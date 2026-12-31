# wayland-widgets

> [English](README.md) · **[Bahasa Indonesia](README.id.md)**

Koleksi widget desktop ringan dan portabel untuk compositor Wayland berbasis `wlr-layer-shell` (**niri**, **Hyprland**, **Sway**, **River**, **Labwc**, **Wayfire**) — dibangun dengan **GTK3 + GtkLayerShell + PyCairo**, tanpa Electron dan hemat resource.

---

## Daftar Widget

| Widget | Isi & Fitur | Preview |
| --- | --- | --- |
| [`velvet-bento`](widgets/velvet-bento/) | Dashboard kaca transparan: **Jam & Cuaca live**, **4 ring gauge Cairo** (`CPU`/`RAM`/`DISK`/`BAT`), **Mini Kalender**, **Now Playing (MPRIS)**, dan **mini-terminal `Clawd` bergerak** (`WALK` / `THINK` / `WAVE` / `SLEEP`) + info sistem asli gaya `fastfetch`. Mendukung **EN / ID**. | Di bawah |
| [`antigravity-terminal`](widgets/antigravity-terminal/) | Widget mini-terminal standalone (1 kartu) dengan **karakter Zero-G Antigravity hidup** (`FLOAT` / `THINK` / `BOOST` / `DRIFT`), 3 orb agen mengorbit, info sistem asli, dan deteksi versi `agy` CLI. Mendukung **EN / ID**. | Di bawah |
| [`claude-terminal`](widgets/claude-terminal/) | Widget mini-terminal standalone (1 kartu) dengan maskot pixel-art **`Clawd`** (`WALK` / `THINK` / `WAVE` / `SLEEP`), info sistem asli, deteksi versi `claude` CLI, drag header, dan tombol gembok. Mendukung **EN / ID**. | Di bawah |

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

## Kebutuhan Sistem

- Compositor Wayland yang mendukung `wlr-layer-shell` (`niri`, `Hyprland`, `Sway`, dll.)
  *(Belum didukung langsung di GNOME/Mutter maupun X11 murni.)*
- Python 3, `PyGObject` (GTK3), `gtk-layer-shell`, `PyCairo`
- Opsional: `playerctl` (kartu media MPRIS), `nmcli` (nama WiFi)

### Install Dependensi per Distro

| Distro | Perintah |
| --- | --- |
| **Fedora** | `sudo dnf install python3-gobject gtk3 gtk-layer-shell python3-cairo playerctl` |
| **Arch Linux** | `sudo pacman -S python-gobject gtk3 gtk-layer-shell python-cairo playerctl` |
| **Ubuntu / Debian** | `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 python3-cairo playerctl` |
| **openSUSE** | `sudo zypper install python3-gobject-Gdk typelib-1_0-Gtk-3_0 typelib-1_0-GtkLayerShell-0_1 python3-cairo playerctl` |

---

## Cara Pakai Cepat

```bash
git clone https://github.com/LathifNurHidayat/wayland-widgets.git
cd wayland-widgets

# Jalankan Velvet Bento (auto-detect libgtk-layer-shell.so.0 lintas distro)
./widgets/velvet-bento/run.sh

# Atau jalankan widget standalone Antigravity / Claude Terminal
./widgets/antigravity-terminal/run.sh
./widgets/claude-terminal/run.sh

# Atau coba mode demo (tanpa data asli) & pilih bahasa
./widgets/velvet-bento/run.sh --demo --lang id
./widgets/velvet-bento/run.sh --demo --lang en
```

### Konfigurasi

Salin contoh konfigurasi untuk mengatur bahasa (`"id"` atau `"en"`), nama sapaan, posisi, transparansi, dan kartu mana saja yang ditampilkan:

```bash
mkdir -p ~/.config/velvet-bento
cp widgets/velvet-bento/config.example.json ~/.config/velvet-bento/config.json
```

Lihat [`widgets/velvet-bento/README.md`](widgets/velvet-bento/README.md) untuk daftar lengkap opsi dan contoh autostart (`niri`, `Hyprland`, `Sway`).

---

## Dukungan Lintas Platform (Windows 10/11 & Linux X11 / GNOME)

- **Linux Wayland (`niri`, `Hyprland`, `Sway`, dll.):** Gunakan `widgets/*` (GTK3 + GtkLayerShell). Geser posisi widget langsung dari **header bar** — klik ikon gembok kecil untuk mengunci/membuka. Koordinat tersimpan otomatis ke `config.json`.
- **Windows 10/11 & Linux X11 / GNOME:** Gunakan [`platforms/qt/`](platforms/qt/) (edisi `PySide6`) dengan drag cursor native, tombol gembok, dan workflow **GitHub Actions** (`.github/workflows/build-windows.yml`) untuk build `antigravity-terminal.exe` otomatis.

## Menambah Widget Baru

Tambahkan kreasi widget barumu di folder `widgets/<nama-widget>/` dengan `widget.py`, `run.sh`, dan `README.md` masing-masing agar repositori tetap rapi.

## Lisensi

[MIT](LICENSE) © 2026 LathifNurHidayat
