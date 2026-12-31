"""Cross-platform prayer schedule helper (Aladhan API + auto IP geolocation, stdlib only)."""

import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

PRAYER_KEYS = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")

METHOD_BY_COUNTRY = {
    "ID": 20,  # Kementerian Agama Republik Indonesia
    "MY": 17,  # JAKIM Malaysia
    "SG": 11,  # MUIS Singapore
    "SA": 4,   # Umm al-Qura University, Makkah
    "TR": 13,  # Diyanet, Turkey
    "EG": 5,   # Egyptian General Authority
    "US": 2,   # ISNA
    "CA": 2,   # ISNA
    "GB": 3,   # MWL
}

METHOD_LABELS = {
    2: "ISNA",
    3: "MWL",
    4: "MAKKAH",
    5: "EGYPT",
    11: "MUIS",
    13: "DIYANET",
    17: "JAKIM",
    20: "KEMENAG",
}


def get_cache_path():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return base / "sholat-hud" / "schedule.json"


def method_label(method_id):
    return METHOD_LABELS.get(int(method_id), f"M{int(method_id)}")


def resolve_method(method_cfg, country_code=""):
    if isinstance(method_cfg, int) and method_cfg > 0:
        return method_cfg
    raw = str(method_cfg or "auto").strip().lower()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return METHOD_BY_COUNTRY.get((country_code or "").upper(), 3)


def detect_location(timeout=8):
    req = urllib.request.Request("https://ipwho.is/", headers={"User-Agent": "sholat-hud/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not data.get("success"):
        raise ValueError(data.get("message") or "Geolocation lookup failed")
    return {
        "city": str(data.get("city", "")).strip(),
        "country": str(data.get("country", "")).strip(),
        "country_code": str(data.get("country_code", "")).strip().upper(),
        "latitude": float(data["latitude"]),
        "longitude": float(data["longitude"]),
    }


def _clean_time(raw):
    return str(raw).strip().split(" ", 1)[0][:5]


def _cache_key(city, country, lat, lon, method_cfg):
    if city:
        return f"city:{city.lower()}|{country.lower()}|{method_cfg}"
    if lat is not None and lon is not None:
        return f"coord:{float(lat):.2f},{float(lon):.2f}|{method_cfg}"
    return f"auto|{method_cfg}"


def load_today_cache(city="", country="", method_cfg="auto", lat=None, lon=None):
    path = get_cache_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("date") != date.today().isoformat():
        return None
    if data.get("key") != _cache_key(city, country, lat, lon, method_cfg):
        return None
    if not isinstance(data.get("timings"), dict):
        return None
    data["from_cache"] = True
    return data


def _save_cache(payload):
    path = get_cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def fetch_prayer_times(city="", country="", method_cfg="auto", lat=None, lon=None, timeout=10):
    city = str(city or "").strip()
    country = str(country or "").strip()
    country_code = ""
    loc_label = city

    if lat is not None and lon is not None:
        use_lat, use_lon = float(lat), float(lon)
        method_id = resolve_method(method_cfg, "")
        url = f"https://api.aladhan.com/v1/timings?latitude={use_lat:.5f}&longitude={use_lon:.5f}&method={method_id}"
        loc_label = city or f"{use_lat:.2f}, {use_lon:.2f}"
    elif city:
        if country.lower() in ("indonesia", "id"):
            country_code = "ID"
        method_id = resolve_method(method_cfg, country_code)
        q_city = urllib.parse.quote(city)
        q_country = urllib.parse.quote(country)
        url = f"https://api.aladhan.com/v1/timingsByCity?city={q_city}&country={q_country}&method={method_id}"
    else:
        geo = detect_location(timeout=min(8, timeout))
        use_lat, use_lon = geo["latitude"], geo["longitude"]
        country_code = geo["country_code"]
        loc_label = geo["city"] or geo["country"]
        method_id = resolve_method(method_cfg, country_code)
        url = f"https://api.aladhan.com/v1/timings?latitude={use_lat:.5f}&longitude={use_lon:.5f}&method={method_id}"

    req = urllib.request.Request(url, headers={"User-Agent": "sholat-hud/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("code") != 200:
        raise ValueError(f"Aladhan API error code: {body.get('code')}")

    raw_t = body["data"]["timings"]
    timings = {k: _clean_time(raw_t[k]) for k in (*PRAYER_KEYS, "Sunrise")}
    hijri_obj = body["data"]["date"]["hijri"]
    hijri = f"{hijri_obj['day']} {hijri_obj['month']['en']} {hijri_obj['year']} H"

    payload = {
        "date": date.today().isoformat(),
        "key": _cache_key(city, country, lat, lon, method_cfg),
        "city": loc_label,
        "country_code": country_code,
        "method": method_id,
        "method_label": method_label(method_id),
        "timings": timings,
        "hijri": hijri,
        "from_cache": False,
    }
    _save_cache(payload)
    return payload


def _parse_hhmm(hhmm, base_date):
    hh, mm = hhmm.split(":", 1)
    return datetime(base_date.year, base_date.month, base_date.day, int(hh), int(mm))


def compute_next_prayer(timings, now=None):
    """Return (prev_key, next_key, remaining_sec, interval_progress, next_time_str)."""
    if now is None:
        now = datetime.now()
    today = now.date()
    schedule = [(k, _parse_hhmm(timings[k], today)) for k in PRAYER_KEYS]

    for i, (key, dt) in enumerate(schedule):
        if now < dt:
            if i == 0:
                prev_key = "Isha"
                prev_dt = _parse_hhmm(timings["Isha"], today - timedelta(days=1))
            else:
                prev_key, prev_dt = schedule[i - 1]
            total = max(1.0, (dt - prev_dt).total_seconds())
            prog = max(0.0, min(1.0, (now - prev_dt).total_seconds() / total))
            rem = max(0.0, (dt - now).total_seconds())
            return prev_key, key, rem, prog, timings[key]

    # After Isha -> next prayer is tomorrow's Fajr
    prev_key, prev_dt = schedule[-1]
    next_dt = _parse_hhmm(timings["Fajr"], today + timedelta(days=1))
    total = max(1.0, (next_dt - prev_dt).total_seconds())
    prog = max(0.0, min(1.0, (now - prev_dt).total_seconds() / total))
    rem = max(0.0, (next_dt - now).total_seconds())
    return prev_key, "Fajr", rem, prog, timings["Fajr"]
