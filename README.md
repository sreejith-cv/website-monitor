# Website monitor

A small Python tool that checks websites on a schedule and sends an alert to a webhook
when one goes down, and again when it comes back.

- Checks each site every 5 minutes (changeable).
- Sends a **DOWN** alert only after 2 failed checks in a row, so one slow reply does not raise a false alarm.
- Sends the DOWN alert once per outage, not on every failed check.
- Sends one **UP** message when the site recovers.
- Writes every check to `site_monitor.log`.
- Uses the Python standard library only. Nothing to install.

## Set up

1. Install Python 3.8 or newer.
2. Copy `config.example.json` to `config.json`.
3. Put your webhook address in `webhook_url` (for a quick test, https://webhook.site gives you one), and change `sites` to the websites you want to watch.

`config.json` is listed in `.gitignore`, so your webhook address is never uploaded.
You can also give the address in an environment variable named `WEBHOOK_URL`.

## Run

```
python3 site_monitor.py                # runs until stopped, checks every 5 minutes
python3 site_monitor.py --test-alert   # sends one TEST message to prove the webhook works
python3 site_monitor.py --once         # one round of checks, then stops
```

Run it in the background:

- Windows: Task Scheduler, trigger "At startup", action `python site_monitor.py`
- macOS / Linux: `nohup python3 site_monitor.py &`, or a launchd / systemd service

## Example alert

```json
{"event": "DOWN", "site": "https://www.example.com",
 "detail": "2 failed checks in a row: HTTP 503", "time_utc": "2026-11-20T10:05:00+00:00"}
```

## How it was tested

- `python3 -m unittest -v` runs four tests of the alert rules with no internet needed: no alert after one failure, one DOWN after two failures (not repeated), one UP on recovery, and nothing sent for a single blip.
- `--test-alert`: the TEST message arrived at the webhook.

## How it was built

I wrote the specification (what to check, when to alert, what to log) and built the script with an AI coding assistant (Claude).
The tests above are how the result is checked before it is used.

## Author

Sreejith Chempadathil - https://sreejith.cv
