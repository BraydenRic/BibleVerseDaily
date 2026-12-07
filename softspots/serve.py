"""Serve the TikTok copies to the browser for TikTok Studio uploads.

Browser automation (Browser MCP) can't hand files of 5 MB or more to a file
input, so the TikTok Studio page fetches each video from this local server
instead (see softspots/PLAYBOOK.md, "Scheduling TikTok").

    python -m softspots.serve            # serves Downloads/softspots-tiktok on :8765
    python -m softspots.serve <folder>

The page is on tiktok.com, so responses carry Access-Control-Allow-Origin.
Stop it with Ctrl+C when scheduling is done.
"""

from __future__ import annotations

import http.server
import sys
from functools import partial
from pathlib import Path

PORT = 8765


class _CorsHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, *args):  # quiet: one line per file is noise
        pass


def main(argv: list[str]) -> None:
    if argv:
        folder = Path(argv[0])
    else:
        from .cli import TIKTOK_FOLDER_NAME
        from .importer import user_downloads
        folder = user_downloads() / TIKTOK_FOLDER_NAME
    if not folder.is_dir():
        sys.exit(f"no such folder: {folder} (run: python -m softspots tiktok-files)")
    print(f"serving {folder} on http://localhost:{PORT}/")
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), partial(_CorsHandler, directory=str(folder))).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1:])
