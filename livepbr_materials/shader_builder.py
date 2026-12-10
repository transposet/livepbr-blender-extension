# SPDX-License-Identifier: GPL-3.0-or-later
"""Principled BSDF v4 + OpenPBR shader node builder & Asset Browser tagging for Blender 4.2+."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy

SRGB_CHANNELS = frozenset(
    {
        "base_color",
        "emissive",
        "fuzz_color",
        "coat_color",
        "subsurface_color",
        "transmission_color",
    }
)


def _load_image(path: Path, is_color: bool) -> bpy.types.Image:
    img = bpy.data.images.load(str(path), check_existing=True)
    target_space = "sRGB" if is_color else "Non-Color"
    try:
        img.colorspace_settings.name = target_space
    except TypeError:
        # Fallback if a custom OCIO config uses alternate names
        if not is_color:
            for fallback in ("Raw", "Linear", "Generic Data"):
                try:
                    img.colorspace_settings.name = fallback
                    break
                except TypeError:
                    continue
    return img


def _set_input_default(node: bpy.types.Node, socket_name: str, value: Any) -> bool:
    sock = node.inputs.get(socket_name)
    if sock is None:
        return False
    try:
        sock.default_value = value
        return True
    except (TypeError, ValueError):
        return False


def _add_image_node(
    nodes: bpy.types.Nodes,
    links: bpy.types.NodeLinks,
    mapping_node: bpy.types.Node,
    path: Path,
    label: str,
    is_color: bool,
    location: tuple[float, float],
) -> bpy.types.ShaderNodeTexImage:
    tex = nodes.new(type="ShaderNodeTexImage")
    tex.label = label
    tex.image = _load_image(path, is_color=is_color)
    tex.location = location
    tex.width = 240
    links.new(mapping_node.outputs["Vector"], tex.inputs["Vector"])
    return tex


def build_pbr_material(
    material_meta: dict[str, Any],
    maps: dict[str, Path],
    resolution: str = "2k",
    use_ao_multiply: bool = True,
    displacement_scale: float = 0.04,
    use_physical_uv_scale: bool = False,
    mark_as_asset: bool = False,
    thumb_path: Path | None = None,
) -> bpy.types.Material:
    """Create or rebuild a calibrated Blender 4.2+ Principled BSDF v4 / OpenPBR material."""
    title = str(material_meta.get("title") or material_meta.get("slug") or "LivePBR Material")
    slug = str(material_meta.get("slug") or "material")
    mat_name = f"LivePBR_{title} ({resolution.upper()})"

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat["livepbr_slug"] = slug
    mat["livepbr_license"] = "CC0-1.0"
    mat["livepbr_url"] = str(material_meta.get("detailUrl") or f"https://livepbr.com/textures/{slug}/")

    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    # Output & Principled BSDF v4
    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (640, 260)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 260)
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    # UV Coordinates + Mapping (supports real-world physicalSizeMeters scale)
    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-1040, 120)

    mapping = nodes.new(type="ShaderNodeMapping")
    mapping.location = (-820, 120)
    phys = material_meta.get("physicalSizeMeters")
    if use_physical_uv_scale and isinstance(phys, list) and len(phys) == 2:
        try:
            sx = max(0.05, float(phys[0]))
            sy = max(0.05, float(phys[1]))
            mapping.inputs["Scale"].default_value = (1.0 / sx, 1.0 / sy, 1.0)
        except (TypeError, ValueError):
            pass
    links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    # Stack image texture nodes cleanly from top to bottom
    y_cursor = 640
    y_step = 285

    def next_loc(x: float = -480) -> tuple[float, float]:
        nonlocal y_cursor
        loc = (x, y_cursor)
        y_cursor -= y_step
        return loc

    # 1. Base Color + optional AO Multiply
    base_node = None
    if "base_color" in maps:
        base_node = _add_image_node(nodes, links, mapping, maps["base_color"], "Base Color", True, next_loc())

    if base_node is not None and use_ao_multiply and "ao" in maps:
        ao_node = _add_image_node(nodes, links, mapping, maps["ao"], "Ambient Occlusion", False, next_loc())
        mix_ao = nodes.new(type="ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.label = "AO Multiply"
        mix_ao.location = (-120, base_node.location.y - 60)
        mix_ao.inputs["Factor"].default_value = 0.45
        links.new(base_node.outputs["Color"], mix_ao.inputs["A"])
        links.new(ao_node.outputs["Color"], mix_ao.inputs["B"])
        links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    elif base_node is not None:
        links.new(base_node.outputs["Color"], bsdf.inputs["Base Color"])

    # 2. Core PBR scalar maps
    direct_scalar_slots: list[tuple[str, str, str]] = [
        ("metallic", "Metallic", "Metallic"),
        ("roughness", "Roughness", "Roughness"),
        ("opacity", "Opacity (Alpha)", "Alpha"),
        ("specular_ior", "Specular IOR Level", "Specular IOR Level"),
        ("anisotropy", "Anisotropic", "Anisotropic"),
        ("anisotropy_angle", "Anisotropic Rotation", "Anisotropic Rotation"),
        ("coat_weight", "Coat Weight", "Coat Weight"),
        ("coat_roughness", "Coat Roughness", "Coat Roughness"),
        ("fuzz_weight", "Sheen Weight", "Sheen Weight"),
        ("fuzz_roughness", "Sheen Roughness", "Sheen Roughness"),
        ("transmission_weight", "Transmission Weight", "Transmission Weight"),
        ("subsurface_weight", "Subsurface Weight", "Subsurface Weight"),
        ("thin_film_weight", "Thin Film Weight", "Thin Film Weight"),
        ("thin_film_thickness", "Thin Film Thickness", "Thin Film Thickness"),
    ]

    for ch_key, label, bsdf_socket in direct_scalar_slots:
        if ch_key not in maps:
            continue
        sock = bsdf.inputs.get(bsdf_socket)
        if sock is None:
            continue
        node = _add_image_node(
            nodes,
            links,
            mapping,
            maps[ch_key],
            label,
            ch_key in SRGB_CHANNELS,
            next_loc(),
        )
        links.new(node.outputs["Color"], sock)
        if ch_key == "subsurface_weight":
            _set_input_default(bsdf, "Subsurface Scale", 0.05)

    # 3. Color tint OpenPBR sockets (Sheen Tint, Coat Tint, Emissive)
    if "fuzz_color" in maps and bsdf.inputs.get("Sheen Tint") is not None:
        n = _add_image_node(nodes, links, mapping, maps["fuzz_color"], "Sheen Tint (Fuzz)", True, next_loc())
        links.new(n.outputs["Color"], bsdf.inputs["Sheen Tint"])

    if "coat_color" in maps and bsdf.inputs.get("Coat Tint") is not None:
        n = _add_image_node(nodes, links, mapping, maps["coat_color"], "Coat Tint", True, next_loc())
        links.new(n.outputs["Color"], bsdf.inputs["Coat Tint"])

    if "emissive" in maps and bsdf.inputs.get("Emission Color") is not None:
        n = _add_image_node(nodes, links, mapping, maps["emissive"], "Emissive", True, next_loc())
        links.new(n.outputs["Color"], bsdf.inputs["Emission Color"])
        _set_input_default(bsdf, "Emission Strength", 1.0)

    # 4. OpenGL NormalGL -> Tangent Space Normal Map
    if "normal" in maps and bsdf.inputs.get("Normal") is not None:
        norm_tex = _add_image_node(nodes, links, mapping, maps["normal"], "Normal (OpenGL)", False, next_loc())
        norm_map = nodes.new(type="ShaderNodeNormalMap")
        norm_map.space = "TANGENT"
        norm_map.location = (-120, norm_tex.location.y)
        norm_map.inputs["Strength"].default_value = 1.0
        links.new(norm_tex.outputs["Color"], norm_map.inputs["Color"])
        links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    # 5. OpenPBR Coat NormalGL
    if "coat_normal" in maps and bsdf.inputs.get("Coat Normal") is not None:
        cn_tex = _add_image_node(nodes, links, mapping, maps["coat_normal"], "Coat Normal (OpenGL)", False, next_loc())
        cn_map = nodes.new(type="ShaderNodeNormalMap")
        cn_map.space = "TANGENT"
        cn_map.location = (-120, cn_tex.location.y)
        links.new(cn_tex.outputs["Color"], cn_map.inputs["Color"])
        links.new(cn_map.outputs["Normal"], bsdf.inputs["Coat Normal"])

    # 6. 16-bit Height -> Displacement node (Midlevel 0.5)
    if "height" in maps:
        h_tex = _add_image_node(nodes, links, mapping, maps["height"], "Height (16-bit)", False, next_loc())
        disp = nodes.new(type="ShaderNodeDisplacement")
        disp.location = (260, -240)
        disp.inputs["Midlevel"].default_value = 0.5
        disp.inputs["Scale"].default_value = max(0.0, float(displacement_scale))
        links.new(h_tex.outputs["Color"], disp.inputs["Height"])
        links.new(disp.outputs["Displacement"], output.inputs["Displacement"])
        if hasattr(mat, "displacement_method"):
            try:
                mat.displacement_method = "BOTH"
            except TypeError:
                pass

    # 7. Optional Blender Asset Browser registration
    if mark_as_asset:
        _mark_material_as_asset(mat, material_meta, thumb_path)

    return mat


def _mark_material_as_asset(
    mat: bpy.types.Material,
    material_meta: dict[str, Any],
    thumb_path: Path | None = None,
) -> None:
    try:
        mat.asset_mark()
        asset_data = mat.asset_data
        if asset_data is not None:
            asset_data.author = "LivePBR (CC0 1.0)"
            asset_data.license = "CC0 1.0 Universal Public Domain"
            cat = str(material_meta.get("category") or "")
            sub = str(material_meta.get("subCategory") or "")
            phys = material_meta.get("physicalSizeMeters")
            phys_str = (
                f"{phys[0]}x{phys[1]}m"
                if isinstance(phys, list) and len(phys) == 2
                else ""
            )
            asset_data.description = (
                f"CC0 1.0 procedural PBR material from LivePBR ({cat}/{sub} {phys_str}). "
                f"Customize 4K at {material_meta.get('studioUrl', 'https://livepbr.com/studio/')}"
            ).strip()

            tag_pool: list[str] = ["LivePBR", "CC0"]
            if cat:
                tag_pool.append(cat)
            color_family = str(material_meta.get("colorFamily") or "")
            if color_family:
                tag_pool.append(color_family)
            if material_meta.get("hasOpenPbr"):
                tag_pool.append("OpenPBR")
            for t in (material_meta.get("tags") or [])[:6]:
                if isinstance(t, str) and t.strip():
                    tag_pool.append(t.strip())

            seen: set[str] = set()
            for tag in tag_pool:
                low = tag.lower()
                if low not in seen:
                    seen.add(low)
                    asset_data.tags.new(tag, skip_if_exists=True)

        if thumb_path is not None and thumb_path.is_file():
            try:
                with bpy.context.temp_override(id=mat):
                    bpy.ops.ed.lib_id_load_custom_preview(filepath=str(thumb_path))
            except Exception:
                mat.asset_generate_preview()
        else:
            mat.asset_generate_preview()
    except Exception:
        # Asset Browser tagging is optional and should never block shader creation
        pass


def assign_material_to_selected(
    context: bpy.types.Context,
    mat: bpy.types.Material,
) -> int:
    """Assign the created PBR material to all selected mesh/surface/curve objects."""
    assigned = 0
    selected = list(getattr(context, "selected_objects", []) or [])
    if not selected and getattr(context, "active_object", None) is not None:
        selected = [context.active_object]

    for obj in selected:
        if obj is None or not hasattr(obj, "data") or obj.data is None:
            continue
        if not hasattr(obj.data, "materials"):
            continue
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            slot_idx = max(0, min(obj.active_material_index, len(obj.data.materials) - 1))
            obj.data.materials[slot_idx] = mat
        assigned += 1
    return assigned
