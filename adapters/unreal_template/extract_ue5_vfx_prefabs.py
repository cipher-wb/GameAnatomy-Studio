"""Generic UE5 Niagara VFX Prefab Recursive Extractor & Engine Reuse Packager.

Turns UE5's decoupled 4-layer VFX tree into self-contained reusable engineering packs
+ a standard `vfx_prefabs/vfx_studio_catalog.json` that automatically activates the
built-in GameAnatomy-Studio 3D Live VFX & Slash Shader Studio (`/vfx_studio.html`).

4-Layer UE5 VFX Chain Resolved:
  1. NiagaraSystem (`NG_*` / `NS_*` JSON) -> Emitters, Renderers (Ribbon/Mesh/Sprite/Decal/Light),
     SubImageSize (Flipbook grid), ColorCurve keyframes
  2. Referenced Material Instances (`MI_*` JSON) -> Parent master shader, BlendMode,
     ScalarParameterValues, VectorParameterValues (HDR tint & UV scroll), TextureParameterValues
  3. Referenced Textures (`T_*` -> PNG) -> Main masks, noise/distort tiles, normal maps, Flipbooks
  4. Referenced 3D VFX StaticMeshes (`SM_*` -> .uemodel -> .glb via blender_ueformat_pro.py)

Requires a user-supplied CUE4Parse CLI supporting `export-json`, `export-tex`, `export-ueformat`
and a per-game JSON spec listing the Niagara assets to dissect (zero game data hardcoded here).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
from typing import Any


def load_vfs_map(vfs_index_path: pathlib.Path) -> dict[str, str]:
    lines = vfs_index_path.read_text(encoding="utf-8-sig").splitlines()
    return {p.lower(): p for p in lines if p.endswith(".uasset")}


def norm_obj_to_vfs(obj_path: str | None, vfs_set: dict[str, str], content_root: str) -> str | None:
    if not obj_path or not isinstance(obj_path, str):
        return None
    clean = obj_path.rsplit(".", 1)[0]
    if clean.startswith("/Game/"):
        clean = content_root.rstrip("/") + "/" + clean[6:]
    elif clean.startswith("Game/"):
        clean = content_root.rstrip("/") + "/" + clean[5:]
    cand = clean + ".uasset"
    return vfs_set.get(cand.lower())


def parse_color_curve(props: dict[str, Any]) -> list[dict[str, float]]:
    channels: dict[str, list[tuple[float, float]]] = {}
    times: set[float] = set()
    for ch, key in (("r", "RedCurve"), ("g", "GreenCurve"), ("b", "BlueCurve"), ("a", "AlphaCurve")):
        ks = props.get(key, {}).get("Keys", []) if isinstance(props.get(key), dict) else []
        channels[ch] = [(float(k.get("Time", 0.0)), float(k.get("Value", 1.0))) for k in ks]
        for t, _ in channels[ch]:
            times.add(round(t, 3))
    if not times:
        return []

    def sample(pts: list[tuple[float, float]], t: float) -> float:
        if not pts:
            return 1.0
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for i in range(len(pts) - 1):
            t0, v0 = pts[i]
            t1, v1 = pts[i + 1]
            if t0 <= t <= t1 and t1 > t0:
                return v0 + (v1 - v0) * ((t - t0) / (t1 - t0))
        return pts[-1][1]

    return [
        {
            "t": t,
            "r": round(sample(channels["r"], t), 3),
            "g": round(sample(channels["g"], t), 3),
            "b": round(sample(channels["b"], t), 3),
            "a": round(sample(channels["a"], t), 3),
        }
        for t in sorted(times)[:6]
    ]


def parse_ng_json(ng_json_path: pathlib.Path, vfs_set: dict[str, str], content_root: str) -> dict[str, Any]:
    data = json.loads(ng_json_path.read_text(encoding="utf-8-sig"))
    emitters, renderers, color_curves = [], [], []
    mat_vfs_set, mesh_vfs_set, tex_vfs_set = set(), set(), set()

    for exp in data:
        t = exp.get("Type", "")
        name = exp.get("Name", "")
        outer = exp.get("Outer", "")
        props = exp.get("Properties", {}) or {}
        if t == "NiagaraEmitter":
            emitters.append({
                "name": name,
                "sim_target": props.get("SimTarget", "CPUSim"),
                "local_space": bool(props.get("bLocalSpace", False)),
            })
        elif "RendererProperties" in t:
            rkind = t.replace("Niagara", "").replace("RendererProperties", "")
            r_mats, r_meshes = [], []
            mat = props.get("Material")
            if isinstance(mat, dict) and mat.get("ObjectPath"):
                mv = norm_obj_to_vfs(mat["ObjectPath"], vfs_set, content_root)
                if mv:
                    mat_vfs_set.add(mv)
                    r_mats.append(mv)
            for ov in props.get("OverrideMaterials") or []:
                em = ov.get("ExplicitMat") if isinstance(ov, dict) else None
                if isinstance(em, dict) and em.get("ObjectPath"):
                    mv = norm_obj_to_vfs(em["ObjectPath"], vfs_set, content_root)
                    if mv:
                        mat_vfs_set.add(mv)
                        r_mats.append(mv)
            for mentry in props.get("Meshes") or []:
                mo = mentry.get("Mesh") if isinstance(mentry, dict) else None
                if isinstance(mo, dict) and mo.get("ObjectPath"):
                    smv = norm_obj_to_vfs(mo["ObjectPath"], vfs_set, content_root)
                    if smv:
                        mesh_vfs_set.add(smv)
                        r_meshes.append(smv)
            sub_img = props.get("SubImageSize")
            renderers.append({
                "kind": rkind,
                "name": name,
                "emitter": outer,
                "materials": sorted(set(r_mats)),
                "meshes": sorted(set(r_meshes)),
                "sub_image_size": [int(sub_img.get("X", 1)), int(sub_img.get("Y", 1))] if isinstance(sub_img, dict) else None,
                "facing_mode": str(props.get("FacingMode", "")).split("::")[-1] if props.get("FacingMode") else None,
                "alignment": str(props.get("Alignment", "")).split("::")[-1] if props.get("Alignment") else None,
            })
        elif t == "NiagaraDataInterfaceColorCurve":
            cc = parse_color_curve(props)
            if cc:
                color_curves.append({"name": name, "emitter": outer, "keys": cc})
        elif t == "NiagaraDataInterfaceTexture":
            tx = props.get("Texture")
            if isinstance(tx, dict) and tx.get("ObjectPath"):
                tv = norm_obj_to_vfs(tx["ObjectPath"], vfs_set, content_root)
                if tv:
                    tex_vfs_set.add(tv)

    return {
        "export_count": len(data),
        "emitters": emitters,
        "renderers": renderers,
        "color_curves": color_curves[:8],
        "mat_vfs": sorted(mat_vfs_set),
        "mesh_vfs": sorted(mesh_vfs_set),
        "direct_tex_vfs": sorted(tex_vfs_set),
    }


def parse_mat_json(mj_path: pathlib.Path, vfs_set: dict[str, str], content_root: str) -> dict[str, Any]:
    data = json.loads(mj_path.read_text(encoding="utf-8-sig"))
    for e in data:
        pr = e.get("Properties", {}) or {}
        scalars = {
            x["ParameterInfo"]["Name"]: round(float(x.get("ParameterValue", 0.0)), 4)
            for x in (pr.get("ScalarParameterValues") or [])
            if isinstance(x, dict) and "ParameterInfo" in x
        }
        vectors = {
            x["ParameterInfo"]["Name"]: [round(float((x.get("ParameterValue") or {}).get(c, 0.0)), 3) for c in ("R", "G", "B", "A")]
            for x in (pr.get("VectorParameterValues") or [])
            if isinstance(x, dict) and "ParameterInfo" in x
        }
        textures, tex_vfs = {}, []
        for x in (pr.get("TextureParameterValues") or []):
            if isinstance(x, dict) and "ParameterInfo" in x:
                op = (x.get("ParameterValue") or {}).get("ObjectPath")
                tv = norm_obj_to_vfs(op, vfs_set, content_root)
                textures[x["ParameterInfo"]["Name"]] = tv or op
                if tv:
                    tex_vfs.append(tv)
        parent = (pr.get("Parent") or {}).get("ObjectPath", "")
        blend = (pr.get("BasePropertyOverrides") or {}).get("BlendMode", "")
        if blend:
            blend = str(blend).split("::")[-1]
        else:
            pl = parent.lower()
            blend = "BLEND_Additive" if any(k in pl for k in ("add", "glow", "spark", "pulse", "fire", "shock", "distort")) else "BLEND_Translucent"
        return {
            "name": mj_path.stem,
            "parent_shader": parent.rsplit(".", 1)[0] if parent else "",
            "blend_mode": blend,
            "scalars": scalars,
            "vectors": vectors,
            "textures": textures,
            "tex_vfs": sorted(set(tex_vfs)),
        }
    return {"name": mj_path.stem, "parent_shader": "", "blend_mode": "BLEND_Additive", "scalars": {}, "vectors": {}, "textures": {}, "tex_vfs": []}


def write_reuse_guide(spec: dict[str, Any], recipe: dict[str, Any], out_md: pathlib.Path) -> None:
    lines = [
        f"# {spec['name']} — UE5 / Unity 可复用特效预制体拆解指南",
        "",
        f"- **预制体代号**：`{spec['id']}`",
        f"- **所属分类**：{spec.get('group', '核心技能特效')}",
        f"- **原始 Niagara 资产**：`{spec['ng_vfs']}`",
        f"- **发射器结构**：{len(recipe['emitters'])} 个 Emitter · {len(recipe['renderers'])} 个 Renderer",
        f"- **效果摘要**：{spec.get('summary', '')}",
        "",
        "## 一、渲染层拆解（Emitter → Renderer → Material）",
        "",
        "| 序号 | 渲染器类型 | 关联材质实例 | 混合模式 | Flipbook | 绑定3D网格 |",
        "|---|---|---|---|---|---|",
    ]
    mat_by_vfs = {m["vfs"]: m for m in recipe["materials"]}
    for idx, r in enumerate(recipe["renderers"], 1):
        m_names = [pathlib.Path(m).stem for m in r["materials"]]
        blends = [mat_by_vfs[m]["blend_mode"].replace("BLEND_", "") for m in r["materials"] if m in mat_by_vfs]
        sub = f"{r['sub_image_size'][0]}×{r['sub_image_size'][1]}" if r["sub_image_size"] else "单帧"
        ms = ", ".join(pathlib.Path(x).stem for x in r["meshes"]) or "程序化生成"
        lines.append(f"| {idx} | **{r['kind']}** | `{', '.join(m_names) or '默认'}` | `{', '.join(blends) or 'Additive'}` | {sub} | `{ms}` |")

    lines.extend(["", "## 二、材质参数与贴图配方", ""])
    for m in recipe["materials"]:
        lines.append(f"### `{m['name']}` ({m['blend_mode']})")
        if m["parent_shader"]:
            lines.append(f"- **母材质**：`{m['parent_shader']}`")
        if m["vectors"]:
            lines.append(f"- **颜色/UV向量**：`{json.dumps(m['vectors'], ensure_ascii=False)}`")
        if m["scalars"]:
            lines.append(f"- **标量参数**：`{json.dumps(dict(list(m['scalars'].items())[:10]), ensure_ascii=False)}`")
        if m["textures_local"]:
            lines.append("- **绑定贴图**：" + ", ".join(f"`{k}` → `textures/{v}`" for k, v in m["textures_local"].items()))
        lines.append("")

    lines.extend([
        "## 三、引擎复用步骤（UE5 Niagara / Unity VFX Graph）",
        "",
        "1. 将 `meshes/*.glb` 与 `textures/*.png` 导入项目资产目录；",
        "2. 依据上表混合模式配置 Unlit Transparent/Additive 材质，接入双层噪波与 UV 流动速度（Panner / TilingAndOffset + Time）并乘以 HDR 发光色；",
        "3. 丝带刀光（Ribbon）挂在武器根/尖双 Socket，3D 弧面刀光与冲击波直接绑定 Mesh Particle 驱动旋转缩放曲线。",
        "",
    ])
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generic UE5 Niagara VFX Prefab Recursive Extractor")
    ap.add_argument("--spec-json", required=True, help="JSON file with {game, content_root, prefabs:[...]}")
    ap.add_argument("--vfs-index", required=True, help="Text file listing all .uasset VFS paths")
    ap.add_argument("--exporter-cli", required=True, help="CUE4Parse CLI executable (supports export-json/export-tex/export-ueformat)")
    ap.add_argument("--export-dir", required=True, help="Target GameAnatomy-Studio external export directory")
    ap.add_argument("--work-dir", required=True, help="Scratch directory for intermediate JSON/UEModel files")
    ap.add_argument("--tex-max-dim", type=int, default=512)
    args = ap.parse_args()

    spec_doc = json.loads(pathlib.Path(args.spec_json).read_text(encoding="utf-8-sig"))
    content_root = spec_doc.get("content_root", "Game/Content")
    prefab_specs: list[dict[str, Any]] = spec_doc["prefabs"]
    vfs_set = load_vfs_map(pathlib.Path(args.vfs_index))

    export_dir = pathlib.Path(args.export_dir)
    work_dir = pathlib.Path(args.work_dir)
    vfx_out = export_dir / "vfx_prefabs"
    vfx_tex_dir = export_dir / "media" / "vfx_prefab_tex"
    for d in (work_dir, vfx_out, vfx_tex_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Export NG_*.json
    ng_list = sorted({vfs_set[s["ng_vfs"].lower()] for s in prefab_specs if s["ng_vfs"].lower() in vfs_set})
    ng_list_f = work_dir / "ng_list.txt"
    ng_list_f.write_text("\n".join(ng_list) + "\n", encoding="utf-8")
    ng_json_dir = work_dir / "ng_json"
    subprocess.run([args.exporter_cli, "export-json", str(ng_list_f), str(ng_json_dir)], check=False)

    parsed_ngs: dict[str, dict[str, Any]] = {}
    all_mats, all_meshes, all_tex = set(), set(), set()
    for sp in prefab_specs:
        jp = ng_json_dir / pathlib.Path(sp["ng_vfs"]).with_suffix(".json")
        info = parse_ng_json(jp, vfs_set, content_root) if jp.exists() else {
            "export_count": 0, "emitters": [], "renderers": [], "color_curves": [],
            "mat_vfs": [], "mesh_vfs": [], "direct_tex_vfs": [],
        }
        for em in sp.get("extra_meshes", []):
            ev = vfs_set.get(em.lower())
            if ev and ev not in info["mesh_vfs"]:
                info["mesh_vfs"].append(ev)
        parsed_ngs[sp["id"]] = info
        all_mats.update(info["mat_vfs"])
        all_meshes.update(info["mesh_vfs"])
        all_tex.update(info["direct_tex_vfs"])

    # 2. Export referenced MI_*.json
    mat_list_f = work_dir / "mat_list.txt"
    mat_list_f.write_text("\n".join(sorted(all_mats)) + "\n", encoding="utf-8")
    mat_json_dir = work_dir / "mat_json"
    if all_mats:
        subprocess.run([args.exporter_cli, "export-json", str(mat_list_f), str(mat_json_dir)], check=False)

    parsed_mats: dict[str, dict[str, Any]] = {}
    for mv in sorted(all_mats):
        mjp = mat_json_dir / pathlib.Path(mv).with_suffix(".json")
        if mjp.exists():
            mi = parse_mat_json(mjp, vfs_set, content_root)
            mi["vfs"] = mv
            mi["json_src"] = str(mjp)
            parsed_mats[mv] = mi
            all_tex.update(mi["tex_vfs"])

    # 3. Export referenced Textures -> PNG
    tex_lines, tex_map = [], {}
    for tv in sorted(all_tex):
        fn = f"{pathlib.Path(tv).parent.name}_{pathlib.Path(tv).stem}.png".replace(" ", "_")
        tex_map[tv] = fn
        if not (vfx_tex_dir / fn).exists():
            tex_lines.append(f"{tv}|{fn}")
    if tex_lines:
        tlf = work_dir / "tex_list.txt"
        tlf.write_text("\n".join(tex_lines) + "\n", encoding="utf-8")
        subprocess.run([args.exporter_cli, "export-tex", str(tlf), str(vfx_tex_dir), str(args.tex_max_dim)], check=False)

    # 4. Export referenced 3D VFX StaticMeshes -> .uemodel
    mesh_uef_dir = work_dir / "mesh_uef"
    valid_meshes = [m for m in sorted(all_meshes) if "engine/content/" not in m.lower()]
    if valid_meshes:
        mlf = work_dir / "mesh_list.txt"
        mlf.write_text("\n".join(valid_meshes) + "\n", encoding="utf-8")
        subprocess.run([args.exporter_cli, "export-ueformat", str(mlf), str(mesh_uef_dir)], check=False)

    # 5. Package self-contained prefab directories + Blender mesh job list + vfx_studio_catalog.json
    studio_prefabs, blender_jobs = [], []
    seen_mesh = set()
    for sp in prefab_specs:
        vid = sp["id"]
        info = parsed_ngs[vid]
        pkg_dir = vfx_out / vid
        for sub in ("textures", "meshes", "source_json"):
            (pkg_dir / sub).mkdir(parents=True, exist_ok=True)
        ng_jp = ng_json_dir / pathlib.Path(sp["ng_vfs"]).with_suffix(".json")
        if ng_jp.exists():
            shutil.copy2(ng_jp, pkg_dir / "source_json" / ng_jp.name)

        mats_out, prefab_textures = [], []
        seen_t: set[str] = set()
        primary_abs, primary_web, noise_web, fb_web, fb_grid = None, None, None, None, None

        for mv in info["mat_vfs"]:
            mi = parsed_mats.get(mv)
            if not mi:
                continue
            if pathlib.Path(mi["json_src"]).exists():
                shutil.copy2(mi["json_src"], pkg_dir / "source_json" / pathlib.Path(mi["json_src"]).name)
            local_map = {}
            for slot, tv in mi["textures"].items():
                if tv in tex_map:
                    fn = tex_map[tv]
                    src_png = vfx_tex_dir / fn
                    if src_png.exists():
                        if fn not in seen_t:
                            shutil.copy2(src_png, pkg_dir / "textures" / fn)
                            seen_t.add(fn)
                            prefab_textures.append({"slot": slot, "file": fn, "web_url": f"media/vfx_prefab_tex/{fn}"})
                        local_map[slot] = fn
                        sl = (slot + " " + fn).lower()
                        if any(k in sl for k in ("8x8", "4x4", "6x6", "subuv")) and not fb_web:
                            fb_web = f"media/vfx_prefab_tex/{fn}"
                            fb_grid = [8, 8] if "8x8" in sl else ([6, 6] if "6x6" in sl else [4, 4])
                        if any(k in sl for k in ("noise", "disturb", "tile", "flow")) and not noise_web:
                            noise_web = f"media/vfx_prefab_tex/{fn}"
                        elif not primary_web:
                            primary_web = f"media/vfx_prefab_tex/{fn}"
                            primary_abs = str(src_png)
            mats_out.append({
                "name": mi["name"], "vfs": mv, "parent_shader": mi["parent_shader"],
                "blend_mode": mi["blend_mode"], "scalars": mi["scalars"],
                "vectors": mi["vectors"], "textures_local": local_map,
            })

        prefab_meshes = []
        for smv in info["mesh_vfs"]:
            if "engine/content/" in smv.lower():
                continue
            uem = mesh_uef_dir / pathlib.Path(smv).with_suffix(".uemodel")
            if not uem.exists():
                continue
            stem = pathlib.Path(smv).stem
            glb_id = f"vfxmesh_{stem.lower()}"
            if glb_id not in seen_mesh:
                seen_mesh.add(glb_id)
                blender_jobs.append({
                    "id": glb_id,
                    "name": f"3D VFX Mesh · {stem}",
                    "uemodels": [str(uem)],
                    "target_height": 2.2,
                    "scale_by_max_dim": True,
                    "max_tris": 40000,
                    "vfx_style": {
                        "texture": primary_abs,
                        "color": sp.get("default_color", [1.0, 0.78, 0.25]),
                        "emissive_strength": 2.4,
                        "alpha": 0.90,
                        "use_luma_alpha": True,
                    },
                    "clips": [],
                })
            prefab_meshes.append({
                "stem": stem, "vfs": smv, "glb_id": glb_id,
                "web_glb": f"media/models_3d/{glb_id}.glb",
                "local_glb": f"meshes/{glb_id}.glb",
            })

        recipe = {
            "id": vid, "name": sp["name"], "group": sp.get("group", "核心特效"),
            "summary": sp.get("summary", ""),
            "preview_archetype": sp.get("preview_archetype", "mesh_vfx"),
            "default_color": sp.get("default_color", [1.0, 0.78, 0.25]),
            "accent_color": sp.get("accent_color", [1.0, 0.95, 0.65]),
            "uv_speed": sp.get("uv_speed", [0.6, -0.35]),
            "primary_texture": primary_web, "noise_texture": noise_web,
            "flipbook_texture": fb_web, "flipbook_grid": fb_grid,
            "ng_vfs": sp["ng_vfs"], "emitters": info["emitters"],
            "renderers": info["renderers"], "color_curves": info["color_curves"],
            "materials": mats_out, "textures": prefab_textures, "meshes": prefab_meshes,
        }
        (pkg_dir / "prefab_recipe.json").write_text(json.dumps(recipe, ensure_ascii=False, indent=2), encoding="utf-8")
        write_reuse_guide(sp, recipe, pkg_dir / "复用指南_UE5与Unity.md")
        studio_prefabs.append(recipe)

    (vfx_out / "vfx_studio_catalog.json").write_text(json.dumps({
        "game": spec_doc.get("game", ""),
        "total_prefabs": len(studio_prefabs),
        "total_unique_textures": len(all_tex),
        "total_3d_vfx_meshes": len(blender_jobs),
        "prefabs": studio_prefabs,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (work_dir / "vfx_blender_jobs.json").write_text(json.dumps(blender_jobs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Extracted {len(studio_prefabs)} UE5 VFX prefabs + {len(blender_jobs)} 3D VFX mesh jobs -> {vfx_out}", flush=True)


if __name__ == "__main__":
    main()
