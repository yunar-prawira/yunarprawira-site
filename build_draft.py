#!/usr/bin/env python3
"""Bangun halaman DRAFT /draft/ (/draft/ = EN, /draft/id/ = ID) untuk perbandingan
visual dengan production, tanpa menyentuh halaman production sama sekali.

Sumber isi: COPY dari build.py (satu-satunya sumber klaim terverifikasi) + feed
Kilas yang sama. Berkas ini hanya mengganti presentasi.

Pakai:  python3 build_draft.py          # tulis docs/draft/ + docs/draft/id/
        python3 build_draft.py --check  # bangun ke folder sementara, jangan tulis
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from build import (  # noqa: E402  - sengaja impor: COPY & parser feed harus identik
    COPY, KILAS, PORTFOLIO, ambil_edisi, esc,
)

TEMPLATE = ROOT / "redesign" / "draft.html"
ASSETS = ROOT / "redesign"
BASE = "https://www.yunarprawira.com/draft/"

EXTRA = {
    "en": {
        "striptag": "Draft",
        "stripnote": "Redesign preview. Production is untouched.",
        "striplive": "Production version",
        "stripother": "Indonesian",
        "otherlang": "id",
        "draftother": "/draft/id/",
        "footnav": "Footer",
        "mail": "mail@yunarprawira.com",
        "portfolio_pre": "Enterprise case studies live in Notion, new tab: ",
        "portfolio_cta": "Portfolio (Notion)",
        "name": "Yunar Prawira",
        "edition_read": "Read this edition of Kilas",
        "edition_none": "Read the latest editions on Kilas",
        "portfoliolabel_short": "Portfolio",
        "themelabel": "Light theme on. Switch to dark",
        "themetxt": "Dark",
    },
    "id": {
        "striptag": "Draf",
        "stripnote": "Pratinjau redesign. Versi production tidak diubah.",
        "striplive": "Versi production",
        "stripother": "English",
        "otherlang": "en",
        "draftother": "/draft/",
        "footnav": "Tautan kaki",
        "mail": "mail@yunarprawira.com",
        "portfolio_pre": "Studi kasus implementasi enterprise ada di Notion, tab baru: ",
        "portfolio_cta": "Portfolio (Notion)",
        "name": "Yunar Prawira",
        "edition_read": "Baca edisi Kilas ini",
        "edition_none": "Baca edisi terbaru di Kilas",
        "portfoliolabel_short": "Portfolio",
        "themelabel": "Tema terang aktif. Ganti ke gelap",
        "themetxt": "Gelap",
    },
}


def blok_stats(copy: dict) -> str:
    return "\n".join(
        f'<li data-reveal><span class="val">{esc(v)}</span>'
        f'<span class="lbl">{esc(l)}</span></li>'
        for v, l in copy["proof"])


def blok_records(copy: dict, lang: str) -> str:
    del lang
    items = []
    for i, item in enumerate(copy["work"], start=1):
        links = "".join(
            f'<a class="text-link" href="{esc(href)}">{esc(label)}</a>'
            for label, href in item["links"])
        # Kalimat "result" dibiarkan apa adanya; penekanan angka tidak dikarang.
        items.append(f"""<li data-reveal>
<span class="num" aria-hidden="true">{i:02d}</span>
<div class="body">
<h3>{esc(item['title'])}</h3>
<p class="what">{esc(item['what'])}</p>
<p class="result">{esc(item['result'])}</p>
<p class="links">{links}</p>
</div>
</li>""")
    return "\n".join(items)


def blok_edisi(edisi, lang: str) -> str:
    extra = EXTRA[lang]
    if not edisi:
        return (f'<p class="kosong"><a class="text-link" href="{KILAS}/">'
                f'{esc(extra["edition_none"])}</a></p>')
    out = []
    for e in edisi:
        # Sama seperti production: edisi tanpa terjemahan direview tampil sebagai
        # tautan saja, bukan terjemahan karangan.
        from build import TRANSLATIONS
        ok = e["judul"] in TRANSLATIONS and e["ringkas"] in TRANSLATIONS
        if lang == "en":
            judul = TRANSLATIONS[e["judul"]] if ok else extra["edition_read"]
            ringkas = TRANSLATIONS[e["ringkas"]] if ok else ""
            tanggal = e["date_en"]
        else:
            judul = e["judul"] if ok else extra["edition_read"]
            ringkas = e["ringkas"] if ok else ""
            tanggal = e["tanggal"]
        no = f"No. {e['nomor']}" if e["nomor"] else ""
        ringkas_html = (f'\n<p class="edisi-ringkas">{esc(ringkas)}</p>' if ringkas else "")
        out.append(f"""<li class="edisi" data-reveal>
<p class="edisi-meta"><span>{esc(tanggal)}</span><span>{esc(no)}</span></p>
<div>
<a class="edisi-judul" href="{esc(e['link'])}">{esc(judul)}</a>{ringkas_html}
</div>
</li>""")
    return '<ol class="daftar-edisi">\n' + "\n".join(out) + "\n</ol>"


def render(lang: str, edisi) -> str:
    copy = COPY[lang]
    extra = EXTRA[lang]
    out = TEMPLATE.read_text(encoding="utf-8")
    portfolio = (f'{esc(extra["portfolio_pre"])}'
                 f'<a href="{esc(PORTFOLIO)}" target="_blank" rel="noopener noreferrer">'
                 f'{esc(extra["portfolio_cta"])}</a>')
    subs = {
        "{{LANG}}": copy["lang"],
        "{{TITLE}}": esc(copy["title"]),
        "{{DESC}}": esc(copy["desc"]),
        "{{CANONICAL}}": BASE if lang == "en" else BASE + "id/",
        "{{OGLOCALE}}": copy["oglocale"],
        "{{SHAREALT}}": esc(copy["sharealt"]),
        "{{JOBTITLE}}": esc(copy["jobtitle"]),
        "{{SKIP}}": esc(copy["skip"]),
        "{{NAVLABEL}}": esc(copy["navlabel"]),
        "{{NAVWORK}}": esc(copy["navwork"]),
        "{{NAVKILAS}}": esc(copy["navkilas"]),
        "{{NAVCONTACT}}": esc(copy["navcontact"]),
        "{{SWITCHURL}}": extra["draftother"].replace("/draft", "/draft") if lang == "id" else "/draft/id/",
        "{{SWITCHLANG}}": copy["switchlang"],
        "{{ENACTIVE}}": copy["enactive"],
        "{{IDACTIVE}}": copy["idactive"],
        "{{SWITCHLABEL}}": esc(copy["switchlabel"]),
        "{{ROLE}}": esc(copy["role"]),
        "{{NAME}}": esc(extra["name"]),
        "{{LEDE}}": esc(copy["lede"]),
        "{{LEDE2}}": esc(copy["lede2"]),
        "{{BTNCV}}": esc(copy["btncv"]),
        "{{BTNTALK}}": esc(copy["btntalk"]),
        "{{PROOFHEAD}}": esc(copy["proofhead"]),
        "{{PROOF}}": blok_stats(copy),
        "{{WORKHEAD}}": esc(copy["workhead"]),
        "{{WORKLEAD}}": esc(copy["worklead"]),
        "{{WORKITEMS}}": blok_records(copy, lang),
        "{{PORTFOLIO}}": portfolio,
        "{{KILASHEAD}}": esc(copy["kilashead"]),
        "{{KILASALL}}": esc(copy["kilasall"]),
        "{{EDITIONS}}": blok_edisi(edisi, lang),
        "{{CONTACTHEAD}}": esc(copy["contacthead"]),
        "{{CONTACTPITCH}}": esc(copy["contactpitch"]),
        "{{CONTACTASK}}": esc(copy["contactask"]),
        "{{BTNMAIL}}": esc(copy["btnmail"]),
        "{{BTNLINKEDIN}}": esc(copy["btnlinkedin"]),
        "{{MAILSUBJECT}}": copy["mailsubject"],
        "{{CVSUBJECT}}": copy["cvsubject"],
        "{{TAHUN}}": "2026",
        "{{STRIPTAG}}": esc(extra["striptag"]),
        "{{STRIPNOTE}}": esc(extra["stripnote"]),
        "{{STRIPLIVE}}": esc(extra["striplive"]),
        "{{STRIPOTHER}}": esc(extra["stripother"]),
        "{{OTHERLANG}}": extra["otherlang"],
        "{{DRAFTOTHER}}": extra["draftother"],
        "{{FOOTNAV}}": esc(extra["footnav"]),
        "{{MAIL}}": esc(extra["mail"]),
        "{{THEMELABEL}}": esc(extra["themelabel"]),
        "{{THEMETXT}}": esc(extra["themetxt"]),
    }
    for k, v in subs.items():
        out = out.replace(k, v)
    import re
    left = re.findall(r"\{\{[A-Z0-9_]+\}\}", out)
    if left:
        raise SystemExit(f"gagal: placeholder belum terisi: {sorted(set(left))}")
    return out


def salin(assets_out: Path) -> None:
    (assets_out / "fonts").mkdir(parents=True, exist_ok=True)
    for f in sorted((ASSETS / "fonts").glob("*.woff2")):
        (assets_out / "fonts" / f.name).write_bytes(f.read_bytes())
    (assets_out / "draft.css").write_bytes((ASSETS / "draft.css").read_bytes())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="bangun ke folder sementara")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    edisi = ambil_edisi()
    base = Path(args.out) if args.out else (Path(tempfile.mkdtemp()) if args.check
                                            else ROOT / "docs" / "draft")
    (base / "id").mkdir(parents=True, exist_ok=True)
    for lang, path in (("en", base / "index.html"), ("id", base / "id" / "index.html")):
        html_out = render(lang, edisi)
        path.write_text(html_out, encoding="utf-8")
        print(f"built {path} — {len(html_out)} byte")
    salin(base / "assets")
    print(f"aset: {base / 'assets'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
