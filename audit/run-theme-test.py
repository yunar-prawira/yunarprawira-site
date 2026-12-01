#!/usr/bin/env python3
"""Jalankan audit/test-theme.py terhadap docs/ tanpa perlu menyalakan server manual.

Menyajikan docs/ di port acak, meneruskan hasil test-theme apa adanya, lalu
mematikan server. Dipakai verify.sh langkah 9 supaya perintah kanonik repo tetap
satu langkah.

Pakai: python3 audit/run-theme-test.py [outdir]
"""
from __future__ import annotations

import functools
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VENV = Path("/home/ubuntu/.hermes/hermes-agent/venv/bin/python3")
ROOT = Path(__file__).resolve().parent.parent
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/draft-shots"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - tanda tangan bawaan
        """Redam log akses: bukan kondisi gagal."""
        return


def main() -> int:
    handler = functools.partial(Quiet, directory=str(ROOT / "docs"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        r = subprocess.run(
            [str(VENV) if VENV.is_file() else sys.executable,
             str(ROOT / "audit" / "test-theme.py"), base, OUT],
            cwd=str(ROOT), text=True)
    finally:
        srv.shutdown()
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
