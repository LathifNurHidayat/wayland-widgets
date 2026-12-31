"""Cross-platform system info readers (Linux & Windows, stdlib only)."""

import getpass
import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path


def _cmd_first_line(cmd):
    if shutil.which(cmd[0]) is None:
        return None
    try:
        kwargs = {"capture_output": True, "text": True, "timeout": 1.5, "check": False}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(cmd, **kwargs)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def get_user_host():
    return f"{getpass.getuser()}@{socket.gethostname()}"


def get_os_name():
    if os.name == "nt":
        return f"Windows {platform.release()}"
    os_release = Path("/etc/os-release")
    if os_release.exists():
        for line in os_release.read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"').split(" (", 1)[0]
    return f"{platform.system()} {platform.release()}"


def get_wm_name():
    if os.name == "nt":
        return f"DWM (Windows {platform.version().split('.')[0]})"
    if os.environ.get("NIRI_SOCKET"):
        return _cmd_first_line(["niri", "--version"]) or "niri"
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "Hyprland"
    if os.environ.get("SWAYSOCK"):
        return _cmd_first_line(["sway", "--version"]) or "Sway"
    return os.environ.get("XDG_CURRENT_DESKTOP", "").strip() or "Desktop"


def get_kernel():
    return platform.release()


def get_shell():
    if os.name == "nt":
        if os.environ.get("PSModulePath"):
            return "PowerShell"
        return os.path.basename(os.environ.get("COMSPEC", "cmd.exe"))
    return os.path.basename(os.environ.get("SHELL", "")) or "sh"


def get_agy_version(missing_label="Not installed"):
    ver = _cmd_first_line(["agy", "--version"])
    if ver:
        return ver if ver.lower().startswith("agy") else f"agy {ver}"
    return missing_label


def get_claude_version(missing_label="Not installed"):
    ver = _cmd_first_line(["claude", "--version"])
    if ver:
        return ver
    return missing_label


def get_power_label(not_charging_label="AC · Not charging"):
    if os.name == "nt":
        return "AC"
    ps_dir = Path("/sys/class/power_supply")
    if not ps_dir.exists():
        return "AC"
    bat_dir = None
    for entry in sorted(ps_dir.glob("BAT*")):
        if (entry / "status").exists():
            bat_dir = entry
            break
    if bat_dir is None:
        return "AC"
    status = (bat_dir / "status").read_text(encoding="utf-8").strip()
    watts = None
    if (bat_dir / "power_now").exists():
        watts = int((bat_dir / "power_now").read_text(encoding="utf-8").strip()) / 1_000_000
    elif (bat_dir / "current_now").exists() and (bat_dir / "voltage_now").exists():
        cur = int((bat_dir / "current_now").read_text(encoding="utf-8").strip())
        vol = int((bat_dir / "voltage_now").read_text(encoding="utf-8").strip())
        watts = (cur * vol) / 1_000_000_000_000
    if watts is not None and watts > 0.1:
        return f"{status} · {watts:.1f}W"
    if status == "Not charging":
        return not_charging_label
    return status


def get_network_info(offline_label="Offline"):
    ssid = None
    if os.name == "nt":
        out = _cmd_first_line(["netsh", "wlan", "show", "interfaces"])
        if out is None:
            try:
                res = subprocess.run(
                    ["netsh", "wlan", "show", "interfaces"],
                    capture_output=True, text=True, timeout=1.5, check=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if res.returncode == 0:
                    for line in res.stdout.splitlines():
                        parts = line.split(":", 1)
                        if len(parts) == 2 and parts[0].strip().lower() == "ssid":
                            ssid = parts[1].strip()
                            break
            except (OSError, subprocess.SubprocessError):
                pass
    else:
        try:
            res = subprocess.run(
                ["nmcli", "-t", "-f", "TYPE,NAME", "connection", "show", "--active"],
                capture_output=True, text=True, timeout=1.5, check=False,
            )
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    if line.startswith("802-11-wireless:") or line.startswith("802-3-ethernet:"):
                        ssid = line.split(":", 1)[1].strip()
                        break
        except (OSError, subprocess.SubprocessError):
            pass

    ip_addr = None
    if os.name == "nt":
        try:
            ip_addr = socket.gethostbyname(socket.gethostname())
            if ip_addr.startswith("127."):
                ip_addr = None
        except OSError:
            pass
    else:
        try:
            res = subprocess.run(
                ["ip", "-4", "-brief", "addr", "show", "scope", "global"],
                capture_output=True, text=True, timeout=1.5, check=False,
            )
            if res.returncode == 0:
                for line in res.stdout.splitlines():
                    parts = line.split()
                    if len(parts) >= 3 and parts[1] == "UP":
                        ip_addr = parts[2].split("/", 1)[0]
                        break
        except (OSError, subprocess.SubprocessError):
            pass

    return ssid or offline_label, ip_addr or "—"
