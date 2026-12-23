#!/usr/bin/env python3
"""Serve this folder and open the slice in a browser."""
from __future__ import annotations

import socket
import os
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
ROOT = os.path.dirname(os.path.abspath(__file__))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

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
