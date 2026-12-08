# DDWFLY Tools — Facebook Page Autopilot (`flysavelink`)

Repositori otomatisasi khusus akun **`https://github.com/flysavelink`** (`lihlasrj4@gmail.com`) untuk mempromosikan 17 alat gratis **`https://tools.ddwfly.com`** ke **Facebook Page** secara terjadwal (100% terpisah dari Paduka Sambas).

## Fitur Utama
- **Rotasi otomatis 17 alat** (`data/tools_campaigns.json`) menggunakan gambar OG Card resmi (`https://tools.ddwfly.com/assets/og/<slug>.png`).
- **Ramah Algoritma Facebook:** Caption utama bebas link agar jangkauan organik tetap tinggi, lalu **otomatis mengirim komentar pertama berisi link alat**.
- **Jadwal Otomatis:** Tayang 2× sehari pukul **11:30 WIB** dan **19:00 WIB** via GitHub Actions (plus tombol manual `Run workflow` & mode simulasi `dry_run`).
- **Nol dependensi pihak ketiga:** Pure Python 3.11 standar (`urllib`).

## Cara Aktivasi (3 Langkah)

### 1. Buat Repo Kosong & Push ke Akun `flysavelink`
Buat repo kosong bernama **`ddwfly-fb-autopilot`** di https://github.com/flysavelink, lalu jalankan di PowerShell:
```powershell
gh auth login   # login dengan akun flysavelink (lihlasrj4@gmail.com)
gh auth switch --user flysavelink
cd D:\LIHLAS\GITHUB\ddwfly-fb-autopilot
git push -u origin main
```

### 2. Isi 2 GitHub Secrets
Buka `https://github.com/flysavelink/ddwfly-fb-autopilot/settings/secrets/actions`, lalu tambahkan:
- `FB_PAGE_ID` — ID Facebook Page baru Anda (`DDWFLY Tools`)
- `FB_PAGE_ACCESS_TOKEN` — Long-Lived Page Access Token dari Meta Graph API Explorer

### 3. Uji Coba Pertama
Buka tab **Actions** → **DDWFLY Tools — Facebook Page Auto-Publisher** → **Run workflow**:
- Tes simulasi dulu dengan `dry_run = true`,
- Jika sudah siap tayang, jalankan dengan `dry_run = false`.
