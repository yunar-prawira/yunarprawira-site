# DESIGN.md — draft /draft/ (perbandingan dengan production)

Status: **draft untuk dibandingkan**, bukan pengganti. Production (`docs/index.html`,
`docs/id/index.html`) tidak disentuh oleh build ini.

## Tujuan & audiens
Situs pribadi Yunar Prawira: recruiter/ hiring manager (kerja PM implementasi HRIS) dan
calon klien (implementasi, delivery, otomasi AI). Tugas utama halaman: dalam 10 detik
terjawab "siapa, seberapa terbukti, dan apa yang bisa dibuka sekarang", lalu satu aksi:
minta CV atau kirim email.

## Arah visual
Editorial grid: sans-serif presisi (Inter) untuk teks, display serif (Fraunces) hanya untuk
nama/angka/judul, kertas hangat, satu aksen merah brand `#D70015`. Bedanya dengan
production: production satu kolom menerus; draft memakai grid asimetris — hero dua kolom
dengan rail angka, daftar kerja bernomor dengan garis tipis, dan blok kontak gelap
sebagai penutup.

Alasan: production terbaca sebagai esai; yang hilang adalah bukti terukur (angka) dan
pemisahan tegas antara "apa yang saya bangun" dan "tulisan". Rail angka + penomoran
memindahkan bukti ke jalur baca pertama tanpa menambah klaim baru.

## Token
| Token | Terang | Gelap |
|---|---|---|
| paper | `#FAF7F1` | `#12100D` |
| ink | `#15120E` | `#F4EFE6` |
| muted | `#6A6052` | `#B3A794` |
| hairline | `#DFD7C7` | `#2B2521` |
| accent | `#D70015` | `#FF5A4A` |
| panel (kontak) | `#15120E` | `#1D1915` |

Aksen gelap dinaikkan terangnya supaya teks tautan tetap ≥4.5:1 (diukur, 6.16:1 pada
sampel terendah). Skala font 11–13 label mono, 15 small, 17 body, 20 lead, 30 h2,
`clamp(52px,8.2vw,104px)` h1. Lebar isi 1140px, gutter 40/20.

## Tema terang/gelap
- Toggle satu tombol di masthead (ikon bulan = tawaran ke gelap, matahari = tawaran ke terang),
  `aria-pressed` + label dinamis, area sentuh 44×44.
- Pilihan disimpan di `localStorage['yp-theme']`; kalau belum pernah memilih, ikut
  `prefers-color-scheme` dan tetap mengikuti perubahan sistem.
- Tema disetel skrip inline di `<head>` sebelum CSS dilukis → tidak ada kedip terang.
- `color-scheme: light dark` supaya scrollbar/form bawaan ikut.

## Isi
Semua teks diambil dari `COPY` di `build.py` dan feed Kilas yang sama (satu sumber klaim
terverifikasi: `cv_source_MASTER_CV.md`). Tidak ada angka, nama klien, atau testimoni
baru. Edisi Kilas tanpa terjemahan tampil sebagai tautan, bukan terjemahan karangan.

## Kriteria terima (dijalankan, bukan dikira)
1. `python3 audit/check-draft.py` → statis + geometri di 1440/1280/390, tema terang & gelap,
   EN & ID: tepi kiri ≤4, tanpa overflow, font ≥13px, target ≥44px, tanpa paragraf pendek pecah.
2. `python3 audit/test-theme.py` → toggle, persistensi, anti-flash, kontras, lintas halaman.
3. `python3 audit/shots-draft.py` → tangkapan 1440/768/390 untuk review visual.
4. `docs/draft` diberi `noindex,nofollow` + strip "Draft" di atas supaya tidak tertukar
   dengan production dan tidak masuk indeks mesin pencari.

## Yang belum
- Keputusan Yunar: mana yang jadi production (draft ini, sebagian, atau tetap).
- Foto/aset visual: belum ada, sengaja tipografis.
- Halaman `/draft/cv/` belum dibuat; tombol CV masih `mailto:` seperti production.
