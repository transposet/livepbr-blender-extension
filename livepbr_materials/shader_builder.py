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
        "material_id",
    }
)

# Fallback peak-to-valley physical relief depths (meters) when catalog metadata lacks `displacementMeters`.
CATEGORY_DISPLACEMENT_METERS: dict[str, float] = {
    "asphalt": 0.010,
    "brick": 0.015,
    "concrete": 0.010,
    "fabric": 0.003,
    "facade": 0.040,
    "food": 0.007,
    "glass": 0.006,
    "ground": 0.024,
    "leather": 0.002,
    "metal": 0.006,
    "organic": 0.004,
    "paint": 0.002,
    "paper": 0.003,
    "plants": 0.020,
    "plaster": 0.006,
    "plastic": 0.004,
    "roofing": 0.032,
    "stone": 0.022,
    "synthetic": 0.004,
    "tile": 0.004,
    "water": 0.010,
    "wood": 0.005,
}

ASSET_KIND_MAX_DISPLACEMENT_METERS: dict[str, float] = {
    "decal": 0.003,
    "atlas": 0.008,
    "generator": 0.010,
}


def resolve_displacement_scale(
    material_meta: dict[str, Any],
    fallback_scale: float = 0.04,
    use_physical_displacement: bool = True,
) -> float:
    """Resolve calibrated real-world displacement height (meters) for a LivePBR material."""
    if not use_physical_displacement:
        return max(0.0, float(fallback_scale))

    raw_disp = material_meta.get("displacementMeters")
    if isinstance(raw_disp, (int, float)) and raw_disp > 0:
        return max(0.0002, min(0.12, float(raw_disp)))

    category = str(material_meta.get("category") or "").strip().lower()
    asset_kind = str(material_meta.get("assetKind") or "").strip().lower()
    base = CATEGORY_DISPLACEMENT_METERS.get(category, max(0.001, min(0.04, float(fallback_scale))))

    phys = material_meta.get("physicalSizeMeters")
    if isinstance(phys, list) and len(phys) == 2:
        try:
            span = max(0.05, min(float(phys[0]), float(phys[1])))
            base = min(base, max(0.0005, span * 0.04))
        except (TypeError, ValueError):
            pass

    kind_cap = ASSET_KIND_MAX_DISPLACEMENT_METERS.get(asset_kind)
    if kind_cap is not None:
        base = min(base, kind_cap)

    return round(max(0.0002, min(0.12, base)), 4)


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
    use_physical_displacement: bool = True,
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

    # 2. Core PBR scalar maps (direct 0..1 sockets; IOR and Thin Film calibrated below)
    direct_scalar_slots: list[tuple[str, str, str]] = [
        ("metallic", "Metallic", "Metallic"),
        ("roughness", "Roughness", "Roughness"),
        ("opacity", "Opacity (Alpha)", "Alpha"),
        ("anisotropy", "Anisotropic", "Anisotropic"),
        ("anisotropy_angle", "Anisotropic Rotation", "Anisotropic Rotation"),
        ("coat_weight", "Coat Weight", "Coat Weight"),
        ("coat_roughness", "Coat Roughness", "Coat Roughness"),
        ("fuzz_weight", "Sheen Weight", "Sheen Weight"),
        ("fuzz_roughness", "Sheen Roughness", "Sheen Roughness"),
        ("transmission_weight", "Transmission Weight", "Transmission Weight"),
        ("subsurface_weight", "Subsurface Weight", "Subsurface Weight"),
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

    # 2b. Cycles OpenPBR calibrated sockets:
    # - SpecularIOR [0..1] -> physical IOR [1.0..2.5] wired to BSDF IOR (keep Specular IOR Level = 0.5)
    ior_sock = bsdf.inputs.get("IOR")
    if "specular_ior" in maps and ior_sock is not None:
        spec_tex = _add_image_node(nodes, links, mapping, maps["specular_ior"], "Specular IOR", False, next_loc())
        _set_input_default(bsdf, "Specular IOR Level", 0.5)
        ior_madd = nodes.new(type="ShaderNodeMath")
        ior_madd.operation = "MULTIPLY_ADD"
        ior_madd.label = "IOR (1.0-2.5)"
        ior_madd.location = (spec_tex.location.x + 280, spec_tex.location.y)
        ior_madd.inputs[1].default_value = 1.5
        ior_madd.inputs[2].default_value = 1.0
        links.new(spec_tex.outputs["Color"], ior_madd.inputs[0])
        links.new(ior_madd.outputs["Value"], ior_sock)

    # - ThinFilmThickness [0..1] -> optical path 250..900 nm, gated by ThinFilmWeight + substrate Thin Film IOR
    tf_sock = bsdf.inputs.get("Thin Film Thickness")
    if "thin_film_thickness" in maps and tf_sock is not None:
        tf_tex = _add_image_node(
            nodes,
            links,
            mapping,
            maps["thin_film_thickness"],
            "Thin Film Thickness",
            False,
            next_loc(),
        )
        tf_madd = nodes.new(type="ShaderNodeMath")
        tf_madd.operation = "MULTIPLY_ADD"
        tf_madd.label = "Thin Film (250-900nm)"
        tf_madd.location = (tf_tex.location.x + 280, tf_tex.location.y)
        tf_madd.inputs[1].default_value = 650.0
        tf_madd.inputs[2].default_value = 250.0
        links.new(tf_tex.outputs["Color"], tf_madd.inputs[0])

        if "thin_film_weight" in maps:
            tfw_tex = _add_image_node(
                nodes,
                links,
                mapping,
                maps["thin_film_weight"],
                "Thin Film Weight",
                False,
                next_loc(),
            )
            tf_gate = nodes.new(type="ShaderNodeMath")
            tf_gate.operation = "MULTIPLY"
            tf_gate.label = "Thin Film Weight Gate"
            tf_gate.location = (tf_madd.location.x + 200, tf_madd.location.y)
            links.new(tf_madd.outputs["Value"], tf_gate.inputs[0])
            links.new(tfw_tex.outputs["Color"], tf_gate.inputs[1])
            links.new(tf_gate.outputs["Value"], tf_sock)
        else:
            links.new(tf_madd.outputs["Value"], tf_sock)

        is_metallic = bool(material_meta.get("hasMetallic")) or ("metallic" in maps)
        _set_input_default(bsdf, "Thin Film IOR", 1.65 if is_metallic else 2.25)

    # - SubsurfaceColor (sRGB) -> Subsurface Radius (replaces skin-red (1.0, 0.2, 0.1) default)
    sss_rad_sock = bsdf.inputs.get("Subsurface Radius")
    if "subsurface_color" in maps and sss_rad_sock is not None:
        ssc_node = _add_image_node(
            nodes,
            links,
            mapping,
            maps["subsurface_color"],
            "Subsurface Color (Radius)",
            True,
            next_loc(),
        )
        links.new(ssc_node.outputs["Color"], sss_rad_sock)

    # - P1 SSS Thickness (Non-Color) -> modulates Subsurface Scale when SSS is active
    sss_scale_sock = bsdf.inputs.get("Subsurface Scale")
    if "thickness" in maps and "subsurface_weight" in maps and sss_scale_sock is not None:
        thick_node = _add_image_node(
            nodes,
            links,
            mapping,
            maps["thickness"],
            "Utility: SSS Thickness",
            False,
            next_loc(),
        )
        thick_mul = nodes.new(type="ShaderNodeMath")
        thick_mul.operation = "MULTIPLY"
        thick_mul.label = "SSS Thickness Scale"
        thick_mul.location = (thick_node.location.x + 280, thick_node.location.y)
        thick_mul.inputs[1].default_value = 0.05
        links.new(thick_node.outputs["Color"], thick_mul.inputs[0])
        links.new(thick_mul.outputs["Value"], sss_scale_sock)

    # - P1/P2 Companion Utility Maps (Curvature, EdgeMask, ColorID, HairID, RootTip, Flow) placed cleanly for wear/hair/masking
    utility_slots: list[tuple[str, str, bool]] = [
        ("curvature", "Utility: Curvature (0.5 Neutral)", False),
        ("edge_mask", "Utility: Edge Mask", False),
        ("material_id", "Utility: Color ID", True),
        ("hair_id", "Utility: Hair ID", False),
        ("root_tip", "Utility: Root-to-Tip", False),
        ("flow", "Utility: Tangent Flow", False),
    ]
    for util_key, util_label, util_srgb in utility_slots:
        if util_key in maps:
            _add_image_node(nodes, links, mapping, maps[util_key], util_label, util_srgb, next_loc())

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

    # 6. 16-bit Height -> Displacement node (Midlevel 0.5, calibrated per-material physical height)
    if "height" in maps:
        h_tex = _add_image_node(nodes, links, mapping, maps["height"], "Height (16-bit)", False, next_loc())
        disp = nodes.new(type="ShaderNodeDisplacement")
        disp.location = (260, -240)
        disp.inputs["Midlevel"].default_value = 0.5
        resolved_disp = resolve_displacement_scale(
            material_meta,
            fallback_scale=displacement_scale,
            use_physical_displacement=use_physical_displacement,
        )
        disp.inputs["Scale"].default_value = resolved_disp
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
