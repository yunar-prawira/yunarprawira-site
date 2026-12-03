# Aturan kerja agen — yunarprawira.com

Repo ini adalah **sumber** landing page. Situsnya statis, di-deploy lewat **GitHub Pages**, bukan Vercel.

## Rantai deploy (jangan ditebak, ini yang sebenarnya)

```
build.py / build_cv.py  →  docs/  →  git push origin master  →  GitHub Pages  →  www.yunarprawira.com
```

- Pages source: branch **`master`**, folder **`/docs`**. Bukan `main`, bukan root.
- Domain: `www.yunarprawira.com` (CNAME di `docs/CNAME`), apex dialihkan Cloudflare.
- **Edit `docs/` langsung akan tertimpa** — `docs/` adalah hasil build. Ubah `template.html`,
  `build.py`, atau `cv_source_MASTER_CV.md`, lalu bangun ulang.
- Deploy hanya lewat `./deploy.sh "pesan commit"`. Script itu punya gerbang: build, `verify.sh`,
  tolak placeholder `{{...}}` yang tersisa, push, lalu tunggu Pages benar-benar menyajikan build
  baru (cocokkan penanda `<!-- build <hash> -->` di HTML yang disajikan). Jangan push manual ke
  `master` untuk perubahan konten — kamu akan melewati semua gerbang itu.

## Batas keras

- Jangan `vercel --prod`, jangan `vercel deploy`. Situs ini tidak dilayani Vercel.
- Jangan ubah DNS, `docs/CNAME`, atau konfigurasi Cloudflare.
- Jangan mengarang angka, nama klien, atau klaim. Isi hanya dari `cv_source_MASTER_CV.md` dan
  produk yang benar-benar bisa dibuka. Kalau tidak terverifikasi, jangan tulis.
- Jangan commit rahasia. `.dev.vars` dan `node_modules/` sudah di-ignore; jangan menambah
  kredensial ke file yang di-track.
- `functions/api/*.js` dilayani sebagai Pages Functions. **API harus absolut** ke
  `yunarprawira.pages.dev` + CORS, karena `www` dilayani GitHub Pages dan tidak menjalankan
  Functions. Jangan mengubah ini jadi path relatif.

## Verifikasi sebelum melapor selesai

```bash
./verify.sh          # 9 pemeriksaan: sintaks JS/Python, JSON, gerbang CV, audit build
```

`verify.sh` wajib exit 0. Jangan melaporkan "sudah jalan" dari `git push` saja — push bukan
bukti halaman berubah. Bukti yang sah adalah keluaran `deploy.sh` yang mencetak
`LIVE (<sha>): https://www.yunarprawira.com/`.

## Kalau kamu hanya punya akses baca

Tulis perubahan sebagai diff atau isi file penuh di chat, sebutkan file mana yang diganti.
Jangan mengaku sudah push.
