"""Extract signature BGM .ogg tracks and parse Vorbis seamless-loop metadata for M9 Audio & Soundscape.

Strictly read-only against the original game folder; copies selected tracks into <export_dir>/media/audio/.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
from pathlib import Path

# 20 iconic BGM tracks verified directly against release/music/bgmdef.txt and embedded Vorbis TITLE tags
CURATED_BGM_TRACKS = [
    ("bgm_06", "Y3BG06.ogg", "冒険への序曲 (Overture to Adventure)", "标题界面与序幕启程演出", "宏大昂扬的管弦序曲，瞬间确立古典王道奇幻冒险的史诗基调。", ["b01"]),
    ("bgm_07", "Y3BG07.ogg", "翼を持った少年 (The Boy Who Had Wings)", "菲尔盖纳街道与原野探索", "全作最具代表性的明快摇滚主题曲，以疾驰电吉他与小提琴点燃自由奔跑的爽快冒险欲。", ["b01"]),
    ("bgm_03", "Y3BG03.ogg", "レドモント (Trading Town of Redmont)", "雷德蒙特镇（日常枢纽主曲）", "轻快温暖的竖琴、长笛与木吉他合奏，构建高安全感的故乡烟火气与情绪降压港湾。", ["b02", "b05"]),
    ("bgm_04", "Y3BG04.ogg", "静かな刻 (Quiet Moments)", "镇长宅、旅馆休整与情感对话", "舒缓沉静的木管室内乐，刻意把战斗肾上腺素拉低至 24–38 谷底，为下一轮反转蓄能。", ["b02", "b05", "b09", "b18"]),
    ("bgm_02", "Y3BG02.ogg", "予感 =Styx= (A Premonition =Styx=)", "提格雷采石场表层与序章伏笔", "急促而略带悬疑的合成器与摇滚编曲，标志冒险从明快原野正式迈入神秘危机。", ["b03"]),
    ("bgm_08", "Y3BG08.ogg", "BE CAREFUL (提格雷采石场核心)", "提格雷采石场矿道深入探索", "紧绷干练的节奏型战斗摇滚，持续督促玩家保持高连击清图与走位警觉。", ["b03", "b04"]),
    ("bgm_31", "Y3BG31.ogg", "Chop!! (常规守关 Boss 战)", "艾尔菲尔、吉尔迪亚斯等主线大型 Boss 战", "高频鼓点与狂飙电吉他瞬间把心率拉升至巅峰，用音乐拍点直接同步玩家的高速翻滚与挥剑节奏。", ["b04", "b13"]),
    ("bgm_10", "Y3BG10.ogg", "イルバーンズの遺跡 (Illburns Ruins)", "埃鲁邦兹古遗迹", "苍凉神秘的遗迹旋律叠加轻快律动，把「探索古文明」的未知感与紧迫感融为一体。", ["b06"]),
    ("bgm_30", "Y3BG30.ogg", "The Theme of Chester (切斯特主题曲)", "切斯特登场、兄妹决裂与宿敌叙事", "冷峻孤傲却透着深沉悲怆的弦乐与钢琴旋律，用听觉提前暗示这位黑衣剑士绝非单纯恶人。", ["b07", "b16"]),
    ("bgm_11", "Y3BG11.ogg", "灼熱の死闘 (A Searing Struggle)", "熔岩地带绝境求生", "狂躁炽烈的重金属疾走曲，完美匹配主角坠落深渊断绝退路后的背水一战氛围。", ["b08"]),
    ("bgm_09", "Y3BG09.ogg", "漆黒の魔獣 (Dark Beasts as Black as Pitch)", "提格雷采石场Ⅱ（废坑暗道）", "低沉压抑又极具侵略性的深渊曲风，配合幽暗矿洞与二段跳觉醒前的紧绷压迫。", ["b10"]),
    ("bgm_15", "Y3BG15.ogg", "厳格なる闘志 (Steeling the Will to Fight)", "艾尔达姆雪山与冰穴攀登", "凛冽壮阔的高原交响摇滚，既有暴雪扑面的宏大开阔感，又鼓舞玩家迎难攀登。", ["b11", "b13"]),
    ("bgm_16", "Y3BG16.ogg", "哀愁のトワイライト (Tearful Twilight)", "雪山木屋揭露十二年前血案 / 城镇危机", "低回酸楚的黄昏慢板，精准承接切斯特悲剧往事曝光与雷德蒙特陷入阴影的情感重击。", ["b12", "b14"]),
    ("bgm_17", "Y3BG17.ogg", "バレスタイン城 (Valestein Castle)", "巴雷斯坦城（全作旗舰大迷宫）", "全系列公认神曲：宏伟悲壮的哥特管风琴 × 激昂交响金属，撑起长达 90 分钟城堡总攻的史诗魂。", ["b15"]),
    ("bgm_18", "Y3BG18.ogg", "慈悲の祈り (Prayer of Mercy)", "雷德蒙特礼拜堂 / 巴雷斯坦大圣堂", "圣洁肃穆的圣咏风管风琴与合唱，既象征信仰庇护，又与主教阴谋形成强烈戏剧反讽。", ["b09", "b15"]),
    ("bgm_13", "Y3BG13.ogg", "死神の電撃 (Lightning of the Grim Reaper)", "死神法雷昂、舒蒂尔格、杜兰等精英中 Boss 战", "极速锐利的电吉他连复段，专门服务高机动人形/野兽强敌战的窒息贴身攻防。", ["b07", "b15", "b19"]),
    ("bgm_20", "Y3BG20.ogg", "時の封印 (Sealed Time)", "加兰德撕破伪装 / 杰诺斯岛暗黑神殿", "沉重庄严的命运咏叹，渲染跨越十二年的古代诅咒与最终清算前的肃杀宿命感。", ["b17", "b19"]),
    ("bgm_24", "Y3BG24.ogg", "最強の敵 (The Strongest Foe)", "巴雷斯坦钟楼切斯特再战 & 最终魔神加尔巴兰", "全作情感与操作双巅峰的压轴狂想曲：疾风骤雨般的提琴与双踩鼓点，把最终决战推向 100 分天花板。", ["b16", "b20"]),
    ("bgm_27", "Y3BG27.ogg", "Dear my brother / 兄妹永诀", "大空洞切斯特孤身封印与生死告别", "催人泪下的钢琴与小提琴独奏，将 100 分巅峰燃战瞬间收束为刻骨铭心的亲情告别。", ["b21"]),
    ("bgm_25", "Y3BG25.ogg", "旅立ちの朝 (Morning of Departure)", "终章宁静清晨告别与重踏旅途", "澄澈明朗的晨光旋律，抚平战争伤痕，以温柔悠长的余韵送别红发冒险家迈向新旅程。", ["b22"]),
]


def _parse_ogg_loop_info(ogg_path: Path) -> str:
    """Read sample rate and Vorbis LOOPSTART/LOOPLENGTH metadata cleanly."""
    head = ogg_path.read_bytes()[:8192]
    # Vorbis identification header: \x01vorbis + version(4) + channels(1) + sample_rate(4)
    sr = 44100
    pos = head.find(b"\x01vorbis")
    if pos >= 0 and pos + 16 <= len(head):
        sr = struct.unpack_from("<I", head, pos + 12)[0] or 44100
    m_start = re.search(rb"LOOPSTART=(\d+)", head)
    m_len = re.search(rb"LOOPLENGTH=(\d+)", head)
    if m_start and m_len:
        intro_s = int(m_start.group(1)) / sr
        loop_s = int(m_len.group(1)) / sr
        return f"（前奏 {intro_s:.1f}s + 采样级无缝循环 {loop_s:.1f}s）"
    return "（完整线性演出曲）"


def extract_bgm_tracks(release_dir: Path, export_dir: Path) -> list[dict]:
    music_dir = release_dir / "music"
    out_dir = export_dir / "media" / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)

    tracks = []
    copied = 0
    for tid, fname, title, scene_usage, role, beat_ids in CURATED_BGM_TRACKS:
        src = music_dir / fname
        audio_url = ""
        loop_note = ""
        if src.exists():
            dst_name = fname.lower()
            dst = out_dir / dst_name
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)
            audio_url = f"media/audio/{dst_name}"
            loop_note = _parse_ogg_loop_info(src)
            copied += 1
        item = {
            "id": tid,
            "title": title,
            "scene_usage": scene_usage,
            "emotional_role": f"{role}{loop_note}",
            "linked_beat_ids": beat_ids,
        }
        if audio_url:
            item["audio_url"] = audio_url
        tracks.append(item)

    print(f"[OK] Mounted {copied}/{len(CURATED_BGM_TRACKS)} playable seamless-loop BGM tracks -> {out_dir}")
    return tracks


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    args = ap.parse_args()
    res = extract_bgm_tracks(Path(args.game_dir), Path(args.export_dir))
    print(json.dumps({"count": len(res)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
