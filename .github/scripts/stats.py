"""Download the site's GoatCounter stats and save them encrypted.

Runs in the "Stats" GitHub Action. It needs two repository secrets:
  GOATCOUNTER_TOKEN  API key from GoatCounter (Settings -> API, "Read statistics")
  STATS_PASSWORD     the password typed on saraseu.com/stats to open the data

The output (stats.json) holds only ciphertext: AES-256-GCM with a key derived
from STATS_PASSWORD (PBKDF2-SHA256), the same scheme /stats.html decrypts with
WebCrypto. Without the password the file says nothing.
"""

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

SITE = "https://saraseu.goatcounter.com"
TZ = ZoneInfo("Europe/Rome")
SINCE = date(2026, 12, 2)  # tracking started
ITERATIONS = 250_000
PAGES = ["toprefs", "locations", "sizes", "browsers", "systems"]


def api(path, params, token, tries=0):
    url = f"{SITE}/api/v0/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "saraseu-stats",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429 and tries < 5:
            time.sleep(1.5)
            return api(path, params, token, tries + 1)
        body = e.read().decode("utf-8", "replace")[:300]
        sys.exit(f"GoatCounter {path}: HTTP {e.code}: {body}")
    finally:
        time.sleep(0.3)  # the API allows 4 requests a second


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    token = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    password = os.environ.get("STATS_PASSWORD", "")
    if not token or not password:
        sys.exit("Set the GOATCOUNTER_TOKEN and STATS_PASSWORD repository secrets.")

    now = datetime.now(TZ)
    today = now.date()
    end = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

    starts = {
        "today": today,
        "7": today - timedelta(days=6),
        "30": today - timedelta(days=29),
        "all": SINCE,
    }
    out = {"generated": iso(now), "ranges": {}}
    done = {}
    for key, start_day in starts.items():
        start_day = max(start_day, SINCE)
        if start_day in done:  # e.g. "30" and "all" in the first month
            out["ranges"][key] = done[start_day]
            continue
        start = datetime(start_day.year, start_day.month, start_day.day, tzinfo=TZ)
        params = {"start": iso(start), "end": iso(end)}
        r = {"start": start_day.isoformat()}
        r["total"] = api("stats/total", params, token)
        r["hits"] = api("stats/hits", {**params, "limit": 100}, token)
        for page in PAGES:
            r[page] = api(f"stats/{page}", {**params, "limit": 10}, token)
        out["ranges"][key] = done[start_day] = r

    salt = os.urandom(16)
    iv = os.urandom(12)
    key = PBKDF2HMAC(hashes.SHA256(), 32, salt, ITERATIONS).derive(password.encode("utf-8"))
    data = AESGCM(key).encrypt(iv, json.dumps(out, separators=(",", ":")).encode("utf-8"), None)
    b64 = lambda b: base64.b64encode(b).decode("ascii")
    enc = {"v": 1, "iterations": ITERATIONS, "salt": b64(salt), "iv": b64(iv), "data": b64(data)}

    with open("stats.json", "w") as f:
        json.dump(enc, f)
    print(f"stats.json written ({len(data)} bytes encrypted), generated {out['generated']}")


if __name__ == "__main__":
    main()
