#!/usr/bin/env python3
"""Screenshot halaman draft untuk perbandingan visual.

Pakai: python3 audit/shots-draft.py [base_url] [outdir]
Default base_url = http://127.0.0.1:8799 (server lokal docs/.draft)
Fallback: pakai venv Hermes karena playwright hanya ada di sana.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VENV = Path("/home/ubuntu/.hermes/hermes-agent/venv/bin/python")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    if VENV.is_file() and sys.executable != str(VENV):
        os.execv(str(VENV), [str(VENV), str(Path(__file__).resolve()), *sys.argv[1:]])
    sys.exit("gagal: playwright tidak tersedia")

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8799"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/draft-shots")
OUT.mkdir(parents=True, exist_ok=True)

PAGES = [("en", "/"), ("id", "/id/")]
VPS = [("1440", 1440, 1000), ("768", 768, 1000), ("390", 390, 844)]

with sync_playwright() as p:
    b = p.chromium.launch()
    for tag, path in PAGES:
        for name, w, h in VPS:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg.goto(BASE + path, wait_until="networkidle")
            pg.wait_for_timeout(400)
            # reveal untuk konten di bawah lipatan
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(700)
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(300)
            f = OUT / f"draft-{tag}-{name}.png"
            pg.screenshot(path=str(f), full_page=(name != "390"))
            print(f)
            pg.close()
    b.close()
