#!/usr/bin/env python3
"""Audit halaman draft /draft/: statis + geometri, dua tema, dua bahasa.

Aturan geometri mengikuti audit/check-home.py (tepi kiri, overflow, target 44px,
font >=13px, paragraf pendek tak terpecah). Bedanya: halaman ini punya dua tema,
jadi tiap viewport diukur dua kali (terang + gelap).

Pakai: python3 audit/check-draft.py [base_url]   (default http://127.0.0.1:8801/draft)
Exit 1 kalau ada temuan.
"""
from __future__ import annotations

import functools
import json
import os
import re
import sys
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

VENV = Path("/home/ubuntu/.hermes/hermes-agent/venv/bin/python")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    if VENV.is_file() and sys.executable != str(VENV):
        os.execv(str(VENV), [str(VENV), str(Path(__file__).resolve()), *sys.argv[1:]])
    sys.exit("gagal: playwright tidak tersedia")

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CV_SRC = ROOT / "cv_source_MASTER_CV.md"
CLAIMS = {"en": ("51,500", "108", "10 of 11"), "id": ("51.500", "108", "10 dari 11")}
MAX_EDGES, MIN_TARGET, MIN_FONT = 4, 44, 13

fails: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        fails.append(label)


def serve() -> str:
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(DOCS))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def static() -> None:
    cv_digits = re.sub(r"\D", "", CV_SRC.read_text(encoding="utf-8")) if CV_SRC.is_file() else ""
    for lang, rel in (("en", "draft/index.html"), ("id", "draft/id/index.html")):
        p = DOCS / rel
        check(f"[{lang}] berkas ada", p.is_file(), rel)
        if not p.is_file():
            continue
        html = p.read_text(encoding="utf-8")
        t = f"[{lang}]"
        check(f"{t} tanpa placeholder", not re.findall(r"\{\{[A-Z0-9_]+\}\}", html))
        check(f"{t} satu h1", html.count("<h1") == 1)
        check(f"{t} html lang", f'<html lang="{lang}">' in html)
        check(f"{t} hreflang id/en/x-default", html.count('rel="alternate" hreflang=') == 3)
        check(f"{t} canonical /draft/", 'rel="canonical" href="https://www.yunarprawira.com/draft' in html)
        check(f"{t} noindex", 'name="robots" content="noindex' in html)
        check(f"{t} og:image 1200x630",
              'og:image:width" content="1200"' in html and 'og:image:height" content="630"' in html)
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        check(f"{t} JSON-LD Person",
              bool(ld) and json.loads(ld.group(1)).get("@type") == "Person")
        desc = re.search(r'name="description" content="([^"]*)"', html)
        check(f"{t} description <=155", bool(desc) and len(desc.group(1)) <= 155,
              f"{len(desc.group(1))} char" if desc else "")
        check(f"{t} tanpa em dash", "\u2014" not in html)
        check(f"{t} tanpa link MU", "manutd-dashboard" not in html)
        check(f"{t} skip link sebelum main", html.index('class="skip"') < html.index("<main"))
        check(f"{t} mailto ada", "mailto:mail@yunarprawira.com" in html)
        check(f"{t} toggle tema ada", html.count('id="themebtn"') == 1)
        check(f"{t} skrip tema di head (anti-flash)",
              html.index("yp-theme") < html.index("</head>"))
        # Pratinjau memakai sheet aset yang sama dengan production, dirujuk relatif
        # terhadap halaman ("../assets/..."), jadi tidak ada salinan gaya terpisah.
        for ref in sorted(set(re.findall(r'(?:href|src)="([^"#?]*\.(?:css|woff2|png|js))"', html))):
            if ref.startswith("http") or ref.startswith("data:"):
                continue
            target = (p.parent / ref).resolve()
            check(f"{t} {ref} resolve", target.is_file(), str(target))
        for token in CLAIMS[lang]:
            check(f"{t} klaim {token!r} ada + sumber",
                  token in html and re.sub(r"\D", "", token) in cv_digits)
        # switch bahasa menunjuk halaman draft yang benar
        tuj = "/draft/id/" if lang == "en" else "/draft/"
        check(f"{t} switch bahasa -> {tuj}", f'href="{tuj}"' in html)

        # Pratinjau dan production dirender kode yang sama; satu-satunya beda yang
        # diizinkan ada di kepala/atribut. Teks yang dibaca pengunjung harus identik,
        # jadi tidak ada klaim yang cuma ada di salah satu versi.
        prod = (DOCS / ("index.html" if lang == "en" else "id/index.html")).read_text(encoding="utf-8")

        def main_text(h: str) -> str:
            body = re.search(r"<main.*?</main>", h, re.S).group(0)
            body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S)
            return " ".join(re.sub(r"<[^>]+>", " ", body).split())

        check(f"{t} teks <main> identik dengan production", main_text(html) == main_text(prod))


PROBE = r"""(() => {
  const SKIP = new Set(['LI','UL','OL','SECTION','MAIN','DIV','HEADER','FOOTER','NAV','BODY','HTML','DL','DT','DD']);
  const leaf = el => !SKIP.has(el.tagName) && !el.querySelector('p,li,h1,h2,h3,a')
                    && el.textContent.trim().length > 2;
  const lines = el => {
    const cs = getComputedStyle(el), lh = parseFloat(cs.lineHeight) || 0;
    if (cs.display === 'flex' || cs.display === 'inline-flex')
      return lh ? Math.max(1, Math.round(el.getBoundingClientRect().height / lh)) : 1;
    const rg = document.createRange(); rg.selectNodeContents(el);
    return new Set([...rg.getClientRects()].map(r => Math.round(r.top))).size;
  };
  const leaves = [...document.querySelectorAll('main h1, main h2, main h3, main p, main .val, main .lbl')]
      .filter(leaf);
  const box = el => el.getBoundingClientRect();
  const panel = document.querySelector('#contact');
  return {
    edges: [...new Set(leaves.filter(el => getComputedStyle(el).display !== 'inline')
        .map(el => Math.round(box(el).x)))].sort((a, b) => a - b),
    broken: leaves.map(el => ({sel: el.tagName + '.' + String(el.className || '').split(' ')[0],
                               chars: el.textContent.trim().length,
                               width: Math.round(box(el).width), lines: lines(el)}))
        .filter(x => x.chars <= 120 && x.lines > 1 && x.width >= 600),
    targets: [...document.querySelectorAll('a, button')].filter(el => !el.classList.contains('skip'))
        .map(el => ({t: el.textContent.trim().slice(0, 18),
                     w: Math.round(box(el).width), h: Math.round(box(el).height)}))
        .filter(x => x.h > 0 && (x.h < 44 || x.w < 44)),
    tiny: leaves.filter(el => parseFloat(getComputedStyle(el).fontSize) < 13)
        .map(el => el.textContent.trim().slice(0, 18)),
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth,
    // warna efektif: pastikan panel kontak tidak menyatu dengan latar halaman
    bg: getComputedStyle(document.body).backgroundColor,
    panelBg: panel ? getComputedStyle(panel).backgroundColor : null,
    theme: document.documentElement.getAttribute('data-theme'),
  };
})()"""


def geometry(base: str) -> None:
    def rgb(s: str) -> tuple[int, ...]:
        return tuple(int(x) for x in re.findall(r"\d+", s)[:3])

    def lum(c: tuple[int, ...]) -> float:
        def f(v: float) -> float:
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (f(x) for x in c[:3])
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for theme in ("light", "dark"):
            for path, lang in (("/draft/", "en"), ("/draft/id/", "id")):
                for w, h in ((1440, 900), (1280, 900), (390, 844)):
                    ctx = browser.new_context(viewport={"width": w, "height": h})
                    pg = ctx.new_page()
                    pg.add_init_script(f"try{{localStorage.setItem('yp-theme','{theme}')}}catch(e){{}}")
                    pg.goto(base + path, wait_until="networkidle")
                    pg.wait_for_timeout(200)
                    d = pg.evaluate(PROBE)
                    t = f"[{lang}@{w} {theme}]"
                    check(f"{t} tema terbaca", d["theme"] == theme, str(d["theme"]))
                    check(f"{t} tepi kiri <= {MAX_EDGES}", len(d["edges"]) <= MAX_EDGES,
                          str(d["edges"]))
                    check(f"{t} tanpa overflow", d["scrollW"] == d["clientW"],
                          f"{d['scrollW']}/{d['clientW']}")
                    check(f"{t} font >= {MIN_FONT}px", not d["tiny"], str(d["tiny"][:3]))
                    check(f"{t} target >= {MIN_TARGET}px", not d["targets"], str(d["targets"][:3]))
                    if w >= 1280:
                        check(f"{t} tanpa paragraf pendek pecah", not d["broken"],
                              str([(x["sel"], x["chars"], x["lines"]) for x in d["broken"]]))
                    if w == 1440:
                        delta = abs(lum(rgb(d["panelBg"])) - lum(rgb(d["bg"])))
                        check(f"{t} panel kontak beda dari latar", delta > 0.002, f"{delta:.4f}")
                    ctx.close()
        browser.close()


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else serve()
    static()
    geometry(base if base.startswith("http") else serve() + base)
    print()
    print("SELESAI:", "semua PASS" if not fails else f"{len(fails)} GAGAL")
    for f in fails:
        print(" -", f)
    sys.exit(1 if fails else 0)
