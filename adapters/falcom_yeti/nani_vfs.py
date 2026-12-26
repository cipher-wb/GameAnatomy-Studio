"""Portable read-only Falcom NNI/NA archive reader for Yeti-engine games (Ys: The Oath in Felghana, etc.)."""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ArchiveEntry:
    name: str
    logical_name: str
    compressed: bool
    name_hash: int
    data_size: int
    data_offset: int
    archive: str


def decrypt_nni_block(data: bytes) -> bytes:
    buf = bytearray(data)
    ecx = 0x7C53F961
    for i in range(len(buf)):
        ecx = (ecx * 0x3D09) & 0xFFFFFFFF
        buf[i] = (buf[i] - ((ecx >> 16) & 0xFF)) & 0xFF
    return bytes(buf)


def _read_cstr(blob: bytes, off: int) -> str:
    end = blob.find(b"\x00", off)
    if end == -1:
        end = len(blob)
    return blob[off:end].decode("shift_jis", errors="replace")


class FalcomVFS:
    def __init__(self, release_dir: Path | str):
        self.release_dir = Path(release_dir)
        self.archives: dict[str, dict[str, ArchiveEntry]] = {}
        for base in ("data", "data_us", "data_cn"):
            ni = self.release_dir / f"{base}.ni"
            na = self.release_dir / f"{base}.na"
            if ni.exists() and na.exists():
                self.archives[base] = self._load_ni(ni, base)
        if not self.archives:
            raise FileNotFoundError(f"No data.ni/data.na archives found in {self.release_dir}")

    def _load_ni(self, ni_path: Path, base: str) -> dict[str, ArchiveEntry]:
        raw = ni_path.read_bytes()
        magic, count, str_len, _ = struct.unpack_from("<4sIII", raw, 0)
        if magic != b"NNI\x00":
            raise ValueError(f"Bad NNI magic in {ni_path}: {magic!r}")
        ent_end = 16 + count * 16
        ent_dec = decrypt_nni_block(raw[16:ent_end])
        str_dec = decrypt_nni_block(raw[ent_end : ent_end + str_len])

        mapping: dict[str, ArchiveEntry] = {}
        for i in range(count):
            name_hash, size, offset, name_off = struct.unpack_from("<IIII", ent_dec, i * 16)
            name = _read_cstr(str_dec, name_off)
            compressed = name.upper().endswith(".Z")
            logical = name[:-2] if compressed else name
            mapping[logical.upper()] = ArchiveEntry(
                name=name,
                logical_name=logical,
                compressed=compressed,
                name_hash=name_hash,
                data_size=size,
                data_offset=offset,
                archive=base,
            )
        return mapping

    def exists(self, logical_path: str, archive: str = "data") -> bool:
        key = logical_path.replace("/", "\\").upper()
        if key.startswith("DATA\\"):
            key = key[5:]
        return archive in self.archives and key in self.archives[archive]

    def read_file(self, logical_path: str, archive: str = "data") -> bytes:
        key = logical_path.replace("/", "\\").upper()
        if key.startswith("DATA\\"):
            key = key[5:]
        entry = self.archives[archive][key]
        na_path = self.release_dir / f"{archive}.na"
        with na_path.open("rb") as f:
            f.seek(entry.data_offset)
            blob = f.read(entry.data_size)
        if entry.compressed:
            return zlib.decompress(blob[8:])
        return blob

    def list_matching(self, prefix_or_sub: str = "", archive: str = "data") -> list[ArchiveEntry]:
        if archive not in self.archives:
            return []
        q = prefix_or_sub.replace("/", "\\").upper()
        return sorted(
            [e for k, e in self.archives[archive].items() if q in k],
            key=lambda e: e.logical_name,
        )
