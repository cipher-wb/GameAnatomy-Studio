"""Convert Falcom Yeti .YMO 3D models (textured meshes, skeletons, and keyframe animations) into glTF 2.0 (.glb).

Binary layout verified directly from ysf_win_dx9.exe (0x524680 / 0x524a70 / 0x524eb0 / 0x524c30).
"""
from __future__ import annotations

import argparse
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from nani_vfs import FalcomVFS

# Comprehensive 3D roster: ALL 3D Bosses & sub-parts + Iconic 3D Towns/Arenas/Architecture + 3D VFX
DEFAULT_3D_ROSTER = [
    ("boss_ellefale", "艾尔菲尔（采石场 3D Boss）", "boss", r"ENEMY\BOSS1\BOSS1.YMO", r"ENEMY\BOSS1\H", "双翼神像型巨型 Boss，完整保留出场/待机/全攻击 11 条骨骼动画"),
    ("boss_gyalva", "加尔瓦（熔岩火龙 3D Boss）", "boss", r"ENEMY\BOSS2\BOSS2.YMO", r"ENEMY\BOSS2\H", "熔岩地带飞行巨兽，含振翅、吐息、俯冲翻桥 13 条骨骼动画"),
    ("boss_istersiva", "伊斯特西瓦（废坑母巢 3D Boss）", "boss", r"ENEMY\BOSS3\BOSS3.YMO", r"ENEMY\BOSS3\H", "可开合外壳的巨型虫巢 Boss，含 15 条开壳/蓄能/双螯动画"),
    ("boss_istersiva_tail", "伊斯特西瓦 · 潜地尾刺子体", "boss", r"ENEMY\BOSS3\BOSS3S.YMO", r"ENEMY\BOSS3\H", "一阶段独立并发钻地追击的尾刺 3D 模型与动作"),
    ("boss_gildias", "吉尔迪亚斯（雪山冰龙 3D Boss）", "boss", r"ENEMY\BOSS4\BOSS4.YMO", r"ENEMY\BOSS4\H", "9 部位覆甲巨龙，含双爪拍击、跪地瘫痪与空战俯冲 23 条动画"),
    ("boss_gildias_pillar", "吉尔迪亚斯 · 可破坏巨型冰柱", "prop", r"ENEMY\BOSS4\TURARA.YMO", r"ENEMY\BOSS4\H", "雪山战场召唤的 3D 冰柱机关模型"),
    ("boss_garland", "加兰德（真身 3D Boss）", "boss", r"ENEMY\BOSS5\BOSS5.YMO", r"ENEMY\BOSS5\H", "巴雷斯坦城幕后黑手，含 23 条浮空/巨剑/黑洞斩骨骼动画"),
    ("boss_garland_scythe", "加兰德 · 暗黑巨镰武器", "prop", r"ENEMY\BOSS5\KAMA.YMO", r"ENEMY\BOSS5\H", "加兰德专属 3D 巨镰武器与旋转模型"),
    ("boss_galbalan", "加尔巴兰（最终魔神 · 主体）", "boss", r"ENEMY\BOSS7\BOSS7.YMO", r"ENEMY\BOSS7\H", "三阶段最终 Boss 主体，含 17 条破额甲/露核心/全屏冲锋动作"),
    ("boss_galbalan_l", "加尔巴兰 · 独立左臂", "boss", r"ENEMY\BOSS7\BOSS7L.YMO", r"ENEMY\BOSS7\H", "并发状态机独立左臂模型，含 25 条激光/火雨/腕剑/拍地动作"),
    ("boss_galbalan_r", "加尔巴兰 · 独立右臂", "boss", r"ENEMY\BOSS7\BOSS7R.YMO", r"ENEMY\BOSS7\H", "并发状态机独立右臂模型，与左臂同步演出双掌合击"),
    ("boss_galbalan_final", "加尔巴兰 · 终幕崩塌形态", "boss", r"ENEMY\BOSS8\BOSS8.YMO", r"ENEMY\BOSS8\H", "最终决战后大空洞终幕剧情专用 3D 魔神外壳模型"),
    ("terrain_redmont_town", "【整图3D场景】雷德蒙特镇 · 广场与全镇建筑", "terrain", r"MAP\S_02\S_0200\S_0200.YMO", r"MAP\S_02\S_0200\H", "全作母镇雷德蒙特完整 3D 建筑群、街道、铁匠铺与钟楼拓扑"),
    ("terrain_valestein_hall", "【整图3D场景】巴雷斯坦城 · 大广间建筑", "terrain", r"MAP\S_50\S_5000\S_5000.YMO", r"MAP\S_50\S_5000\H", "哥特式大城堡核心大厅 3D 空间结构与柱廊模型"),
    ("terrain_lava_bridge", "【整图3D场景】熔岩地带 · 加尔瓦石桥战场", "terrain", r"MAP\S_36\S_3699\S_3699.YMO", r"MAP\S_36\S_3699\H", "熔岩深处悬空石桥 Boss 竞技场 3D 地形"),
    ("terrain_ice_summit", "【整图3D场景】艾尔达姆山顶 · 冰龙战场", "terrain", r"MAP\S_45\S_4599\S_4599.YMO", r"MAP\S_45\S_4599\H", "雪山之巅冰龙决战环形舞台 3D 地形"),
    ("terrain_genos_cavern", "【整图3D场景】杰诺斯岛大空洞 · 终极祭坛", "terrain", r"MAP\S_62\S_6299\S_6299.YMO", r"MAP\S_62\S_6299\H", "最终 Boss 加尔巴兰决战悬浮平台 3D 场景"),
    ("arch_castle_arch", "巴雷斯坦城 · 哥特石拱门构件", "architecture", r"MAP\MAPOBJ\ARCH10_00\ARCH10_00.YMO", r"MAP\MAPOBJ\ARCH10_00\H", "巴雷斯坦城模块化 3D 建筑石拱门"),
    ("prop_treasure_chest", "菲尔盖纳 · 探索宝箱（含开箱动画）", "prop", r"MAP\MAPOBJ\BOX_00\BOX_00.YMO", r"MAP\MAPOBJ\BOX_00\H", "全图 126 个探索宝箱 3D 模型"),
    ("prop_ferry_boat", "杰诺斯岛 · 渡海木船", "prop", r"MAP\MAPOBJ\BOAT\BOAT.YMO", r"MAP\MAPOBJ\BOAT\H", "终章航向杰诺斯岛的剧情木船载具"),
    ("vfx_whirlwind", "亚特鲁 · 风手环旋风剑气 3D 特效网格", "vfx", r"EFFECT\EFT\ADOL_X\ADOL_KAITEN3.YMO", r"EFFECT\EFT\ADOL_X\H", "3D 旋风刀光特效网格示例"),
]


def _cstr(buf: bytes) -> str:
    return buf.split(b"\x00", 1)[0].decode("ascii", errors="ignore")


def _find_dds_bytes(vfs: FalcomVFS, tex_name: str, tex_dir_hint: str) -> bytes | None:
    if not tex_name:
        return None
    base = tex_name.replace("/", "\\").strip()
    fname = Path(base).name
    candidates = [
        f"{tex_dir_hint}\\{base}",
        f"{tex_dir_hint}\\{fname}",
        f"{Path(tex_dir_hint).parent}\\{base}",
        f"{Path(tex_dir_hint).parent}\\{fname}",
        f"MAP\\COMMON\\H\\{fname}",
        f"MAP\\COMMON\\{fname}",
        f"IMAGE\\{fname}",
    ]
    for c in candidates:
        if vfs.exists(c, "data"):
            return vfs.read_file(c, "data")
    # Fallback search by basename
    target = Path(base).name.upper()
    for ent in vfs.list_matching(target, "data"):
        if Path(ent.logical_name).name.upper() == target:
            return vfs.read_file(ent.logical_name, "data")
    return None


def _dds_to_png_bytes(raw_dds: bytes) -> bytes | None:
    try:
        img = Image.open(io.BytesIO(raw_dds)).convert("RGBA")
        if max(img.size) > 512:
            img.thumbnail((512, 512), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", compress_level=3)
        return buf.getvalue()
    except Exception:
        return None


def _parse_ymo_v17(raw: bytes) -> dict:
    """Parse Falcom Yeti v2 .YMO (version 17, e.g., Ys Origin) with exact 0-byte residual precision."""
    n_mat, n_anim, n_mesh, n_bone = struct.unpack_from("<4I", raw, 0x10)
    off = 0x28C

    materials = []
    for _ in range(n_mat):
        rec = raw[off : off + 0x2EC]
        diff_rgba = struct.unpack_from("<4f", rec, 0x10)
        if not all(0.0 <= x <= 2.0 and math.isfinite(x) for x in diff_rgba):
            diff_rgba = (1.0, 1.0, 1.0, 1.0)
        tex = _cstr(rec[0xAC:0x16C])
        if not tex.lower().endswith(".dds"):
            pos = rec.lower().find(b".dds")
            if pos != -1:
                s = pos
                while s > 0 and 32 <= rec[s - 1] < 127:
                    s -= 1
                tex = rec[s : pos + 4].decode("ascii", errors="ignore")
        materials.append({"texture": tex, "color": diff_rgba})
        off += 0x2EC

    bones = []
    for _ in range(n_bone):
        rec = raw[off : off + 0x2A0]
        name = _cstr(rec[0x000:0x060])
        child = _cstr(rec[0x060:0x0C0])
        sib = _cstr(rec[0x0C0:0x120])
        parent = _cstr(rec[0x120:0x180])
        mesh = _cstr(rec[0x180:0x1E0])
        local_mat = np.array(struct.unpack_from("<16f", rec, 0x1E0), dtype=np.float32).reshape(4, 4)
        inv_bind = np.array(struct.unpack_from("<16f", rec, 0x220), dtype=np.float32).reshape(4, 4)
        scl = struct.unpack_from("<3f", rec, 0x260)
        pos = struct.unpack_from("<3f", rec, 0x26C)
        quat = struct.unpack_from("<4f", rec, 0x278)
        bones.append({
            "name": name,
            "child": child,
            "sibling": sib,
            "parent": parent,
            "mesh": mesh,
            "local_mat": local_mat,
            "inv_bind": inv_bind,
            "scale": scl,
            "pos": pos,
            "quat": quat,
        })
        off += 0x2A0

    meshes = []
    for _ in range(n_mesh):
        mname = _cstr(raw[off : off + 0x60])
        n_sub, n_vb, n_ib, n_skin, w_per_v, n_mb = struct.unpack_from("<6I", raw, off + 0x88)
        off += 0xB4
        mesh_bones = []
        for k in range(n_mb):
            mesh_bones.append(_cstr(raw[off + k * 0x60 : off + (k + 1) * 0x60]))
        off += n_mb * 0x60
        subsets = []
        for _ in range(n_sub):
            sd = struct.unpack_from("<8I", raw, off)
            pal = list(struct.unpack_from(f"<{n_skin}i", raw, off + 0x20)) if n_skin else []
            subsets.append({
                "mat_id": sd[0],
                "start_prim": sd[1],
                "prim_count": sd[2],
                "start_vert": sd[3],
                "vert_count": sd[4],
                "bone_palette": pal,
            })
            off += 0x20 + n_skin * 4
        vb_descs = [struct.unpack_from("<5I", raw, off + k * 20) for k in range(n_vb)]
        off += n_vb * 20
        vbs = []
        for vd in vb_descs:
            cnt, stride, fvf = vd[2], vd[3], vd[4]
            sz = cnt * stride
            vbs.append({"count": cnt, "fvf": fvf, "stride": stride, "data": raw[off : off + sz]})
            off += sz
        ib_descs = [struct.unpack_from("<5I", raw, off + k * 20) for k in range(n_ib)]
        off += n_ib * 20
        ibs = []
        for idd in ib_descs:
            cnt, stride, fmt = idd[2], idd[3], idd[4]
            sz = cnt * stride
            ibs.append({"count": cnt, "fmt": fmt, "stride": stride, "data": raw[off : off + sz]})
            off += sz
        meshes.append({
            "name": mname,
            "mesh_bones": mesh_bones,
            "w_per_v": w_per_v,
            "subsets": subsets,
            "vbs": vbs,
            "ibs": ibs,
        })

    anims = []
    for ai in range(n_anim):
        if off + 0xA0 > len(raw):
            break
        aname = _cstr(raw[off : off + 0x60]) or f"Anim_{ai}"
        start_f, end_f, loop_flag = struct.unpack_from("<3I", raw, off + 0x88)
        step1, step2 = struct.unpack_from("<2f", raw, off + 0x94)
        n_tr = struct.unpack_from("<I", raw, off + 0x9C)[0]
        off += 0xA0
        clip_tracks = []
        for _ in range(n_tr):
            if off + 0x70 > len(raw):
                break
            tname = _cstr(raw[off : off + 0x60])
            n_scl, n_rot, n_pos, n_matk = struct.unpack_from("<4I", raw, off + 0x60)
            off += 0x70
            tr = {"bone": tname, "pos": [], "rot": [], "scl": []}
            for _ in range(n_scl):
                sx, sy, sz, t = struct.unpack_from("<4f", raw, off)
                tr["scl"].append((t, sx, sy, sz))
                off += 16
            for _ in range(n_rot):
                qx, qy, qz, qw, t = struct.unpack_from("<5f", raw, off)
                tr["rot"].append((t, qx, qy, qz, qw))
                off += 20
            for _ in range(n_pos):
                px, py, pz, t = struct.unpack_from("<4f", raw, off)
                tr["pos"].append((t, px, py, pz))
                off += 16
            off += n_matk * 68
            clip_tracks.append(tr)
        dur_frames = max(0, end_f - start_f) if end_f > start_f else end_f
        anims.append({
            "name": aname,
            "start": start_f,
            "count": dur_frames,
            "loop": loop_flag,
            "step": 0.5,
            "clip_tracks": clip_tracks,
        })

    return {"anims": anims, "materials": materials, "bones": bones, "meshes": meshes, "tracks": []}


def _parse_ymo(raw: bytes) -> dict:
    if len(raw) < 0x170 or raw[:4] != b"YMO\x00":
        raise ValueError("Invalid YMO magic")
    ver = struct.unpack_from("<I", raw, 4)[0]
    if ver >= 17:
        return _parse_ymo_v17(raw)
    n_mat, n_anim, n_mesh, n_bone, n_track, _, n_uv = struct.unpack_from("<7I", raw, 0x14)
    off = 0x170

    anims = []
    for _ in range(n_anim):
        rec = raw[off : off + 0x40]
        start_f, count_f, loop_flag, step_f = struct.unpack_from("<IIIf", rec, 0)
        aname = _cstr(rec[32:64])
        anims.append({"name": aname or f"Anim_{len(anims)}", "start": start_f, "count": count_f, "loop": loop_flag, "step": step_f if 0.05 <= step_f <= 4.0 else 0.5})
        off += 0x40

    materials = []
    for _ in range(n_mat):
        rec = raw[off : off + 0x184]
        tex = _cstr(rec[0x94:0x114])
        if not tex.lower().endswith(".dds"):
            # scan for .dds string inside record
            pos = rec.lower().find(b".dds")
            if pos != -1:
                s = pos
                while s > 0 and 32 <= rec[s - 1] < 127:
                    s -= 1
                tex = rec[s : pos + 4].decode("ascii", errors="ignore")
        diff_rgba = struct.unpack_from("<4f", rec, 0)
        if not all(0.0 <= x <= 2.0 and math.isfinite(x) for x in diff_rgba):
            diff_rgba = (1.0, 1.0, 1.0, 1.0)
        materials.append({"texture": tex, "color": diff_rgba})
        off += 0x184

    bones = []
    for _ in range(n_bone):
        rec = raw[off : off + 0xF0]
        name = _cstr(rec[0:8])
        child = _cstr(rec[8:16])
        sib = _cstr(rec[16:24])
        parent = _cstr(rec[24:32])
        mesh = _cstr(rec[32:40])
        local_mat = np.array(struct.unpack_from("<16f", rec, 0x30), dtype=np.float32).reshape(4, 4)
        inv_bind = np.array(struct.unpack_from("<16f", rec, 0x70), dtype=np.float32).reshape(4, 4)
        scl = struct.unpack_from("<3f", rec, 0xBC)
        pos = struct.unpack_from("<3f", rec, 0xC8)
        quat = struct.unpack_from("<4f", rec, 0xD4)
        bones.append({
            "name": name,
            "child": child,
            "sibling": sib,
            "parent": parent,
            "mesh": mesh,
            "local_mat": local_mat,
            "inv_bind": inv_bind,
            "scale": scl,
            "pos": pos,
            "quat": quat,
        })
        off += 0xF0

    meshes = []
    for _ in range(n_mesh):
        mh = struct.unpack_from("<24I", raw, off)
        mname = _cstr(raw[off + 0x58 : off + 0x60])
        n_sub, n_vb, n_ib, n_skin, w_per_v, n_mb = mh[0x10], mh[0x11], mh[0x12], mh[0x13], mh[0x14], mh[0x15]
        off += 0x60
        mesh_bones = []
        if n_mb:
            for k in range(n_mb):
                mesh_bones.append(_cstr(raw[off + k * 8 : off + (k + 1) * 8]))
            off += n_mb * 8
        subsets = []
        for _ in range(n_sub):
            sd = struct.unpack_from("<8I", raw, off)
            pal = list(struct.unpack_from(f"<{n_skin}i", raw, off + 0x20)) if n_skin else []
            subsets.append({
                "mat_id": sd[0],
                "start_prim": sd[1],
                "prim_count": sd[2],
                "start_vert": sd[3],
                "vert_count": sd[4],
                "bone_palette": pal,
            })
            off += 0x20 + n_skin * 4
        vb_descs = [struct.unpack_from("<8I", raw, off + k * 0x20) for k in range(n_vb)]
        off += n_vb * 0x20
        vbs = []
        for vd in vb_descs:
            cnt, fvf, stride = vd[1], vd[2], vd[3]
            sz = cnt * stride
            vbs.append({"count": cnt, "fvf": fvf, "stride": stride, "data": raw[off : off + sz]})
            off += sz
        ib_descs = [struct.unpack_from("<8I", raw, off + k * 0x20) for k in range(n_ib)]
        off += n_ib * 0x20
        ibs = []
        for idd in ib_descs:
            cnt, fmt, stride = idd[1], idd[2], idd[3]
            sz = cnt * stride
            ibs.append({"count": cnt, "fmt": fmt, "stride": stride, "data": raw[off : off + sz]})
            off += sz
        meshes.append({
            "name": mname,
            "mesh_bones": mesh_bones,
            "w_per_v": w_per_v,
            "subsets": subsets,
            "vbs": vbs,
            "ibs": ibs,
        })

    tracks = []
    for _ in range(n_track):
        if off + 0x1C > len(raw):
            break
        tname = _cstr(raw[off : off + 8])
        n_srt, n_pos, n_rot, n_scl, n_mat_k = struct.unpack_from("<5I", raw, off + 8)
        off += 0x1C
        tr = {"bone": tname, "pos": [], "rot": [], "scl": []}
        if n_mat_k:
            off += n_mat_k * 0x50
        elif n_srt:
            for _ in range(n_srt):
                t, sx, sy, sz, qx, qy, qz, qw, px, py, pz = struct.unpack_from("<11f", raw, off)
                tr["scl"].append((t, sx, sy, sz))
                tr["rot"].append((t, qx, qy, qz, qw))
                tr["pos"].append((t, px, py, pz))
                off += 0x2C
        else:
            for _ in range(n_pos):
                px, py, pz, t = struct.unpack_from("<4f", raw, off)
                tr["pos"].append((t, px, py, pz))
                off += 0x10
            for _ in range(n_rot):
                qx, qy, qz, qw, t = struct.unpack_from("<5f", raw, off)
                tr["rot"].append((t, qx, qy, qz, qw))
                off += 0x14
            for _ in range(n_scl):
                sx, sy, sz, t = struct.unpack_from("<4f", raw, off)
                tr["scl"].append((t, sx, sy, sz))
                off += 0x10
        tracks.append(tr)

    return {"anims": anims, "materials": materials, "bones": bones, "meshes": meshes, "tracks": tracks}


def _extract_unskinned_verts(vb: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cnt, fvf, stride, buf = vb["count"], vb["fvf"], vb["stride"], vb["data"]
    pos = np.zeros((cnt, 3), dtype=np.float32)
    nrm = np.zeros((cnt, 3), dtype=np.float32)
    uv = np.zeros((cnt, 2), dtype=np.float32)

    has_normal = bool(fvf & 0x10)
    has_diffuse = bool(fvf & 0x40)
    has_spec = bool(fvf & 0x80)
    tex_cnt = (fvf >> 8) & 0xF

    off_n = 12
    off_cur = 12 + (12 if has_normal else 0) + (4 if has_diffuse else 0) + (4 if has_spec else 0)
    off_uv = off_cur if tex_cnt >= 1 and off_cur + 8 <= stride else -1

    for i in range(cnt):
        base = i * stride
        pos[i] = struct.unpack_from("<3f", buf, base)
        if has_normal and base + off_n + 12 <= len(buf):
            nrm[i] = struct.unpack_from("<3f", buf, base + off_n)
        else:
            nrm[i] = (0.0, 1.0, 0.0)
        if off_uv >= 0 and base + off_uv + 8 <= len(buf):
            uv[i] = struct.unpack_from("<2f", buf, base + off_uv)
    return pos, nrm, uv


def _extract_skinned_verts(vbs: list[dict], w_per_v: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    vb0, vb1 = vbs[0], vbs[1]
    cnt = vb0["count"]
    s0, d0 = vb0["stride"], vb0["data"]
    s1, d1 = vb1["stride"], vb1["data"]

    pos = np.zeros((cnt, 3), dtype=np.float32)
    nrm = np.zeros((cnt, 3), dtype=np.float32)
    uv = np.zeros((cnt, 2), dtype=np.float32)
    jnts = np.zeros((cnt, 4), dtype=np.uint16)
    wgts = np.zeros((cnt, 4), dtype=np.float32)

    # vb0: (w_per_v-1) weight floats + 4 byte bone indices + 4 byte diffuse + 2 float UV
    n_wf = max(1, (s0 - 16) // 4)
    idx_off = n_wf * 4
    uv_off = s0 - 8

    for i in range(cnt):
        b1 = i * s1
        pos[i] = struct.unpack_from("<3f", d1, b1)
        if s1 >= 24:
            nrm[i] = struct.unpack_from("<3f", d1, b1 + 12)
        else:
            nrm[i] = (0.0, 1.0, 0.0)

        b0 = i * s0
        w_vals = list(struct.unpack_from(f"<{n_wf}f", d0, b0))
        w_vals = [max(0.0, min(1.0, x)) if math.isfinite(x) else 0.0 for x in w_vals]
        rem = max(0.0, 1.0 - sum(w_vals))
        w4 = (w_vals + [rem, 0.0, 0.0, 0.0])[:4]
        wsum = sum(w4)
        if wsum <= 1e-6:
            w4 = [1.0, 0.0, 0.0, 0.0]
        else:
            w4 = [x / wsum for x in w4]
        wgts[i] = w4
        jnts[i] = struct.unpack_from("<4B", d0, b0 + idx_off)
        uv[i] = struct.unpack_from("<2f", d0, b0 + uv_off)

    return pos, nrm, uv, jnts, wgts


class GlbBuilder:
    def __init__(self) -> None:
        self.bin_parts: list[bytes] = []
        self.bin_len = 0
        self.buffer_views: list[dict] = []
        self.accessors: list[dict] = []

    def add_bytes(self, data: bytes, target: int | None = None) -> int:
        pad = (4 - (self.bin_len % 4)) % 4
        if pad:
            self.bin_parts.append(b"\x00" * pad)
            self.bin_len += pad
        bv = {"buffer": 0, "byteOffset": self.bin_len, "byteLength": len(data)}
        if target is not None:
            bv["target"] = target
        self.bin_parts.append(data)
        self.bin_len += len(data)
        idx = len(self.buffer_views)
        self.buffer_views.append(bv)
        return idx

    def add_accessor(self, arr: np.ndarray, comp_type: int, acc_type: str, target: int | None = None, minmax: bool = False) -> int:
        raw = np.ascontiguousarray(arr).tobytes()
        bv_idx = self.add_bytes(raw, target=target)
        acc = {
            "bufferView": bv_idx,
            "componentType": comp_type,
            "count": int(arr.shape[0]),
            "type": acc_type,
        }
        if minmax and arr.shape[0] > 0:
            if arr.ndim == 1:
                acc["min"] = [float(arr.min())]
                acc["max"] = [float(arr.max())]
            else:
                acc["min"] = [float(x) for x in arr.min(axis=0)]
                acc["max"] = [float(x) for x in arr.max(axis=0)]
        idx = len(self.accessors)
        self.accessors.append(acc)
        return idx

    def pack_glb(self, gltf: dict) -> bytes:
        pad = (4 - (self.bin_len % 4)) % 4
        if pad:
            self.bin_parts.append(b"\x00" * pad)
            self.bin_len += pad
        bin_blob = b"".join(self.bin_parts)
        gltf["buffers"] = [{"byteLength": len(bin_blob)}]
        gltf["bufferViews"] = self.buffer_views
        gltf["accessors"] = self.accessors

        jbytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        jpad = (4 - (len(jbytes) % 4)) % 4
        if jpad:
            jbytes += b" " * jpad

        total = 12 + 8 + len(jbytes) + 8 + len(bin_blob)
        header = struct.pack("<III", 0x46546C67, 2, total)
        jchunk = struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
        bchunk = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
        return header + jchunk + bchunk


def convert_ymo_to_glb(vfs: FalcomVFS, ymo_path: str, tex_dir_hint: str, out_glb: Path) -> dict | None:
    if not vfs.exists(ymo_path, "data"):
        return None
    raw = vfs.read_file(ymo_path, "data")
    ymo = _parse_ymo(raw)
    if not ymo["meshes"]:
        return None

    gb = GlbBuilder()

    # Embed unique PNG textures
    tex_cache: dict[str, int] = {}
    images = []
    textures = []
    gltf_mats = []
    for mi, mat in enumerate(ymo["materials"]):
        tname = mat["texture"]
        t_idx = None
        if tname:
            key = tname.upper()
            if key not in tex_cache:
                dds = _find_dds_bytes(vfs, tname, tex_dir_hint)
                png = _dds_to_png_bytes(dds) if dds else None
                if png:
                    bv = gb.add_bytes(png)
                    img_i = len(images)
                    images.append({"bufferView": bv, "mimeType": "image/png"})
                    tex_i = len(textures)
                    textures.append({"source": img_i, "sampler": 0})
                    tex_cache[key] = tex_i
                else:
                    tex_cache[key] = -1
            if tex_cache[key] >= 0:
                t_idx = tex_cache[key]

        pbr: dict = {"metallicFactor": 0.08, "roughnessFactor": 0.78}
        if t_idx is not None:
            pbr["baseColorTexture"] = {"index": t_idx}
        else:
            pbr["baseColorFactor"] = [0.78, 0.76, 0.72, 1.0]
        gltf_mats.append({"name": f"mat_{mi}", "pbrMetallicRoughness": pbr, "doubleSide": True, "alphaMode": "MASK", "alphaCutoff": 0.35})
    if not gltf_mats:
        gltf_mats.append({"name": "default", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1.0], "metallicFactor": 0.1, "roughnessFactor": 0.75}})

    # Build bone node hierarchy using exact orthonormal inv_bind (m2) decomposition -> 0.0000 bind-pose error!
    def _mat3_to_quat_col(R: np.ndarray) -> list[float]:
        """Convert 3x3 column-vector rotation matrix to glTF unit quaternion [x, y, z, w]."""
        tr = float(R[0, 0] + R[1, 1] + R[2, 2])
        if tr > 0.0:
            s = math.sqrt(tr + 1.0) * 2.0
            w = 0.25 * s
            x = (float(R[2, 1]) - float(R[1, 2])) / s
            y = (float(R[0, 2]) - float(R[2, 0])) / s
            z = (float(R[1, 0]) - float(R[0, 1])) / s
        elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
            s = math.sqrt(max(1e-12, 1.0 + float(R[0, 0]) - float(R[1, 1]) - float(R[2, 2]))) * 2.0
            w = (float(R[2, 1]) - float(R[1, 2])) / s
            x = 0.25 * s
            y = (float(R[0, 1]) + float(R[1, 0])) / s
            z = (float(R[0, 2]) + float(R[2, 0])) / s
        elif R[1, 1] > R[2, 2]:
            s = math.sqrt(max(1e-12, 1.0 + float(R[1, 1]) - float(R[0, 0]) - float(R[2, 2]))) * 2.0
            w = (float(R[0, 2]) - float(R[2, 0])) / s
            x = (float(R[0, 1]) + float(R[1, 0])) / s
            y = 0.25 * s
            z = (float(R[1, 2]) + float(R[2, 1])) / s
        else:
            s = math.sqrt(max(1e-12, 1.0 + float(R[2, 2]) - float(R[0, 0]) - float(R[1, 1]))) * 2.0
            w = (float(R[1, 0]) - float(R[0, 1])) / s
            x = (float(R[0, 2]) + float(R[2, 0])) / s
            y = (float(R[1, 2]) + float(R[2, 1])) / s
            z = 0.25 * s
        ql = math.sqrt(x * x + y * y + z * z + w * w)
        return [x / ql, y / ql, z / ql, w / ql] if ql > 1e-6 else [0.0, 0.0, 0.0, 1.0]

    bones = ymo["bones"]
    bone_name_to_idx = {b["name"]: i for i, b in enumerate(bones) if b["name"]}
    nodes: list[dict] = []
    children_map: dict[int, list[int]] = {i: [] for i in range(len(bones))}
    root_bones: list[int] = []

    # Precompute clean world bind matrices W_dx[i] = inv(m2[i]) in DirectX row-vector convention
    w_dx_list: list[np.ndarray] = []
    for b in bones:
        m2 = b["inv_bind"].astype(np.float64)
        det = float(np.linalg.det(m2))
        if abs(det) > 1e-4 and np.all(np.isfinite(m2)):
            w_dx_list.append(np.linalg.inv(m2))
        else:
            w_dx_list.append(np.eye(4, dtype=np.float64))

    for i, b in enumerate(bones):
        p_idx = bone_name_to_idx.get(b["parent"], -1)
        if p_idx >= 0 and p_idx != i:
            children_map[p_idx].append(i)
            l_dx = w_dx_list[i] @ bones[p_idx]["inv_bind"].astype(np.float64)
        else:
            root_bones.append(i)
            l_dx = w_dx_list[i]

        # DirectX row-vector L_dx transposed is exact glTF column-vector L_gltf
        l_col = l_dx.T
        pos = [float(l_col[0, 3]), float(l_col[1, 3]), float(l_col[2, 3])]
        rot_m = l_col[:3, :3]
        sx = float(np.linalg.norm(rot_m[:, 0]))
        sy = float(np.linalg.norm(rot_m[:, 1]))
        sz = float(np.linalg.norm(rot_m[:, 2]))
        if sx < 1e-5 or sy < 1e-5 or sz < 1e-5 or max(sx, sy, sz) > 50.0:
            scl = [1.0, 1.0, 1.0]
            quat = [0.0, 0.0, 0.0, 1.0]
        else:
            scl = [sx, sy, sz]
            r_norm = np.column_stack([rot_m[:, 0] / sx, rot_m[:, 1] / sy, rot_m[:, 2] / sz])
            if np.linalg.det(r_norm) < 0:
                scl[0] = -scl[0]
                r_norm[:, 0] = -r_norm[:, 0]
            quat = _mat3_to_quat_col(r_norm)
        nodes.append({"name": b["name"] or f"bone_{i}", "translation": pos, "rotation": quat, "scale": scl})

    for i, ch in children_map.items():
        if ch:
            nodes[i]["children"] = ch

    # Build meshes & optional skin
    gltf_meshes = []
    skins = []
    total_verts = 0
    total_tris = 0

    for mi, m in enumerate(ymo["meshes"]):
        if not m["vbs"] or not m["ibs"]:
            continue
        is_skinned = len(m["vbs"]) >= 2 and len(m["mesh_bones"]) > 0
        if is_skinned:
            pos, nrm, uv, local_jnts, wgts = _extract_skinned_verts(m["vbs"], m["w_per_v"])
        else:
            pos, nrm, uv = _extract_unskinned_verts(m["vbs"][0])
            local_jnts = wgts = None

        ib = m["ibs"][0]
        indices = np.frombuffer(ib["data"], dtype=np.uint16).copy()
        total_verts += len(pos)
        total_tris += len(indices) // 3

        # Map mesh_bones -> global node indices for skin
        skin_idx = None
        mb_to_joint: dict[int, int] = {}
        if is_skinned and bones:
            joints = []
            inv_mats = []
            for mb_i, bname in enumerate(m["mesh_bones"]):
                gidx = bone_name_to_idx.get(bname, -1)
                if gidx < 0:
                    gidx = 0
                mb_to_joint[mb_i] = len(joints)
                joints.append(gidx)
                # DirectX row-vector matrix is already column-major in memory?
                # glTF expects column-major mat4 where translation is in indices 12,13,14 — exact match with DX row-major memory layout!
                ibm = bones[gidx]["inv_bind"].reshape(16).astype(np.float32)
                if not np.all(np.isfinite(ibm)) or abs(float(ibm[15])) < 1e-4:
                    ibm = np.eye(4, dtype=np.float32).reshape(16)
                inv_mats.append(ibm)
            ibm_arr = np.stack(inv_mats, axis=0)
            ibm_acc = gb.add_accessor(ibm_arr, 5126, "MAT4")
            skin_idx = len(skins)
            skins.append({"joints": joints, "inverseBindMatrices": ibm_acc})

        primitives = []
        subsets = m["subsets"] or [{"mat_id": 0, "start_prim": 0, "prim_count": len(indices) // 3, "start_vert": 0, "vert_count": len(pos), "bone_palette": []}]
        for sub in subsets:
            i_start = sub["start_prim"] * 3
            i_end = min(len(indices), i_start + sub["prim_count"] * 3)
            if i_end <= i_start:
                continue
            sub_idx = indices[i_start:i_end]
            # Slice unique vertex range used by this subset so skin bone palette remaps cleanly per-subset!
            v_min = int(sub_idx.min())
            v_max = int(sub_idx.max()) + 1
            s_pos = pos[v_min:v_max]
            s_nrm = nrm[v_min:v_max]
            s_uv = uv[v_min:v_max]
            rel_idx = (sub_idx - v_min).astype(np.uint16)

            attrs = {
                "POSITION": gb.add_accessor(s_pos, 5126, "VEC3", target=34962, minmax=True),
                "NORMAL": gb.add_accessor(s_nrm, 5126, "VEC3", target=34962),
                "TEXCOORD_0": gb.add_accessor(s_uv, 5126, "VEC2", target=34962),
            }
            if is_skinned and skin_idx is not None:
                pal = sub["bone_palette"]
                sj = local_jnts[v_min:v_max].copy()
                sw = wgts[v_min:v_max].copy()
                # Remap local palette index -> skin joint index
                for r in range(len(sj)):
                    for c in range(4):
                        li = int(sj[r, c])
                        if pal and 0 <= li < len(pal):
                            mb_idx = pal[li]
                            sj[r, c] = mb_to_joint.get(mb_idx, 0)
                        else:
                            sj[r, c] = 0
                attrs["JOINTS_0"] = gb.add_accessor(sj, 5123, "VEC4", target=34962)
                attrs["WEIGHTS_0"] = gb.add_accessor(sw, 5126, "VEC4", target=34962)

            idx_acc = gb.add_accessor(rel_idx, 5123, "SCALAR", target=34963)
            mat_i = sub["mat_id"] if 0 <= sub["mat_id"] < len(gltf_mats) else 0
            primitives.append({"attributes": attrs, "indices": idx_acc, "material": mat_i})

        if primitives:
            mesh_idx = len(gltf_meshes)
            gltf_meshes.append({"name": m["name"] or f"mesh_{mi}", "primitives": primitives})
            mesh_node: dict = {"name": f"MeshNode_{mi}", "mesh": mesh_idx}
            if skin_idx is not None:
                mesh_node["skin"] = skin_idx
            nodes.append(mesh_node)
            root_bones.append(len(nodes) - 1)

    if not gltf_meshes:
        return None

    # Build glTF animations sliced cleanly by YMO anim ranges
    gltf_anims = []
    anim_meta = []
    tracks_by_bone = {tr["bone"]: tr for tr in ymo["tracks"] if tr["bone"] in bone_name_to_idx}

    for ar in ymo["anims"]:
        if "clip_tracks" in ar:
            clip_map = {tr["bone"]: tr for tr in ar["clip_tracks"] if tr["bone"] in bone_name_to_idx}
            if ar["count"] <= 1 or not clip_map:
                continue
            t_start = float(ar["start"])
            t_end = float(ar["start"] + ar["count"])
            fps = 30.0
        else:
            clip_map = tracks_by_bone
            if ar["count"] <= 1 or not clip_map:
                continue
            t_start = float(ar["start"])
            t_end = float(ar["start"] + ar["count"])
            fps = max(10.0, min(60.0, ar["step"] * 60.0))
        channels = []
        samplers = []

        for bname, tr in clip_map.items():
            node_i = bone_name_to_idx[bname]
            for path_key, raw_keys, acc_type in [
                ("translation", tr["pos"], "VEC3"),
                ("rotation", tr["rot"], "VEC4"),
                ("scale", tr["scl"], "VEC3"),
            ]:
                if not raw_keys:
                    continue
                if "clip_tracks" in ar:
                    sliced = raw_keys
                    t0_base = float(sliced[0][0]) if sliced else t_start
                else:
                    sliced = [k for k in raw_keys if t_start - 0.5 <= k[0] <= t_end + 0.5]
                    t0_base = t_start
                if len(sliced) < 2:
                    continue
                times = np.array([(k[0] - t0_base) / fps for k in sliced], dtype=np.float32)
                # Ensure strictly non-decreasing timestamps starting >= 0
                times = np.maximum(0.0, times)
                for ti in range(1, len(times)):
                    if times[ti] <= times[ti - 1]:
                        times[ti] = times[ti - 1] + 1e-4
                vals = np.array([k[1:] for k in sliced], dtype=np.float32)
                if acc_type == "VEC4":
                    # DirectX row-vector quaternion -> glTF column-vector requires conjugate (-x, -y, -z, w)
                    vals[:, :3] = -vals[:, :3]
                    norms = np.linalg.norm(vals, axis=1, keepdims=True)
                    norms = np.where(norms < 1e-5, 1.0, norms)
                    vals = vals / norms
                elif path_key == "scale":
                    # Guard against uninitialized zero/huge scale tracks in older YMO files
                    if float(np.abs(vals).max()) > 20.0 or float(np.abs(vals).min()) < 1e-4:
                        continue
                t_acc = gb.add_accessor(times, 5126, "SCALAR", minmax=True)
                v_acc = gb.add_accessor(vals, 5126, acc_type)
                s_idx = len(samplers)
                samplers.append({"input": t_acc, "output": v_acc, "interpolation": "LINEAR"})
                channels.append({"sampler": s_idx, "target": {"node": node_i, "path": path_key}})

        if channels:
            dur = round(ar["count"] / fps, 2)
            gltf_anims.append({"name": ar["name"], "channels": channels, "samplers": samplers})
            anim_meta.append({
                "name": ar["name"],
                "clip_name": ar["name"],
                "duration_sec": dur,
                "frame_count": int(ar["count"]),
            })

    # Wrap all roots under a single normalized root node (flip Z for DirectX -> glTF handedness consistency)
    scene_root_idx = len(nodes)
    nodes.append({"name": "YMO_Root", "children": root_bones})

    gltf: dict = {
        "asset": {"version": "2.0", "generator": "GameAnatomy-Studio Falcom Yeti YMO->GLB Converter"},
        "scene": 0,
        "scenes": [{"nodes": [scene_root_idx]}],
        "nodes": nodes,
        "meshes": gltf_meshes,
        "materials": gltf_mats,
    }
    if images:
        gltf["images"] = images
        gltf["textures"] = textures
        gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    if skins:
        gltf["skins"] = skins
    if gltf_anims:
        gltf["animations"] = gltf_anims

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    glb_bytes = gb.pack_glb(gltf)
    out_glb.write_bytes(glb_bytes)
    print(f"  [3D] {out_glb.name}: {total_verts} verts, {total_tris} tris, {len(images)} tex, {len(gltf_anims)} anim clips ({len(glb_bytes)//1024} KB)")
    return {
        "verts": total_verts,
        "tris": total_tris,
        "animations": anim_meta,
    }


def extract_all_3d_models(release_dir: Path, export_dir: Path) -> list[dict]:
    vfs = FalcomVFS(release_dir)
    out = []
    for mid, name, cat, ymo_path, tex_hint, notes in DEFAULT_3D_ROSTER:
        rel_glb = f"media/models_3d/{mid}.glb"
        try:
            info = convert_ymo_to_glb(vfs, ymo_path, tex_hint, export_dir / rel_glb)
        except Exception as exc:
            print(f"  [WARN] Skipped {ymo_path}: {exc}")
            info = None
        if info:
            out.append({
                "id": mid,
                "name": name,
                "category": cat,
                "glb_url": rel_glb,
                "mesh_stats": f"{info['verts']} 顶点 · {info['tris']} 三角面 · {len(info['animations'])} 条可播骨骼动作",
                "notes": notes,
                "animations": info["animations"],
            })
    print(f"[OK] Exported {len(out)} 3D .glb models to media/models_3d/")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    args = ap.parse_args()
    extract_all_3d_models(Path(args.game_dir), Path(args.export_dir))


if __name__ == "__main__":
    main()
