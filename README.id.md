# wayland-widgets

> [English](README.md) · **[Bahasa Indonesia](README.id.md)**

[![CI](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml)
[![Build & Release](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml)
[![Latest Release](https://img.shields.io/github/v/release/LathifNurHidayat/wayland-widgets?label=Release)](https://github.com/LathifNurHidayat/wayland-widgets/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-c4b5fd.svg)](LICENSE)

Koleksi widget desktop ringan dan portabel dengan paket build **masing-masing widget per OS** (**Windows 10/11**, **Linux X11 / GNOME / KDE / XFCE**, dan **Linux Wayland**) — tanpa Electron dan hemat resource.

---

## Daftar Widget & Unduhan per OS

Setiap widget memiliki file rilis **terpisah** untuk tiap OS di halaman [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases) (lengkap dengan `SHA256SUMS.txt`):

| Widget | Windows 10/11 (`.exe`) | Linux X11 / GNOME / KDE (`tar.gz`) | Linux Wayland (`tar.gz`) |
| --- | --- | --- | --- |
| [**`velvet-bento`**](widgets/velvet-bento/) | `velvet-bento-windows-x86_64.exe` | `velvet-bento-linux-qt-x86_64.tar.gz` | `velvet-bento-wayland.tar.gz` |
| [**`antigravity-terminal`**](widgets/antigravity-terminal/) | `antigravity-terminal-windows-x86_64.exe` | `antigravity-terminal-linux-qt-x86_64.tar.gz` | `antigravity-terminal-wayland.tar.gz` |
| [**`claude-terminal`**](widgets/claude-terminal/) | `claude-terminal-windows-x86_64.exe` | `claude-terminal-linux-qt-x86_64.tar.gz` | `claude-terminal-wayland.tar.gz` |
| [**`pomo-desk`**](widgets/pomo-desk/) | `pomo-desk-windows-x86_64.exe` | `pomo-desk-linux-qt-x86_64.tar.gz` | `pomo-desk-wayland.tar.gz` |
| [**`sholat-hud`**](widgets/sholat-hud/) | `sholat-hud-windows-x86_64.exe` | `sholat-hud-linux-qt-x86_64.tar.gz` | `sholat-hud-wayland.tar.gz` |

> **macOS:** Belum diuji / didukung resmi.

### Ringkasan Fitur

- **`velvet-bento`** — Dashboard kaca transparan: **Jam & Cuaca live**, **4 ring gauge** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Kalender**, **Now Playing** (`playerctl` di Linux; status kosong di Windows), dan **mini-terminal `Clawd` bergerak**. Mendukung **EN / ID**.
- **`antigravity-terminal`** — Widget mini-terminal standalone (1 kartu) dengan **karakter Zero-G Antigravity hidup** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), 3 orb agen mengorbit, info sistem asli, dan deteksi versi `agy` CLI. Mendukung **EN / ID**.
- **`claude-terminal`** — Widget mini-terminal standalone (1 kartu) dengan maskot pixel-art **`Clawd`** (`WALK` / `THINK` / `WAVE` / `SLEEP`), info sistem asli, deteksi versi `claude` CLI, drag header, dan tombol gembok. Mendukung **EN / ID**.
- **`pomo-desk`** — Timer Pomodoro `25 / 5 / 15` (100% offline) dengan **tanaman pixel-art yang tumbuh** (`Biji` → `Tunas` → `Daun` → `Kuncup` → `Mekar`), counter sesi harian, kontrol vektor, drag header, dan tombol gembok. Mendukung **EN / ID**.
- **`sholat-hud`** — Jadwal sholat harian, tanggal Hijriah & countdown dengan **deteksi lokasi terdekat otomatis** (`ipwho.is` → Aladhan API, otomatis `method=20` Kemenag RI untuk Indonesia), cache offline harian, pengingat adzan, drag header, dan tombol gembok. Mendukung **EN / ID**.

### Velvet Bento — Preview Animasi

<p align="center">
  <img src="assets/velvet-bento-demo.gif" alt="Demo animasi Velvet Bento menampilkan Clawd berjalan, berpikir, melambai, dan tidur" width="520" />
</p>

### Antigravity Terminal — Preview Animasi

<p align="center">
  <img src="assets/antigravity-terminal-demo.gif" alt="Demo animasi Antigravity Terminal menampilkan mode FLOAT, THINK, BOOST, dan DRIFT" width="560" />
</p>

### Claude Terminal — Preview Animasi

<p align="center">
  <img src="assets/claude-terminal-demo.gif" alt="Demo animasi Claude Terminal menampilkan Clawd berjalan, berpikir, melambai, dan tidur" width="560" />
</p>

### Pomo Desk — Preview Animasi

<p align="center">
  <img src="assets/pomo-desk-demo.gif" alt="Demo animasi Pomo Desk menampilkan tanaman tumbuh dari Biji sampai Mekar" width="520" />
</p>

### Sholat HUD — Preview Animasi

<p align="center">
  <img src="assets/sholat-hud-demo.gif" alt="Demo animasi Sholat HUD menampilkan countdown dan sorotan waktu sholat" width="560" />
</p>

> *Clawd* dan karakter Zero-G *Antigravity* adalah widget komunitas tidak resmi yang terinspirasi dari Claude Code dan Google Antigravity.

---

## Panduan Pemasangan per Perangkat

<details open>
<summary><b>1. Linux Wayland — niri, Hyprland, Sway, River, Labwc, Wayfire</b></summary>

Edisi native **GTK3 + GtkLayerShell + PyCairo** (paling ringan & terintegrasi penuh).

#### Langkah 1 — Install dependensi sistem

| Distro | Perintah |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux / EndeavourOS / Manjaro** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian / Pop!_OS** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

*(Opsional: `playerctl` untuk kartu media MPRIS pada Velvet Bento; `nmcli` dari NetworkManager untuk menampilkan nama WiFi.)*

#### Langkah 2 — Unduh paket satu widget (atau clone semua)

**Dari Releases (1 widget saja):**
```bash
tar -xzf claude-terminal-wayland.tar.gz
cd claude-terminal-wayland
./widgets/claude-terminal/run.sh
```

**Atau dari Git (semua widget):**
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

./widgets/velvet-bento/run.sh
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Mode demo / pilih bahasa
./widgets/velvet-bento/run.sh --demo --lang id
./widgets/claude-terminal/run.sh --demo --lang en
```

#### Langkah 3 — Atur konfigurasi (opsional)

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json

# Pola yang sama untuk:
# ~/.config/antigravity-terminal/config.json
# ~/.config/claude-terminal/config.json
```

#### Langkah 4 — Autostart & shortcut toggle

**niri** (`~/.config/niri/config.kdl`):
```kdl
spawn-sh-at-startup "/path/to/wayland-widgets/widgets/velvet-bento/run.sh"
binds {
    Mod+Shift+H { spawn-sh "/path/to/wayland-widgets/widgets/velvet-bento/toggle.sh"; }
    Mod+Shift+A { spawn-sh "/path/to/wayland-widgets/widgets/antigravity-terminal/toggle.sh"; }
    Mod+Shift+C { spawn-sh "/path/to/wayland-widgets/widgets/claude-terminal/toggle.sh"; }
}
```

**Hyprland** (`~/.config/hypr/hyprland.conf`):
```ini
exec-once = /path/to/wayland-widgets/widgets/velvet-bento/run.sh
bind = SUPER SHIFT, H, exec, /path/to/wayland-widgets/widgets/velvet-bento/toggle.sh
```

**Sway** (`~/.config/sway/config`):
```text
exec /path/to/wayland-widgets/widgets/velvet-bento/run.sh
bindsym $mod+Shift+h exec /path/to/wayland-widgets/widgets/velvet-bento/toggle.sh
```

</details>

<details>
<summary><b>2. Windows 10 / 11</b></summary>

#### Cara A — Paling Mudah: Download `.exe` (Tanpa Install Python)
1. Buka halaman [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases).
2. Unduh widget yang diinginkan:
   - `velvet-bento-windows-x86_64.exe`
   - `antigravity-terminal-windows-x86_64.exe`
   - `claude-terminal-windows-x86_64.exe`
   - `pomo-desk-windows-x86_64.exe`
   - `sholat-hud-windows-x86_64.exe`
3. Klik dua kali file `.exe` untuk langsung menjalankan.

> **Catatan Windows SmartScreen:** Karena file `.exe` di-build otomatis lewat GitHub Actions tanpa sertifikat *code-signing* berbayar, Windows mungkin menampilkan *"Windows protected your PC"*. Klik **More info → Run anyway** selama diunduh langsung dari halaman Releases repo ini.

#### Cara B — Jalankan dari Source Python
1. Install **Python 3.10+** dari [python.org](https://www.python.org/downloads/) (centang *Add Python to PATH*).
2. Buka **PowerShell** atau **Command Prompt**:
   ```powershell
   git clone https://github.com/LathifNurHidayat/wayland-widgets.git
   cd wayland-widgets
   pip install -r platforms/qt/requirements.txt

   python platforms\qt\velvet_bento_qt.py
   # atau
   python platforms\qt\antigravity_qt.py
   # atau
   python platforms\qt\claude_qt.py
   ```

#### Cara C — Build Kelima `.exe` Sendiri secara Lokal
```bat
cd platforms\qt
build_windows.bat
```
Hasil build tersimpan di `platforms\qt\dist\*-windows-x86_64.exe`.

#### Autostart Saat Login Windows
1. Tekan `Win + R`, ketik `shell:startup`, lalu tekan **Enter**.
2. Taruh *shortcut* ke file `.exe` widget pilihanmu di dalam folder Startup tersebut.

#### Lokasi Konfigurasi & Bahasa (`id` / `en`)
Tersimpan otomatis di:
- `%APPDATA%\velvet-bento\config.json`
- `%APPDATA%\antigravity-terminal\config.json`
- `%APPDATA%\claude-terminal\config.json`

Contoh (`velvet-bento` Bahasa Indonesia & menyembunyikan kartu media kosong di Windows):
```json
{
  "language": "id",
  "opacity": 0.56,
  "show_media": false,
  "locked": false
}
```

</details>

<details>
<summary><b>3. Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint</b></summary>

GNOME (Mutter) dan sesi X11 murni tidak mendukung `wlr-layer-shell`, jadi gunakan **edisi Qt (`PySide6`)** masing-masing widget.

#### Cara A — Download Paket Binary Standalone (Per Widget)
1. Unduh paket widget pilihanmu dari [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases):
   - `velvet-bento-linux-qt-x86_64.tar.gz`
   - `antigravity-terminal-linux-qt-x86_64.tar.gz`
   - `claude-terminal-linux-qt-x86_64.tar.gz`
   - `pomo-desk-linux-qt-x86_64.tar.gz`
   - `sholat-hud-linux-qt-x86_64.tar.gz`
2. Ekstrak dan jalankan (contoh `claude-terminal`):
   ```bash
   tar -xzf claude-terminal-linux-qt-x86_64.tar.gz
   cd claude-terminal-linux-qt-x86_64
   chmod +x claude-terminal
   ./claude-terminal
   ```
   *(Di Ubuntu 24.04+ / Debian minimal, jika muncul error `xcb-cursor`, jalankan `sudo apt install libxcb-cursor0`.)*

#### Cara B — Jalankan dari Source (`venv`)
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets
python3 -m venv .venv
source .venv/bin/activate
pip install -r platforms/qt/requirements.txt

python platforms/qt/velvet_bento_qt.py
# atau antigravity_qt.py / claude_qt.py
```

#### Autostart (file `.desktop`)
Buat file `~/.config/autostart/<widget>.desktop`:
```ini
[Desktop Entry]
Type=Application
Name=Claude Terminal Widget
Exec=/path/lengkap/ke/claude-terminal
Terminal=false
```

</details>

---

## Cara Menggunakan Widget

- **Geser posisi:** Tarik (*drag*) langsung dari bagian **header bar** — posisi tersimpan otomatis ke `config.json`.
- **Kunci / buka posisi:** Klik ikon **gembok kecil** di sisi kanan header bar.
- **Ganti mode animasi secara manual:** Klik bagian isi kartu terminal (animasi juga berganti otomatis secara berkala).
- **Opsi argumen CLI (semua widget):**

| Flag | Contoh | Fungsi |
| --- | --- | --- |
| `--demo` | `--demo` | Menampilkan data contoh anonim (aman untuk screenshot) |
| `--lang` | `--lang id` / `--lang en` | Memaksa pilihan bahasa tanpa mengubah `config.json` |

---

## Troubleshooting (FAQ)

| Masalah | Solusi |
| --- | --- |
| **Windows muncul *"Windows protected your PC"*** | `.exe` hasil PyInstaller belum di-*code-sign*. Klik **More info → Run anyway** (pastikan dari halaman Releases repo ini). |
| **Linux Wayland error `libgtk-layer-shell.so.0`** | Install paket `gtk-layer-shell` sesuai distro, lalu jalankan lewat `./widgets/<nama>/run.sh`. |
| **Widget tidak menempel di GNOME / X11** | GNOME/Mutter dan X11 tidak mendukung `wlr-layer-shell`. Gunakan file **`<widget>-linux-qt-x86_64.tar.gz`**. |
| **Binary Qt error `xcb` di Ubuntu 24.04+** | Jalankan `sudo apt install libxcb-cursor0`, lalu coba lagi. |
| **Kartu Media `velvet-bento` tertulis `Tidak ada pemutar` di Windows** | `playerctl` hanya tersedia di Linux. Atur `"show_media": false` di `%APPDATA%\velvet-bento\config.json` bila ingin menyembunyikannya. |
| **`agy` / `claude` terbaca `Not installed`** | Widget membaca perintah `agy --version` / `claude --version` dari `PATH` sistem. |
| **Widget keluar layar setelah lepas monitor eksternal** | Reset `x`/`y` (Qt) atau `margin_top`/`margin_left` (Wayland) di `config.json`, atau hapus file config untuk kembali ke default. |

---

## Build & Rilis Otomatis (GitHub Actions)

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — validasi otomatis sintaks Python, JSON config, skrip shell, dan YAML workflow pada push/PR.
- [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) — matrix build untuk **15 paket terpisah** (5 widget × Windows `.exe`, Linux Qt `tar.gz`, Wayland `tar.gz`), menghasilkan `SHA256SUMS.txt`, dan auto-publish ke halaman **Releases** saat mendorong tag `v*`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Lisensi

[MIT](LICENSE) © 2026 LathifNurHidayat
