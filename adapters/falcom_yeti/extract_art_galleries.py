"""Extract YsF DDS visual assets (portraits, story CGs, item icons, UI, VFX) into PNG galleries."""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

from PIL import Image
from nani_vfs import FalcomVFS

PORTRAIT_LABELS = {
    "P_100": "亚特鲁·克里斯汀（立绘主图）",
    "P_100A": "亚特鲁（表情差分 A）",
    "P_100B": "亚特鲁（表情差分 B）",
    "P_100C": "亚特鲁（表情差分 C）",
    "P_100D": "亚特鲁（表情差分 D）",
    "P_100E": "亚特鲁（表情差分 E）",
    "T_200A": "爱蕾娜（微笑）",
    "T_200B": "爱蕾娜（担心）",
    "T_200C": "爱蕾娜（惊讶）",
    "T_200D": "爱蕾娜（坚毅）",
    "T_200E": "爱蕾娜（悲伤）",
    "T_200F": "爱蕾娜（焦急）",
    "T_200G": "爱蕾娜（羞赧）",
    "T_200H": "爱蕾娜（落泪）",
    "T_200I": "爱蕾娜（祈祷）",
    "T_200J": "爱蕾娜（释怀微笑）",
    "T_210A": "多奇（爽朗）",
    "T_210B": "多奇（严肃）",
    "T_210C": "多奇（惊讶）",
    "T_300A": "艾德加镇长",
    "T_310A": "安东尼奥（商人）",
    "T_320A": "兰道夫（旅馆老板）",
    "T_320B": "兰道夫（担忧）",
    "T_350A": "阿妮娅",
    "T_360A": "辛西亚",
    "T_370A": "皮埃尔",
    "T_380A": "尼古拉斯主教",
    "T_380B": "尼古拉斯主教（阴险）",
    "T_390A": "鲍勃（矿工）",
    "T_500A": "加德纳（铁匠）",
    "T_500B": "加德纳（赞叹）",
    "T_600A": "麦克奎因领主",
    "T_610A": "贝雷斯神父",
    "T_610B": "贝雷斯神父（忧虑）",
    "T_620A": "修女妮露",
    "T_630A": "贝尔哈特（剑圣师父）",
    "T_640A": "加兰德（城主亲信）",
    "T_640B": "加兰德（冷笑）",
    "T_640C": "加兰德（真面目）",
    "T_700A": "杜兰（暗黑魔导师）",
    "T_700B": "杜兰（怒意）",
    "T_700C": "杜兰（冷酷）",
    "T_760A": "切斯特·斯托达特（冷峻）",
    "T_760B": "切斯特（愤怒）",
    "T_760C": "切斯特（动摇）",
    "T_760D": "切斯特（释怀）",
}


def _save_dds_as_png(vfs: FalcomVFS, logical: str, out_path: Path, archive: str = "data", max_dim: int | None = None) -> tuple[int, int] | None:
    try:
        raw = vfs.read_file(logical, archive)
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        if max_dim and max(img.size) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_path, format="PNG", optimize=True)
        return img.size
    except Exception:
        return None


def extract_galleries(release_dir: Path, export_dir: Path) -> dict:
    vfs = FalcomVFS(release_dir)
    galleries = {
        "portraits": [],
        "items_icons": [],
        "ui_hud": [],
        "architecture_terrain": [],
        "vfx": [],
    }

    # 1. Character portraits (IMAGE\T_*.DDS + P_100*.DDS)
    for stem, label in PORTRAIT_LABELS.items():
        logical = f"IMAGE\\{stem}.DDS"
        if not vfs.exists(logical, "data"):
            continue
        rel = f"media/portraits/{stem.lower()}.png"
        sz = _save_dds_as_png(vfs, logical, export_dir / rel, "data", max_dim=512)
        if sz:
            galleries["portraits"].append({
                "id": stem.lower(),
                "name": label,
                "tag": "角色立绘",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # Story event CGs (V_000..V_010, V_100, V_200, V_300, V_400)
    for cg in ["V_000", "V_001", "V_004", "V_100", "V_200", "V_300", "V_400", "TITLE_000"]:
        logical = f"IMAGE\\{cg}.DDS"
        if not vfs.exists(logical, "data"):
            continue
        rel = f"media/screenshots/{cg.lower()}.png"
        sz = _save_dds_as_png(vfs, logical, export_dir / rel, "data", max_dim=960)
        if sz:
            galleries["architecture_terrain"].append({
                "id": cg.lower(),
                "name": f"剧情与标题插画 · {cg}",
                "tag": "剧情插画 / CG",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 2. Item & Equipment Icons (MENU\ICON2\*.DDS — sample all unique iconic items up to 48)
    icon_entries = [e for e in vfs.list_matching("MENU\\ICON2\\", "data") if e.logical_name.upper().endswith(".DDS")]
    for idx, ent in enumerate(icon_entries[:48]):
        stem = Path(ent.logical_name).stem.lower()
        rel = f"media/icons/{stem}.png"
        sz = _save_dds_as_png(vfs, ent.logical_name, export_dir / rel, "data", max_dim=192)
        if sz:
            pref = stem.split("_")[0].upper()
            tag_map = {"AC": "饰品", "AR": "防具", "IT": "道具", "SW": "武器剑", "SH": "盾牌", "RG": "魔法手环", "ST": "圣像"}
            galleries["items_icons"].append({
                "id": f"icon_{idx}_{stem}",
                "name": f"{tag_map.get(pref, '装备道具')} ({stem.upper()})",
                "tag": tag_map.get(pref, "道具图标"),
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 3. UI & HUD elements
    ui_candidates = [
        ("IMAGE\\FACEWIN0.DDS", "对话头像框与界面组件", "data"),
        ("IMAGE\\BOSS_NAME00.DDS", "Boss 登场名牌 · 杜兰", "data_cn"),
        ("IMAGE\\BOSS_NAME01.DDS", "Boss 登场名牌 · 艾尔菲尔", "data_cn"),
        ("IMAGE\\BOSS_NAME02.DDS", "Boss 登场名牌 · 切斯特", "data_cn"),
        ("IMAGE\\BOSS_NAME07.DDS", "Boss 登场名牌 · 吉尔迪亚斯", "data_cn"),
        ("IMAGE\\BOSS_NAME15.DDS", "Boss 登场名牌 · 加尔巴兰", "data_cn"),
        ("MENU\\BACK00.DDS", "菜单背景底板", "data"),
        ("MENU\\OPTION.DDS", "系统设置面板", "data"),
    ]
    for logical, title, pref_arc in ui_candidates:
        arc = pref_arc if vfs.exists(logical, pref_arc) else ("data" if vfs.exists(logical, "data") else None)
        if not arc:
            continue
        stem = Path(logical).stem.lower()
        rel = f"media/ui/{stem}.png"
        sz = _save_dds_as_png(vfs, logical, export_dir / rel, arc, max_dim=640)
        if sz:
            galleries["ui_hud"].append({
                "id": stem,
                "name": title,
                "tag": "UI / HUD",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 4. Representative VFX textures (slash arcs, flames, lightning, boss projectiles)
    vfx_entries = [e for e in vfs.list_matching("EFFECT\\EFT\\", "data") if e.logical_name.upper().endswith(".DDS")]
    picked_vfx = []
    seen_dirs = set()
    for ent in vfx_entries:
        parts = ent.logical_name.split("\\")
        dkey = parts[2] if len(parts) > 3 else ent.logical_name
        if dkey in seen_dirs and len(picked_vfx) < 28:
            continue
        seen_dirs.add(dkey)
        picked_vfx.append(ent)
        if len(picked_vfx) >= 28:
            break
    for idx, ent in enumerate(picked_vfx):
        stem = f"vfx_{idx:02d}_{Path(ent.logical_name).stem.lower()}"
        rel = f"media/vfx/{stem}.png"
        sz = _save_dds_as_png(vfs, ent.logical_name, export_dir / rel, "data", max_dim=256)
        if sz:
            folder = ent.logical_name.split("\\")[2] if len(ent.logical_name.split("\\")) > 3 else "VFX"
            galleries["vfx"].append({
                "id": stem,
                "name": f"特效材质 · {folder}/{Path(ent.logical_name).stem}",
                "tag": "VFX 粒子/刀光贴图",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    # 5. Representative scene/skybox textures for architecture & terrain reference
    sky_candidates = [
        ("MAP\\B_000\\H\\SKY_F.DDS", "天空盒·晴昼菲尔盖纳"),
        ("MAP\\B_010\\H\\SKY_F.DDS", "天空盒·黄昏城堡"),
        ("MAP\\B_020\\H\\SKY_F.DDS", "天空盒·暗黑神殿夜空"),
    ]
    for idx, (logical, title) in enumerate(sky_candidates):
        if not vfs.exists(logical, "data"):
            continue
        rel = f"media/screenshots/sky_{idx}.png"
        sz = _save_dds_as_png(vfs, logical, export_dir / rel, "data", max_dim=640)
        if sz:
            galleries["architecture_terrain"].append({
                "id": f"sky_{idx}",
                "name": title,
                "tag": "环境天空盒",
                "image_url": rel,
                "dimensions": f"{sz[0]}×{sz[1]}",
            })

    print(
        f"[OK] Extracted galleries: portraits={len(galleries['portraits'])}, "
        f"icons={len(galleries['items_icons'])}, ui={len(galleries['ui_hud'])}, "
        f"arch={len(galleries['architecture_terrain'])}, vfx={len(galleries['vfx'])}"
    )
    return galleries


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    args = ap.parse_args()
    extract_galleries(Path(args.game_dir), Path(args.export_dir))


if __name__ == "__main__":
    main()
