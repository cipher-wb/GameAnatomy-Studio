"""Blender 5.3 headless script: convert UEFormat (.uemodel + .ueanim + pre-processed .png) into multi-clip skinned .glb.

Zero external Python packages required beyond Blender + io_scene_ueformat.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import bpy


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


BASE_FPS = 60.0


def _rescale_action_to_base_fps(act: bpy.types.Action, src_fps: float, base_fps: float = BASE_FPS) -> None:
    """Normalize .ueanim keyframe timeline to BASE_FPS so 30fps and 60fps clips play at exact 1:1 speed."""
    if src_fps <= 1.0 or abs(src_fps - base_fps) < 0.8:
        return
    factor = base_fps / src_fps
    for fc in _get_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.co.x *= factor
            kp.handle_left.x *= factor
            kp.handle_right.x *= factor
        fc.update()


def _stitch_actions(sub_actions: list[bpy.types.Action], stitched_name: str) -> bpy.types.Action | None:
    """Concatenate sequential UE5 P1/P2/P3 sub-actions into a single seamless Action."""
    valid = [a for a in sub_actions if a is not None]
    if not valid:
        return None
    if len(valid) == 1:
        valid[0].name = stitched_name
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

    return base


def _bind_materials(mesh_obj: bpy.types.Object, tex_hints: dict[str, str], fallback_tex: str | None) -> bool:
    bound_any = False
    if not mesh_obj or not mesh_obj.data.materials:
        return False
    for mat in mesh_obj.data.materials:
        if not mat:
            continue
        nt = mat.node_tree
        if nt is None:
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.06
        ml = mat.name.lower()

        chosen_path: Path | None = None
        for k, tp in tex_hints.items():
            if k.lower() in ml and tp and Path(tp).exists():
                chosen_path = Path(tp)
                break
        if chosen_path is None and fallback_tex and Path(fallback_tex).exists():
            chosen_path = Path(fallback_tex)

        if chosen_path is not None:
            img = bpy.data.images.load(str(chosen_path), check_existing=True)
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = img
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            bound_any = True
    return bound_any


def _render_qa_shot(arm: bpy.types.Object, clip_name: str, out_png: Path, cam_dist: float = 3.2) -> None:
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new("QACam")
    cam = bpy.data.objects.new("QACam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (cam_dist * 0.35, -cam_dist, cam_dist * 0.48)
    tgt = bpy.data.objects.new("QATgt", None)
    tgt.location = (0.0, 0.0, 1.0)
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

    target_trk = next((t for t in arm.animation_data.nla_tracks if t.name == clip_name), None)
    if target_trk:
        for t in arm.animation_data.nla_tracks:
            t.mute = (t != target_trk)
        strip = target_trk.strips[0]
        mid_f = int(strip.frame_start + (strip.frame_end - strip.frame_start) * 0.48)
        sc.frame_set(mid_f)
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)


def process_job(job: dict[str, Any], out_dir: Path, qa_dir: Path | None) -> dict[str, Any] | None:
    from io_scene_ueformat.importer.import_context import UEFormatImport
    from io_scene_ueformat.options import UEAnimOptions, UEModelOptions

    mid = job["id"]
    uemodel = Path(job["uemodel"])
    if not uemodel.exists():
        print(f"  [SKIP] Missing uemodel for {mid}: {uemodel}", flush=True)
        return None

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = int(BASE_FPS)
    sc.render.fps_base = 1.0

    m_opts = UEModelOptions(scale_factor=0.01)
    UEFormatImport(m_opts).import_file(uemodel)

    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not arm or not meshes:
        print(f"  [FAIL] No armature/mesh imported for {mid}", flush=True)
        return None

    # Normalize character height nicely for Three.js inspection
    zs = [v.co.z for m in meshes for v in m.data.vertices]
    raw_h = (max(zs) - min(zs)) if zs else 1.8
    target_h = float(job.get("target_height", 2.0))
    if raw_h > 0.05:
        ratio = target_h / raw_h
        arm.scale = (ratio, ratio, ratio)

    tex_bound = False
    for m in meshes:
        if _bind_materials(m, job.get("tex_hints", {}), job.get("fallback_tex")):
            tex_bound = True

    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    arm.animation_data_create()

    exported_clips = []
    for clip_spec in job.get("clips", []):
        clip_id = clip_spec["clip_name"]
        label = clip_spec["label"]
        note = clip_spec.get("note", "")
        linked_skill = clip_spec.get("linked_skill_id", "")
        files = [Path(f) for f in clip_spec["files"] if Path(f).exists()]
        if not files:
            continue

        sub_actions = []
        for af in files:
            try:
                arm.animation_data.action = None
                a_opts = UEAnimOptions(scale_factor=0.01)
                act_obj, dto = UEFormatImport(a_opts).import_file_with_dto(af)
                act = arm.animation_data.action or act_obj
                if act is not None:
                    src_fps = float(getattr(getattr(dto, "metadata", None), "frames_per_second", BASE_FPS) or BASE_FPS)
                    if src_fps < 5.0 or src_fps > 240.0:
                        src_fps = BASE_FPS
                    _rescale_action_to_base_fps(act, src_fps, BASE_FPS)
                    sub_actions.append(act)
            except Exception as e:
                print(f"    [WARN] Failed anim {af.name}: {e}", flush=True)

        if not sub_actions:
            continue

        stitched = _stitch_actions(sub_actions, clip_id)
        if stitched is None:
            continue

        f0, f1 = float(stitched.frame_range[0]), float(stitched.frame_range[1])
        fcnt = max(2, int(round(f1 - f0)))
        dur = round(fcnt / BASE_FPS, 2)

        trk = arm.animation_data.nla_tracks.new()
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
        }
        if linked_skill:
            clip_meta["linked_skill_id"] = linked_skill
        if note:
            clip_meta["note"] = note
        exported_clips.append(clip_meta)

    arm.animation_data.action = None

    out_glb = out_dir / f"{mid}.glb"
    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_nla_strips_merged_animation_name="",
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_image_format="AUTO",
    )

    qa_target = job.get("qa_clip") or (exported_clips[2]["clip_name"] if len(exported_clips) > 2 else (exported_clips[0]["clip_name"] if exported_clips else ""))
    if qa_dir and qa_target and any(c["clip_name"] == qa_target for c in exported_clips):
        _render_qa_shot(arm, qa_target, qa_dir / f"pose_{mid}.png", cam_dist=max(3.2, target_h * 1.65))

    verts = sum(len(m.data.vertices) for m in meshes)
    tris = sum(sum(max(0, len(p.vertices) - 2) for p in m.data.polygons) for m in meshes)
    bones = len(arm.data.bones)
    print(f"  [OK] {mid:26s} | {verts:6d}v {tris:6d}t {bones:3d}b | {len(exported_clips):2d} real clips | {out_glb.stat().st_size//1024:4d}KB", flush=True)
    return {
        "id": mid,
        "file": f"media/models_3d/{mid}.glb",
        "verts": verts,
        "tris": tris,
        "bones": bones,
        "has_texture": tex_bound,
        "size_bytes": out_glb.stat().st_size,
        "animations": exported_clips,
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--ueformat-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--qa-dir", default="")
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
        res = process_job(job, out_dir, qa_dir)
        if res:
            results.append(res)

    Path(args.manifest).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Exported {len(results)} animated skinned .glb models -> {args.manifest}", flush=True)


if __name__ == "__main__":
    main()
