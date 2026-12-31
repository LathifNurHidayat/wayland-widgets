# wayland-widgets

> [English](README.md) · **[Bahasa Indonesia](README.id.md)**

[![CI](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/ci.yml)
[![Build & Release](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml/badge.svg)](https://github.com/LathifNurHidayat/wayland-widgets/actions/workflows/build-release.yml)
[![Latest Release](https://img.shields.io/github/v/release/LathifNurHidayat/wayland-widgets?label=Release)](https://github.com/LathifNurHidayat/wayland-widgets/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-c4b5fd.svg)](LICENSE)

Koleksi widget desktop ringan dan portabel untuk **Linux Wayland** (`niri`, `Hyprland`, `Sway`, `River`, `Labwc`, `Wayfire`), **Linux X11 / GNOME / KDE / XFCE**, dan **Windows 10/11** — tanpa Electron dan hemat resource.

---

## Daftar Widget

| Widget | Isi & Fitur | Platform |
| --- | --- | --- |
| [`velvet-bento`](widgets/velvet-bento/) | Dashboard kaca transparan: **Jam & Cuaca live**, **4 ring gauge Cairo** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Kalender**, **Now Playing (MPRIS)**, dan **mini-terminal `Clawd` bergerak** (`WALK` / `THINK` / `WAVE` / `SLEEP`) + info sistem asli gaya `fastfetch`. **EN / ID**. | Linux Wayland (`wlr-layer-shell`) |
| [`antigravity-terminal`](widgets/antigravity-terminal/) | Widget mini-terminal standalone (1 kartu) dengan **karakter Zero-G Antigravity hidup** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), 3 orb agen mengorbit, info sistem asli, dan deteksi versi `agy` CLI. **EN / ID**. | Wayland, Windows 10/11, Linux X11/GNOME |
| [`claude-terminal`](widgets/claude-terminal/) | Widget mini-terminal standalone (1 kartu) dengan maskot pixel-art **`Clawd`** (`WALK` / `THINK` / `WAVE` / `SLEEP`), info sistem asli, deteksi versi `claude` CLI, drag header, dan tombol gembok. **EN / ID**. | Wayland, Windows 10/11, Linux X11/GNOME |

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

> *Clawd* dan karakter Zero-G *Antigravity* adalah widget komunitas tidak resmi yang terinspirasi dari Claude Code dan Google Antigravity.

---

## Pilih Versi Sesuai Perangkatmu

| Perangkat / Desktop | Edisi yang Disarankan | Unduhan / Folder |
| --- | --- | --- |
| **Linux Wayland** (`niri`, `Hyprland`, `Sway`, `River`, `Labwc`, `Wayfire`) | Native **GTK3 + GtkLayerShell + PyCairo** *(paling ringan)* | Clone repo atau [`wayland-source` tar.gz](https://github.com/LathifNurHidayat/wayland-widgets/releases) → `widgets/*` |
| **Windows 10 / 11** | **`.exe` standalone** *(tanpa install Python)* atau source **PySide6** | [`antigravity-terminal.exe` / `claude-terminal.exe`](https://github.com/LathifNurHidayat/wayland-widgets/releases) atau `platforms/qt/` |
| **Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint** | Binary **Linux Qt standalone** atau source **PySide6** | [`wayland-widgets-linux-qt-x86_64.tar.gz`](https://github.com/LathifNurHidayat/wayland-widgets/releases) atau `platforms/qt/` |
| **macOS** | Belum diuji / didukung resmi | — |

---

## Panduan Pemasangan per Perangkat

<details open>
<summary><b>1. Linux Wayland — niri, Hyprland, Sway, River, Labwc, Wayfire</b></summary>

#### Langkah 1 — Install dependensi sistem

| Distro | Perintah |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux / EndeavourOS / Manjaro** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian / Pop!_OS** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

*(Opsional: `playerctl` untuk kartu media MPRIS pada Velvet Bento; `nmcli` dari NetworkManager untuk menampilkan nama WiFi.)*

#### Langkah 2 — Download & jalankan

```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

# Jalankan Velvet Bento (auto-detect libgtk-layer-shell.so.0 lintas distro)
./widgets/velvet-bento/run.sh

# Atau jalankan widget mini-terminal standalone
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Coba mode demo (data anonim) atau paksa pilihan bahasa
./widgets/velvet-bento/run.sh --demo --lang id
./widgets/claude-terminal/run.sh --demo --lang en
```

#### Langkah 3 — Atur konfigurasi (opsional)

Salin file contoh konfigurasi:

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json

# Pola yang sama untuk widget standalone:
# ~/.config/antigravity-terminal/config.json
# ~/.config/claude-terminal/config.json
```

Lihat daftar opsi lengkap pada README masing-masing widget: [`velvet-bento`](widgets/velvet-bento/README.md), [`antigravity-terminal`](widgets/antigravity-terminal/README.md), [`claude-terminal`](widgets/claude-terminal/README.md).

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
2. Unduh `antigravity-terminal.exe` dan/atau `claude-terminal.exe` (bisa dicek keasliannya dengan `SHA256SUMS.txt`).
3. Klik dua kali file `.exe` untuk langsung menjalankan widget.

> **Catatan Windows SmartScreen:** Karena file `.exe` di-build otomatis lewat GitHub Actions tanpa sertifikat *code-signing* berbayar, Windows mungkin memunculkan peringatan *"Windows protected your PC"*. Klik **More info → Run anyway** selama file diunduh langsung dari halaman Releases repo ini.

#### Cara B — Jalankan dari Source Python
1. Install **Python 3.10+** dari [python.org](https://www.python.org/downloads/) (centang *Add Python to PATH*).
2. Buka **PowerShell** atau **Command Prompt**:
   ```powershell
   git clone https://github.com/LathifNurHidayat/wayland-widgets.git
   cd wayland-widgets
   pip install -r platforms/qt/requirements.txt

   python platforms\qt\antigravity_qt.py
   # atau
   python platforms\qt\claude_qt.py
   ```

#### Cara C — Build `.exe` Sendiri secara Lokal
```bat
cd platforms\qt
build_windows.bat
```
File hasil build ada di `platforms\qt\dist\antigravity-terminal.exe` dan `platforms\qt\dist\claude-terminal.exe`.

#### Autostart Saat Login Windows
1. Tekan `Win + R`, ketik `shell:startup`, lalu tekan **Enter**.
2. Buat *shortcut* ke `antigravity-terminal.exe` atau `claude-terminal.exe` di dalam folder Startup tersebut.

#### Lokasi Konfigurasi & Bahasa (`id` / `en`)
Pengaturan disimpan otomatis di:
- `%APPDATA%\antigravity-terminal\config.json`
- `%APPDATA%\claude-terminal\config.json`

Contoh mengubah bahasa ke Indonesia & mengatur transparansi:
```json
{
  "language": "id",
  "opacity": 0.56,
  "locked": false
}
```

</details>

<details>
<summary><b>3. Linux X11 / GNOME / KDE / XFCE / Cinnamon / Linux Mint</b></summary>

GNOME (Mutter) dan sesi X11 murni tidak mendukung `wlr-layer-shell`, jadi gunakan **edisi Qt (`PySide6`)**.

#### Cara A — Download Binary Standalone
1. Unduh `wayland-widgets-linux-qt-x86_64.tar.gz` dari halaman [**Releases**](https://github.com/LathifNurHidayat/wayland-widgets/releases).
2. Ekstrak dan jalankan:
   ```bash
   tar -xzf wayland-widgets-linux-qt-x86_64.tar.gz
   cd wayland-widgets-linux-qt-x86_64
   chmod +x antigravity-terminal claude-terminal

   ./claude-terminal
   # atau
   ./antigravity-terminal
   ```
   *(Di Ubuntu 24.04+ / Debian minimal, jika muncul error `xcb-cursor`, jalankan `sudo apt install libxcb-cursor0`.)*

#### Cara B — Jalankan dari Source (`venv`)
```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets
python3 -m venv .venv
source .venv/bin/activate
pip install -r platforms/qt/requirements.txt

python platforms/qt/claude_qt.py
# atau
python platforms/qt/antigravity_qt.py
```

#### Autostart (file `.desktop`)
Buat file `~/.config/autostart/claude-terminal.desktop`:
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
| **Windows muncul *"Windows protected your PC"*** | `.exe` hasil PyInstaller belum di-*code-sign*. Klik **More info → Run anyway** (pastikan berasal dari halaman Releases repo ini). |
| **Linux Wayland error `libgtk-layer-shell.so.0`** | Pastikan paket `gtk-layer-shell` sudah terpasang sesuai distro, lalu jalankan lewat `./widgets/<nama>/run.sh` (otomatis mendeteksi & preload library). |
| **Widget tidak menempel di GNOME / X11** | GNOME/Mutter dan X11 tidak mendukung `wlr-layer-shell`. Gunakan **edisi Qt** (`platforms/qt/` atau `linux-qt-x86_64.tar.gz`). |
| **Binary Qt error `xcb` di Ubuntu 24.04+** | Install `sudo apt install libxcb-cursor0`, lalu jalankan ulang. |
| **`agy` / `claude` terbaca `Not installed`** | Widget membaca perintah `agy --version` / `claude --version` dari `PATH`. Pastikan lokasi CLI tersebut sudah masuk ke `PATH` sistem. |
| **Widget keluar layar setelah lepas monitor eksternal** | Buka `config.json` widget lalu reset `x`/`y` (Qt) atau `margin_top`/`margin_left` (Wayland), atau hapus file config untuk kembali ke default. |

---

## Build & Rilis Otomatis (GitHub Actions)

Repositori ini menyediakan 2 workflow:
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — otomatis berjalan tiap push/PR ke `main` (validasi sintaks Python, JSON config, skrip shell, dan YAML workflow).
- [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) — membangun:
  - `windows-widgets-exe` (`antigravity-terminal.exe` & `claude-terminal.exe`)
  - `linux-qt-widgets` (`wayland-widgets-linux-qt-x86_64.tar.gz`)
  - `wayland-source` (`wayland-widgets-wayland-source.tar.gz`)

**Memicu build uji coba manual:** `GitHub → Actions → Build & Release → Run workflow`.

**Membuat rilis baru otomatis (setelah push ke `main`):**
```bash
git tag v1.0.0
git push origin v1.0.0
```
GitHub Actions akan membangun paket Windows & Linux, membuat `SHA256SUMS.txt`, dan mempublikasikannya langsung ke halaman **Releases**.

---

## Menambah Widget Baru

Tambahkan kreasi widget barumu di folder `widgets/<nama-widget>/` dengan `widget.py`, `run.sh`, `config.example.json`, dan `README.md` masing-masing agar repositori tetap rapi.

## Lisensi

[MIT](LICENSE) © 2026 LathifNurHidayat
