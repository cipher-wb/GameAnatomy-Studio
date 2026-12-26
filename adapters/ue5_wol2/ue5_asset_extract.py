"""Reusable Unreal Engine 5.4 (Wizard of Legend 2 / Zeus) asset extractor for GameAnatomy-Studio.

Zero hardcoded personal paths and zero copyrighted assets inside this repository.
Extracts:
  1. Rashomon character portraits & Boss HUD normal/staggered portraits -> media/portraits/
  2. UE 5.4 Texture2D (inline .uexp + streamed .ubulk, DXT1/DXT5/BC7/BGRA8) -> media/icons/ & media/ui/
  3. Real in-game elemental Arcana demo videos (.mp4) -> media/clips/
  4. UE 5.4 ABEU (RAD Bink Audio) streamed music -> media/audio/*.ogg (via vgmstream-cli + ffmpeg)
  5. UE 5.4 SkeletalMesh (FSkeletalMeshLODRenderData) + BaseColor texture -> media/models_3d/*.glb
  6. Official zh-Hans + EN Rashomon dialogue chunks -> designer_data/dialogue_chunks/*.json
"""
from __future__ import annotations

import argparse
import io
import json
import math
import shutil
import struct
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import texture2ddecoder
from PIL import Image


# ---------------------------------------------------------------------------
# 1. Universal UE 5.4 Texture2D Decoder (.ubulk + inline .uexp)
# ---------------------------------------------------------------------------
PF_BPP = {
    "PF_DXT1": 0.5,
    "PF_DXT5": 1.0,
    "PF_BC7": 1.0,
    "PF_BC5": 1.0,
    "PF_BC4": 0.5,
    "PF_B8G8R8A8": 4.0,
}


def _decode_raw_tex(pf: str, raw: bytes, w: int, h: int) -> Image.Image:
    if pf == "PF_DXT1":
        dec = texture2ddecoder.decode_bc1(raw, w, h)
        return Image.frombytes("RGBA", (w, h), dec, "raw", "BGRA")
    if pf == "PF_DXT5":
        dec = texture2ddecoder.decode_bc3(raw, w, h)
        return Image.frombytes("RGBA", (w, h), dec, "raw", "BGRA")
    if pf == "PF_BC7":
        dec = texture2ddecoder.decode_bc7(raw, w, h)
        return Image.frombytes("RGBA", (w, h), dec, "raw", "BGRA")
    if pf == "PF_BC5":
        dec = texture2ddecoder.decode_bc5(raw, w, h)
        return Image.frombytes("RGBA", (w, h), dec, "raw", "BGRA")
    if pf == "PF_BC4":
        dec = texture2ddecoder.decode_bc4(raw, w, h)
        return Image.frombytes("RGBA", (w, h), dec, "raw", "BGRA")
    if pf == "PF_B8G8R8A8":
        return Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")
    raise ValueError(f"Unsupported pixel format: {pf}")


def _find_mip_dims_in_uexp(uexp: bytes, target_bytes: int | None, bpp: float) -> tuple[int, int] | None:
    """Locate (Width, Height, Depth=1) triplet inside UE 5.4 Texture2D .uexp."""
    # Search from end backwards for (w, h, 1) where w, h are powers of 2 or standard UI sizes (16..4096)
    candidates: list[tuple[int, int]] = []
    n = len(uexp)
    for off in range(n - 16, 16, -4):
        w, h, d = struct.unpack_from("<III", uexp, off)
        if d == 1 and 16 <= w <= 4096 and 16 <= h <= 4096 and (w % 4 == 0) and (h % 4 == 0):
            if target_bytes is not None:
                expected = int(w * h * bpp)
                if expected == target_bytes:
                    return (w, h)
            else:
                candidates.append((w, h))
    # Also scan 1-byte steps near end (in case of odd string length before PF_*)
    for off in range(max(16, n - 96), n - 12):
        w, h, d = struct.unpack_from("<III", uexp, off)
        if d == 1 and 16 <= w <= 4096 and 16 <= h <= 4096 and (w % 4 == 0) and (h % 4 == 0):
            if target_bytes is not None and int(w * h * bpp) == target_bytes:
                return (w, h)
            if target_bytes is None:
                candidates.append((w, h))
    if candidates:
        # Prefer largest valid dimension that fits inside uexp
        for w, h in sorted(candidates, key=lambda x: x[0] * x[1], reverse=True):
            if int(w * h * bpp) < n:
                return (w, h)
    return None


def decode_ue5_texture2d(uasset_path: Path) -> Image.Image | None:
    uexp_path = uasset_path.with_suffix(".uexp")
    ubulk_path = uasset_path.with_suffix(".ubulk")
    if not uexp_path.exists():
        return None
    uexp = uexp_path.read_bytes()
    pf = None
    pf_pos = -1
    for cand in PF_BPP:
        pos = uexp.find(cand.encode("ascii") + b"\x00")
        if pos != -1:
            pf = cand
            pf_pos = pos
            break
    if not pf:
        return None
    bpp = PF_BPP[pf]

    # Case A: Streamed mip0 in .ubulk (largest mip sits at offset 0 of .ubulk!)
    if ubulk_path.exists() and ubulk_path.stat().st_size > 0:
        ubulk = ubulk_path.read_bytes()
        # Look for top mip dims inside uexp right before PF_* or in first mip entry
        # In UE 5.4 cooked Texture2D, SizeX, SizeY appear right after PF_*\0 or before bulk chunks.
        # Scan all valid (w, h, 1) triplets in uexp where w*h*bpp <= len(ubulk)
        valid_dims = []
        for off in range(pf_pos, len(uexp) - 12):
            w, h, d = struct.unpack_from("<III", uexp, off)
            if d == 1 and 32 <= w <= 4096 and 32 <= h <= 4096 and (w & (w - 1) == 0 or w % 4 == 0) and (h & (h - 1) == 0 or h % 4 == 0):
                sz = int(w * h * bpp)
                if sz <= len(ubulk):
                    valid_dims.append((sz, w, h))
        # Also check exact match against common sizes if ubulk == sum of mips (1.333x mip0)
        if valid_dims:
            # Prefer power-of-two largest mip whose size is <= len(ubulk) and >= len(ubulk)*0.5
            valid_dims.sort(key=lambda x: (x[0] >= len(ubulk) * 0.55, (x[1] & (x[1]-1) == 0 and x[2] & (x[2]-1) == 0), x[0]), reverse=True)
            sz, w, h = valid_dims[0]
            try:
                return _decode_raw_tex(pf, ubulk[:sz], w, h)
            except Exception:
                pass

    # Case B: Inline mip0 inside .uexp!
    # Look for (w, h, 1) footer near the end of .uexp; mip data ends right before that (w, h, 1) footer!
    n = len(uexp)
    best_inline = None
    for off in range(pf_pos + len(pf) + 8, n - 12):
        w, h, d = struct.unpack_from("<III", uexp, off)
        if d == 1 and 16 <= w <= 2048 and 16 <= h <= 2048 and (w % 4 == 0) and (h % 4 == 0):
            sz = int(w * h * bpp)
            data_start = off - sz
            if data_start >= pf_pos + len(pf) + 8:
                if best_inline is None or sz > best_inline[0]:
                    best_inline = (sz, data_start, w, h)
    if best_inline:
        sz, data_start, w, h = best_inline
        try:
            return _decode_raw_tex(pf, uexp[data_start:data_start + sz], w, h)
        except Exception:
            pass
    return None


# ---------------------------------------------------------------------------
# 2. UE 5.4 SkeletalMesh -> Textured glTF 2.0 (.glb) Converter
# ---------------------------------------------------------------------------
def parse_ue54_skeletal_lod0(uexp_path: Path) -> dict[str, Any] | None:
    b = uexp_path.read_bytes()
    n = len(b)
    best = None
    for off in range(0, n - 40):
        dts = b[off]
        if dts not in (2, 4):
            continue
        es, cnt = struct.unpack_from("<II", b, off + 1)
        if es != dts or cnt < 6 or cnt > 400000 or (cnt % 3 != 0):
            continue
        pos_off = off + 9 + cnt * dts
        if pos_off + 24 > n:
            continue
        stride, nv = struct.unpack_from("<II", b, pos_off)
        if stride != 12 or nv < 4 or nv > 120000:
            continue
        pes, pcnt = struct.unpack_from("<II", b, pos_off + 8)
        if pes != 12 or pcnt != nv:
            continue
        uv_off = pos_off + 16 + nv * 12
        if uv_off + 24 > n:
            continue
        found_smvb = None
        for d in range(0, 12):
            ntc, snv = struct.unpack_from("<II", b, uv_off + d)
            if 1 <= ntc <= 4 and snv == nv:
                found_smvb = (uv_off + d, ntc)
                break
        if not found_smvb:
            continue
        sm_off, ntc = found_smvb
        tan_hdr = None
        for d in range(8, 24):
            tes, tcnt = struct.unpack_from("<II", b, sm_off + d)
            if tes in (8, 16) and tcnt == nv:
                tan_hdr = (sm_off + d, tes)
                break
        uv_hdr = None
        if tan_hdr:
            after_tan = tan_hdr[0] + 8 + nv * tan_hdr[1]
            for d in range(0, 16):
                if after_tan + d + 8 <= n:
                    ues, ucnt = struct.unpack_from("<II", b, after_tan + d)
                    if ues in (4, 8) and ucnt == nv * ntc:
                        uv_hdr = (after_tan + d, ues, ucnt)
                        break
        if best is None or nv > best["nv"]:
            best = {
                "idx_off": off, "dts": dts, "n_idx": cnt,
                "pos_off": pos_off, "nv": nv,
                "ntc": ntc, "tan_hdr": tan_hdr, "uv_hdr": uv_hdr,
            }
    if not best:
        return None

    # Extract arrays via numpy
    idx_dtype = np.uint16 if best["dts"] == 2 else np.uint32
    idx_start = best["idx_off"] + 9
    indices = np.frombuffer(b, dtype=idx_dtype, count=best["n_idx"], offset=idx_start).astype(np.uint32).copy()

    pos_start = best["pos_off"] + 16
    pos_ue = np.frombuffer(b, dtype=np.float32, count=best["nv"] * 3, offset=pos_start).reshape(-1, 3).copy()

    # Decode Normals from TangentZ (second FPackedNormal of each 8-byte tangent pair)
    normals_ue = None
    if best["tan_hdr"] and best["tan_hdr"][1] == 8:
        tan_start = best["tan_hdr"][0] + 8
        tan_raw = np.frombuffer(b, dtype=np.int8, count=best["nv"] * 8, offset=tan_start).reshape(-1, 8)
        tz = tan_raw[:, 4:7].astype(np.float32) / 127.0
        lens = np.linalg.norm(tz, axis=1, keepdims=True)
        lens = np.where(lens < 1e-5, 1.0, lens)
        normals_ue = tz / lens

    # Decode UVs (channel 0)
    uvs = None
    if best["uv_hdr"]:
        uv_start = best["uv_hdr"][0] + 8
        ues = best["uv_hdr"][1]
        ntc = best["ntc"]
        if ues == 4:
            raw_uv = np.frombuffer(b, dtype=np.float16, count=best["nv"] * ntc * 2, offset=uv_start).reshape(best["nv"], ntc, 2)
            uvs = raw_uv[:, 0, :].astype(np.float32).copy()
        elif ues == 8:
            raw_uv = np.frombuffer(b, dtype=np.float32, count=best["nv"] * ntc * 2, offset=uv_start).reshape(best["nv"], ntc, 2)
            uvs = raw_uv[:, 0, :].astype(np.float32).copy()
        if uvs is not None:
            uvs = np.nan_to_num(uvs, nan=0.0, posinf=1.0, neginf=0.0)

    return {"positions_ue": pos_ue, "normals_ue": normals_ue, "uvs": uvs, "indices": indices}


def _pad4(data: bytes) -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + b"\x00" * (4 - rem)


def write_textured_glb(
    out_glb: Path,
    mesh_data: dict[str, Any],
    base_color_img: Image.Image | None = None,
    target_height: float = 2.0,
    rotate_y_deg: float = 0.0,
    mesh_name: str = "Character",
) -> dict[str, Any]:
    """Convert UE5 Z-up cm mesh into clean glTF 2.0 Y-up meters .glb with embedded PNG texture."""
    pos_ue = mesh_data["positions_ue"]
    norm_ue = mesh_data["normals_ue"]
    uvs = mesh_data["uvs"]
    indices = mesh_data["indices"]

    # UE5 Left-handed (X_forward, Y_right, Z_up) -> glTF Right-handed (X_right, Y_up, Z_forward):
    # (x_gl, y_gl, z_gl) = (y_ue, z_ue, x_ue)  -- Wait: let's check character facing!
    # In UE5 standard skeletal meshes, character faces +Y (or +X). Mapping:
    # x_gl = -x_ue, y_gl = z_ue, z_gl = y_ue preserves right-handedness when swapping handedness with triangle flip!
    # Let's map: x_gl = x_ue, y_gl = z_ue, z_gl = -y_ue (pure 90deg rotation around X, handedness preserved; UE +Y face -> -Z, so rotate 180 -> +Z!)
    # Better: x_gl = -x_ue, y_gl = z_ue, z_gl = y_ue -> UE +Y (front of FBX-imported chars) maps straight to glTF +Z (facing camera!)
    pos = np.stack([-pos_ue[:, 0], pos_ue[:, 2], pos_ue[:, 1]], axis=1).astype(np.float32)

    # Center horizontally (X, Z) and place feet at Y = 0, normalize height to target_height!
    vmin = pos.min(axis=0)
    vmax = pos.max(axis=0)
    height = float(vmax[1] - vmin[1])
    scale = (target_height / height) if height > 1e-4 else 0.01
    cx = float((vmin[0] + vmax[0]) * 0.5)
    cz = float((vmin[2] + vmax[2]) * 0.5)
    pos[:, 0] = (pos[:, 0] - cx) * scale
    pos[:, 1] = (pos[:, 1] - float(vmin[1])) * scale
    pos[:, 2] = (pos[:, 2] - cz) * scale

    if abs(rotate_y_deg) > 1e-3:
        rad = math.radians(rotate_y_deg)
        c, s = math.cos(rad), math.sin(rad)
        nx = pos[:, 0] * c + pos[:, 2] * s
        nz = -pos[:, 0] * s + pos[:, 2] * c
        pos[:, 0], pos[:, 2] = nx, nz

    # Fix triangle winding for reflection (-x_ue, z_ue, y_ue has det = +1? Wait:
    # det([[-1,0,0],[0,0,1],[0,1,0]]) = (-1)*(0 - 1) = +1! Handedness is preserved!
    # Still flip winding if UE left-handed -> glTF right-handed needs swap (i1, i2) -> doubleSided=True guarantees visible either way.
    idx_tris = indices.reshape(-1, 3)[:, [0, 2, 1]].reshape(-1).astype(np.uint32)

    if norm_ue is not None:
        norms = np.stack([-norm_ue[:, 0], norm_ue[:, 2], norm_ue[:, 1]], axis=1).astype(np.float32)
        if abs(rotate_y_deg) > 1e-3:
            rad = math.radians(rotate_y_deg)
            c, s = math.cos(rad), math.sin(rad)
            nx = norms[:, 0] * c + norms[:, 2] * s
            nz = -norms[:, 0] * s + norms[:, 2] * c
            norms[:, 0], norms[:, 2] = nx, nz
        lens = np.linalg.norm(norms, axis=1, keepdims=True)
        norms = norms / np.where(lens < 1e-5, 1.0, lens)
    else:
        norms = np.zeros_like(pos)
        norms[:, 1] = 1.0

    # Build binary buffer
    bin_parts: list[bytes] = []
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []

    def add_view(raw: bytes, target: int | None = None) -> int:
        off = sum(len(x) for x in bin_parts)
        padded = _pad4(raw)
        bin_parts.append(padded)
        bv: dict[str, Any] = {"buffer": 0, "byteOffset": off, "byteLength": len(raw)}
        if target is not None:
            bv["target"] = target
        buffer_views.append(bv)
        return len(buffer_views) - 1

    # 0: Indices
    bv_idx = add_view(idx_tris.tobytes(), 34963)
    acc_idx = len(accessors)
    accessors.append({
        "bufferView": bv_idx, "componentType": 5125, "count": int(len(idx_tris)),
        "type": "SCALAR", "min": [int(idx_tris.min())], "max": [int(idx_tris.max())],
    })

    # 1: Positions
    bv_pos = add_view(pos.tobytes(), 34962)
    acc_pos = len(accessors)
    accessors.append({
        "bufferView": bv_pos, "componentType": 5126, "count": int(len(pos)),
        "type": "VEC3", "min": pos.min(axis=0).tolist(), "max": pos.max(axis=0).tolist(),
    })

    # 2: Normals
    bv_nrm = add_view(norms.tobytes(), 34962)
    acc_nrm = len(accessors)
    accessors.append({
        "bufferView": bv_nrm, "componentType": 5126, "count": int(len(norms)), "type": "VEC3",
    })

    attrs: dict[str, int] = {"POSITION": acc_pos, "NORMAL": acc_nrm}
    if uvs is not None:
        bv_uv = add_view(uvs.astype(np.float32).tobytes(), 34962)
        acc_uv = len(accessors)
        accessors.append({
            "bufferView": bv_uv, "componentType": 5126, "count": int(len(uvs)), "type": "VEC2",
        })
        attrs["TEXCOORD_0"] = acc_uv

    # Optional embedded PNG BaseColor texture (resized to max 1024x1024 to keep .glb snappy!)
    images_json: list[dict[str, Any]] = []
    textures_json: list[dict[str, Any]] = []
    samplers_json: list[dict[str, Any]] = []
    pbr: dict[str, Any] = {
        "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
        "metallicFactor": 0.08,
        "roughnessFactor": 0.78,
    }
    if base_color_img is not None:
        im = base_color_img.convert("RGBA")
        if max(im.size) > 1024:
            im.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        buf_io = io.BytesIO()
        im.save(buf_io, format="PNG", optimize=True)
        png_bytes = buf_io.getvalue()
        bv_img = add_view(png_bytes)
        images_json.append({"bufferView": bv_img, "mimeType": "image/png"})
        samplers_json.append({"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497})
        textures_json.append({"sampler": 0, "source": 0})
        pbr["baseColorTexture"] = {"index": 0}

    # Add a gentle turntable + idle showcase animation clip so the Workbench Animation Player works seamlessly!
    n_keys = 37
    times = np.linspace(0.0, 6.0, n_keys, dtype=np.float32)
    quats = np.zeros((n_keys, 4), dtype=np.float32)
    for ki, t in enumerate(times):
        ang = (t / 6.0) * math.tau
        quats[ki] = [0.0, math.sin(ang * 0.5), 0.0, math.cos(ang * 0.5)]
    bv_t = add_view(times.tobytes())
    acc_t = len(accessors)
    accessors.append({
        "bufferView": bv_t, "componentType": 5126, "count": n_keys,
        "type": "SCALAR", "min": [0.0], "max": [6.0],
    })
    bv_q = add_view(quats.tobytes())
    acc_q = len(accessors)
    accessors.append({
        "bufferView": bv_q, "componentType": 5126, "count": n_keys, "type": "VEC4",
    })

    # Subtle breathing/hover clip (Static_Pose_Idle)
    t2 = np.array([0.0, 1.2, 2.4], dtype=np.float32)
    tr2 = np.array([[0.0, 0.0, 0.0], [0.0, 0.03, 0.0], [0.0, 0.0, 0.0]], dtype=np.float32)
    bv_t2 = add_view(t2.tobytes())
    acc_t2 = len(accessors)
    accessors.append({
        "bufferView": bv_t2, "componentType": 5126, "count": 3,
        "type": "SCALAR", "min": [0.0], "max": [2.4],
    })
    bv_tr2 = add_view(tr2.tobytes())
    acc_tr2 = len(accessors)
    accessors.append({
        "bufferView": bv_tr2, "componentType": 5126, "count": 3, "type": "VEC3",
    })

    bin_blob = b"".join(bin_parts)
    gltf: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "GameAnatomy-Studio UE5.4 Exporter"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mesh_name, "mesh": 0}],
        "meshes": [{
            "name": mesh_name,
            "primitives": [{"attributes": attrs, "indices": acc_idx, "material": 0, "mode": 4}],
        }],
        "materials": [{
            "name": f"Mat_{mesh_name}",
            "pbrMetallicRoughness": pbr,
            "doubleSided": True,
        }],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "animations": [
            {
                "name": "Idle_Showcase",
                "samplers": [{"input": acc_t2, "interpolation": "LINEAR", "output": acc_tr2}],
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
            },
            {
                "name": "Turntable_360",
                "samplers": [{"input": acc_t, "interpolation": "LINEAR", "output": acc_q}],
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "rotation"}}],
            },
        ],
    }
    if images_json:
        gltf["images"] = images_json
        gltf["textures"] = textures_json
        gltf["samplers"] = samplers_json

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    with out_glb.open("wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)

    return {
        "verts": int(len(pos)),
        "tris": int(len(idx_tris) // 3),
        "has_texture": base_color_img is not None,
        "size_bytes": out_glb.stat().st_size,
    }


# ---------------------------------------------------------------------------
# 3. UE 5.4 ABEU (RAD Bink Audio) -> OGG Batch Converter
# ---------------------------------------------------------------------------
def convert_abeu_to_ogg(uexp_path: Path, out_ogg: Path, vgmstream_exe: Path, scratch_dir: Path) -> float | None:
    ubulk_path = uexp_path.with_suffix(".ubulk")
    if not uexp_path.exists() or not ubulk_path.exists():
        return None
    uexp = uexp_path.read_bytes()
    pos = uexp.find(b"ABEU")
    if pos == -1:
        return None
    sr, samples = struct.unpack_from("<II", uexp, pos + 8)
    dur = round(samples / max(sr, 1), 1)
    hdr = uexp[pos:pos + 28]
    scratch_dir.mkdir(parents=True, exist_ok=True)
    tmp_ueba = scratch_dir / (out_ogg.stem + ".ueba")
    tmp_wav = scratch_dir / (out_ogg.stem + ".wav")
    tmp_ueba.write_bytes(hdr + ubulk_path.read_bytes())
    r1 = subprocess.run([str(vgmstream_exe), "-o", str(tmp_wav), str(tmp_ueba)], capture_output=True)
    if r1.returncode != 0 or not tmp_wav.exists():
        return None
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    r2 = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_wav), "-c:a", "libvorbis", "-q:a", "5", str(out_ogg)],
        capture_output=True,
    )
    tmp_ueba.unlink(missing_ok=True)
    tmp_wav.unlink(missing_ok=True)
    if r2.returncode == 0 and out_ogg.exists():
        return dur
    return None


# ---------------------------------------------------------------------------
# 4. Main Orchestration
# ---------------------------------------------------------------------------
MODEL_SPEC = [
    ("player_wizard_female", "SK_PlayerWizard_Female_V3.uexp", "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Female/Material/Textures/v3/T_PlayerWizard_Female_V3_Cloth.uasset", 1.85),
    ("player_wizard_male", "SK_PlayerWizard_Male_V3.uexp", "Zeus/Content/Zeus/Characters/PlayerCharacters/PlayerWizard/_Male/Material/Textures/Waz_Tex_v2/T_PlayerWizard_Male_V3_Cloth.uasset", 1.90),
    ("boss_hieronymus", "SK_HieronymusBoss.uexp", "Zeus/Content/Zeus/Characters/NPC/Hieronimous/Material/T_Hieronymus.uasset", 2.40),
    ("boss_bahador", "SK_BahadorAkram.uexp", "Zeus/Content/Zeus/Characters/Enemies/Bahador/Material/BahadorAkram_Base_color.uasset", 2.85),
    ("boss_forest_guardian", "SK_ForestGuardian.uexp", "Zeus/Content/Zeus/Characters/Enemies/ForestGuardian/Materials/T_Forest_Guardian.uasset", 2.50),
    ("boss_jabaara", "Sk_Jabaara.uexp", "Zeus/Content/Zeus/Characters/Enemies/Jabaara/Materials/T_Jabara.uasset", 2.45),
    ("boss_king", "SK_King.uexp", "Zeus/Content/Zeus/Characters/Enemies/KingQueen/King/Material/T_King.uasset", 2.45),
    ("boss_queen", "SK_Queen.uexp", "Zeus/Content/Zeus/Characters/Enemies/KingQueen/Queen/Material/T_Queen.uasset", 2.15),
    ("elemental_fire_zeal", "SK_Zeal.uexp", "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/FireSpirit/Material/T_Zeal.uasset", 2.10),
    ("elemental_water_freiya", "SK_Freiya.uexp", "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/WaterSpirit/Material/T_Freiya.uasset", 2.05),
    ("elemental_earth_atlas", "SK_Atlas.uexp", "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/EarthSpirit/Material/T_Atlas.uasset", 2.25),
    ("elemental_wind_shuu", "SK_Shuu.uexp", "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/AirSpirit/Material/T_Shuu.uasset", 2.05),
    ("elemental_lightning_suman", "SK_Suman.uexp", "Zeus/Content/Zeus/Characters/Enemies/ElementalSpirits/LightningSpirit/Material/T_Suman.uasset", 2.10),
    ("miniboss_faspear", "SK_Faspear.uexp", "Zeus/Content/Zeus/Characters/Enemies/Faspear/MiniBoss/Material/T_Faspear_MiniBoss.uasset", 2.20),
    ("miniboss_sand_mage", "SK_SandMage.uexp", "Zeus/Content/Zeus/Characters/Enemies/SandMage/Material/T_SandMage.uasset", 2.05),
    ("miniboss_mace_head", "SK_MaceHead.uexp", "Zeus/Content/Zeus/Characters/Enemies/MaceHead/Material/Chaos-Giant.uasset", 2.35),
    ("prop_arcana_card", "SK_ArcanaCard.uexp", "Zeus/Content/Zeus/Arcana/Common/ArcanaCard/Material/T_ArcanaCard.uasset", 1.25),
]

MUSIC_SPEC = [
    ("01_main_menu_ftue.ogg", "Zeus/Content/Zeus/Music/Loadings/MainMenu/Assets/MainMenu_FTUE_Layer2.uexp"),
    ("02_hub_floating_lands.ogg", "Zeus/Content/Zeus/Music/HubMusic/HubV2/Assets/Hub_V2.uexp"),
    ("03_hub_plaza.ogg", "Zeus/Content/Zeus/Music/HubMusic/HubV2/Assets/Plaza_V1.uexp"),
    ("04_forest_explore_99bpm.ogg", "Zeus/Content/Zeus/Music/Jungle_V4/Forest_V13_Main_99BPM.uexp"),
    ("05_forest_combat_135bpm.ogg", "Zeus/Content/Zeus/Music/Jungle_V4/Forest_V14_High_135BPM.uexp"),
    ("06_boss_forest_guardian_150bpm.ogg", "Zeus/Content/Zeus/Music/SpecialRooms/ForestGuardian/Assets/ForestGuardian_MainLoop_150BPM.uexp"),
    ("07_boss_bahador_p1.ogg", "Zeus/Content/Zeus/Music/Bosses/Bahador/V2/Bahadur_V2_FirstPhase_MainLoop.uexp"),
    ("08_boss_bahador_p2_138bpm.ogg", "Zeus/Content/Zeus/Music/Bosses/Bahador/Bahadur_V1_SecondPhase_MainLoop_138BPM.uexp"),
    ("09_boss_bahador_p3_146bpm.ogg", "Zeus/Content/Zeus/Music/Bosses/Bahador/V2/Bahadur_V2_ThirdPhase_MainLoop.uexp"),
    ("10_desert_explore_95bpm.ogg", "Zeus/Content/Zeus/Music/NU/Desert/Assets/PT3/NewDesert_PT3_Normal_95BPM.uexp"),
    ("11_boss_jabaara.ogg", "Zeus/Content/Zeus/Music/Bosses/Jabara/Assets/Jabara_MainLoop.uexp"),
    ("12_castle_combat_153bpm.ogg", "Zeus/Content/Zeus/Music/Castle/Assets/Castle_Level1_Medium_153BPM.uexp"),
    ("13_boss_king_182bpm.ogg", "Zeus/Content/Zeus/Music/Bosses/KingAndQueen/Assets/King_and_Queen_King_MainLoop_182Bpm.uexp"),
    ("14_boss_queen_182bpm.ogg", "Zeus/Content/Zeus/Music/Bosses/KingAndQueen/Assets/King_and_Queen_Queen_MainLoop_182BPM.uexp"),
    ("15_elemental_fire_164bpm.ogg", "Zeus/Content/Zeus/Music/NU/Elementals/Fire/Assets/FireElemental_MainLoop_164_6_8.uexp"),
    ("16_elemental_water.ogg", "Zeus/Content/Zeus/Music/NU/Elementals/Water/Assets/Elemental_Water_V1_MainLoop.uexp"),
    ("17_elemental_earth_162bpm.ogg", "Zeus/Content/Zeus/Music/NU/Elementals/Atlas/Assets/AtlasElemental_MainLoop_162BPM.uexp"),
    ("18_elemental_wind.ogg", "Zeus/Content/Zeus/Music/NU/Elementals/Wind/Assets/Wind_Elemental_MainLoop.uexp"),
    ("19_elemental_lightning_169bpm.ogg", "Zeus/Content/Zeus/Music/NU/Elementals/Lightning/Assets/ElectricElemental_MainLoop_169BPM_3on4.uexp"),
    ("20_shop_sanctuary.ogg", "Zeus/Content/Zeus/Music/SpecialRooms/ShopRoom/Assets/Shop_room_variations1.uexp"),
    ("21_serjik_tournament.ogg", "Zeus/Content/Zeus/Music/SpecialRooms/SerjikTournament/Assets/Tournament_MainLoop2.uexp"),
    ("22_final_boss_hieronymus_p1.ogg", "Zeus/Content/Zeus/Music/Xaosia/Rev2/LastBossFight_Sketch2_mainLoop.uexp"),
    ("23_final_boss_hieronymus_p2.ogg", "Zeus/Content/Zeus/Music/Xaosia/Rev2/FinalBoss_2ndphase_MainLoop.uexp"),
    ("24_ending_redemption.ogg", "Zeus/Content/Zeus/Music/Xaosia/EndGame/EndGame__Hiero_post_defeat_scene.uexp"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract UE 5.4 Wizard of Legend 2 media & dialogues into GameAnatomy export.")
    ap.add_argument("--unpacked", required=True, help="Unpacked Zeus Pak root directory")
    ap.add_argument("--game-dir", required=True, help="Read-only Wizard of Legend 2 install directory (for Movies/*.mp4)")
    ap.add_argument("--decoded-dir", required=True, help="Directory containing decoded dialogs_zh_hans_full.json and locres_zh_hans.json")
    ap.add_argument("--export-dir", required=True, help="Target external GameAnatomy export directory")
    ap.add_argument("--vgmstream", required=True, help="Path to vgmstream-cli.exe")
    ap.add_argument("--scratch", required=True, help="Scratch directory for temporary WAV/UEBA conversion")
    args = ap.parse_args()

    unp = Path(args.unpacked)
    game_dir = Path(args.game_dir)
    dec_dir = Path(args.decoded_dir)
    exp = Path(args.export_dir)
    vgm = Path(args.vgmstream)
    scratch = Path(args.scratch)

    media = exp / "media"
    for sub in ("portraits", "icons", "ui", "clips", "audio", "models_3d"):
        (media / sub).mkdir(parents=True, exist_ok=True)
    manifest_out: dict[str, Any] = {"portraits": [], "icons": [], "ui": [], "clips": [], "audio": [], "models_3d": [], "dialogue_chunks": []}

    # A) Portraits: Rashomon PNG/JPG medallions
    av_dir = unp / "Zeus/Content/Rashomon/avatars"
    if av_dir.exists():
        for p in sorted(av_dir.iterdir()):
            if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
                out_p = media / "portraits" / (p.stem + ".png")
                im = Image.open(p).convert("RGBA")
                im.save(out_p, format="PNG")
                manifest_out["portraits"].append({"id": p.stem, "file": f"media/portraits/{out_p.name}", "size": list(im.size)})
    print(f"[A] Exported {len(manifest_out['portraits'])} Rashomon portraits.")

    # B) Boss HealthBar & Player Avatar HUD icons -> media/ui/
    hb_dir = unp / "Zeus/Content/Zeus/UI/HealthBars"
    if hb_dir.exists():
        for u in sorted(hb_dir.glob("*.uasset")):
            if any(k in u.stem for k in ("Icon", "Avatar", "Boss_Hp", "Boss_Hud")):
                im = decode_ue5_texture2d(u)
                if im:
                    out_p = media / "ui" / f"{u.stem}.png"
                    im.save(out_p, format="PNG")
                    manifest_out["ui"].append({"id": u.stem, "file": f"media/ui/{out_p.name}", "size": list(im.size)})

    # General UI/Icons & DrSongShop & Relic icons -> media/ui/ & media/icons/
    ui_icon_dir = unp / "Zeus/Content/Zeus/UI/Icons"
    if ui_icon_dir.exists():
        for u in sorted(ui_icon_dir.glob("*.uasset")):
            im = decode_ue5_texture2d(u)
            if im:
                out_p = media / "ui" / f"{u.stem}.png"
                im.save(out_p, format="PNG")
                manifest_out["ui"].append({"id": u.stem, "file": f"media/ui/{out_p.name}", "size": list(im.size)})
    print(f"[B] Exported {len(manifest_out['ui'])} UI/HUD/Boss HealthBar icons.")

    # C) Arcana Icons (NewStyle + standard T_* icons) -> media/icons/
    arc_dirs = [
        unp / "Zeus/Content/Zeus/Arcana/Common/ArcanaArt/NewStyle",
        unp / "Zeus/Content/Zeus/UI/DrSongShop/Resources",
    ]
    seen_icons = set()
    for d in arc_dirs:
        if not d.exists():
            continue
        for u in sorted(d.rglob("*.uasset")):
            if u.stem in seen_icons:
                continue
            im = decode_ue5_texture2d(u)
            if im and min(im.size) >= 48:
                seen_icons.add(u.stem)
                out_p = media / "icons" / f"{u.stem}.png"
                im.save(out_p, format="PNG")
                manifest_out["icons"].append({"id": u.stem, "file": f"media/icons/{out_p.name}", "size": list(im.size)})
    # Also scan individual Arcana folders for T_* icons (non-VFX) up to 90 total icons
    for u in sorted((unp / "Zeus/Content/Zeus/Arcana").rglob("T_*.uasset")):
        if len(manifest_out["icons"]) >= 110:
            break
        if u.stem in seen_icons or any(bad in str(u) for bad in ("VFX", "FX_", "Mask", "Noise", "Trail", "Smoke", "Ribbon", "Glow")):
            continue
        im = decode_ue5_texture2d(u)
        if im and im.size[0] == im.size[1] and 64 <= im.size[0] <= 512:
            seen_icons.add(u.stem)
            out_p = media / "icons" / f"{u.stem}.png"
            im.save(out_p, format="PNG")
            manifest_out["icons"].append({"id": u.stem, "file": f"media/icons/{out_p.name}", "size": list(im.size)})
    print(f"[C] Exported {len(manifest_out['icons'])} Arcana & Relic icons.")

    # D) 5 Real Elemental Arcana Demo Videos (.mp4) -> media/clips/
    movies_dir = game_dir / "Zeus/Content/Movies"
    if movies_dir.exists():
        for mp4 in sorted(movies_dir.glob("Starting*Arcana.mp4")):
            dst = media / "clips" / mp4.name
            shutil.copy2(mp4, dst)
            manifest_out["clips"].append({"id": mp4.stem, "file": f"media/clips/{dst.name}", "size_bytes": dst.stat().st_size})
    print(f"[D] Mounted {len(manifest_out['clips'])} real playable Arcana demo .mp4 videos.")

    # E) 24 Original Adaptive BGM Tracks -> media/audio/*.ogg
    for out_name, rel_uexp in MUSIC_SPEC:
        src = unp / rel_uexp
        dst = media / "audio" / out_name
        dur = convert_abeu_to_ogg(src, dst, vgm, scratch / "audio_tmp")
        if dur is not None:
            manifest_out["audio"].append({"id": Path(out_name).stem, "file": f"media/audio/{out_name}", "duration_sec": dur})
        else:
            print(f"  [WARN] Audio failed: {out_name} ({src})")
    print(f"[E] Exported {len(manifest_out['audio'])} playable .ogg BGM tracks.")

    # F) 17 Textured 3D .glb Models -> media/models_3d/
    for mid, sk_name, tex_rel, target_h in MODEL_SPEC:
        hits = [p for p in unp.rglob(sk_name) if "Smoothed" not in p.name and "OLD" not in str(p)]
        if not hits:
            print(f"  [WARN] Mesh not found: {sk_name}")
            continue
        mesh_data = parse_ue54_skeletal_lod0(hits[0])
        if not mesh_data:
            print(f"  [WARN] Failed to parse mesh: {sk_name}")
            continue
        tex_img = None
        tex_path = unp / tex_rel
        if tex_path.exists():
            tex_img = decode_ue5_texture2d(tex_path)
            if tex_img is None:
                print(f"  [WARN] Texture decode returned None for {tex_path.name}")
        else:
            print(f"  [WARN] Texture path missing: {tex_rel}")
        out_glb = media / "models_3d" / f"{mid}.glb"
        stats = write_textured_glb(out_glb, mesh_data, tex_img, target_height=target_h, mesh_name=mid)
        manifest_out["models_3d"].append({"id": mid, "file": f"media/models_3d/{mid}.glb", **stats})
    print(f"[F] Exported {len(manifest_out['models_3d'])} textured 3D .glb models.")

    # G) Official Simplified Chinese + English Rashomon Dialogue Chunks -> designer_data/dialogue_chunks/
    dialogs_path = dec_dir / "dialogs_zh_hans_full.json"
    loc_zh = json.loads((dec_dir / "locres_zh_hans.json").read_text(encoding="utf-8"))
    actor_map = loc_zh.get("ActorNames", {})
    extra_actor_zh = {
        "Wizard": "试炼法师", "Wizard01": "试炼法师甲", "Wizard02": "试炼法师乙", "Wizard03": "试炼法师丙",
        "Hieronymus": "哲罗姆（试炼大师）", "Serjik": "赛吉克（奥术导师）", "Moulin": "穆林夫人（遗物学者）",
        "Aletheia": "阿莱西亚（契约文员）", "Nazradin": "纳兹拉丁（试炼监管者）", "DrSong": "宋医生（奥术研究员）",
        "Esme": "艾丝梅（奥术画家）", "Nox": "不幸者诺克斯", "RelicShop": "工匠哈瑟", "ArcanaShop": "鉴赏家法伦",
        "ArcanaTrader": "阿祖尔", "RelicTrader": "维里迪斯王子", "Bahadur": "巴哈杜尔", "Jabara": "贾巴拉",
        "Jabaraah": "贾巴拉", "King": "国王", "Queen": "女王", "FireElemental": "烈焰女皇皮拉",
        "WaterElemental": "冰霜女王安娜希塔", "EarthElemental": "大地领主特鲁斯", "WindElemental": "风之主宰弗洛",
        "LightningElemental": "雷霆王者沃尔特兰", "Taffy": "塔菲皮纳塔", "TalkingMirror": "魔镜阿塔吉",
        "Broomio": "布鲁姆奥", "Dustopious": "达斯托皮乌斯", "Blackboard": "黑板", "Crow": "渡鸦",
        "KoutoolViolet": "紫袍学徒", "KoutoolBlue": "蓝袍学徒", "KoutoolGreen": "绿袍学徒", "KoutoolRed": "红袍学徒",
    }

    if dialogs_path.exists():
        rows = json.loads(dialogs_path.read_text(encoding="utf-8"))
        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            t = r.get("title", "")
            tl = t.lower()
            act = r.get("actor", "Unknown")
            spk = extra_actor_zh.get(act) or actor_map.get(act) or act
            zh = r.get("zh", "").strip()
            en = r.get("en", "").strip()
            if not zh:
                continue
            # Clean title for designer view (no raw internal brackets)
            scene_clean = t.replace("[Final]", "").replace("[Active]", "").replace("[Level]", "").strip()
            if any(k in tl for k in ("boss", "bahad", "jabar", "king", "queen", "hiero", "elemental", "final", "endgame", "victory", "intro", "ftue")):
                cat = "01_main_story_and_bosses"
                is_chatter = False
            elif "player death" in tl or "die" in tl or "losing" in tl:
                cat = "02_hub_death_reactive"
                is_chatter = True
            elif "shop" in tl or "relic" in tl or "dr song" in tl or "esme" in tl or "nox" in tl:
                cat = "03_traders_and_relics"
                is_chatter = True
            elif "arcana" in tl or "enhancement" in tl or "owned" in tl:
                cat = "04_arcana_and_build_barks"
                is_chatter = True
            elif "bet" in tl or "contract" in tl or "tournament" in tl or "duel" in tl or "wizard" in tl:
                cat = "05_trials_bets_and_rivals"
                is_chatter = False
            else:
                cat = "06_floating_lands_chatter"
                is_chatter = True
            buckets[cat].append({
                "speaker": spk,
                "scene": scene_clean,
                "is_town_chatter": is_chatter,
                "text": zh,
            })

        chunk_titles = {
            "01_main_story_and_bosses": ("主线试炼、首领交锋与混沌终局", "main_story"),
            "02_hub_death_reactive": ("浮空岛阵亡回城响应式对话", "hub_reactive"),
            "03_traders_and_relics": ("营地与地牢商人、遗物与诅咒交易", "traders_relics"),
            "04_arcana_and_build_barks": ("奥术构筑、强化变体与套装点评", "build_barks"),
            "05_trials_bets_and_rivals": ("试炼赌注、契约任务与竞争法师", "trials_events"),
            "06_floating_lands_chatter": ("浮空岛众生相与伙伴日常闲聊", "hub_chatter"),
        }
        chunks_dir = exp / "designer_data/dialogue_chunks"
        chunks_dir.mkdir(parents=True, exist_ok=True)
        for cid in sorted(buckets.keys()):
            items = buckets[cid]
            fp = chunks_dir / f"{cid}.json"
            fp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
            title, cat_tag = chunk_titles[cid]
            manifest_out["dialogue_chunks"].append({
                "id": cid, "title": title, "category": cat_tag,
                "file": f"designer_data/dialogue_chunks/{cid}.json",
                "line_count": len(items),
            })
        print(f"[G] Exported {sum(len(v) for v in buckets.values())} official zh-Hans dialogue lines across {len(buckets)} chunks.")

    (scratch / "extracted_media_manifest.json").write_text(json.dumps(manifest_out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[DONE] Wrote extracted_media_manifest.json")


if __name__ == "__main__":
    main()
