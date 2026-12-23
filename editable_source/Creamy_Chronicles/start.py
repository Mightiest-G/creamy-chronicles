#!/usr/bin/env python3
"""Serve this folder and open the slice in a browser."""
from __future__ import annotations

import json
import secrets
import socket
import os
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
ROOT = os.path.dirname(os.path.abspath(__file__))
# 18+ content lives OUTSIDE the served folder. It is only sent through /adult/<file>.glb with the
# per-run token that /adult/unlock hands out after the in-game 18+ confirmation. Set CC_ADULT=0 to disable it.
ADULT_DIR = os.path.join(os.path.dirname(ROOT), "Creamy_Chronicles_private", "adult")
ADULT_FILES = {
    "/adult/char_valerie_nude.glb": "char_valerie_nude.glb",
    "/adult/char_bianca_nude.glb": "char_bianca_nude.glb",  # B22 live, Dec 1 2026 — do not replace pending VM + Gabriel OK
    "/adult/char_bianca_nude_b23.glb": "char_bianca_nude_b23.glb",  # B23 polish test route only
    "/adult/char_bianca_nude_b24.glb": "char_bianca_nude_b24.glb",  # B24 polish test route only
    "/adult/char_maya_nude_f4a.glb": "char_maya_nude_f4a.glb",  # F4b test route only — do not use as a live install
    "/adult/char_maya_nude_f3y.glb": "char_maya_nude_f3y.glb",  # F4b test route only
    "/adult/char_maya_nude_m12.glb": "char_maya_nude_m12.glb",  # F4b snapshot kept; ?maya=m12 now loads the F4d walking copy below
    "/adult/char_maya_nude_m12_f4d.glb": "char_maya_nude_m12_f4d.glb",  # F4d walking M12 ref (local-quat rifle clips); old m12 GLB bytes untouched
    "/adult/char_maya_nude_f4c.glb": "char_maya_nude_f4c.glb",  # F4c textured F4a test route only — do not use as a live install
    "/adult/char_maya_nude_f4d.glb": "char_maya_nude_f4d.glb",  # F4d test route only — do not use as a live install
    "/adult/char_maya_nude_f4e.glb": "char_maya_nude_f4e.glb",  # F4e test route only — do not use as a live install
    "/adult/char_maya_nude_f4f.glb": "char_maya_nude_f4f.glb",  # F4f test route only — do not use as a live install
    "/adult/char_maya_nude_f4g.glb": "char_maya_nude_f4g.glb",  # F4g test route only — do not use as a live install
    "/adult/char_maya_nude_f4h.glb": "char_maya_nude_f4h.glb",  # F4h test route only — do not use as a live install
    "/adult/char_maya_nude_g1.glb": "char_maya_nude_g1.glb",  # G1 test route only — do not use as a live install
    "/adult/char_maya_nude_g2.glb": "char_maya_nude_g2.glb",  # G2 test route only — do not use as a live install
    "/adult/char_maya_nude_g3.glb": "char_maya_nude_g3.glb",  # G3 test route only — do not use as a live install
    "/adult/char_maya_nude_g4.glb": "char_maya_nude_g4.glb",  # G4 test route only — do not use as a live install
    "/adult/char_maya_nude_g5.glb": "char_maya_nude_g5.glb",  # G5 test route only — do not use as a live install
    "/adult/char_maya_nude_g6.glb": "char_maya_nude_g6.glb",  # G6 test route only — do not use as a live install
    "/adult/char_luna_underwear_test.glb": "char_luna_underwear_test.glb",  # Luna pilot test route only (?luna=underwear) — not a live install
    "/adult/char_luna_nude_test.glb": "char_luna_nude_test.glb",  # Luna pilot test route only (?luna=nude) — not a live install
    "/adult/char_maya_nude.glb": "char_maya_nude.glb",  # G6 LIVE install (compressed), Dec 8 2026 — Gabriel OK 6:01 PM
}
ADULT_ON = os.environ.get("CC_ADULT", "1") != "0"
ADULT_TOKEN = secrets.token_urlsafe(24)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def _deny(self, code, msg):
        body = msg.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.split("?")[0] != "/adult/unlock":
            return self._deny(404, "Not found")
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 4096)
            ok = json.loads(self.rfile.read(n) or b"{}").get("confirm18") is True
        except (ValueError, AttributeError):
            ok = False
        if not ADULT_ON:
            return self._deny(403, "Adult content is disabled on this server (CC_ADULT=0).")
        if not ok:
            return self._deny(403, "18+ confirmation required.")
        body = json.dumps({"token": ADULT_TOKEN}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/adult/"):
            name = ADULT_FILES.get(path)
            if not name:
                return self._deny(404, "Not found")
            if not ADULT_ON or not secrets.compare_digest(self.headers.get("X-Adult-Token", ""), ADULT_TOKEN):
                return self._deny(403, "18+ content: enable it in the game settings and confirm you are 18 or older.")
            fp = os.path.join(ADULT_DIR, name)
            if not os.path.isfile(fp):
                return self._deny(404, "Not installed")
            self.send_response(200)
            self.send_header("Content-Type", "model/gltf-binary")
            self.send_header("Content-Length", str(os.path.getsize(fp)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with open(fp, "rb") as f:
                self.copyfile(f, self.wfile)
            return None
        return super().do_GET()

    def do_HEAD(self):
        if self.path.split("?")[0].startswith("/adult/"):
            return self._deny(403, "Forbidden")
        return super().do_HEAD()

    def log_message(self, fmt, *args):
        sys.stderr.write("[serve] " + (fmt % args) + "\n")


def lan_urls():
    urls = []
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        infos = []
    seen = set()
    for info in infos:
        ip = info[4][0]
        if ip.startswith("127.") or ip in seen:
            continue
        seen.add(ip)
        urls.append(f"http://{ip}:{PORT}/index.html")
    return urls


def main():
    os.chdir(ROOT)
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    local = f"http://127.0.0.1:{PORT}/index.html"
    print("Creamy Chronicles")
    print("Serving", ROOT)
    print("This computer:", local)
    for url in lan_urls():
        print("Phone on the same Wi-Fi:", url)
    print("Ctrl+C to stop")
    threading.Timer(0.6, lambda: webbrowser.open(local)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")


if __name__ == "__main__":
    main()
