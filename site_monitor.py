#!/usr/bin/env python3
"""Website monitor.

Checks a list of websites on a schedule. After 2 failed checks in a row it posts a
JSON "DOWN" alert to a webhook, and it posts one "UP" message when the site recovers.
Standard library only (Python 3.8+).

Settings are read from config.json (copy config.example.json and edit it).
The webhook address can also be given in the WEBHOOK_URL environment variable.
"""
import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

DEFAULTS = {
    "sites": ["https://www.apple.com", "https://www.wikipedia.org", "https://www.example.com"],
    "webhook_url": "",
    "interval_seconds": 300,   # 5 minutes
    "fails_before_alert": 2,   # consecutive failures before a DOWN alert
    "timeout_seconds": 10,
    "log_file": "site_monitor.log",
}


def load_config(path="config.json"):
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    cfg["webhook_url"] = os.environ.get("WEBHOOK_URL", cfg["webhook_url"])
    return cfg


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def check(url, timeout):
    """Return (ok, detail). OK = HTTP status below 400 within the timeout."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "site-monitor/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status < 400, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, type(e).__name__ + ": " + str(e)[:120]


def send(cfg, event, site, detail):
    """Post one alert to the webhook. Returns True if it was delivered."""
    if not cfg["webhook_url"]:
        logging.error("no webhook_url set - %s alert for %s not sent", event, site)
        return False
    payload = {"event": event, "site": site, "detail": detail, "time_utc": now()}
    req = urllib.request.Request(cfg["webhook_url"], data=json.dumps(payload).encode(),
                                 method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=cfg["timeout_seconds"]) as r:
            logging.info("webhook %s sent for %s (HTTP %s)", event, site, r.status)
            return True
    except Exception as e:
        logging.error("webhook %s FAILED for %s: %s", event, site, e)
        return False


def run_once(cfg, state):
    for site in cfg["sites"]:
        ok, detail = check(site, cfg["timeout_seconds"])
        st = state.setdefault(site, {"fails": 0, "down": False})
        if ok:
            logging.info("UP %s %s", site, detail)
            if st["down"]:
                send(cfg, "UP", site, f"recovered: {detail}")  # one "back up" message
            st["fails"], st["down"] = 0, False
        else:
            st["fails"] += 1
            logging.warning("FAIL %s %s (consecutive=%d)", site, detail, st["fails"])
            if st["fails"] >= cfg["fails_before_alert"] and not st["down"]:
                send(cfg, "DOWN", site, f"{st['fails']} failed checks in a row: {detail}")
                st["down"] = True  # alert only once per outage


def main():
    cfg = load_config()
    logging.basicConfig(filename=cfg["log_file"], level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    if "--test-alert" in sys.argv:  # sends a sample alert to prove the webhook works
        ok = send(cfg, "TEST", "https://test.invalid", "test alert from site_monitor.py")
        print("test alert sent" if ok else "test alert NOT sent - see " + cfg["log_file"])
        sys.exit(0 if ok else 1)
    state = {}
    logging.info("monitor started for %s", ", ".join(cfg["sites"]))
    if "--once" in sys.argv:  # one round of checks, then stop (useful with a scheduler)
        run_once(cfg, state)
        return
    while True:
        run_once(cfg, state)
        time.sleep(cfg["interval_seconds"])


if __name__ == "__main__":
    main()
