"""Universal Blender 4.x / 5.x headless converter for UEFormat (.uemodel + .ueanim) -> Web-ready .glb.

Production features built for GameAnatomy-Studio:
  1. True FPS Normalization via UEFormatImport.import_file_with_dto():
     Reads each .ueanim's actual frames_per_second metadata (24/30/60/120fps) and rescales
     all keyframes onto a unified 60fps Blender timeline so glTF playback speed matches
     the original game 1:1 (eliminates 2x slow-motion bugs on 60fps UE5 animations).
  2. Multi-Part Modular Mesh Assembly & Auxiliary Bone Weight Remapping:
     Merges multi-part rigs (body/head/arms/legs) onto a single master armature and remaps
     dangling physics/cloth/hair bone weights up the parent chain to prevent vertex stretching.
  3. Root Motion XY Clamping:
     Locks horizontal root bone translation so dashes/combos stay centered in WebGL OrbitControls.
  4. UV/Material-Preserving Decimation for smooth browser loading.
  5. Dedicated 3D VFX Mesh Mode (vfx_style):
     Exports static 3D slash arcs, shockwave rings, lightning bolts, and magic spheres with
     extracted textures, HDR emissive tinting, and luminance-derived alpha transparency.
  6. Bounding-Box Auto-Framed QA Shot Renderer for zero-blind-guess visual verification.

Zero game-specific or copyrighted paths hardcoded.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

DEFAULT_BASE_FPS = 60.0


def _get_action_fcurves(act: bpy.types.Action):
    """Blender 4.x / 5.x slotted-action compatible fcurve iterator."""
    if hasattr(act, "layers") and len(act.layers) > 0:
        fcurves = []
        for layer in act.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for cb in strip.channelbags:
                        fcurves.extend(cb.fcurves)
        if fcurves:
            return fcurves
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return []


def _rescale_action_to_base_fps(act: bpy.types.Action, src_fps: float, base_fps: float = DEFAULT_BASE_FPS) -> None:
    """Rescale keyframe X coordinates so mixed 30fps/60fps animations share one exact timeline."""
    if src_fps <= 1.0 or abs(src_fps - base_fps) < 0.8:
        return
    factor = base_fps / src_fps
    for fc in _get_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.co.x *= factor
            kp.handle_left.x *= factor
            kp.handle_right.x *= factor
        fc.update()


def _clamp_root_motion_xy(act: bpy.types.Action, root_bone_names: tuple[str, ...] = ("root",), clamp_z: bool = False) -> None:
    """Keep horizontal root-motion animations centered in browser 3D viewports."""
    targets = tuple(b.lower() for b in root_bone_names)
    for fc in _get_action_fcurves(act):
        dp = fc.data_path.lower()
        is_root_loc = any(
            (f'pose.bones["{rb}"].location' in dp or f"pose.bones['{rb}'].location" in dp)
            for rb in targets
        )
        if is_root_loc and (fc.array_index in (0, 1) or (clamp_z and fc.array_index == 2)):
            for kp in fc.keyframe_points:
                kp.co.y = 0.0
                kp.handle_left.y = 0.0
                kp.handle_right.y = 0.0
            fc.update()


def _stitch_actions(sub_actions: list[bpy.types.Action], stitched_name: str, clamp_root_xy: bool = True) -> bpy.types.Action | None:
    """Concatenate sequential sub-actions into one seamless Action."""
    valid = [a for a in sub_actions if a is not None]
    if not valid:
        return None
    if len(valid) == 1:
        valid[0].name = stitched_name
        if clamp_root_xy:
            _clamp_root_motion_xy(valid[0])
        return valid[0]

    base = valid[0]
    base.name = stitched_name
    base_fcs = _get_action_fcurves(base)
    if not base_fcs:
        return base

    fc_map = {(fc.data_path, fc.array_index): fc for fc in base_fcs}
    cur_end = float(base.frame_range[1])

    for nxt in valid[1:]:
        nxt_start, nxt_end = float(nxt.frame_range[0]), float(nxt.frame_range[1])
        nxt_dur = max(1.0, nxt_end - nxt_start)
        offset = cur_end - nxt_start
        for nfc in _get_action_fcurves(nxt):
            key = (nfc.data_path, nfc.array_index)
            dst = fc_map.get(key)
            if dst is None:
                continue
            for kp in nfc.keyframe_points:
                if abs(kp.co.x - nxt_start) < 1e-4:
                    continue
                new_kp = dst.keyframe_points.insert(kp.co.x + offset, kp.co.y, options={"FAST"})
                new_kp.interpolation = kp.interpolation
            dst.update()
        cur_end += nxt_dur
        bpy.data.actions.remove(nxt)
    if clamp_root_xy:
        _clamp_root_motion_xy(base)
    return base


def _remap_extra_part_weights(
    extra_mesh: bpy.types.Object,
    extra_arm: bpy.types.Object | None,
    master_arm: bpy.types.Object,
) -> None:
    """Remap auxiliary/cloth/physics bone weights of modular armor parts onto nearest master bone."""
    master_bones = {b.name for b in master_arm.data.bones}
    parent_map: dict[str, str | None] = {}
    if extra_arm is not None:
        for b in extra_arm.data.bones:
            parent_map[b.name] = b.parent.name if b.parent else None

    fallback_bone = next((b for b in ("pelvis", "spine_01", "Hips", "root") if b in master_bones), next(iter(master_bones)))

    def resolve_target(bname: str) -> str:
        cur: str | None = bname
        seen: set[str] = set()
        while cur and cur not in seen:
            seen.add(cur)
            if cur in master_bones:
                return cur
            cur = parent_map.get(cur)
        bl = bname.lower()
        if any(k in bl for k in ("head", "hair", "feather", "crown", "ear", "jaw", "eye", "face", "neck")):
            if "head" in master_bones:
                return "head"
        if any(k in bl for k in ("hand_l", "wrist_l")) and "hand_l" in master_bones:
            return "hand_l"
        if any(k in bl for k in ("hand_r", "wrist_r")) and "hand_r" in master_bones:
            return "hand_r"
        return fallback_bone

    missing_vgs = [vg for vg in extra_mesh.vertex_groups if vg.name not in master_bones]
    if not missing_vgs:
        return
    missing_idx_to_target: dict[int, str] = {vg.index: resolve_target(vg.name) for vg in missing_vgs}
    target_vgs: dict[str, bpy.types.VertexGroup] = {}
    for tname in set(missing_idx_to_target.values()):
        vg = extra_mesh.vertex_groups.get(tname)
        if vg is None:
            vg = extra_mesh.vertex_groups.new(name=tname)
        target_vgs[tname] = vg

    accum: dict[str, list[tuple[int, float]]] = {t: [] for t in target_vgs}
    for v in extra_mesh.data.vertices:
        for g in v.groups:
            tname = missing_idx_to_target.get(g.group)
            if tname is not None and g.weight > 1e-6:
                accum[tname].append((v.index, g.weight))

    for tname, pairs in accum.items():
        tvg = target_vgs[tname]
        for vi, w in pairs:
            tvg.add([vi], w, "ADD")

    for vg in missing_vgs:
        extra_mesh.vertex_groups.remove(vg)


def _bind_vfx_material(mesh_obj: bpy.types.Object, vfx_style: dict[str, Any]) -> int:
    """Bind extracted VFX texture + HDR emissive tint + transparency onto 3D slash/shockwave meshes."""
    tex_path = vfx_style.get("texture")
    tint = vfx_style.get("color", [1.0, 0.72, 0.25])
    emissive_strength = float(vfx_style.get("emissive_strength", 2.2))
    alpha_val = float(vfx_style.get("alpha", 0.88))

    if not mesh_obj.data.materials:
        m = bpy.data.materials.new(name=f"VFX_{mesh_obj.name}")
        mesh_obj.data.materials.append(m)

    bound = 0
    for mat in mesh_obj.data.materials:
        if not mat:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        r, g, b = float(tint[0]), float(tint[1]), float(tint[2])
        bsdf.inputs["Base Color"].default_value = (min(1.0, r), min(1.0, g), min(1.0, b), 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (min(1.0, r), min(1.0, g), min(1.0, b), 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emissive_strength

        if tex_path and Path(tex_path).exists():
            img = bpy.data.images.load(tex_path, check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (min(1.0, r), min(1.0, g), min(1.0, b), 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
            if "Emission Color" in bsdf.inputs:
                nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
            if vfx_style.get("use_luma_alpha", True):
                rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
                nt.links.new(tex.outputs["Color"], rgb2bw.inputs["Color"])
                math_m = nt.nodes.new("ShaderNodeMath")
                math_m.operation = "MULTIPLY"
                math_m.inputs[1].default_value = max(0.35, min(1.5, alpha_val * 1.35))
                math_m.use_clamp = True
                nt.links.new(rgb2bw.outputs["Val"], math_m.inputs[0])
                nt.links.new(math_m.outputs["Value"], bsdf.inputs["Alpha"])
            else:
                bsdf.inputs["Alpha"].default_value = alpha_val
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            bound += 1
        else:
            bsdf.inputs["Alpha"].default_value = alpha_val
            if alpha_val < 0.99 and hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            bound += 1
    return bound


def _bind_materials_from_map(mesh_obj: bpy.types.Object, mat_tex_map: dict[str, dict[str, Any]]) -> int:
    """Bind PBR diffuse textures from pre-parsed material JSON map while hiding helper proxy cards."""
    bound = 0
    if not mesh_obj or not mesh_obj.data.materials:
        return 0
    for mat in mesh_obj.data.materials:
        if not mat:
            continue
        base_name = mat.name.split(".")[0].lower()
        mat.use_nodes = True
        nt = mat.node_tree
        if nt is None:
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

        if any(bad in base_name for bad in (
            "invisible", "occlusion", "lacrimal", "weapon_fx", "shadowproxy", "collision",
            "eye_wet", "clothsim", "simproxy", "proxy", "cornea", "tearline", "eyeblur",
            "scalp", "cap_hide", "fx_dummy", "groom_proxy",
        )):
            bsdf.inputs["Alpha"].default_value = 0.0
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            continue

        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Metallic"].default_value = 0.14

        info = mat_tex_map.get(base_name)
        if not info:
            for mk, mv in mat_tex_map.items():
                if mk in base_name or base_name in mk:
                    info = mv
                    break

        if info:
            diff_p = info.get("diffuse")
            if diff_p and Path(diff_p).exists():
                img = bpy.data.images.load(diff_p, check_existing=True)
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = img
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                if info.get("is_masked") or any(h in base_name for h in ("hair", "feather", "fur", "eyelash", "wing", "leaf")):
                    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
                    if hasattr(mat, "blend_method"):
                        mat.blend_method = "CLIP"
                bound += 1

            if any(g in base_name for g in ("weapon", "armor", "metal", "gold", "blade", "spear", "staff", "sword")):
                bsdf.inputs["Metallic"].default_value = 0.42
                bsdf.inputs["Roughness"].default_value = 0.38
        else:
            bsdf.inputs["Base Color"].default_value = (0.18, 0.16, 0.14, 1.0)
    return bound


def _decimate_safely(meshes: list[bpy.types.Object], max_total_tris: int) -> None:
    total_tris = sum(sum(max(0, len(p.vertices) - 2) for p in m.data.polygons) for m in meshes)
    if total_tris <= max_total_tris or total_tris == 0:
        return
    ratio = max(0.20, min(0.88, max_total_tris / float(total_tris)))
    for m in meshes:
        m_tris = sum(max(0, len(p.vertices) - 2) for p in m.data.polygons)
        if m_tris < 8000:
            continue
        mod = m.modifiers.new(name="WebDecimate", type="DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        mod.delimit = {"UV", "MATERIAL"}
        bpy.context.view_layer.objects.active = m
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            try:
                m.modifiers.remove(mod)
            except Exception:
                pass


def _compute_world_bbox(meshes: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for m in meshes:
        ev = m.evaluated_get(depsgraph)
        for corner in ev.bound_box:
            co = ev.matrix_world @ Vector(corner)
            xs.append(co.x)
            ys.append(co.y)
            zs.append(co.z)
    if not xs:
        return Vector((0, 0, 0)), Vector((0, 0, 2))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def _render_qa_shot(arm: bpy.types.Object | None, meshes: list[bpy.types.Object], clip_name: str, out_png: Path, frac: float = 0.25) -> None:
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name.startswith("QA"):
            bpy.data.objects.remove(o, do_unlink=True)

    if arm and arm.animation_data and arm.animation_data.nla_tracks and clip_name:
        target_trk = next((t for t in arm.animation_data.nla_tracks if t.name == clip_name), None)
        if target_trk:
            for t in arm.animation_data.nla_tracks:
                t.mute = (t != target_trk)
            strip = target_trk.strips[0]
            mid_f = int(strip.frame_start + (strip.frame_end - strip.frame_start) * frac)
            sc.frame_set(mid_f)

    bmin, bmax = _compute_world_bbox(meshes)
    center = (bmin + bmax) * 0.5
    size = bmax - bmin
    max_dim = max(size.x, size.y, size.z, 0.5)

    cam_data = bpy.data.cameras.new("QACam")
    cam = bpy.data.objects.new("QACam", cam_data)
    sc.collection.objects.link(cam)
    dist = max_dim * 1.65
    cam.location = (center.x + dist * 0.55, center.y - dist * 0.90, center.z + max_dim * 0.22)
    tgt = bpy.data.objects.new("QATgt", None)
    tgt.location = center
    sc.collection.objects.link(tgt)
    tc = cam.constraints.new(type="TRACK_TO")
    tc.target = tgt
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    sc.camera = cam

    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x = 420
    sc.render.resolution_y = 420
    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


def process_job(job: dict[str, Any], out_dir: Path, qa_dir: Path | None, base_fps: float = DEFAULT_BASE_FPS) -> dict[str, Any] | None:
    from io_scene_ueformat.importer.import_context import UEFormatImport
    from io_scene_ueformat.options import UEAnimOptions, UEModelOptions

    mid = job["id"]
    raw_parts = job.get("uemodels") or ([job["uemodel"]] if job.get("uemodel") else [])
    part_files = [Path(p) for p in raw_parts if Path(p).exists()]
    if not part_files:
        print(f"  [SKIP] No uemodel found for {mid}", flush=True)
        return None

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = int(round(base_fps))
    sc.render.fps_base = 1.0

    scale_factor = float(job.get("scale_factor", 0.01))
    m_opts = UEModelOptions(scale_factor=scale_factor)
    UEFormatImport(m_opts).import_file(part_files[0])

    master_arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]

    for extra_p in part_files[1:]:
        before = set(bpy.data.objects)
        UEFormatImport(m_opts).import_file(extra_p)
        added = [o for o in bpy.data.objects if o not in before]
        extra_arms = [o for o in added if o.type == "ARMATURE"]
        extra_arm = extra_arms[0] if extra_arms else None
        extra_meshes = [o for o in added if o.type == "MESH"]
        for em in extra_meshes:
            if master_arm is not None:
                _remap_extra_part_weights(em, extra_arm, master_arm)
                em.parent = master_arm
                for mod in em.modifiers:
                    if mod.type == "ARMATURE":
                        mod.object = master_arm
            meshes.append(em)
        for ea in extra_arms:
            bpy.data.objects.remove(ea, do_unlink=True)

    if not meshes:
        print(f"  [FAIL] No mesh imported for {mid}", flush=True)
        return None

    max_tris = int(job.get("max_tris", 95000))
    _decimate_safely(meshes, max_tris)

    xs, ys, zs = [], [], []
    for m in meshes:
        for v in m.data.vertices:
            co = m.matrix_world @ v.co
            xs.append(co.x)
            ys.append(co.y)
            zs.append(co.z)
    raw_h = (max(zs) - min(zs)) if zs else 1.8
    raw_max = max((max(xs) - min(xs)) if xs else 0.0, (max(ys) - min(ys)) if ys else 0.0, raw_h)
    target_h = float(job.get("target_height", 2.0))
    scale_ref = raw_max if job.get("scale_by_max_dim") else raw_h
    if scale_ref > 0.01:
        ratio = target_h / scale_ref
        if master_arm is not None:
            master_arm.scale = (ratio, ratio, ratio)
        else:
            for m in meshes:
                m.scale = (ratio, ratio, ratio)

    bound_cnt = 0
    if job.get("vfx_style"):
        for m in meshes:
            bound_cnt += _bind_vfx_material(m, job["vfx_style"])
    else:
        mat_tex_map = job.get("mat_tex_map", {})
        for m in meshes:
            bound_cnt += _bind_materials_from_map(m, mat_tex_map)

    exported_clips = []
    clamp_root_xy = bool(job.get("clamp_root_xy", True))
    if master_arm is not None and job.get("clips"):
        bpy.context.view_layer.objects.active = master_arm
        master_arm.select_set(True)
        master_arm.animation_data_create()

        for clip_spec in job.get("clips", []):
            clip_id = clip_spec["clip_name"]
            label = clip_spec["label"]
            note = clip_spec.get("note", "")
            linked_skill = clip_spec.get("linked_skill_id", "")
            files = [Path(f) for f in clip_spec["files"] if Path(f).exists()]
            if not files:
                continue

            sub_actions = []
            detected_fps = base_fps
            for af in files:
                try:
                    master_arm.animation_data.action = None
                    a_opts = UEAnimOptions(scale_factor=scale_factor)
                    act_obj, dto = UEFormatImport(a_opts).import_file_with_dto(af)
                    act = master_arm.animation_data.action or act_obj
                    if act is not None:
                        src_fps = float(getattr(getattr(dto, "metadata", None), "frames_per_second", base_fps) or base_fps)
                        if src_fps < 5.0 or src_fps > 240.0:
                            src_fps = base_fps
                        detected_fps = src_fps
                        _rescale_action_to_base_fps(act, src_fps, base_fps)
                        sub_actions.append(act)
                except Exception as e:
                    print(f"    [WARN] Failed anim {af.name}: {e}", flush=True)

            if not sub_actions:
                continue

            stitched = _stitch_actions(sub_actions, clip_id, clamp_root_xy=clamp_root_xy)
            if stitched is None:
                continue

            f0, f1 = float(stitched.frame_range[0]), float(stitched.frame_range[1])
            fcnt = max(2, int(round(f1 - f0)))
            dur = round(fcnt / base_fps, 2)

            trk = master_arm.animation_data.nla_tracks.new()
            trk.name = clip_id
            strip = trk.strips.new(clip_id, int(round(f0)), stitched)
            strip.action_frame_start = f0
            strip.action_frame_end = f1
            trk.mute = False

            clip_meta: dict[str, Any] = {
                "name": label,
                "clip_name": clip_id,
                "duration_sec": dur,
                "frame_count": fcnt,
                "source_fps": round(detected_fps, 1),
            }
            if linked_skill:
                clip_meta["linked_skill_id"] = linked_skill
            if note:
                clip_meta["note"] = note
            exported_clips.append(clip_meta)

        master_arm.animation_data.action = None

    if master_arm and master_arm.animation_data:
        for t in master_arm.animation_data.nla_tracks:
            t.mute = False

    out_glb = out_dir / f"{mid}.glb"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_fmt = "AUTO" if job.get("vfx_style") else job.get("image_format", "JPEG")
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_animations=bool(exported_clips),
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_nla_strips_merged_animation_name="",
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_image_format=img_fmt,
        export_image_quality=int(job.get("image_quality", 78)),
    )

    qa_target = job.get("qa_clip") or (exported_clips[0]["clip_name"] if exported_clips else "")
    if qa_dir:
        _render_qa_shot(master_arm, meshes, qa_target, qa_dir / f"pose_{mid}.png")

    verts = sum(len(m.data.vertices) for m in meshes)
    tris = sum(sum(max(0, len(p.vertices) - 2) for p in m.data.polygons) for m in meshes)
    bones = len(master_arm.data.bones) if master_arm else 0
    print(f"  [OK] {mid:30s} | {verts:6d}v {tris:6d}t {bones:3d}b | mats={bound_cnt:2d} | clips={len(exported_clips):2d} | {out_glb.stat().st_size//1024:5d}KB", flush=True)
    return {
        "id": mid,
        "file": f"media/models_3d/{mid}.glb",
        "verts": verts,
        "tris": tris,
        "bones": bones,
        "materials_bound": bound_cnt,
        "size_bytes": out_glb.stat().st_size,
        "animations": exported_clips,
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="GameAnatomy-Studio Universal UEFormat -> 60fps GLB Converter")
    ap.add_argument("--jobs", required=True, help="JSON list of conversion job dicts")
    ap.add_argument("--ueformat-dir", required=True, help="Directory containing io_scene_ueformat plugin")
    ap.add_argument("--out-dir", required=True, help="Output directory for .glb files")
    ap.add_argument("--manifest", required=True, help="Output JSON manifest path")
    ap.add_argument("--qa-dir", default="", help="Optional directory to render bounding-box QA poses")
    ap.add_argument("--base-fps", type=float, default=DEFAULT_BASE_FPS, help="Normalized timeline FPS (default 60)")
    args = ap.parse_args(argv)

    sys.path.insert(0, args.ueformat_dir)
    import io_scene_ueformat
    io_scene_ueformat.register()

    jobs = json.loads(Path(args.jobs).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    qa_dir = Path(args.qa_dir) if args.qa_dir else None
    if qa_dir:
        qa_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for job in jobs:
        try:
            res = process_job(job, out_dir, qa_dir, base_fps=args.base_fps)
            if res:
                results.append(res)
        except Exception as e:
            import traceback
            print(f"  [ERR] {job.get('id')}: {e}", flush=True)
            traceback.print_exc()

    Path(args.manifest).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Processed {len(results)}/{len(jobs)} jobs -> {args.manifest}", flush=True)


if __name__ == "__main__":
    main()
