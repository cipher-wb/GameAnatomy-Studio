"""Zero-dependency offline HTTP server for GameAnatomy-Studio Designer Workbench.

Supports:
  - Single external game export directory (--game <path>)
  - Multi-game exports library directory (--library <path>) with live game switcher
  - Byte-range streaming for local MP4/WebM gameplay clips and OGG/MP3 audio
  - Strict path sandboxing (serves only workbench/app + registered game directories)
  - Optional local clip upload endpoint so designers can drag-drop MP4/GIF/PNG onto a skill card
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent / "app"

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("video/webm", ".webm")
mimetypes.add_type("audio/ogg", ".ogg")
mimetypes.add_type("image/webp", ".webp")


class GameRegistry:
    def __init__(self, game_dirs: list[Path], default_game: str | None = None) -> None:
        self.games: dict[str, tuple[Path, dict]] = {}
        self.default_game = default_game
        for gd in game_dirs:
            mp = gd / "game_manifest.json"
            if mp.exists():
                try:
                    data = json.loads(mp.read_text(encoding="utf-8"))
                    gid = data.get("game_id") or gd.name
                    self.games[gid] = (gd.resolve(), data)
                except Exception as exc:
                    print(f"[WARN] Failed loading {mp}: {exc}")
        if not self.default_game and self.games:
            self.default_game = next(iter(self.games))

    def list_payload(self) -> dict:
        items = []
        for gid, (_, data) in sorted(self.games.items()):
            items.append({
                "game_id": gid,
                "title": data.get("title", gid),
                "original_title": data.get("original_title", ""),
                "genre": data.get("genre", ""),
                "combat_paradigm": data.get("combat_paradigm", "realtime_action"),
                "visual_mode": data.get("visual_mode", "2.5d_hybrid"),
                "cover_image": data.get("cover_image", ""),
                "updated_at": data.get("updated_at", ""),
            })
        return {"default_game": self.default_game, "games": items}

    def resolve_file(self, game_id: str, rel_path: str) -> Path | None:
        entry = self.games.get(game_id)
        if not entry:
            return None
        base = entry[0]
        clean = urllib.parse.unquote(rel_path).lstrip("/\\")
        target = (base / clean).resolve()
        try:
            target.relative_to(base)
        except ValueError:
            return None
        return target


def make_handler(registry: GameRegistry):
    class WorkbenchHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            # Keep console tidy except errors
            if args and str(args[1]).startswith(("4", "5")):
                super().log_message(fmt, *args)

        def _send_json(self, payload: dict, status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_file(self, path: Path, head_only: bool = False) -> None:
            if not path.exists() or not path.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return
            ctype, _ = mimetypes.guess_type(str(path))
            if not ctype:
                ctype = "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/json", "application/javascript"):
                ctype += "; charset=utf-8"

            fsize = path.stat().st_size
            range_hdr = self.headers.get("Range")
            if not head_only and range_hdr and range_hdr.startswith("bytes="):
                m = re.match(r"bytes=(\d*)-(\d*)", range_hdr)
                if m:
                    start = int(m.group(1)) if m.group(1) else 0
                    end = int(m.group(2)) if m.group(2) else fsize - 1
                    end = min(end, fsize - 1)
                    if start > end or start >= fsize:
                        self.send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                        return
                    length = end - start + 1
                    self.send_response(HTTPStatus.PARTIAL_CONTENT)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{fsize}")
                    self.send_header("Content-Length", str(length))
                    self.end_headers()
                    with path.open("rb") as fh:
                        fh.seek(start)
                        remaining = length
                        while remaining > 0:
                            chunk = fh.read(min(65536, remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                    return

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fsize))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if head_only:
                return
            with path.open("rb") as fh:
                while True:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    self.wfile.write(chunk)

        def do_HEAD(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            if path.startswith("/api/game/"):
                parts = [p for p in path.split("/") if p]
                if len(parts) >= 4 and parts[3] == "asset":
                    gid = urllib.parse.unquote(parts[2])
                    rel = urllib.parse.unquote("/".join(parts[4:]))
                    gdir = registry.game_dir(gid)
                    if gdir:
                        target = (gdir / rel).resolve()
                        if str(target).startswith(str(gdir.resolve())) and target.is_file():
                            self._send_file(target, head_only=True)
                            return
                self.send_error(HTTPStatus.NOT_FOUND, "Not found")
                return
            rel = path.lstrip("/") or "index.html"
            target = (APP_DIR / rel).resolve()
            if str(target).startswith(str(APP_DIR.resolve())) and target.is_file():
                self._send_file(target, head_only=True)
                return
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")

        def do_GET(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path

            if path == "/api/games":
                self._send_json(registry.list_payload())
                return

            if path.startswith("/api/game/"):
                rest = path[len("/api/game/"):]
                parts = rest.split("/", 1)
                if len(parts) < 2:
                    self.send_error(HTTPStatus.BAD_REQUEST)
                    return
                gid, rel = parts[0], parts[1]
                # Block direct vault access through /api/game/ unless explicit /api/vault/
                if rel.lstrip("/\\").startswith("_ai_engineering_vault"):
                    self.send_error(HTTPStatus.FORBIDDEN, "Use /api/vault/ when engineering mode is enabled")
                    return
                fp = registry.resolve_file(gid, rel)
                if not fp:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                self._send_file(fp)
                return

            if path.startswith("/api/vault/"):
                rest = path[len("/api/vault/"):]
                parts = rest.split("/", 1)
                if len(parts) < 2:
                    self.send_error(HTTPStatus.BAD_REQUEST)
                    return
                gid, rel = parts[0], parts[1]
                fp = registry.resolve_file(gid, "_ai_engineering_vault/" + rel.lstrip("/\\"))
                if not fp:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                self._send_file(fp)
                return

            # Static workbench frontend
            rel_app = "index.html" if path in ("/", "") else path.lstrip("/")
            fp = (APP_DIR / urllib.parse.unquote(rel_app)).resolve()
            try:
                fp.relative_to(APP_DIR.resolve())
            except ValueError:
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            self._send_file(fp)

        def do_POST(self) -> None:
            # Allow designer drag-drop binding of local MP4/WebM/GIF/PNG clips directly into media/clips/
            parsed = urllib.parse.urlsplit(self.path)
            m = re.match(r"^/api/upload-clip/([^/]+)/([A-Za-z0-9_.\-]+)$", parsed.path)
            if not m:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            gid, filename = m.group(1), m.group(2)
            ext = Path(filename).suffix.lower()
            if ext not in (".mp4", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".webp"):
                self.send_error(HTTPStatus.BAD_REQUEST, "Unsupported clip format")
                return
            entry = registry.games.get(gid)
            if not entry:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 150 * 1024 * 1024:
                self.send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            dest_dir = entry[0] / "media" / "clips"
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / filename
            data = self.rfile.read(length)
            dest.write_bytes(data)
            self._send_json({"ok": True, "url": f"media/clips/{filename}", "size": len(data)})

    return WorkbenchHandler


def pick_port(preferred: int) -> int:
    for p in range(preferred, preferred + 40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def discover_games(game: str | None, library: str | None) -> list[Path]:
    found: list[Path] = []
    if game:
        found.append(Path(game).resolve())
    if library:
        lib = Path(library).resolve()
        if (lib / "game_manifest.json").exists():
            found.append(lib)
        elif lib.exists():
            for child in sorted(lib.iterdir()):
                if child.is_dir() and (child / "game_manifest.json").exists():
                    found.append(child.resolve())
    return found


def main() -> None:
    ap = argparse.ArgumentParser(description="Launch GameAnatomy-Studio Offline Designer Workbench")
    ap.add_argument("--game", help="Path to a single exported game folder")
    ap.add_argument("--library", help="Path to a parent folder containing multiple exported game folders")
    ap.add_argument("--default-game", help="Default game_id to open when using --library")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="Open browser automatically")
    args = ap.parse_args()

    game_dirs = discover_games(args.game, args.library)
    if not game_dirs:
        print("[WARN] No exported games found yet. Pass --game <dir> or --library <exports_dir>.")
    registry = GameRegistry(game_dirs, args.default_game)

    port = pick_port(args.port)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(registry))
    url = f"http://127.0.0.1:{port}/"
    print(f"[GameAnatomy-Studio] Workbench listening at {url} ({len(registry.games)} game(s) mounted)", flush=True)
    for gid, (gdir, _) in registry.games.items():
        print(f"  - mounted game '{gid}' <- {gdir}", flush=True)
    if args.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[GameAnatomy-Studio] Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
