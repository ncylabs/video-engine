# video-engine
Mesin render umum di GitHub Actions. Gaya, durasi, dan rasio ditentukan oleh zip proyek di repo private `video-project`; hasil dikunci password.

Secrets: `PROJECT_REPO`, `PROJECT_TOKEN` (Contents: Read-only), `VIDEO_PASSWORD` (min. 16 karakter).

Jalankan: Actions → Render Video → Run workflow → mode + nama zip.

## Format zip proyek
`render.json` di akar: `{"entry": "build.py", "pip": [], "apt": []}`.
Skrip entry (.py atau .sh) membuat video di `$OUT` sesuai `$MODE` (preview, final, final-4k). Tersedia juga `$SRC` (isi video-project) dan `$WORKERS`.
