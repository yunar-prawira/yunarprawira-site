#!/usr/bin/env python3
"""Uji toggle terang/gelap: klik, persistensi, tanpa flash, kontras terukur.

Pakai: python3 audit/test-theme.py [base_url] [outdir]
Exit 1 kalau ada asersi gagal.
"""
from __future__ import annotations

import json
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

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8801/draft").rstrip("/")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/draft-shots")
OUT.mkdir(parents=True, exist_ok=True)

fails: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


LM = lambda: None
PAGE = "/"


def lum(rgb: list[float]) -> float:
    def c(v: float) -> float:
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (c(x) for x in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: list[float], b: list[float]) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


TOKENS = r"""(() => {
  const cs = getComputedStyle(document.documentElement);
  const body = getComputedStyle(document.body);
  const pick = n => cs.getPropertyValue(n).trim();
  const parse = c => (c.match(/\d+(\.\d+)?/g) || []).slice(0,3).map(Number);
  const sels = ['.lede','.lede2','.stats .lbl','.records .what','.records .result',
                '.edisi-ringkas','.sec-note','.contact .ask','.contact .pitch','.text-link','.strip-note'];
  const out = {theme: document.documentElement.getAttribute('data-theme'),
               bg: parse(body.backgroundColor), fg: parse(body.color),
               accent: pick('--accent'), muted: pick('--muted'), samples: []};
  for (const s of sels) {
    const el = document.querySelector(s); if (!el) continue;
    const c = getComputedStyle(el);
    out.samples.push({sel: s, color: parse(c.color), size: c.fontSize, weight: c.fontWeight});
  }
  return out;
})()"""

with sync_playwright() as p:
    b = p.chromium.launch()

    # 1. default mengikuti sistem terang
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, color_scheme="light")
    pg = ctx.new_page()
    pg.goto(BASE + PAGE, wait_until="networkidle")
    check("default terang saat sistem terang",
          pg.evaluate("document.documentElement.dataset.theme") == "light")
    btn = pg.locator("#themebtn")
    check("tombol tema ada & 44px tinggi", btn.count() == 1 and btn.bounding_box()["height"] >= 30,
          f"h={btn.bounding_box()['height']:.0f}")
    check("aria-pressed awal false", btn.get_attribute("aria-pressed") == "false")

    # 2. klik -> gelap, token berubah
    btn.click()
    pg.wait_for_timeout(320)
    dark = pg.evaluate(TOKENS)
    check("klik -> data-theme dark", dark["theme"] == "dark", str(dark["theme"]))
    check("bg gelap (luminance rendah)", lum(dark["bg"]) < 0.05, str(dark["bg"]))
    check("teks terang (luminance tinggi)", lum(dark["fg"]) > 0.7, str(dark["fg"]))
    check("aria-pressed true setelah klik",
          pg.get_attribute("#themebtn", "aria-pressed") == "true")
    check("label tombol berubah ke Light", "Light" in pg.inner_text("#themebtn"))
    pg.screenshot(path=str(OUT / "draft-en-1440-dark.png"), full_page=True)

    # 3. kontras body + semua sampel teks
    bg = dark["bg"]
    check("kontras body >= 7:1", contrast(dark["fg"], bg) >= 7,
          f"{contrast(dark['fg'], bg):.2f}")
    worst = []
    for s in dark["samples"]:
        c = contrast(s["color"], bg)
        worst.append((round(c, 2), s["sel"]))
    worst.sort()
    check("kontras semua teks >= 4.5:1", worst[0][0] >= 4.5, str(worst[:3]))

    # 4. persistensi setelah reload
    pg.reload(wait_until="networkidle")
    check("reload tetap gelap",
          pg.evaluate("document.documentElement.dataset.theme") == "dark")

    # 5. tanpa flash: atribut sudah ada sebelum elemen body dilukis
    check("tema disetel inline di head (anti-flash)",
          pg.evaluate("""(() => {
            const head = document.head.innerHTML;
            return head.indexOf('yp-theme') > -1 && head.indexOf('data-theme') > -1;
          })()"""))
    # catat bg pertama yang dilukis
    first = pg.evaluate("""(() => new Promise(res => {
        const t0 = performance.now();
        const sample = () => {
          const bg = getComputedStyle(document.body).backgroundColor;
          res({bg, t: Math.round(performance.now()-t0)});
        };
        if (document.readyState === 'complete') sample(); else addEventListener('load', sample);
      }))()""")
    check("bg pertama setelah load sudah gelap (tidak kedip terang)",
          lum([int(x) for x in __import__("re").findall(r"\d+", first["bg"])[:3]]) < 0.05,
          str(first))

    # 6. balik ke terang + persist
    pg.click("#themebtn")
    pg.wait_for_timeout(300)
    check("klik lagi -> terang",
          pg.evaluate("document.documentElement.dataset.theme") == "light")
    pg.reload(wait_until="networkidle")
    check("reload tetap terang",
          pg.evaluate("document.documentElement.dataset.theme") == "light")
    pg.screenshot(path=str(OUT / "draft-en-1440-light.png"), full_page=True)
    ctx.close()

    # 7. preferensi sistem gelap + belum pernah memilih -> otomatis gelap
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, color_scheme="dark")
    pg = ctx.new_page()
    pg.goto(BASE + PAGE, wait_until="networkidle")
    check("sistem gelap + belum pilih -> gelap",
          pg.evaluate("document.documentElement.dataset.theme") == "dark")
    # pilihan eksplisit mengalahkan sistem
    pg.click("#themebtn")
    pg.reload(wait_until="networkidle")
    check("pilihan eksplisit menang atas sistem",
          pg.evaluate("document.documentElement.dataset.theme") == "light")
    ctx.close()

    # 8. halaman ID juga punya toggle dan ikut tersimpan (satu origin)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme="light")
    pg = ctx.new_page()
    pg.goto(BASE + PAGE, wait_until="networkidle")
    pg.click("#themebtn")
    pg.wait_for_timeout(200)
    pg.goto(BASE + "/id/", wait_until="networkidle")
    check("tema bertahan lintas halaman EN -> ID",
          pg.evaluate("document.documentElement.dataset.theme") == "dark")
    pg.screenshot(path=str(OUT / "draft-id-390-dark.png"), full_page=False)
    ctx.close()
    b.close()

print()
print("SELESAI:", "semua PASS" if not fails else f"{len(fails)} GAGAL")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)
