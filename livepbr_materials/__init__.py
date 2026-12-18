# SPDX-License-Identifier: GPL-3.0-or-later
"""LivePBR — CC0 4K Procedural PBR Library Extension for Blender 4.2+."""

from __future__ import annotations

import os
import threading
import webbrowser
from pathlib import Path
from typing import Any

import bpy
import bpy.utils.previews
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

from . import catalog_client, shader_builder, translations

COLOR_FAMILY_ITEMS = translations.COLOR_FAMILY_ITEMS
I18N_CTX = translations.I18N_CTX


class _RuntimeState:
    """In-memory session cache shared between background worker threads and main-thread timers."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.catalog: dict[str, Any] | None = None
        self.materials_by_slug: dict[str, dict[str, Any]] = {}
        self.raw_categories: list[tuple[str, str, int]] = []
        self.total_materials = 0
        self.catalog_rev = 0
        self.category_items_cache_key: tuple[str, bool, int] | None = None
        self.category_items: list[tuple[str, str, str]] = [
            ("all", "All Categories", "Browse all LivePBR material categories"),
        ]
        self.busy_catalog = False
        self.busy_import_slug = ""
        self.status_message = ""
        self.status_is_error = False
        self.previews: bpy.utils.previews.ImagePreviewCollection | None = None
        self.pending_thumbs: set[str] = set()
        self.available_update_version = ""
        self.available_update_url = catalog_client.DEFAULT_ADDON_PAGE_URL


_STATE = _RuntimeState()


def _is_online_allowed() -> bool:
    return bool(getattr(bpy.app, "online_access", True))


def _get_prefs(context: bpy.types.Context | None = None) -> LivePBRPreferences | None:
    ctx = context or bpy.context
    addon = ctx.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def _get_cache_root(context: bpy.types.Context | None = None) -> Path:
    prefs = _get_prefs(context)
    if prefs and prefs.cache_directory.strip():
        custom = Path(bpy.path.abspath(prefs.cache_directory.strip()))
        custom.mkdir(parents=True, exist_ok=True)
        return custom
    if hasattr(bpy.utils, "extension_path_user"):
        try:
            return Path(bpy.utils.extension_path_user(__package__, path="cache", create=True))
        except ValueError:
            pass
    fallback = Path(bpy.utils.user_resource("DATAFILES", path="livepbr_cache", create=True))
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _redraw_all_panels() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    if not wm:
        return
    for window in wm.windows:
        screen = window.screen
        if not screen:
            continue
        for area in screen.areas:
            if area.type in {"VIEW_3D", "NODE_EDITOR", "PREFERENCES"}:
                area.tag_redraw()


def _format_bytes(num_bytes: int) -> str:
    if num_bytes <= 0:
        return ""
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.0f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def _set_status(message: str, is_error: bool = False) -> None:
    with _STATE.lock:
        _STATE.status_message = message
        _STATE.status_is_error = is_error
    _redraw_all_panels()


def _ingest_catalog_main_thread(catalog: dict[str, Any]) -> None:
    materials = catalog.get("materials") or []
    cats = catalog.get("categories") or []

    raw_cats: list[tuple[str, str, int]] = []
    for c in cats:
        cid = str(c.get("id") or "").strip()
        cname = str(c.get("name") or cid).strip()
        ccount = int(c.get("count") or 0)
        if cid:
            raw_cats.append((cid, cname, ccount))

    update_info = catalog_client.check_catalog_extension_update(catalog)

    with _STATE.lock:
        _STATE.catalog = catalog
        _STATE.materials_by_slug = {
            str(m.get("slug")): m for m in materials if isinstance(m, dict) and m.get("slug")
        }
        _STATE.raw_categories = raw_cats
        _STATE.total_materials = len(materials)
        _STATE.catalog_rev += 1
        _STATE.category_items_cache_key = None
        _STATE.busy_catalog = False
        _STATE.status_message = translations.tr("Loaded {count} CC0 PBR materials.", count=len(materials))
        _STATE.status_is_error = False
        if update_info:
            _STATE.available_update_version = update_info["version"]
            _STATE.available_update_url = update_info["downloadPageUrl"]
        else:
            _STATE.available_update_version = ""
            _STATE.available_update_url = catalog_client.DEFAULT_ADDON_PAGE_URL

    _rebuild_filtered_items(bpy.context)
    _redraw_all_panels()


def _rebuild_filtered_items(context: bpy.types.Context) -> None:
    scene = getattr(context, "scene", None)
    if scene is None or not hasattr(scene, "livepbr"):
        return
    props = scene.livepbr

    with _STATE.lock:
        catalog = _STATE.catalog
    materials = list(catalog.get("materials") or []) if isinstance(catalog, dict) else []

    filtered = catalog_client.filter_materials(
        materials,
        query=props.search_query,
        category=props.category_filter,
        color_family=props.color_filter,
        openpbr_only=props.openpbr_only,
    )

    prev_slug = ""
    if 0 <= props.active_index < len(props.items):
        prev_slug = props.items[props.active_index].slug

    cache_root = _get_cache_root(context)
    res_key = props.resolution
    props.items.clear()
    new_active = 0

    for idx, m in enumerate(filtered):
        slug = str(m.get("slug") or "")
        entry = props.items.add()
        entry.slug = slug
        entry.title = str(m.get("title") or slug)
        entry.category = str(m.get("category") or "")
        entry.sub_category = str(m.get("subCategory") or "")
        entry.color_family = str(m.get("colorFamily") or "")
        entry.has_openpbr = bool(m.get("hasOpenPbr"))
        phys = m.get("physicalSizeMeters")
        entry.physical_size = (
            f"{phys[0]}x{phys[1]}m" if isinstance(phys, list) and len(phys) == 2 else ""
        )
        dls = m.get("downloads") or {}
        entry.size_1k = _format_bytes(int((dls.get("1k") or {}).get("bytes") or 0))
        entry.size_2k = _format_bytes(int((dls.get("2k") or {}).get("bytes") or 0))
        entry.is_cached = catalog_client.get_material_cache_dir(cache_root, slug, res_key).is_dir()
        if slug == prev_slug:
            new_active = idx

    props.active_index = min(new_active, max(0, len(props.items) - 1))
    _request_active_thumbnail(context)


def _request_active_thumbnail(context: bpy.types.Context) -> None:
    scene = getattr(context, "scene", None)
    if scene is None or not hasattr(scene, "livepbr"):
        return
    props = scene.livepbr
    if not (0 <= props.active_index < len(props.items)):
        return
    slug = props.items[props.active_index].slug
    if not slug or _STATE.previews is None or slug in _STATE.previews:
        return

    with _STATE.lock:
        if slug in _STATE.pending_thumbs:
            return
        meta = _STATE.materials_by_slug.get(slug)
        thumb_url = str(meta.get("thumb") or "") if meta else ""
        if not thumb_url:
            return
        _STATE.pending_thumbs.add(slug)

    cache_root = _get_cache_root(context)
    allow_online = _is_online_allowed()

    def _worker() -> None:
        thumb_path = catalog_client.ensure_thumbnail_cached(
            cache_root=cache_root,
            slug=slug,
            thumb_url=thumb_url,
            allow_online=allow_online,
        )

        def _finish() -> None:
            with _STATE.lock:
                _STATE.pending_thumbs.discard(slug)
            if thumb_path is not None and thumb_path.is_file() and _STATE.previews is not None:
                if slug not in _STATE.previews:
                    try:
                        _STATE.previews.load(slug, str(thumb_path), "IMAGE")
                    except Exception:
                        pass
                _redraw_all_panels()

        bpy.app.timers.register(_finish, first_interval=0.01)

    threading.Thread(target=_worker, daemon=True).start()


def _on_filter_updated(self: LivePBRSceneSettings, context: bpy.types.Context) -> None:
    _rebuild_filtered_items(context)


def _on_active_index_updated(self: LivePBRSceneSettings, context: bpy.types.Context) -> None:
    _request_active_thumbnail(context)


def _category_enum_callback(
    self: LivePBRSceneSettings,
    context: bpy.types.Context | None,
) -> list[tuple[str, str, str]]:
    locale, use_iface = translations.get_ui_locale_state()
    with _STATE.lock:
        cache_key = (locale, use_iface, _STATE.catalog_rev)
        if _STATE.category_items_cache_key == cache_key and _STATE.category_items:
            return _STATE.category_items

        all_label = translations.tr("All Categories")
        if _STATE.total_materials > 0:
            items: list[tuple[str, str, str]] = [
                ("all", f"{all_label} ({_STATE.total_materials})", all_label),
            ]
        else:
            items = [("all", all_label, all_label)]

        for cid, cname, ccount in _STATE.raw_categories:
            localized = translations.tr_category(cid, cname)
            items.append((cid, f"{localized} ({ccount})", localized))

        # Keep strong Python references on _STATE to avoid Blender EnumProperty string GC issues
        _STATE.category_items = items
        _STATE.category_items_cache_key = cache_key
        return _STATE.category_items


def _start_catalog_sync(context: bpy.types.Context, force_refresh: bool = False) -> None:
    with _STATE.lock:
        if _STATE.busy_catalog:
            return
        _STATE.busy_catalog = True
        _STATE.status_message = translations.tr("Syncing LivePBR CC0 catalog...")
        _STATE.status_is_error = False

    cache_root = _get_cache_root(context)
    allow_online = _is_online_allowed()
    _redraw_all_panels()

    def _worker() -> None:
        try:
            catalog = catalog_client.fetch_catalog(
                cache_root=cache_root,
                force_refresh=force_refresh,
                allow_online=allow_online,
            )

            def _apply() -> None:
                _ingest_catalog_main_thread(catalog)

            bpy.app.timers.register(_apply, first_interval=0.01)
        except Exception as exc:
            err_msg = str(exc)

            def _fail() -> None:
                with _STATE.lock:
                    _STATE.busy_catalog = False
                    _STATE.status_message = f"Sync failed: {err_msg}"
                    _STATE.status_is_error = True
                _redraw_all_panels()

            bpy.app.timers.register(_fail, first_interval=0.01)

    threading.Thread(target=_worker, daemon=True).start()


class LivePBRMaterialListItem(bpy.types.PropertyGroup):
    slug: StringProperty(name="Slug")
    title: StringProperty(name="Title")
    category: StringProperty(name="Category")
    sub_category: StringProperty(name="Sub-Category")
    color_family: StringProperty(name="Color")
    physical_size: StringProperty(name="Scale")
    size_1k: StringProperty(name="1K Size")
    size_2k: StringProperty(name="2K Size")
    has_openpbr: BoolProperty(name="OpenPBR")
    is_cached: BoolProperty(name="Cached Locally")


class LivePBRPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    cache_directory: StringProperty(
        name="Cache Folder",
        subtype="DIR_PATH",
        default="",
        translation_context=I18N_CTX,
        description="Optional custom folder for cached LivePBR texture packs (leave blank for Blender's extension user cache)",
    )
    default_resolution: EnumProperty(
        name="Default Resolution",
        translation_context=I18N_CTX,
        items=[
            ("2k", "2K (2048px)", "Download 2K PNG packs (16-bit Height + NormalGL)"),
            ("1k", "1K (1024px)", "Download lightweight 1K PNG packs"),
        ],
        default="2k",
    )
    use_ao_multiply: BoolProperty(
        name="Multiply AO into Base Color",
        default=True,
        translation_context=I18N_CTX,
        description="Blend Ambient Occlusion into Base Color via Mix Multiply (0.45); disable for physically strict Cycles path tracing",
    )
    use_physical_displacement: BoolProperty(
        name="Auto-Calibrate Displacement Height",
        default=True,
        translation_context=I18N_CTX,
        description="Use each material's calibrated physical relief height (meters) instead of a fixed fallback Displacement Scale",
    )
    displacement_scale: FloatProperty(
        name="Displacement Scale",
        default=0.04,
        min=0.0,
        max=2.0,
        soft_max=0.25,
        translation_context=I18N_CTX,
        description="Fallback scale for the 16-bit Height Displacement node when Auto-Calibrate Displacement Height is disabled",
    )
    use_physical_uv_scale: BoolProperty(
        name="Apply Real-World Physical UV Scale",
        default=False,
        translation_context=I18N_CTX,
        description="Scale Mapping node inversely to each material's physicalSizeMeters",
    )
    auto_mark_asset: BoolProperty(
        name="Auto-Mark Imported Materials as Assets",
        default=False,
        translation_context=I18N_CTX,
        description="Automatically mark downloaded materials for Blender's Asset Browser",
    )
    dismissed_update_version: StringProperty(
        name="Dismissed Update Version",
        default="",
        options={"HIDDEN"},
        translation_context=I18N_CTX,
        description="Remembers an extension update version banner dismissed by the user",
    )

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        ver_row = layout.row(align=True)
        ver_row.label(
            text=translations.tr(
                "Installed Version: v{version}",
                version=catalog_client.EXTENSION_VERSION,
            ),
            icon="INFO",
            translate=False,
        )
        with _STATE.lock:
            update_ver = _STATE.available_update_version
        if update_ver:
            ver_row.operator(
                "livepbr.open_extension_update",
                text=translations.tr(
                    "Update v{latest} available (current v{current})",
                    latest=update_ver,
                    current=catalog_client.EXTENSION_VERSION,
                ),
                icon="URL",
                translate=False,
            )
        layout.prop(self, "cache_directory")
        layout.prop(self, "default_resolution")
        col = layout.column(align=True)
        col.prop(self, "use_ao_multiply")
        col.prop(self, "use_physical_displacement")
        col.prop(self, "displacement_scale")
        col.prop(self, "use_physical_uv_scale")
        col.prop(self, "auto_mark_asset")
        row = layout.row()
        row.operator("livepbr.open_cache_dir", icon="FILE_FOLDER", text_ctxt=I18N_CTX)


class LivePBRSceneSettings(bpy.types.PropertyGroup):
    search_query: StringProperty(
        name="Search",
        description="Search 850+ CC0 PBR textures by name, tag, style, or finish",
        default="",
        translation_context=I18N_CTX,
        options={"TEXTEDIT_UPDATE"},
        update=_on_filter_updated,
    )
    category_filter: EnumProperty(
        name="Category",
        translation_context=I18N_CTX,
        items=_category_enum_callback,
        update=_on_filter_updated,
    )
    color_filter: EnumProperty(
        name="Color",
        translation_context=I18N_CTX,
        items=COLOR_FAMILY_ITEMS,
        default="all",
        update=_on_filter_updated,
    )
    openpbr_only: BoolProperty(
        name="OpenPBR Only",
        description="Show materials with extended Coat, Sheen, Glass, SSS, Anisotropy, or Thin-Film channels",
        default=False,
        translation_context=I18N_CTX,
        update=_on_filter_updated,
    )
    resolution: EnumProperty(
        name="Resolution",
        translation_context=I18N_CTX,
        items=[
            ("1k", "1K ZIP", "Instant 1024px PNG pack"),
            ("2k", "2K ZIP", "Production 2048px PNG pack (16-bit Height)"),
        ],
        default="2k",
        update=_on_filter_updated,
    )
    mark_as_asset: BoolProperty(
        name="Mark as Asset",
        description="Register imported material in Blender's Asset Browser with tags & preview",
        default=False,
        translation_context=I18N_CTX,
    )
    items: CollectionProperty(type=LivePBRMaterialListItem)
    active_index: IntProperty(
        name="Active Material Index",
        default=0,
        update=_on_active_index_updated,
    )


class LIVEPBR_UL_material_list(bpy.types.UIList):
    def draw_item(
        self,
        context: bpy.types.Context,
        layout: bpy.types.UILayout,
        data: Any,
        item: LivePBRMaterialListItem,
        icon: int,
        active_data: Any,
        active_propname: str,
        index: int = 0,
    ) -> None:
        if self.layout_type in {"DEFAULT", "COMPACT"}:
            row = layout.row(align=True)
            row_icon = "CHECKMARK" if item.is_cached else ("SHADING_RENDERED" if item.has_openpbr else "MATERIAL")
            row.label(text=item.title, icon=row_icon, translate=False)
            sub = row.row()
            sub.alignment = "RIGHT"
            sub.scale_x = 0.72
            sub.label(text=translations.tr_category(item.category), translate=False)
        elif self.layout_type == "GRID":
            layout.alignment = "CENTER"
            layout.label(text="", icon="MATERIAL")


class LIVEPBR_OT_refresh_catalog(bpy.types.Operator):
    bl_idname = "livepbr.refresh_catalog"
    bl_label = "Sync LivePBR Catalog"
    bl_description = "Fetch the latest CC0 procedural PBR material catalog from livepbr.com"

    force: BoolProperty(default=True)

    def execute(self, context: bpy.types.Context) -> set[str]:
        if not _is_online_allowed() and catalog_client.load_cached_catalog(_get_cache_root(context)) is None:
            self.report(
                {"WARNING"},
                "Enable Preferences -> System -> Network -> Allow Online Access to sync LivePBR.",
            )
            return {"CANCELLED"}
        _start_catalog_sync(context, force_refresh=self.force)
        return {"FINISHED"}


class LIVEPBR_OT_clear_filters(bpy.types.Operator):
    bl_idname = "livepbr.clear_filters"
    bl_label = "Reset Filters"
    bl_description = "Clear search query, category, color, and OpenPBR filters"

    def execute(self, context: bpy.types.Context) -> set[str]:
        props = context.scene.livepbr
        props.search_query = ""
        props.category_filter = "all"
        props.color_filter = "all"
        props.openpbr_only = False
        _rebuild_filtered_items(context)
        return {"FINISHED"}


class LIVEPBR_OT_import_material(bpy.types.Operator):
    bl_idname = "livepbr.import_material"
    bl_label = "Import LivePBR Material"
    bl_description = "Download (or load cached) CC0 PBR maps and build a Principled BSDF v4 / OpenPBR material"

    apply_to_selected: BoolProperty(default=True)
    force_mark_asset: BoolProperty(default=False)

    def execute(self, context: bpy.types.Context) -> set[str]:
        props = context.scene.livepbr
        if not (0 <= props.active_index < len(props.items)):
            self.report({"WARNING"}, "Select a material from the list first.")
            return {"CANCELLED"}

        slug = props.items[props.active_index].slug
        with _STATE.lock:
            if _STATE.busy_import_slug:
                self.report({"INFO"}, f"Already importing {_STATE.busy_import_slug}...")
                return {"CANCELLED"}
            meta = dict(_STATE.materials_by_slug.get(slug) or {})
            if not meta:
                self.report({"ERROR"}, "Material metadata not loaded. Click Sync Catalog first.")
                return {"CANCELLED"}
            _STATE.busy_import_slug = slug
            _STATE.status_message = translations.tr(
                "Downloading {title} ({res})...",
                title=meta.get("title", slug),
                res=props.resolution.upper(),
            )
            _STATE.status_is_error = False

        prefs = _get_prefs(context)
        cache_root = _get_cache_root(context)
        resolution = props.resolution
        allow_online = _is_online_allowed()
        use_ao = prefs.use_ao_multiply if prefs else True
        use_phys_disp = prefs.use_physical_displacement if prefs else True
        disp_scale = prefs.displacement_scale if prefs else 0.04
        use_phys = prefs.use_physical_uv_scale if prefs else False
        mark_asset = bool(self.force_mark_asset or props.mark_as_asset or (prefs and prefs.auto_mark_asset))
        apply_sel = bool(self.apply_to_selected)

        _redraw_all_panels()

        def _worker() -> None:
            try:
                mat_dir = catalog_client.download_and_extract_material(
                    cache_root=cache_root,
                    material=meta,
                    resolution=resolution,
                    allow_online=allow_online,
                )
                maps = catalog_client.discover_texture_maps(mat_dir)
                if not maps:
                    raise RuntimeError("No PBR texture maps were found inside the downloaded archive.")

                thumb_path = catalog_client.ensure_thumbnail_cached(
                    cache_root=cache_root,
                    slug=slug,
                    thumb_url=str(meta.get("thumb") or ""),
                    allow_online=allow_online,
                )

                def _build_on_main_thread() -> None:
                    try:
                        mat = shader_builder.build_pbr_material(
                            material_meta=meta,
                            maps=maps,
                            resolution=resolution,
                            use_ao_multiply=use_ao,
                            displacement_scale=disp_scale,
                            use_physical_uv_scale=use_phys,
                            mark_as_asset=mark_asset,
                            thumb_path=thumb_path,
                            use_physical_displacement=use_phys_disp,
                        )
                        assigned = 0
                        if apply_sel:
                            assigned = shader_builder.assign_material_to_selected(bpy.context, mat)

                        asset_note = translations.tr(" · Marked as Asset") if mark_asset else ""
                        if apply_sel and assigned > 0:
                            msg = translations.tr(
                                "Applied '{name}' to {count} object(s) ({maps} maps){asset}.",
                                name=mat.name,
                                count=assigned,
                                maps=len(maps),
                                asset=asset_note,
                            )
                        else:
                            msg = translations.tr(
                                "Created material '{name}' ({maps} maps){asset}.",
                                name=mat.name,
                                maps=len(maps),
                                asset=asset_note,
                            )
                        with _STATE.lock:
                            _STATE.busy_import_slug = ""
                            _STATE.status_message = msg
                            _STATE.status_is_error = False
                        _rebuild_filtered_items(bpy.context)
                    except Exception as build_err:
                        with _STATE.lock:
                            _STATE.busy_import_slug = ""
                            _STATE.status_message = f"Shader build error: {build_err}"
                            _STATE.status_is_error = True
                    _redraw_all_panels()

                bpy.app.timers.register(_build_on_main_thread, first_interval=0.01)
            except Exception as exc:
                err_msg = str(exc)

                def _fail_on_main_thread() -> None:
                    with _STATE.lock:
                        _STATE.busy_import_slug = ""
                        _STATE.status_message = f"Import failed: {err_msg}"
                        _STATE.status_is_error = True
                    _redraw_all_panels()

                bpy.app.timers.register(_fail_on_main_thread, first_interval=0.01)

        threading.Thread(target=_worker, daemon=True).start()
        return {"FINISHED"}


class LIVEPBR_OT_open_in_studio(bpy.types.Operator):
    bl_idname = "livepbr.open_in_studio"
    bl_label = "Customize 4K in WebGPU Studio"
    bl_description = "Open this material in LivePBR's browser WebGPU Studio for 4K 16-bit export and parameter tweaking"

    def execute(self, context: bpy.types.Context) -> set[str]:
        props = context.scene.livepbr
        url = "https://livepbr.com/studio/"
        if 0 <= props.active_index < len(props.items):
            slug = props.items[props.active_index].slug
            with _STATE.lock:
                meta = _STATE.materials_by_slug.get(slug)
            if meta and meta.get("studioUrl"):
                url = str(meta["studioUrl"])
        webbrowser.open(url)
        return {"FINISHED"}


class LIVEPBR_OT_open_material_page(bpy.types.Operator):
    bl_idname = "livepbr.open_material_page"
    bl_label = "View on LivePBR.com"
    bl_description = "Open this material's detail page on livepbr.com"

    def execute(self, context: bpy.types.Context) -> set[str]:
        props = context.scene.livepbr
        url = "https://livepbr.com/"
        if 0 <= props.active_index < len(props.items):
            slug = props.items[props.active_index].slug
            with _STATE.lock:
                meta = _STATE.materials_by_slug.get(slug)
            if meta and meta.get("detailUrl"):
                url = str(meta["detailUrl"])
        webbrowser.open(url)
        return {"FINISHED"}


class LIVEPBR_OT_open_cache_dir(bpy.types.Operator):
    bl_idname = "livepbr.open_cache_dir"
    bl_label = "Open Local Cache Folder"
    bl_description = "Reveal the folder where downloaded LivePBR texture packs are stored"

    def execute(self, context: bpy.types.Context) -> set[str]:
        cache_dir = _get_cache_root(context)
        cache_dir.mkdir(parents=True, exist_ok=True)
        try:
            bpy.ops.wm.path_open(filepath=str(cache_dir))
        except Exception:
            if os.name == "nt":
                os.startfile(str(cache_dir))  # type: ignore[attr-defined]
        return {"FINISHED"}


class LIVEPBR_OT_open_extension_update(bpy.types.Operator):
    bl_idname = "livepbr.open_extension_update"
    bl_label = "Get Update on LivePBR.com"
    bl_description = "Open the LivePBR Blender extension page to review and download the latest version"

    def execute(self, context: bpy.types.Context) -> set[str]:
        with _STATE.lock:
            url = _STATE.available_update_url or catalog_client.DEFAULT_ADDON_PAGE_URL
        if not catalog_client.is_allowed_url(url):
            url = catalog_client.DEFAULT_ADDON_PAGE_URL
        webbrowser.open(url)
        return {"FINISHED"}


class LIVEPBR_OT_dismiss_extension_update(bpy.types.Operator):
    bl_idname = "livepbr.dismiss_extension_update"
    bl_label = "Dismiss Update Notice"
    bl_description = "Hide this extension update notice until a newer version is released"

    def execute(self, context: bpy.types.Context) -> set[str]:
        with _STATE.lock:
            update_ver = _STATE.available_update_version
        prefs = _get_prefs(context)
        if prefs is not None and update_ver:
            prefs.dismissed_update_version = update_ver
        _redraw_all_panels()
        return {"FINISHED"}


def _draw_livepbr_panel(layout: bpy.types.UILayout, context: bpy.types.Context) -> None:
    props = context.scene.livepbr
    prefs = _get_prefs(context)
    dismissed_ver = prefs.dismissed_update_version if prefs is not None else ""
    with _STATE.lock:
        busy_catalog = _STATE.busy_catalog
        busy_import = _STATE.busy_import_slug
        status_msg = _STATE.status_message
        status_err = _STATE.status_is_error
        total_loaded = len(_STATE.materials_by_slug)
        update_ver = _STATE.available_update_version

    # Header controls
    top = layout.row(align=True)
    sync_label = (
        translations.tr("Syncing...")
        if busy_catalog
        else (
            translations.tr("Sync Catalog")
            if total_loaded == 0
            else translations.tr("Refresh ({count})", count=total_loaded)
        )
    )
    sync_op = top.operator(
        "livepbr.refresh_catalog",
        text=sync_label,
        icon="FILE_REFRESH",
        translate=False,
    )
    sync_op.force = True
    top.operator("livepbr.open_cache_dir", text="", icon="FILE_FOLDER")

    if not _is_online_allowed():
        warn = layout.box()
        warn.label(text="Blender Online Access is disabled.", icon="INFO", text_ctxt=I18N_CTX)
        warn.label(text="Enable: Preferences -> System -> Network.", text_ctxt=I18N_CTX)

    if update_ver and update_ver != dismissed_ver:
        upd_box = layout.box()
        upd_row = upd_box.row(align=True)
        upd_row.label(
            text=translations.tr(
                "Update v{latest} available (current v{current})",
                latest=update_ver,
                current=catalog_client.EXTENSION_VERSION,
            ),
            icon="INFO",
            translate=False,
        )
        upd_row.operator("livepbr.dismiss_extension_update", text="", icon="X")
        upd_box.operator(
            "livepbr.open_extension_update",
            text="Get Update on LivePBR.com",
            icon="URL",
            text_ctxt=I18N_CTX,
        )

    # Search & Filter Controls
    filter_box = layout.box()
    row = filter_box.row(align=True)
    row.prop(props, "search_query", text="", icon="VIEWZOOM")
    if props.search_query or props.category_filter != "all" or props.color_filter != "all" or props.openpbr_only:
        row.operator("livepbr.clear_filters", text="", icon="X")

    split = filter_box.split(factor=0.55, align=True)
    split.prop(props, "category_filter", text="")
    split.prop(props, "color_filter", text="")

    opt_row = filter_box.row(align=True)
    opt_row.prop(props, "openpbr_only", toggle=True)
    opt_row.prop(props, "resolution", expand=True)

    # Material List
    layout.label(text=translations.tr("Materials ({count} shown):", count=len(props.items)), translate=False)
    layout.template_list(
        "LIVEPBR_UL_material_list",
        "",
        props,
        "items",
        props,
        "active_index",
        rows=7,
    )

    # Active Material Card
    if 0 <= props.active_index < len(props.items):
        active = props.items[props.active_index]
        card = layout.box()

        head = card.row(align=True)
        head.label(
            text=active.title,
            icon="SHADING_RENDERED" if active.has_openpbr else "MATERIAL",
            translate=False,
        )

        if _STATE.previews is not None and active.slug in _STATE.previews:
            icon_id = _STATE.previews[active.slug].icon_id
            prev_row = card.row()
            prev_row.alignment = "CENTER"
            prev_row.template_icon(icon_value=icon_id, scale=5.5)

        meta_bits = [translations.tr_category(active.category)]
        if active.color_family:
            meta_bits.append(translations.tr_color_family(active.color_family))
        if active.physical_size:
            meta_bits.append(active.physical_size)
        size_hint = active.size_2k if props.resolution == "2k" else active.size_1k
        if size_hint:
            meta_bits.append(size_hint)
        card.label(text=" · ".join(bit for bit in meta_bits if bit), translate=False)

        card.prop(props, "mark_as_asset")

        actions = card.column(align=True)
        actions.enabled = not bool(busy_import)
        import_label = (
            translations.tr("Importing {res}...", res=props.resolution.upper())
            if busy_import
            else translations.tr("Import & Apply ({res})", res=props.resolution.upper())
        )
        op_apply = actions.operator(
            "livepbr.import_material",
            text=import_label,
            icon="IMPORT",
            translate=False,
        )
        op_apply.apply_to_selected = True
        op_apply.force_mark_asset = False

        sub_row = actions.row(align=True)
        op_create = sub_row.operator("livepbr.import_material", text="Add Only", icon="ADD", text_ctxt=I18N_CTX)
        op_create.apply_to_selected = False
        op_create.force_mark_asset = False

        op_asset = sub_row.operator(
            "livepbr.import_material",
            text="To Asset Browser",
            icon="ASSET_MANAGER",
            text_ctxt=I18N_CTX,
        )
        op_asset.apply_to_selected = False
        op_asset.force_mark_asset = True

        web_row = card.row(align=True)
        web_row.operator("livepbr.open_in_studio", text="4K WebGPU Studio", icon="URL", text_ctxt=I18N_CTX)
        web_row.operator("livepbr.open_material_page", text="Web Page", icon="WORLD", text_ctxt=I18N_CTX)

    # Status Bar & Installed Version
    display_status = status_msg or translations.tr("Click Sync Catalog to load 850+ CC0 PBR materials.")
    if display_status:
        st_box = layout.box()
        st_box.label(text=display_status, icon="ERROR" if status_err else "INFO", translate=False)
    ver_footer = layout.row()
    ver_footer.alignment = "RIGHT"
    ver_footer.label(text=f"LivePBR v{catalog_client.EXTENSION_VERSION}", translate=False)


class VIEW3D_PT_livepbr_main(bpy.types.Panel):
    bl_label = "LivePBR CC0 Library"
    bl_translation_context = I18N_CTX
    bl_idname = "VIEW3D_PT_livepbr_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "LivePBR"

    def draw(self, context: bpy.types.Context) -> None:
        _draw_livepbr_panel(self.layout, context)


class NODE_PT_livepbr_shader(bpy.types.Panel):
    bl_label = "LivePBR CC0 Library"
    bl_translation_context = I18N_CTX
    bl_idname = "NODE_PT_livepbr_shader"
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "UI"
    bl_category = "LivePBR"

    @classmethod
    def poll(cls, context: bpy.types.Context) -> bool:
        space = getattr(context, "space_data", None)
        return bool(space and getattr(space, "tree_type", "") == "ShaderNodeTree")

    def draw(self, context: bpy.types.Context) -> None:
        _draw_livepbr_panel(self.layout, context)


def _auto_load_cached_catalog_on_startup() -> None:
    try:
        cache_root = _get_cache_root(bpy.context)
        cached = catalog_client.load_cached_catalog(cache_root)
        if cached is not None:
            _ingest_catalog_main_thread(cached)
        elif _is_online_allowed():
            _start_catalog_sync(bpy.context, force_refresh=False)
    except Exception:
        pass
    return None


CLASSES = (
    LivePBRMaterialListItem,
    LivePBRPreferences,
    LivePBRSceneSettings,
    LIVEPBR_UL_material_list,
    LIVEPBR_OT_refresh_catalog,
    LIVEPBR_OT_clear_filters,
    LIVEPBR_OT_import_material,
    LIVEPBR_OT_open_in_studio,
    LIVEPBR_OT_open_material_page,
    LIVEPBR_OT_open_cache_dir,
    LIVEPBR_OT_open_extension_update,
    LIVEPBR_OT_dismiss_extension_update,
    VIEW3D_PT_livepbr_main,
    NODE_PT_livepbr_shader,
)


def register() -> None:
    translations.register_translations(__package__)
    _STATE.previews = bpy.utils.previews.new()
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.livepbr = PointerProperty(type=LivePBRSceneSettings)
    bpy.app.timers.register(_auto_load_cached_catalog_on_startup, first_interval=0.5)


def unregister() -> None:
    if hasattr(bpy.types.Scene, "livepbr"):
        del bpy.types.Scene.livepbr
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    if _STATE.previews is not None:
        bpy.utils.previews.remove(_STATE.previews)
        _STATE.previews = None
    translations.unregister_translations(__package__)
