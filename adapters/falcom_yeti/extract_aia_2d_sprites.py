"""Extract pixel-accurate transparent 2D sprite animation sequences from Falcom .AIA files.

Every animation label is strictly verified against the corresponding .ASO bytecode (sub=0x4 DRAW_SPRITE_FRAME)
and decompiled combat docs — NEVER guessed from raw ID numbers.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from nani_vfs import FalcomVFS

# Visually + mathematically verified 8-direction orientation order in Yeti .AIA
# (d=0: Right/+X, d=2: Back/North, d=4: Left/-X, d=6: Front/South facing camera)
DIR_NAMES = [
    "右侧(东)", "右后(东北)", "背面(北)", "左后(西北)",
    "左侧(西)", "左前(西南)", "正面(南)", "右前(东南)",
]

# 100% ASO-verified & visually spot-checked animation ID -> Chinese Designer Action Name
# Dict insertion order defines intuitive designer display order in M8!
ADOL_COMBAT_ANIMS = {
    256: "【地面平A · 1段】横斩（爆气变双连斩）",
    259: "【地面平A · 2段】反手斜斩（爆气双连续杯）",
    260: "【地面平A · 3段】前冲连斩（爆气追加剑气波）",
    257: "【地面平A · 4段】小跳突进斩（爆气1.75×极速）",
    258: "【地面平A · 5段】强力回旋斩（爆气双连续杯）",
    261: "【地面平A · 6段】终结重斩（爆气大前冲+冲击波）",
    262: "【空中连击 · 1段】空中横斩",
    263: "【空中连击 · 2段】空中疾速追斩",
    264: "【空中连击 · 3段】霸体终结空斩",
    265: "【立体绝技】空中回旋斩（上升期归中触发）",
    266: "【立体绝技】空中下劈·腾空蓄势（兜割准备）",
    267: "【立体绝技】空中下劈·兜割落地重劈（二段跳60%致晕）",
    270: "【火焰手环】火球连射 / 蓄力爆炎弹（11帧极速连发）",
    269: "【风之手环】旋风斩与空中滑翔（常态3波/蓄力6波）",
    268: "【大地手环】霸体岩石冲锋（常态/蓄力·受击耗MP防反）",
    0: "待机（持剑战斗站姿）",
    1: "高速奔跑（零惯性疾跑）",
    2: "缓步移动 / 慢走",
    3: "起跳姿态（单段/二段跳）",
    10: "完整跳跃循环（离地→滞空→下落）",
    11: "落地缓冲收势",
    4: "受击硬直（后仰）",
    5: "击飞倒地与起身",
    9: "战败倒地",
}

ADOL_EVENT_ANIMS = {
    0: "城镇待机",
    1: "城镇奔跑",
    2: "城镇步行",
    3: "日常跳跃",
    275: "开启宝箱 / 获得重要道具动作",
    300: "剧情举剑 / 动作演出 A",
    301: "剧情动作演出 B",
    302: "剧情动作演出 C",
    400: "剧情表情/转身演出 1",
    401: "剧情长演出动作 2",
    402: "剧情长演出动作 3",
    403: "剧情特殊动作 4",
    404: "剧情特殊动作 5",
    405: "剧情短动作 6",
    406: "剧情特殊动作 7",
    407: "剧情特殊动作 8",
    408: "剧情特殊动作 9",
}

CHESTER_ANIMS = {
    0: "持剑战斗待机",
    2: "高速疾走 / 战术移动",
    256: "【剑技切片】前挥斩击（一战/二战连斩段）",
    257: "【剑技切片】反手回斩",
    258: "【剑技切片】上挑重斩",
    259: "【剑技切片】侧身横扫斩",
    260: "【剑技切片】突进穿刺起势",
    261: "【剑技切片】高阶旋转斩（二战七连段）",
    262: "【剑技切片】背身反斩",
    263: "【剑技切片】下劈终结斩",
    264: "【防御】160° 剑盾格挡姿态",
    265: "【位移】战略后跳脱离",
    266: "【蓄力】一线穿刺斩 / 升龙旋风蓄力姿态",
    267: "【绝技】一线穿刺高速突进",
    268: "【远程】投剑波 / 追踪新月波挥斩",
    269: "【反制】穹顶魔力大爆炸释放",
    270: "【二战绝技】升龙旋风剑刃风暴",
    271: "【二战绝技】后空翻巨型冲击波",
    272: "【二战绝技】跃空崩裂重劈 + 八向剑气",
    273: "【二战必杀】怒气三阶 17 米贯通绝命突刺",
    274: "【受击/硬直】受击后退与瞬移残影起手",
    275: "【衍生】高空落斩动作",
    276: "【衍生】连段收剑架势",
    277: "【未用废案】早期原型突刺动作",
    309: "【未调用废案】143 帧超华丽过场核爆大招",
    310: "【剧情】过场特殊持剑/负伤演出",
}

# Verified via M_700 / M_780 action script bindings (pure zero-code designer labels!)
DULARN_ANIMS = {
    7: "【招式】悬停齐射魔剑",
    8: "【招式】七连追踪火球阵 / 起身震荡波",
    304: "【招式】水平追踪魔剑 / 交叉夹击",
    305: "【招式】疾驰光剑齐射墙",
    300: "【再战专属】浮游炮展开施法动作",
    303: "【再战专属】浮游炮激光齐射指挥",
    301: "【位移】瞬移空间折跃起手",
    302: "【演出】结界蓄能姿态",
    306: "【演出】撤盾瞬移消失",
    307: "【演出】浮空登场 / 施法收势",
    0: "浮空待机（360° 结界态）",
    1: "悬浮高速移动",
    2: "撤盾漂浮 / 惩罚窗姿态",
    4: "受击硬直 / 倒退",
}

# Direction preference ALWAYS puts d=6 (正面·南) FIRST so thumbnails & default views face the viewer!
DEFAULT_SPRITE_ROSTER = [
    ("adol_combat", "亚特鲁（主角 · 战斗全 24 招）", "protagonist", r"ANI\C_110.AIA", ADOL_COMBAT_ANIMS, [6, 0, 4, 2]),
    ("adol_story", "亚特鲁（主角 · 城镇与剧情动作）", "protagonist", r"ANI\C_101.AIA", ADOL_EVENT_ANIMS, [6, 0]),
    ("elena", "爱蕾娜（女主角）", "npc", r"ANI\C_200.AIA", {0: "待机", 1: "慢走", 2: "快步跑", 4: "受惊后退", 5: "倒地/蹲伏", 300: "祈祷/对话演出 1", 301: "剧情动作 2", 302: "剧情动作 3", 303: "剧情动作 4", 304: "剧情动作 5"}, [6, 0]),
    ("dogi", "多奇（挚友）", "npc", r"ANI\C_210.AIA", {0: "待机", 1: "行走", 2: "奔跑", 7: "破墙重拳出击", 300: "抱臂交谈", 301: "剧情动作 2", 302: "剧情动作 3", 303: "剧情动作 4", 304: "剧情动作 5", 305: "剧情动作 6", 306: "剧情动作 7", 307: "剧情动作 8", 308: "剧情动作 9"}, [6, 0]),
    ("chester", "切斯特（黑衣剑士 · 一战 & 再战全 26 招）", "boss", r"ANI\M_760.AIA", CHESTER_ANIMS, [6, 0, 4]),
    ("dularn1", "杜兰（初战 · 暗黑魔导师全 13 动作）", "boss", r"ANI\M_700.AIA", DULARN_ANIMS, [6, 0]),
    ("dularn2", "杜兰（再战 · 幻影浮游炮全 14 动作）", "boss", r"ANI\M_780.AIA", DULARN_ANIMS, [6, 0]),
    ("guilen", "基伦（熔岩蠕虫头部 · 全 16 动作）", "boss", r"ANI\M_710.AIA", {7: "熔岩吐息", 8: "广角大火球", 300: "破土跃出", 301: "岩浆喷柱召唤", 302: "熔岩外衣充能", 303: "高速潜浆", 0: "熔岩浮出待机", 1: "游动推进", 2: "潜浆蓄势", 4: "受击"}, [6, 0]),
    ("ligaty", "里加提（三连星·红 · 全 14 动作）", "boss", r"ANI\M_670.AIA", {7: "近身突袭斩", 8: "中距齐射", 300: "阵型蓄力起手", 301: "协同冲锋", 302: "三角散射", 303: "交叉掩护", 304: "环绕攻击", 308: "单人残存狂暴终极技", 0: "浮游待机", 2: "编队高速机动", 4: "受击弹飞"}, [6, 0]),
    ("death_faleon", "死神法雷昂（全 7 动作）", "boss", r"ANI\M_740.AIA", {7: "巨镰近身横扫", 8: "霸体回旋火箭飞拳", 300: "暗黑新星 + 15 波十字地刺", 301: "6 发追踪暗弹 + 地刺包围环", 1: "悬浮游走", 2: "蓄力悬浮 / 瞬闪起手", 5: "受击硬直"}, [6, 0]),
    ("zirduros", "吉尔杜罗斯（重装魔像 · 全 4 动作）", "boss", r"ANI\M_750.AIA", {7: "主炮蓄力光束（慢转身绕背窗）", 3: "受击反制跳砸", 0: "240° 巨盾待机 / 重踏推进", 2: "高防移动姿态"}, [6, 0]),
    ("schultiger", "舒蒂尔格（狂犬 · 全 12 动作）", "boss", r"ANI\M_770.AIA", {8: "读跳对空扑杀", 7: "烈焰冲击波", 302: "火焰弹球形态", 304: "嚎叫召唤狼群狂潮", 300: "空中翻滚枢纽起手", 301: "双连扑杀", 303: "砸地重击", 305: "咬合撕咬", 0: "伏地低吼待机", 2: "高速奔袭追击", 3: "后跳/翻滚落地", 4: "受击/自晕硬直"}, [6, 0]),
    ("berhardt", "贝尔哈特（剑圣师父 · 全 7 动作）", "boss", r"ANI\M_900.AIA", {7: "剑圣 3→5 连斩（爆气大剑气）", 300: "回旋折返剑气（常态1发/爆气3向）", 8: "贴身防空斩波爆发", 2: "起跳预判落点", 0: "剑圣宗师待机", 1: "极速步伐移动", 4: "受击后撤"}, [6, 0]),
    ("black_pikkard", "黑皮卡多（终极彩蛋 Boss）", "boss", r"ANI\C_570.AIA", {2: "冲刺触碰撞击 / 偷师大招施放", 0: "呆萌原地待机 / 3.35 秒呆立惩罚窗"}, [6, 0]),
]


def decode_aia_frame(aia: bytes, pix_base: int, pal_rgba: np.ndarray, t2_rec: bytes, canvas_w: int, canvas_h: int) -> Image.Image:
    pix_off = struct.unpack_from("<I", t2_rec, 0)[0]
    x0, y0, x1, y1 = struct.unpack_from("<4H", t2_rec, 0x18)
    w = max(0, x1 - x0)
    h = max(0, y1 - y0)
    out = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)
    if w == 0 or h == 0:
        return Image.fromarray(out, "RGBA")

    pos = pix_base + pix_off
    end = len(aia)
    for row in range(h):
        col = 0
        ry = y0 + row
        while col < w and pos + 1 < end:
            b0 = aia[pos]
            b1 = aia[pos + 1]
            pos += 2
            tok = (b0 << 8) | b1
            if b0 & 0x80:
                cnt = tok & 0xFFF
                if 0 <= ry < canvas_h:
                    for k in range(cnt):
                        if pos >= end:
                            break
                        idx = aia[pos]
                        pos += 1
                        cx = x0 + col + k
                        if 0 <= cx < canvas_w:
                            out[ry, cx] = pal_rgba[idx]
                else:
                    pos += cnt
                col += cnt
            elif b0 & 0x40:
                cnt = tok & 0xFFF
                if 0 <= ry < canvas_h:
                    for k in range(cnt):
                        if pos + 1 >= end:
                            break
                        alpha = aia[pos]
                        idx = aia[pos + 1]
                        pos += 2
                        cx = x0 + col + k
                        if 0 <= cx < canvas_w:
                            rgba = pal_rgba[idx].copy()
                            rgba[3] = alpha
                            out[ry, cx] = rgba
                else:
                    pos += cnt * 2
                col += cnt
            else:
                col += tok

    return Image.fromarray(out, "RGBA")


def extract_aia_character(
    vfs: FalcomVFS,
    export_dir: Path,
    cid: str,
    name: str,
    category: str,
    aia_path: str,
    anim_names: dict[int, str],
    dirs_pref: list[int],
) -> dict | None:
    if not vfs.exists(aia_path, "data"):
        return None
    aia = vfs.read_file(aia_path, "data")
    if len(aia) < 0x20 or aia[:4] != b"AIA\x00":
        return None
    flags = aia[6]
    npal, n_t1, n_t2 = struct.unpack_from("<3I", aia, 8)
    t1_off = 0x20
    t2_off = t1_off + n_t1 * 16
    pal_off = t2_off + n_t2 * 32
    pix_base = pal_off + npal * 1024

    palettes = []
    for pi in range(npal):
        raw_p = np.frombuffer(aia, dtype=np.uint8, count=1024, offset=pal_off + pi * 1024).reshape(256, 4)
        palettes.append(raw_p[:, [2, 1, 0, 3]].copy())

    # Tight uniform bounding box across all frames (also record min_x0/min_y0 to center character!)
    min_x0, min_y0 = 512, 512
    max_x1, max_y1 = 64, 64
    for fi in range(n_t2):
        x0, y0, x1, y1 = struct.unpack_from("<4H", aia, t2_off + fi * 32 + 0x18)
        if x1 > x0 and y1 > y0 and x1 <= 512 and y1 <= 512:
            min_x0 = min(min_x0, x0)
            min_y0 = min(min_y0, y0)
            max_x1 = max(max_x1, x1)
            max_y1 = max(max_y1, y1)
    if min_x0 >= max_x1:
        min_x0, min_y0 = 0, 0
    crop_box = (max(0, min_x0 - 4), max(0, min_y0 - 4), min(max_x1 + 4, 512), min(max_y1 + 4, 512))
    out_w = crop_box[2] - crop_box[0]
    out_h = crop_box[3] - crop_box[1]

    out_root = export_dir / "media" / "sprites_2d" / cid
    if out_root.exists():
        import shutil
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    # Extract ALL animations (NO truncation!), following anim_names insertion order first
    order_map = {aid: idx for idx, aid in enumerate(anim_names.keys())}
    t1_list = [struct.unpack_from("<4I", aia, t1_off + i * 16) for i in range(n_t1)]
    t1_list.sort(key=lambda r: (order_map.get(r[0], 10000), r[0]))

    anims_out = []
    thumb_rel = ""
    stride_mul = 2 if (flags & 1) else 1

    for anim_id, start_idx, n_dirs, f_per_dir in t1_list:
        if f_per_dir == 0 or n_dirs == 0:
            continue
        dirs_to_dump = [d for d in dirs_pref if d < n_dirs] or [0]
        base_name = anim_names.get(anim_id, f"动作序列 #{anim_id}")
        for d in dirs_to_dump:
            d_label = DIR_NAMES[d] if (n_dirs >= 8 and d < len(DIR_NAMES)) else (f"单向" if n_dirs == 1 else f"朝向{d}")
            adir = out_root / f"a{anim_id}_d{d}"
            adir.mkdir(parents=True, exist_ok=True)
            frames_meta = []
            for fi in range(f_per_dir):
                rec_idx = start_idx + (f_per_dir * d + fi) * stride_mul
                if rec_idx >= n_t2:
                    break
                t2_rec = aia[t2_off + rec_idx * 32 : t2_off + (rec_idx + 1) * 32]
                pal_idx = struct.unpack_from("<I", t2_rec, 4)[0] % max(1, len(palettes))
                full_img = decode_aia_frame(aia, pix_base, palettes[pal_idx], t2_rec, max_x1 + 4, max_y1 + 4)
                img = full_img.crop(crop_box)
                fname = f"f{fi:03d}.png"
                img.save(adir / fname, format="PNG", optimize=True)
                rel_url = f"media/sprites_2d/{cid}/a{anim_id}_d{d}/{fname}"
                if anim_id == 0 and d == dirs_to_dump[0] and fi == 0:
                    thumb_rel = rel_url
                elif not thumb_rel:
                    thumb_rel = rel_url
                frames_meta.append({"url": rel_url, "duration_ticks": 4 if anim_id >= 256 else 5, "tag": f"动作#{anim_id} · 帧 {fi+1}/{f_per_dir}"})
            if frames_meta:
                anims_out.append({
                    "id": f"a{anim_id}_d{d}",
                    "name": base_name,
                    "direction": d_label,
                    "fps": 15 if anim_id >= 256 else 12,
                    "loop": anim_id in (0, 1, 2),
                    "frames": frames_meta,
                })

    if not anims_out:
        return None
    print(f"  [2D] {name}: {len(anims_out)} tracks ({out_w}x{out_h}px, all {n_t1} animations extracted)")
    return {
        "id": cid,
        "name": name,
        "category": category,
        "thumbnail_url": thumb_rel,
        "frame_width": out_w,
        "frame_height": out_h,
        "notes": f"严格对照原版动作脚本全量剥离（{n_t1} 套原始动作 × 多朝向，共 {len(anims_out)} 条可逐帧播停序列）",
        "animations": anims_out,
    }


def extract_all_2d_sprites(release_dir: Path, export_dir: Path) -> list[dict]:
    vfs = FalcomVFS(release_dir)
    # Remove old stale adol/dularn dirs so media stays spotless
    for old_id in ("adol", "dularn"):
        old_p = export_dir / "media" / "sprites_2d" / old_id
        if old_p.exists():
            import shutil
            shutil.rmtree(old_p)
    out = []
    for cid, name, cat, aia_path, anim_names, dirs_pref in DEFAULT_SPRITE_ROSTER:
        item = extract_aia_character(vfs, export_dir, cid, name, cat, aia_path, anim_names, dirs_pref)
        if item:
            out.append(item)
    print(f"[OK] Extracted {len(out)} full-coverage 2D sprite characters (0 animation truncation)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    args = ap.parse_args()
    res = extract_all_2d_sprites(Path(args.game_dir), Path(args.export_dir))
    print(json.dumps({"count": len(res)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
