"""Batch orchestrator: extract real UE 5.4 SkeletalMeshes + ACL/UE AnimSequences via CUE4Parse.CLI
and compile multi-clip skinned .glb models via Blender + UEFormat addon.

Zero hardcoded personal paths or copyrighted assets in this repository.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image


def _index_anims(unp: Path, folder_rel: str) -> dict[str, str]:
    """Build case-insensitive stem -> relative .uasset path index under folder_rel."""
    d = unp / folder_rel
    idx: dict[str, str] = {}
    if not d.exists():
        return idx
    for p in sorted(d.rglob("*.uasset")):
        if p.stem.startswith("A_") and "meta" not in p.stem.lower() and "sfx" not in str(p).lower():
            idx[p.stem.lower()] = str(p.relative_to(unp)).replace("\\", "/")
    return idx


def _pick(idx: dict[str, str], stems: list[str]) -> list[str]:
    out = []
    for s in stems:
        hit = idx.get(s.lower())
        if hit:
            out.append(hit)
    return out


def _opt_png(src: Path, dst: Path, tint_rgb: tuple[float, float, float] | None = None, max_dim: int = 1024) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGBA")
    if max(im.size) > max_dim:
        im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    if tint_rgb is not None:
        r, g, b, a = im.split()
        r = r.point(lambda p: int(min(255, p * tint_rgb[0])))
        g = g.point(lambda p: int(min(255, p * tint_rgb[1])))
        b = b.point(lambda p: int(min(255, p * tint_rgb[2])))
        im = Image.merge("RGBA", (r, g, b, a))
    im.save(dst, format="PNG", optimize=True)
    return dst


def build_roster_jobs(unp: Path, uef_root: Path, fb_map: dict[str, Path]) -> tuple[list[str], list[dict[str, Any]]]:
    idx_pw_f = _index_anims(unp, "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Female")
    idx_pw_m = _index_anims(unp, "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Male")
    idx_fb = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/FinalBoss")
    idx_bh = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/Bahador")
    idx_fg = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ForestGuardian")
    idx_jb = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/Jabaara")
    idx_kg = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/KingQueen/King")
    idx_qn = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/KingQueen/Queen")
    idx_fs = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/Faspear")
    idx_sm = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/SandMage")
    idx_mh = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/MaceHead")
    idx_shuu = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/AirSpirit")
    idx_atlas = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/EarthSpirit")
    idx_zeal = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/FireSpirit")
    idx_suman = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/LightningSpirit")
    idx_freiya = _index_anims(unp, "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/WaterSpirit")

    shared_combat_defs = [
        ("Dash", "【冲刺】凌空无敌冲刺", "arcana_dash_system", ["A_PlayerWizard_Male_Dash"]),
        ("FireBall_Combo", "【火系基础】火球术施法", "arcana_fire_starter", ["A_PlayerWizard_Male_FireBall_A_P1", "A_PlayerWizard_Male_FireBall_A_P2", "A_PlayerWizard_Male_FireBall_A_P3"]),
        ("FireBall_Finisher", "【火系基础】火球终结大掷", "arcana_fire_starter", ["A_PlayerWizard_Male_FireBallFinisher_P1", "A_PlayerWizard_Male_FireBallFinisher_P2", "A_PlayerWizard_Male_FireBallFinisher_P3"]),
        ("FlameBreath", "【火系绝技】火焰吐息引导", "arcana_fire_starter", ["A_PlayerWizard_Male_FlameBreath_P1", "A_PlayerWizard_Male_FlameBreath_P2", "A_PlayerWizard_Male_FlameBreath_P3"]),
        ("BlazingWhip", "【火系标准】炽焰长鞭横扫", "arcana_fire_starter", ["A_PlayerWizard_Male_BlazingWhipV3_A_P1", "A_PlayerWizard_Male_BlazingWhipV3_A_P2", "A_PlayerWizard_Male_BlazingWhipV3_A_P3"]),
        ("FrostBlade_Slash", "【水系基础】寒霜之刃斩击", "arcana_water_starter", ["A_PlayerWizard_Male_FrostBladeV3_A_P1", "A_PlayerWizard_Male_FrostBladeV3_A_P2", "A_PlayerWizard_Male_FrostBladeV3_A_P3"]),
        ("FrostBlade_Finisher", "【水系基础】寒霜终结大斩", "arcana_water_starter", ["A_PlayerWizard_Male_FrostBladeFinisherV3_P1", "A_PlayerWizard_Male_FrostBladeFinisherV3_P2", "A_PlayerWizard_Male_FrostBladeFinisherV3_P3"]),
        ("IceBlast", "【水系绝技】空中冰爆猛击", "arcana_water_starter", ["A_PlayerWizard_Male_IceBlast_P1", "A_PlayerWizard_Male_IceBlast_P2", "A_PlayerWizard_Male_IceBlast_P3"]),
        ("CrushingWave", "【水系标准】碎浪前线释放", "arcana_water_starter", ["A_PlayerWizard_Male_CrushingWave_P1", "A_PlayerWizard_Male_CrushingWave_P2", "A_PlayerWizard_Male_CrushingWave_P3"]),
        ("AirVortex", "【风系绝技】聚怪风旋涡", "arcana_wind_starter", ["A_PlayerWizard_Male_AirVortex_P1", "A_PlayerWizard_Male_AirVortex_P2", "A_PlayerWizard_Male_AirVortex_P3"]),
        ("FlyingKicks", "【风系标准】疾风旋风飞踢", "arcana_wind_starter", ["A_PlayerWizard_Male_FlyingKicks_P1", "A_PlayerWizard_Male_FlyingKicks_P2", "A_PlayerWizard_Male_FlyingKicks_P3"]),
        ("WindArrow", "【风系绝技】蓄力疾风箭矢", "arcana_wind_starter", ["A_PlayerWizard_Male_WindArrow_P1", "A_PlayerWizard_Male_WindArrow_P2", "A_PlayerWizard_Male_WindArrow_P3"]),
        ("EarthKnuckles", "【地系基础】大地重拳连打", "arcana_earth_starter", ["A_PlayerWizard_Male_EarthKnuckles_A_P1", "A_PlayerWizard_Male_EarthKnuckles_A_P2", "A_PlayerWizard_Male_EarthKnuckles_A_P3"]),
        ("EarthKnuckles_Finisher", "【地系基础】大地重拳终结砸", "arcana_earth_starter", ["A_PlayerWizard_Male_EarthKnuckles_Finisher_P1", "A_PlayerWizard_Male_EarthKnuckles_Finisher_P2", "A_PlayerWizard_Male_EarthKnuckles_Finisher_P3"]),
        ("Boulder", "【地系标准】巨石投掷", "arcana_earth_starter", ["A_PlayerWizard_Male_Boulder_P1", "A_PlayerWizard_Male_Boulder_P2", "A_PlayerWizard_Male_Boulder_P3"]),
        ("EarthClap", "【地系标准】震地合掌拍击", "arcana_earth_starter", ["A_PlayerWizard_Male_EarthClap_P1", "A_PlayerWizard_Male_EarthClap_P2", "A_PlayerWizard_Male_EarthClap_P3"]),
        ("TerraRing", "【地系标准】大地之环震击", "arcana_earth_starter", ["A_PlayerWizard_Male_TerraRing_V3_Ultimate_P2_A", "A_PlayerWizard_Male_TerraRing_V3_Ultimate_P3"]),
        ("SparkLightning", "【雷系基础】火花闪电释放", "arcana_lightning_starter", ["A_PlayerWizard_Male_SparkLightning_P1", "A_PlayerWizard_Male_SparkLightning_P2", "A_PlayerWizard_Male_SparkLightning_P3Normal"]),
        ("HeavenlyStrikes", "【雷系标准】天雷轰顶召唤", "arcana_lightning_starter", ["A_PlayerWizard_Male_HeavenlyStrikes_P1", "A_PlayerWizard_Male_HeavenlyStrikes_P2", "A_PlayerWizard_Male_HeavenlyStrikes_P3"]),
        ("LightningDash", "【雷系冲刺】闪电折返瞬突", "arcana_lightning_starter", ["A_PlayerWizard_Male_LightningDash_A"]),
        ("ChaosReaper_Slash", "【混沌基础】死神巨镰横斩", "arcana_chaos_mastery", ["A_PlayerWizard_Male_ChaosReaper_Normal_Left_P1", "A_PlayerWizard_Male_ChaosReaper_Normal_Left_P2", "A_PlayerWizard_Male_ChaosReaper_Normal_Left_P3"]),
        ("ChaosReaper_Charge", "【混沌基础】蓄力混沌收割", "arcana_chaos_mastery", ["A_PlayerWizard_Male_ChaosReaper_Charge_Left_P1", "A_PlayerWizard_Male_ChaosReaper_Charge_Left_P2", "A_PlayerWizard_Male_ChaosReaper_Charge_Left_P3"]),
        ("ChaosBow", "【混沌基础】拉满混沌长弓", "arcana_chaos_mastery", ["A_PlayerWizard_Male_Bow"]),
        ("Hit_Reaction", "【受击】战斗受击硬直", "", ["A_PlayerWizard_Male_Hit"]),
        ("Death", "【阵亡】试炼倒地退场", "", ["A_PlayerWizard_Male_Die"]),
    ]
    shared_clips = [{"clip_name": cid, "label": lbl, "linked_skill_id": sk, "files": _pick(idx_pw_m, st)} for cid, lbl, sk, st in shared_combat_defs]

    def find_sub(idx: dict[str, str], sub: str) -> list[str]:
        for k, v in idx.items():
            if sub.lower() in k:
                return [v]
        return []

    raw_specs = [
        {
            "id": "player_wizard_female",
            "mesh": "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Female/SK_PlayerWizard_Female_V3.uasset",
            "target_height": 1.85,
            "qa_clip": "FireBall_Combo",
            "tint_map": {"cape": (0.82, 0.14, 0.16)},
            "clips": [
                {"clip_name": "Idle_Combat", "label": "【待机】战斗备战姿态", "linked_skill_id": "", "files": _pick(idx_pw_f, ["A_PlayerWizard_Female_Idle_LF"])},
                {"clip_name": "Idle_Casual", "label": "【待机】浮空岛休闲待机", "linked_skill_id": "", "files": _pick(idx_pw_f, ["A_PlayerWizard_Female_Idle_Casual_Loop", "A_PlayerWizard_Female_Idle_Casual"])[:1]},
                {"clip_name": "Walk", "label": "【移动】浮空岛漫步", "linked_skill_id": "", "files": _pick(idx_pw_f, ["A_PlayerWizard_Female_Walk"])},
                {"clip_name": "Run_Normal", "label": "【移动】试炼常规奔跑", "linked_skill_id": "", "files": _pick(idx_pw_f, ["A_PlayerWizard_Femle_Run_Normal"])},
                {"clip_name": "Run_Sprint", "label": "【移动】全速冲刺奔跑", "linked_skill_id": "", "files": _pick(idx_pw_f, ["A_PlayerWizard_Female_Run2_Sprint"])},
                *shared_clips,
            ],
        },
        {
            "id": "player_wizard_male",
            "mesh": "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Male/SK_PlayerWizard_Male_V3.uasset",
            "target_height": 1.90,
            "qa_clip": "ChaosReaper_Slash",
            "tint_map": {"cape": (0.16, 0.38, 0.85)},
            "clips": [
                {"clip_name": "Idle_Combat", "label": "【待机】战斗备战姿态", "linked_skill_id": "", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Idle_LF"])},
                {"clip_name": "Idle_Casual", "label": "【待机】浮空岛休闲待机", "linked_skill_id": "", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Idle_Casual_Loop", "A_PlayerWizard_Male_Idle_Casual"])[:1]},
                {"clip_name": "Walk", "label": "【移动】浮空岛漫步", "linked_skill_id": "", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Walk"])},
                {"clip_name": "Run_Normal", "label": "【移动】试炼常规奔跑", "linked_skill_id": "", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Run_Normal"])},
                {"clip_name": "Run_Sprint", "label": "【移动】全速冲刺奔跑", "linked_skill_id": "", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Run6_Sprint"])},
                *shared_clips,
            ],
        },
        {
            "id": "boss_hieronymus",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/FinalBoss/SK_HieronymusBoss.uasset",
            "target_height": 2.40,
            "qa_clip": "Hiero_Whirl",
            "clips": [
                {"clip_name": "Hiero_Idle_Float", "label": "【一阶段待机】浮空御魔悬停", "linked_skill_id": "hiero_five_elements", "files": find_sub(idx_fb, "phase1_idle_float")},
                {"clip_name": "Hiero_Cast_Float", "label": "【一阶段】浮空法术释放", "linked_skill_id": "hiero_five_elements", "files": find_sub(idx_fb, "phase1_cast_float_p1")},
                {"clip_name": "Hiero_EarthKnuckles", "label": "【五元素】大地重拳连击", "linked_skill_id": "hiero_five_elements", "files": _pick(idx_fb, ["A_HieronymusBoss_Phase2_EarthKnuckles_A_P1", "A_HieronymusBoss_Phase2_EarthKnuckles_A_P2", "A_HieronymusBoss_Phase2_EarthKnuckles_A_P3"])},
                {"clip_name": "Hiero_StoneStrike", "label": "【五元素】陨岩轰击", "linked_skill_id": "hiero_five_elements", "files": _pick(idx_fb, ["A_HieronymusBoss_Phase2_StoneStrike_P1", "A_HieronymusBoss_Phase2_StoneStrike_P2", "A_HieronymusBoss_Phase2_StoneStrike_P3"])},
                {"clip_name": "Hiero_Whirl", "label": "【五元素】疾风狂旋", "linked_skill_id": "hiero_five_elements", "files": _pick(idx_fb, ["A_HieronymusBoss_Phase2_Whirl_P1", "A_HieronymusBoss_Phase2_Whirl_P2", "A_HieronymusBoss_Phase2_Whirl_P3"])},
                {"clip_name": "Hiero_Teleport", "label": "【二阶段】混沌虚空传送波", "linked_skill_id": "hiero_explosion_spiral", "files": _pick(idx_fb, ["A_HieronymusBoss_Phase2_Teleport_P1", "A_HieronymusBoss_Phase2_Teleport_P2Loop", "A_HieronymusBoss_Phase2_Teleport_P3"])},
                {"clip_name": "Hiero_ChaosReaper", "label": "【二阶段】混沌收割死神巨镰", "linked_skill_id": "hiero_chaos_reaper", "files": find_sub(idx_fb, "chaosreaper_left_p1") + find_sub(idx_fb, "chaosreaper_left_p2") + find_sub(idx_fb, "chaosreaper_left_p3")},
                {"clip_name": "Hiero_Death", "label": "【退场】传说法师解咒退场", "linked_skill_id": "", "files": find_sub(idx_fb, "death")},
            ],
        },
        {
            "id": "boss_bahador",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/Bahador/SK_BahadorAkram.uasset",
            "target_height": 2.85,
            "qa_clip": "Bahador_HeavyAttack",
            "clips": [
                {"clip_name": "Bahador_Idle", "label": "【待机】丛林巨兽蓄势", "linked_skill_id": "", "files": _pick(idx_bh, ["A_BahadorAkram_Idle"])},
                {"clip_name": "Bahador_Intro", "label": "【开场】巴哈杜尔咆哮登场", "linked_skill_id": "", "files": _pick(idx_bh, ["A_BahadorAkram_Intro"])},
                {"clip_name": "Bahador_AttackA", "label": "【普攻】巨木连挥横扫", "linked_skill_id": "bahador_attack_ab", "files": _pick(idx_bh, ["A_BahadorAkram_Attack_A_P1", "A_BahadorAkram_Attack_A_P2", "A_BahadorAkram_Attack_A_P3"])},
                {"clip_name": "Bahador_HeavyAttack", "label": "【重击】撼地巨木重砸", "linked_skill_id": "bahador_heavy", "files": _pick(idx_bh, ["A_BahadorAkram_HeavyAttack_P1", "A_BahadorAkram_HeavyAttack_P2", "A_BahadorAkram_HeavyAttack_P3"])},
                {"clip_name": "Bahador_BoulderShot", "label": "【远程】泥岩巨石轰掷", "linked_skill_id": "bahador_boulder", "files": _pick(idx_bh, ["A_BahadorAkram_BoulderShot_P1", "A_BahadorAkram_BoulderShot_P2", "A_BahadorAkram_BoulderShot_P3"])},
                {"clip_name": "Bahador_Hit", "label": "【受击】巨兽受创硬直", "linked_skill_id": "", "files": _pick(idx_bh, ["A_BahadorAkram_Hit"])},
                {"clip_name": "Bahador_Death", "label": "【阵亡】丛林霸主轰然倒下", "linked_skill_id": "", "files": _pick(idx_bh, ["A_BahadorAkram_Death"])},
            ],
        },
        {
            "id": "boss_forest_guardian",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ForestGuardian/SK_ForestGuardian.uasset",
            "target_height": 2.50,
            "clips": [
                {"clip_name": "FG_Idle", "label": "【待机】森林守护者警戒", "linked_skill_id": "", "files": _pick(idx_fg, ["A_ForestGuardian_Idle"])},
                {"clip_name": "FG_Move", "label": "【移动】沉重步伐逼近", "linked_skill_id": "", "files": _pick(idx_fg, ["A_ForestGuardian_Move"])},
                {"clip_name": "FG_AttackA", "label": "【连段】巨木重锤挥击", "linked_skill_id": "fg_hammer_combo", "files": _pick(idx_fg, ["A_ForestGuardian_Attack_A_P1", "A_ForestGuardian_Attack_A_P2", "A_ForestGuardian_Attack_A_P3"])},
                {"clip_name": "FG_Dash", "label": "【突进】狂野猛冲", "linked_skill_id": "fg_sprint_charge", "files": _pick(idx_fg, ["A_ForestGuardian_Dash_P1", "A_ForestGuardian_Dash_P2", "A_ForestGuardian_Dash_P3_LeftFoot"])},
                {"clip_name": "FG_EarthWave", "label": "【震地】丛林地裂冲击波", "linked_skill_id": "fg_earth_wave", "files": _pick(idx_fg, ["A_ForestGuardian_EarthWace_P1", "A_ForestGuardian_EarthWace_P2", "A_ForestGuardian_EarthWace_P3"])},
                {"clip_name": "FG_Stun", "label": "【破韧】护盾击破眩晕", "linked_skill_id": "", "files": _pick(idx_fg, ["A_ForestGuardian_Hit_P1", "A_ForestGuardian_Hit_P2_Stun", "A_ForestGuardian_Hit_P3"])},
            ],
        },
        {
            "id": "boss_jabaara",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/Jabaara/Sk_Jabaara.uasset",
            "target_height": 2.45,
            "qa_clip": "Jabaara_PitSpawn",
            "clips": [
                {"clip_name": "Jabaara_Idle", "label": "【待机】沙漠女巫悬浮待机", "linked_skill_id": "", "files": _pick(idx_jb, ["A_Jabaara_Idle"])},
                {"clip_name": "Jabaara_Move", "label": "【移动】流沙滑步", "linked_skill_id": "", "files": _pick(idx_jb, ["A_Jabaara_Move"])},
                {"clip_name": "Jabaara_Dash", "label": "【瞬移】沙影急闪", "linked_skill_id": "jab_slash", "files": _pick(idx_jb, ["A_Jabaara_Dash"])},
                {"clip_name": "Jabaara_PitSpawn", "label": "【地形改写】深坑撕裂召唤", "linked_skill_id": "jab_arena_pit", "files": _pick(idx_jb, ["A_Jabaara_PitSapwn_P1", "A_Jabaara_PitSapwn_P2", "A_Jabaara_PitSapwn_P3"])},
                {"clip_name": "Jabaara_RangeA", "label": "【远程】沙漠寒晶齐射", "linked_skill_id": "jab_ice_shards", "files": _pick(idx_jb, ["A_Jabaara_RangeAttack_A_P1", "A_Jabaara_RangeAttack_A_P2", "A_Jabaara_RangeAttack_A_P3"])},
                {"clip_name": "Jabaara_Roar", "label": "【爆发】女巫沙暴咆哮", "linked_skill_id": "jab_sand_beam", "files": _pick(idx_jb, ["A_Jabaara_Roaring"])},
                {"clip_name": "Jabaara_Death", "label": "【阵亡】流沙崩解退场", "linked_skill_id": "", "files": _pick(idx_jb, ["A_Jabaara_Death"])},
            ],
        },
        {
            "id": "boss_king",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/KingQueen/King/SK_King.uasset",
            "target_height": 2.45,
            "qa_clip": "King_Slam",
            "clips": [
                {"clip_name": "King_Idle", "label": "【待机】重甲君王持刃", "linked_skill_id": "", "files": _pick(idx_kg, ["A_King_Idle"])},
                {"clip_name": "King_Move", "label": "【移动】王座威严推进", "linked_skill_id": "", "files": _pick(idx_kg, ["A_King_Move"])},
                {"clip_name": "King_DashAttack", "label": "【突进】狂暴冲锋斩", "linked_skill_id": "kq_king_slash", "files": _pick(idx_kg, ["A_King_DashAttack_P1", "A_King_DashAttack_P2", "A_King_DashAttack_P3"])},
                {"clip_name": "King_Slam", "label": "【重砸】裂地重击砸落", "linked_skill_id": "kq_king_slash", "files": _pick(idx_kg, ["A_King_SlamAttack_P1", "A_King_SlamAttack_P2", "A_King_SlamAttack_P3"])},
                {"clip_name": "King_Pillar", "label": "【合体】王座石柱召唤", "linked_skill_id": "kq_duo_ultimate", "files": _pick(idx_kg, ["A_King_PillarSpawn_P1", "A_King_PillarSpawn_P2", "A_King_PillarSpawn_P3"])},
                {"clip_name": "King_Rage", "label": "【二阶段】君王狂暴咆哮", "linked_skill_id": "kq_king_slash", "files": _pick(idx_kg, ["A_King_Rage_P1", "A_King_Rage_P2Loop", "A_King_Rage_P3"])},
            ],
        },
        {
            "id": "boss_queen",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/KingQueen/Queen/SK_Queen.uasset",
            "target_height": 2.15,
            "clips": [
                {"clip_name": "Queen_Idle", "label": "【待机】驭器王后优雅悬停", "linked_skill_id": "", "files": _pick(idx_qn, ["A_Queen_Idle"])},
                {"clip_name": "Queen_Move", "label": "【移动】王后疾步滑行", "linked_skill_id": "", "files": _pick(idx_qn, ["A_Queen_Move_Forward"])},
                {"clip_name": "Queen_Spawn", "label": "【召唤】召出魔典与飞剑", "linked_skill_id": "kq_queen_summons", "files": _pick(idx_qn, ["A_Queen_Spawn_P1", "A_Queen_Spawn_P2", "A_Queen_Spawn_P3"])},
                {"clip_name": "Queen_Projectile", "label": "【远程】魔典弹幕齐射", "linked_skill_id": "kq_queen_summons", "files": _pick(idx_qn, ["A_Queen_Projectile_P1", "A_Queen_Projectile_P2", "A_Queen_Projectile_P3"])},
                {"clip_name": "Queen_Pierce", "label": "【御剑】飞剑穿刺指挥", "linked_skill_id": "kq_queen_summons", "files": _pick(idx_qn, ["A_Queen_PierceAttack_P1", "A_Queen_PierceAttack_P2", "A_Queen_PierceAttack_P3"])},
                {"clip_name": "Queen_Swap", "label": "【换位】王座石柱瞬移换位", "linked_skill_id": "kq_pillar_swap", "files": _pick(idx_qn, ["A_Queen_SwapLocation_P1", "A_Queen_SwapLocation_P2"])},
                {"clip_name": "Queen_Stun", "label": "【破韧】王后失衡眩晕", "linked_skill_id": "", "files": _pick(idx_qn, ["A_Queen_Stun_P1", "A_Queen_Stun_P2", "A_Queen_Stun_P3"])},
            ],
        },
        {
            "id": "elemental_fire_zeal",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/FireSpirit/SK_Zeal.uasset",
            "target_height": 2.10,
            "clips": [
                {"clip_name": "Zeal_Idle", "label": "【待机】烈焰女皇备战", "linked_skill_id": "", "files": _pick(idx_zeal, ["A_Zeal_Idle_LF"])},
                {"clip_name": "Zeal_Intro", "label": "【登场】浴火骄傲亮相", "linked_skill_id": "", "files": _pick(idx_zeal, ["A_Zeal_Intro"])},
                {"clip_name": "Zeal_Run", "label": "【移动】烈焰疾步", "linked_skill_id": "", "files": _pick(idx_zeal, ["A_Zeal_Run_Normal"])},
                {"clip_name": "Zeal_FlameBreath", "label": "【招牌】炽焰吐息爆发", "linked_skill_id": "ef_dragon", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_FlameBreath_P1", "A_PlayerWizard_Male_FlameBreath_P2", "A_PlayerWizard_Male_FlameBreath_P3"])},
                {"clip_name": "Zeal_BlazingWhip", "label": "【连段】烈焰长鞭抽击", "linked_skill_id": "ef_line_whip", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_BlazingWhipV3_A_P1", "A_PlayerWizard_Male_BlazingWhipV3_A_P2", "A_PlayerWizard_Male_BlazingWhipV3_A_P3"])},
                {"clip_name": "Zeal_Outro", "label": "【退场】试炼认可谢幕", "linked_skill_id": "", "files": _pick(idx_zeal, ["A_Zeal_Outro"])},
            ],
        },
        {
            "id": "elemental_water_freiya",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/WaterSpirit/SK_Freiya.uasset",
            "target_height": 2.05,
            "clips": [
                {"clip_name": "Freiya_Idle", "label": "【待机】冰霜女王备战", "linked_skill_id": "", "files": _pick(idx_freiya, ["A_Freiya_Idle_LF"])},
                {"clip_name": "Freiya_Intro", "label": "【登场】寒冰女王降临", "linked_skill_id": "", "files": _pick(idx_freiya, ["A_Freiya_Intro"])},
                {"clip_name": "Freiya_Run", "label": "【移动】踏冰疾行", "linked_skill_id": "", "files": _pick(idx_freiya, ["A_Freiya_Run_Normal"])},
                {"clip_name": "Freiya_FrostBlade", "label": "【近战】寒霜冰刃斩击", "linked_skill_id": "ew_iceride", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_FrostBladeV3_A_P1", "A_PlayerWizard_Male_FrostBladeV3_A_P2", "A_PlayerWizard_Male_FrostBladeV3_A_P3"])},
                {"clip_name": "Freiya_IceBlast", "label": "【控场】暴风雪冰爆", "linked_skill_id": "ew_blizzard", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_IceBlast_P1", "A_PlayerWizard_Male_IceBlast_P2", "A_PlayerWizard_Male_IceBlast_P3"])},
                {"clip_name": "Freiya_Outro", "label": "【退场】试炼认可谢幕", "linked_skill_id": "", "files": _pick(idx_freiya, ["A_Freiya_Outro"])},
            ],
        },
        {
            "id": "elemental_earth_atlas",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/EarthSpirit/SK_Atlas.uasset",
            "target_height": 2.25,
            "clips": [
                {"clip_name": "Atlas_Idle", "label": "【待机】大地领主磐石立姿", "linked_skill_id": "", "files": _pick(idx_atlas, ["A_Atlas_Idle_LF"])},
                {"clip_name": "Atlas_Intro", "label": "【登场】震地霸气亮相", "linked_skill_id": "", "files": _pick(idx_atlas, ["A_Atlas_Intro"])},
                {"clip_name": "Atlas_Run", "label": "【移动】重装跨步", "linked_skill_id": "", "files": _pick(idx_atlas, ["A_Atlas_Run_Normal"])},
                {"clip_name": "Atlas_EarthKnuckles", "label": "【重拳】大地拳套连砸", "linked_skill_id": "ee_fissure", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_EarthKnuckles_A_P1", "A_PlayerWizard_Male_EarthKnuckles_A_P2", "A_PlayerWizard_Male_EarthKnuckles_A_P3"])},
                {"clip_name": "Atlas_Boulder", "label": "【远程】巨岩投掷轰击", "linked_skill_id": "ee_shower", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_Boulder_P1", "A_PlayerWizard_Male_Boulder_P2", "A_PlayerWizard_Male_Boulder_P3"])},
                {"clip_name": "Atlas_Outro", "label": "【退场】试炼认可谢幕", "linked_skill_id": "", "files": _pick(idx_atlas, ["A_Atlas_Outro"])},
            ],
        },
        {
            "id": "elemental_wind_shuu",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/AirSpirit/SK_Shuu.uasset",
            "target_height": 2.05,
            "clips": [
                {"clip_name": "Shuu_Idle", "label": "【待机】风之主宰飘逸备战", "linked_skill_id": "", "files": _pick(idx_shuu, ["A_Shuu_Idle_LF"])},
                {"clip_name": "Shuu_Intro", "label": "【登场】乘风从容现身", "linked_skill_id": "", "files": _pick(idx_shuu, ["A_Shuu_Intro"])},
                {"clip_name": "Shuu_Run", "label": "【移动】御风极速奔行", "linked_skill_id": "", "files": _pick(idx_shuu, ["A_Shuu_Run_Normal"])},
                {"clip_name": "Shuu_AirVortex", "label": "【聚怪】呼啸龙卷旋涡", "linked_skill_id": "ea_whirl", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_AirVortex_P1", "A_PlayerWizard_Male_AirVortex_P2", "A_PlayerWizard_Male_AirVortex_P3"])},
                {"clip_name": "Shuu_FlyingKicks", "label": "【连段】疾风腾空飞踢", "linked_skill_id": "ea_slash", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_FlyingKicks_P1", "A_PlayerWizard_Male_FlyingKicks_P2", "A_PlayerWizard_Male_FlyingKicks_P3"])},
                {"clip_name": "Shuu_Outro", "label": "【退场】试炼认可谢幕", "linked_skill_id": "", "files": _pick(idx_shuu, ["A_Shuu_Outro"])},
            ],
        },
        {
            "id": "elemental_lightning_suman",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/LightningSpirit/SK_Suman.uasset",
            "target_height": 2.10,
            "clips": [
                {"clip_name": "Suman_Idle", "label": "【待机】雷霆王者舞台站姿", "linked_skill_id": "", "files": _pick(idx_suman, ["A_Suman_Idle_LF"])},
                {"clip_name": "Suman_Intro", "label": "【登场】摇滚雷王炫酷开场", "linked_skill_id": "", "files": _pick(idx_suman, ["A_Suman_Intro"])},
                {"clip_name": "Suman_Run", "label": "【移动】电闪突进", "linked_skill_id": "", "files": _pick(idx_suman, ["A_Suman_Run_Normal"])},
                {"clip_name": "Suman_Spark", "label": "【电弧】高频火花闪电", "linked_skill_id": "el_zap_array", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_SparkLightning_P1", "A_PlayerWizard_Male_SparkLightning_P2", "A_PlayerWizard_Male_SparkLightning_P3Normal"])},
                {"clip_name": "Suman_HeavenlyStrikes", "label": "【终极】狂暴天雷轰顶", "linked_skill_id": "el_zap_array", "files": _pick(idx_pw_m, ["A_PlayerWizard_Male_HeavenlyStrikes_P1", "A_PlayerWizard_Male_HeavenlyStrikes_P2", "A_PlayerWizard_Male_HeavenlyStrikes_P3"])},
                {"clip_name": "Suman_Outro", "label": "【退场】舞台落幕致意", "linked_skill_id": "", "files": _pick(idx_suman, ["A_Suman_Outro"])},
            ],
        },
        {
            "id": "miniboss_faspear",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/Faspear/SK_Faspear.uasset",
            "target_height": 2.20,
            "clips": [
                {"clip_name": "Faspear_Idle", "label": "【待机】长矛卫士持枪戒备", "linked_skill_id": "", "files": _pick(idx_fs, ["A_Faspear_Idle"])},
                {"clip_name": "Faspear_Move", "label": "【移动】重甲推进", "linked_skill_id": "", "files": _pick(idx_fs, ["A_Faspear_Move"])},
                {"clip_name": "Faspear_Charge", "label": "【突进】破阵长矛冲锋", "linked_skill_id": "fs_charge_combo", "files": _pick(idx_fs, ["A_Faspear_Charge_P1", "A_Faspear_Charge_P2", "A_Faspear_Charge_P3"])},
                {"clip_name": "Faspear_Pierce", "label": "【连刺】疾风突刺连击", "linked_skill_id": "fs_pierce_multi", "files": _pick(idx_fs, ["A_Faspear_PierceAttack_P1", "A_Faspear_PierceAttack_P2", "A_Faspear_PierceAttack_P3"])},
                {"clip_name": "Faspear_JumpAttack", "label": "【跃击】高空跳砸爆破", "linked_skill_id": "fs_spear_throw", "files": _pick(idx_fs, ["A_Faspear_JumpAttack_P1_A", "A_Faspear_JumpAttack_P2", "A_Faspear_JumpAttack_P3"])},
            ],
        },
        {
            "id": "miniboss_sand_mage",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/SandMage/SK_SandMage.uasset",
            "target_height": 2.05,
            "clips": [
                {"clip_name": "SandMage_Idle", "label": "【待机】沙之法师浮杖警戒", "linked_skill_id": "", "files": _pick(idx_sm, ["A_SandMage_Idle"])},
                {"clip_name": "SandMage_Move", "label": "【移动】沙漠步法游走", "linked_skill_id": "", "files": _pick(idx_sm, ["A_SandMage_Move"])},
                {"clip_name": "SandMage_Summon", "label": "【召唤】幽魂蛇卵召唤仪轨", "linked_skill_id": "sm_summon_egg", "files": _pick(idx_sm, ["A_SandMage_Summon_P1", "A_SandMage_Summon_P2", "A_SandMage_Summon_P3"])},
                {"clip_name": "SandMage_Melee", "label": "【近战】贴身挥杖击退", "linked_skill_id": "sm_explosive", "files": _pick(idx_sm, ["A_SandMage_Melee_P1", "A_SandMage_Melee_P2", "A_SandMage_Melee_P3"])},
                {"clip_name": "SandMage_Hit", "label": "【受击】施法打断硬直", "linked_skill_id": "", "files": _pick(idx_sm, ["A_SandMage_Hit_P1", "A_SandMage_Hit_P2Loop", "A_SandMage_Hit_P3"])},
            ],
        },
        {
            "id": "miniboss_mace_head",
            "mesh": "Zeus/Content/Zeus/Characters/Enemies/MaceHead/SK_MaceHead.uasset",
            "target_height": 2.35,
            "clips": [
                {"clip_name": "MaceHead_Idle", "label": "【待机】重锤巨怪喘息", "linked_skill_id": "", "files": _pick(idx_mh, ["A_MaceHead_Idle"])},
                {"clip_name": "MaceHead_Move", "label": "【移动】沉重迈步", "linked_skill_id": "", "files": _pick(idx_mh, ["A_MaceHead_Move"])},
                {"clip_name": "MaceHead_Roll", "label": "【突进】缩身铁球狂滚", "linked_skill_id": "mh_roll", "files": _pick(idx_mh, ["A_MaceHead_Roll_P1", "A_MaceHead_Roll_P2_Loop", "A_MaceHead_Roll_P3"])},
                {"clip_name": "MaceHead_Slam", "label": "【重砸】前后双面连砸", "linked_skill_id": "mh_slam_combo", "files": _pick(idx_mh, ["A_MaceHead_Slam_A_P1", "A_MaceHead_Slam_A_P2", "A_MaceHead_Slam_A_P3_1"])},
                {"clip_name": "MaceHead_Jump", "label": "【跃击】裂地大跳砸击", "linked_skill_id": "mh_jump", "files": _pick(idx_mh, ["A_MaceHead_JumpAttack_P1", "A_MaceHead_JumpAttack_P2", "A_MaceHead_JumpAttack_P3"])},
            ],
        },
    ]

    pkg_set: set[str] = set()
    jobs: list[dict[str, Any]] = []
    for sp in raw_specs:
        mesh_rel = sp["mesh"]
        pkg_set.add(mesh_rel)
        mesh_uemodel = uef_root / Path(mesh_rel).with_suffix(".uemodel")

        clean_clips = []
        for c in sp["clips"]:
            files = [f for f in c["files"] if f]
            if not files:
                continue
            for ef in files:
                pkg_set.add(ef)
            clean_clips.append({
                "clip_name": c["clip_name"],
                "label": c["label"],
                "linked_skill_id": c.get("linked_skill_id", ""),
                "files": [str(uef_root / Path(ef).with_suffix(".ueanim")) for ef in files],
            })

        fb_tex = fb_map.get(sp["id"])
        jobs.append({
            "id": sp["id"],
            "uemodel": str(mesh_uemodel),
            "target_height": sp["target_height"],
            "qa_clip": sp.get("qa_clip", ""),
            "tex_hints": {},
            "tint_map": sp.get("tint_map", {}),
            "fallback_tex": str(fb_tex) if fb_tex and fb_tex.exists() else None,
            "clips": clean_clips,
        })

    return sorted(pkg_set), jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="Batch export animated UE 5.4 skinned .glb models via CUE4Parse + Blender.")
    ap.add_argument("--pak-dir", required=True, help="Directory containing Zeus-Windows.pak (and optional ACLFix_P.pak overlay)")
    ap.add_argument("--unpacked", required=True)
    ap.add_argument("--cue4parse", required=True)
    ap.add_argument("--usmap", required=True)
    ap.add_argument("--blender", required=True)
    ap.add_argument("--ueformat-addon-dir", required=True)
    ap.add_argument("--export-dir", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--skip-cue4parse", action="store_true", help="Reuse previously extracted UEFormat files in scratch/ueformat_batch")
    args = ap.parse_args()

    unp = Path(args.unpacked)
    scratch = Path(args.scratch)
    uef_root = scratch / "ueformat_batch"
    uef_root.mkdir(parents=True, exist_ok=True)
    tex_opt_dir = scratch / "tex_opt_cache"
    tex_opt_dir.mkdir(parents=True, exist_ok=True)

    # Pre-decode & optimize fallback BaseColor PNGs (max 1024px) via Pillow BEFORE Blender
    from ue5_asset_extract import MODEL_SPEC, decode_ue5_texture2d
    fb_map: dict[str, Path] = {}
    for mid, _sk, tex_rel, _h in MODEL_SPEC:
        out_p = tex_opt_dir / f"{mid}_base.png"
        if not out_p.exists():
            tp = unp / tex_rel
            if tp.exists():
                im = decode_ue5_texture2d(tp)
                if im:
                    if max(im.size) > 1024:
                        im.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
                    im.save(out_p, format="PNG", optimize=True)
        if out_p.exists():
            fb_map[mid] = out_p

    pkg_list, jobs = build_roster_jobs(unp, uef_root, fb_map)
    pkg_file = scratch / "ueformat_pkg_list.txt"
    pkg_file.write_text("\n".join(pkg_list) + "\n", encoding="utf-8")
    if not args.skip_cue4parse:
        print(f"[Stage 1] Running CUE4Parse.CLI on {len(pkg_list)} SkeletalMesh & ACL/UE5 AnimSequence packages...", flush=True)
        cmd_c4p = [
            args.cue4parse, "-i", args.pak_dir, "-g", "GAME_UE5_4", "-m", args.usmap,
            "-o", str(uef_root), "--mesh-format", "UEFormat", "-y", "-c", str(pkg_file),
        ]
        r1 = subprocess.run(cmd_c4p, capture_output=True, text=True)
        for line in (r1.stdout or "").splitlines()[-10:]:
            print(" ", line, flush=True)
        if r1.returncode != 0:
            print("[WARN] CUE4Parse stderr:", r1.stderr[-600:], flush=True)
    else:
        print(f"[Stage 1] Skipped (--skip-cue4parse); reusing {uef_root}", flush=True)

    # Pre-optimize & tint exported multi-material textures (Cloth, Skin, Cape) via Pillow!
    for j in jobs:
        mid = j["id"]
        cdir = Path(j["uemodel"]).parent
        tint_map = j.pop("tint_map", {})
        if mid in ("player_wizard_female", "player_wizard_male"):
            for png in cdir.rglob("*.png"):
                pl = png.stem.lower()
                if "cloth" in pl and "emsv" not in pl:
                    j["tex_hints"]["cloth"] = str(_opt_png(png, tex_opt_dir / f"{mid}_cloth.png"))
                elif "skin" in pl:
                    j["tex_hints"]["skin"] = str(_opt_png(png, tex_opt_dir / f"{mid}_skin.png"))
                elif "cape" in pl and "bnw" in pl:
                    tint = tuple(tint_map["cape"]) if "cape" in tint_map else None
                    j["tex_hints"]["cape"] = str(_opt_png(png, tex_opt_dir / f"{mid}_cape.png", tint_rgb=tint))
        else:
            for png in cdir.rglob("*.png"):
                pl = png.stem.lower()
                if not any(bad in pl for bad in ("mask", "emsv", "emissive", "normal", "rough", "fx_")):
                    if not j["fallback_tex"]:
                        j["fallback_tex"] = str(_opt_png(png, tex_opt_dir / f"{mid}_cue_base.png"))

    jobs_file = scratch / "blender_jobs.json"
    jobs_file.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")

    # Shard across 4 parallel Blender workers (interleaved so heavy wizard jobs run on separate cores)
    n_workers = min(4, max(1, len(jobs)))
    shards: list[list[dict[str, Any]]] = [[] for _ in range(n_workers)]
    for i, j in enumerate(jobs):
        shards[i % n_workers].append(j)

    print(f"[Stage 2] Running {n_workers} parallel Blender 5.3 workers to compile {len(jobs)} animated skinned .glb models...", flush=True)
    blender_script = Path(__file__).resolve().parent / "blender_ueformat_to_glb.py"
    anim_manifest = scratch / "animated_glb_manifest.json"
    qa_dir = scratch / "qa_sheets/anim_poses"

    def run_shard(idx: int, shard_jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        sf = scratch / f"blender_jobs_shard_{idx}.json"
        mf = scratch / f"animated_glb_manifest_shard_{idx}.json"
        sf.write_text(json.dumps(shard_jobs, ensure_ascii=False, indent=2), encoding="utf-8")
        if mf.exists():
            mf.unlink()
        cmd_bl = [
            args.blender, "-b", "-P", str(blender_script), "--",
            "--jobs", str(sf),
            "--ueformat-dir", args.ueformat_addon_dir,
            "--out-dir", str(Path(args.export_dir) / "media/models_3d"),
            "--manifest", str(mf),
            "--qa-dir", str(qa_dir),
        ]
        r2 = subprocess.run(cmd_bl, capture_output=True, text=True)
        for line in (r2.stdout or "").splitlines():
            if any(k in line for k in ("[OK]", "[DONE]", "[SKIP]", "[FAIL]", "[WARN]", "Error", "Traceback")):
                print(f"[W{idx}] {line}", flush=True)
        if r2.returncode != 0 or not mf.exists():
            print(f"[ERROR][W{idx}] Blender failed! stderr:", r2.stderr[-1200:], flush=True)
            raise RuntimeError(f"Blender worker {idx} failed")
        return json.loads(mf.read_text(encoding="utf-8"))

    by_id: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_workers) as pool:
        futs = [pool.submit(run_shard, i, sh) for i, sh in enumerate(shards) if sh]
        for fut in concurrent.futures.as_completed(futs):
            for rec in fut.result():
                by_id[rec["id"]] = rec

    ordered = [by_id[j["id"]] for j in jobs if j["id"] in by_id]
    anim_manifest.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ALL DONE] Merged {len(ordered)}/{len(jobs)} animated GLBs -> {anim_manifest}", flush=True)


if __name__ == "__main__":
    main()
