"""Extract 100% of Chinese dialogue scripts from data_cn.na (.XSO) into chapter-chunked JSON."""
from __future__ import annotations

import argparse
import json
import re
import struct
from collections import defaultdict
from pathlib import Path

from nani_vfs import FalcomVFS

REGION_TITLES = {
    "S_00": ("序章与全局演出", "main"),
    "S_01": ("雷德蒙特镇（室内与山小屋）", "town"),
    "S_02": ("雷德蒙特镇（广场与城镇外观）", "town"),
    "S_10": ("菲尔盖纳各地入口与街道", "main"),
    "S_11": ("菲尔盖纳岔道与事件区", "main"),
    "S_20": ("提格雷采石场（序章/杜兰与艾尔菲尔）", "main"),
    "S_25": ("提格雷采石场下层废坑", "main"),
    "S_30": ("埃鲁邦兹遗迹（入口与回廊）", "main"),
    "S_31": ("埃鲁邦兹遗迹（内部）", "main"),
    "S_32": ("埃鲁邦兹遗迹（外廊）", "main"),
    "S_33": ("埃鲁邦兹遗迹（祭祀场·切斯特初战）", "main"),
    "S_35": ("熔岩地带（基伦）", "main"),
    "S_36": ("熔岩地带最深部（加尔瓦）", "main"),
    "S_40": ("艾尔达姆山脉（雪山与里加提）", "main"),
    "S_45": ("艾尔达姆山脉（冰穴与吉尔迪亚斯）", "main"),
    "S_50": ("巴雷斯坦城（主馆与双翼）", "main"),
    "S_52": ("巴雷斯坦城（大圣堂）", "main"),
    "S_53": ("巴雷斯坦城（地下监牢与吉尔杜罗斯）", "main"),
    "S_54": ("巴雷斯坦城（钟楼）", "main"),
    "S_55": ("巴雷斯坦城（屋顶·切斯特再战与加兰德初战）", "main"),
    "S_60": ("杰诺斯岛（栈桥与杜兰再战）", "main"),
    "S_61": ("杰诺斯岛（暗黑神殿与加兰德真战）", "main"),
    "S_62": ("杰诺斯岛（大空洞与最终决战）", "main"),
}

PORTRAIT_TO_SPEAKER = {
    "t_200": "爱蕾娜",
    "t_210": "多奇",
    "t_300": "艾德加镇长",
    "t_310": "安东尼奥",
    "t_320": "兰道夫",
    "t_350": "阿妮娅",
    "t_360": "辛西亚",
    "t_370": "皮埃尔",
    "t_380": "尼古拉斯主教",
    "t_390": "鲍勃",
    "t_500": "加德纳",
    "t_600": "麦克奎因",
    "t_610": "贝雷斯神父",
    "t_620": "修女妮露",
    "t_630": "贝尔哈特",
    "t_640": "加兰德",
    "t_700": "杜兰",
    "t_760": "切斯特",
}

FILENAME_SPEAKER_HINTS = {
    "ERENA": "爱蕾娜",
    "ELENA": "爱蕾娜",
    "DOGI": "多奇",
    "CHESTER": "切斯特",
    "DURAN": "杜兰",
    "GARLAND": "加兰德",
    "EDGAR": "艾德加镇长",
    "ALICE": "艾莉丝",
    "RANDOLF": "兰道夫",
    "RANDLF": "兰道夫",
    "BERHARD": "贝尔哈特",
    "BERHA": "贝尔哈特",
    "ANTONIO": "安东尼奥",
    "BOB": "鲍勃",
    "CYNTHIA": "辛西亚",
    "NICO": "尼古拉斯主教",
    "BISHOP": "尼古拉斯主教",
    "GARDNER": "加德纳",
    "HUGO": "雨果",
    "MARCO": "马可",
    "MAYOR": "艾德加镇长",
    "FATHER": "贝雷斯神父",
    "PIERRE": "皮埃尔",
    "ANYA": "阿妮娅",
    "MCGUIRE": "麦克奎因",
    "MC": "麦克奎因",
    "CHRIS": "克里斯",
    "CLARE": "克莱尔",
    "AIDA": "艾达",
    "SYLVIA": "西尔维娅",
    "ADOL": "亚特鲁",
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _clean_dialogue_text(raw: str) -> str:
    # Normalize Falcom inline escape codes (\n, color tags, etc.)
    t = raw.replace("\\n", "\n").replace("\r", "")
    t = re.sub(r"@[A-Za-z0-9_]+", "", t)
    return t.strip()


def _is_real_dialogue(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    if "出现BUG" in s or "请检查" in s or "Flag：" in s:
        return False
    if not CJK_RE.search(s):
        return False
    # Exclude pure UI/system labels like single-item prompt tokens without punctuation if too technical
    return True


def _infer_speaker_from_filename(stem: str) -> str:
    up = stem.upper()
    for k, name in FILENAME_SPEAKER_HINTS.items():
        if k in up:
            return name
    return "旁白 / NPC"


def parse_xso_dialogues(raw: bytes, script_name: str, scene_label: str, is_town: bool) -> list[dict]:
    if len(raw) < 16 or raw[:4] != b"XSR\x00":
        return []
    _, hsz, _, sc_cnt, _ = struct.unpack_from("<4sHHII", raw, 0)
    table_end = hsz + sc_cnt * 20
    out: list[dict] = []
    default_speaker = _infer_speaker_from_filename(Path(script_name).stem)

    for i in range(sc_cnt):
        sid, flg, off, words, scnt = struct.unpack_from("<5I", raw, hsz + i * 20)
        if scnt == 0:
            continue
        base = table_end + off
        c_end = base + words * 4
        if c_end + scnt * 4 > len(raw):
            continue
        offs = struct.unpack_from(f"<{scnt}I", raw, c_end)
        sbase = c_end + scnt * 4
        strs: list[str] = []
        for o in offs:
            pos = sbase + o
            if pos >= len(raw):
                strs.append("")
                continue
            end = raw.find(b"\x00", pos)
            if end == -1:
                end = len(raw)
            strs.append(raw[pos:end].decode("gbk", errors="replace"))

        # Walk section bytecode to bind portrait changes (sub 0x5a) to dialogue emits (sub 0x51/0x52/0x53)
        insts = struct.unpack_from(f"<{words}I", raw, base)
        cur_speaker = default_speaker
        emitted_idx: set[int] = set()
        idx = 0
        while idx < len(insts):
            w = insts[idx]
            maj = (w >> 24) & 0xFF
            sub = (w >> 12) & 0xFFF
            argc = w & 0xFFF
            args = insts[idx + 1 : idx + 1 + argc]
            idx += 1 + argc

            if maj == 2 and sub == 0x5A and len(args) >= 1 and args[0] < scnt:
                ptag = strs[args[0]].lower().strip()
                for pref, sp in PORTRAIT_TO_SPEAKER.items():
                    if ptag.startswith(pref):
                        cur_speaker = sp
                        break
            elif maj == 2 and sub == 0x5B:
                cur_speaker = default_speaker
            elif maj == 2 and sub in (0x51, 0x52, 0x53, 0x54):
                # Last argument is typically string index
                for cand in reversed(args):
                    if cand < scnt and cand not in emitted_idx:
                        txt = _clean_dialogue_text(strs[cand])
                        if _is_real_dialogue(txt):
                            emitted_idx.add(cand)
                            out.append({
                                "speaker": cur_speaker,
                                "scene": scene_label,
                                "is_town_chatter": is_town,
                                "text": txt,
                            })
                        break

        # Capture any remaining legitimate Chinese lines not bound to sub 0x51..0x54
        for s_idx, raw_s in enumerate(strs):
            if s_idx in emitted_idx:
                continue
            txt = _clean_dialogue_text(raw_s)
            if _is_real_dialogue(txt):
                out.append({
                    "speaker": default_speaker,
                    "scene": scene_label,
                    "is_town_chatter": is_town,
                    "text": txt,
                })
    return out


def extract_all_dialogues(release_dir: Path, export_dir: Path) -> dict:
    vfs = FalcomVFS(release_dir)
    archive = "data_cn" if "data_cn" in vfs.archives else "data"
    entries = [e for e in vfs.list_matching(".XSO", archive) if e.logical_name.upper().startswith("MAP\\")]

    buckets: dict[str, list[dict]] = defaultdict(list)
    for ent in entries:
        parts = ent.logical_name.upper().split("\\")
        region = parts[1] if len(parts) > 2 else "S_00"
        if region.startswith(("S_70", "S_90", "S_TEST", "S_BATTLE", "S_HIDDEN")):
            continue
        reg_title, cat = REGION_TITLES.get(region, (f"区域 {region}", "main"))
        is_town = cat == "town"
        scene_label = reg_title
        raw = vfs.read_file(ent.logical_name, archive)
        lines = parse_xso_dialogues(raw, ent.logical_name, scene_label, is_town)
        if lines:
            buckets[region].extend(lines)

    chunks_dir = export_dir / "designer_data" / "dialogue_chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunk_meta = []
    total = 0
    main_cnt = 0
    town_cnt = 0

    for region in sorted(buckets.keys()):
        rows = buckets[region]
        # Deduplicate consecutive exact duplicates
        dedup = []
        seen_recent = set()
        for r in rows:
            key = (r["speaker"], r["text"])
            if key in seen_recent:
                continue
            seen_recent.add(key)
            dedup.append(r)
        if not dedup:
            continue
        reg_title, cat = REGION_TITLES.get(region, (f"区域 {region}", "main"))
        cid = region.lower()
        rel_file = f"designer_data/dialogue_chunks/{cid}.json"
        (export_dir / rel_file).write_text(json.dumps(dedup, ensure_ascii=False, indent=2), encoding="utf-8")
        chunk_meta.append({
            "id": cid,
            "title": reg_title,
            "category": cat,
            "file": rel_file,
            "line_count": len(dedup),
        })
        total += len(dedup)
        for r in dedup:
            if r["is_town_chatter"]:
                town_cnt += 1
            else:
                main_cnt += 1

    index = {
        "total_lines": total,
        "main_lines": main_cnt,
        "town_chatter_lines": town_cnt,
        "chunks": chunk_meta,
    }
    print(f"[OK] Extracted {total} Chinese dialogue lines across {len(chunk_meta)} chapter chunks ({main_cnt} story / {town_cnt} town)")
    return index


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True, help="Game release directory containing data_cn.na/.ni")
    ap.add_argument("--export-dir", required=True, help="Target GameAnatomy export directory")
    args = ap.parse_args()
    extract_all_dialogues(Path(args.game_dir), Path(args.export_dir))


if __name__ == "__main__":
    main()
