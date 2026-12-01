# yunarprawira.com — peta situs

Tiga properti, satu domain. Semua DNS di Cloudflare (proxied **off**, karena GitHub Pages
butuh DNS langsung untuk menerbitkan sertifikat).

| URL | Isi | Sumber | Deploy |
|---|---|---|---|
| `yunarprawira.com` | redirect 301 → `www` | DNS A/AAAA GitHub Pages | otomatis |
| `www.yunarprawira.com` | landing page pribadi | `~/yunarprawira-site` → repo `yunar-prawira/yunarprawira-site` (branch `master`, folder `/docs`) | `./deploy.sh` |
| `kilas.yunarprawira.com` | Yunar AI Brief (blog AI 3x/minggu) | `~/ai-brief` → repo `yunar-prawira/brief-ai` (branch `main`, folder `/docs`) | `./publish.sh "pesan"` |
| `mail@yunarprawira.com` | email (iCloud Custom Domain) | Cloudflare MX + SPF + DKIM Apple | jangan disentuh manual |

## Landing page (`~/yunarprawira-site`)

- `template.html` — satu-satunya berkas desain. Placeholder `{{...}}` diisi `build.py`.
  Template yang sama menghasilkan production **dan** pratinjau `/draft/`; yang berbeda
  hanya `render(draft=True)`: `noindex`, canonical/hreflang di bawah `/draft/`, dan strip
  pembanding. Jadi tidak ada klaim yang bisa berbeda diam-diam antara keduanya.
- `build.py` — mengambil 3 edisi terbaru dari `kilas.yunarprawira.com/feed.xml` saat build,
  lalu menulis `docs/index.html` (**EN, default**) + `docs/id/index.html` (ID), pratinjau
  `docs/draft/` + `docs/draft/id/`, dan menyalin `assets/` ke `docs/assets/`.
  `docs/en/index.html` hanya stub redirect ke `/` supaya URL lama tidak 404. Kalau feed
  mati, halaman tetap dibangun dengan tautan saja.
- Bahasa pindah lewat **satu** switch dua segmen (`EN`/`ID`) di masthead; segmen
  yang aktif terisi penuh, jadi status bahasa terbaca sekilas. Klik = pindah ke
  bahasa lain. Bukan pasangan tautan ID/EN terpisah.
- `build_cv.py` — menulis `docs/cv/index.html` dari `cv_source_MASTER_CV.md`.
- `assets/` — sumber aset (CSS, font woff2, `share.png` 1200x630, PDF CV). **Satu salinan**
  untuk semua halaman: `docs/assets/`. Halaman menaut relatif terhadap lokasinya
  (`assets/…` dari root, `../assets/…` dari `/id/` dan `/draft/`, `../../assets/…` dari
  `/draft/id/`), supaya jumlah level folder tidak perlu ditebak. Jangan menghidupkan lagi
  `docs/draft/assets/`: build menghapusnya karena sheet basi di sana pernah menang diam-diam.
- `audit/check-home.py` — **satu pemeriksaan untuk halaman home**: lapis statis (placeholder,
  satu h1, lang, hreflang, canonical, og:image, JSON-LD, em dash, link MU, klaim vs MASTER_CV)
  plus lapis geometri dari DOM (tepi kiri ≤4, paragraf pendek tidak pecah, target ≥44px,
  font ≥13px, tanpa overflow) di 1440/1280/390, dua bahasa (`/` = EN, `/id/` = ID). Menyajikan `docs/` sendiri di port
  acak, jadi tidak butuh server manual. `python3 audit/check-home.py`, exit 1 = ada temuan.

Arah desain: **editorial grid** (kertas hangat `#FAF7F1`, display serif Fraunces untuk
nama/angka, Inter untuk teks, satu aksen `#D70015`, panel kontak gelap sebagai penutup).
Skala font 13/15/17/20/30 + `clamp(52px,8.2vw,104px)` untuk h1. Terang dan gelap.

### Pratinjau (`/draft/`)

`/draft/` adalah halaman yang **sama persis** dengan production tetapi ditandai jelas:
`noindex,nofollow`, canonical di bawah `/draft/`, dan strip "Draft" di atas. Fungsinya
satu: menguji perubahan desain di URL yang bisa dibuka di ponsel sebelum menyentuh `/`.

```bash
cd ~/yunarprawira-site && python3 build.py   # tulis /, /id/, /draft/, /draft/id/
python3 audit/check-draft.py                 # statis + geometri, dua tema, dua bahasa,
                                             # + asersi teks <main> identik dengan production
```

`build_draft.py` dan folder `redesign/` sudah tidak dipakai sebagai sumber; desainnya
sudah dinaikkan ke `template.html` + `assets/home.css`. Berkas itu disimpan hanya sebagai
arsip pembanding.

Tema terang/gelap: satu tombol di masthead, pilihan disimpan di `localStorage['yp-theme']`,
default ikut `prefers-color-scheme`, disetel inline di `<head>` supaya tidak kedip terang.
Label tombol menyebut tawaran tema berikutnya (bukan nama tema sekarang), dan teksnya
disiapkan `build.py` lewat `data-label-light` / `data-label-dark`.

### Deploy

```bash
cd ~/yunarprawira-site && ./deploy.sh
```

`deploy.sh` = build → commit → push → tunggu Pages `built` → cek HTML tersaji.
`./verify.sh` menjalankan sembilan lapis pemeriksaan (JS, Python, build idempoten, gate CV,
fungsi serverless, sanitizer unggah, outbox, geometri home + pratinjau, toggle tema).

## Jejak yang harus ikut berubah kalau URL situs berubah

1. `ai-brief/build.py` → `SITE_URL` + `SITE_HOST` (menulis `docs/CNAME`)
2. `ai-brief/test_build.py` → `SITE`
3. `ai-brief/publish.sh` → `SITE`
4. `ai-brief/scripts/test_ui.py` → `PROD`
5. `ai-brief/BRIEF.md` → baris "Situs"
6. cron `1d40805be03a` (`hermes cron edit --prompt`) → tautan di laporan edisi
7. `yunarprawira-site/template.html` → `{{KILAS}}` sudah otomatis, tapi cek tautan manual

## Catatan

- `www` dan `kilas` **tidak** boleh di-proxy Cloudflare oranye: GitHub Pages akan gagal
  menerbitkan sertifikat dan muncul loop redirect.
- Sertifikat custom domain GitHub Pages butuh beberapa menit sampai ~24 jam setelah DNS benar.
  Cek: `gh api repos/yunar-prawira/yunarprawira-site/pages --jq .https_certificate.state`.
  Status `null` = belum diterbitkan, `approved` = siap.
