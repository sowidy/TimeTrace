# TimeTrace

[中文版 README.md](README.md)

A Windows desktop screen-time tracker that shows how much time you spend in each app, every day.

The client is a rework and extension of [DABIAN-afk/usagetime](https://github.com/DABIAN-afk/usagetime);
the website-statistics design takes reference from [Planshit/Tai](https://github.com/Planshit/Tai).
This repository is [sowidy/TimeTrace](https://github.com/sowidy/TimeTrace), maintained independently
of both upstream projects.
New builds use `TimeTrace.exe`, `%APPDATA%\TimeTrace`, and `TIMETRACE_*` config keys. The old
`UsageTracker` data directory, `USAGETIME_*` config keys, and browser-connection paths can still be
read for compatibility, and upgrading does not move the database automatically.
For sources, licenses, and license items still to be confirmed, see
[Third-Party Notices](THIRD_PARTY_NOTICES.md).

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![PySide6](https://img.shields.io/badge/UI-PySide6-4FC08D)
![License](https://img.shields.io/badge/License-MIT-green)

TimeTrace is split into three independent repositories, each able to work on its own:

- **Client** (this repository, `sowidy/TimeTrace`) — a PySide6 desktop app that collects usage
  time on the local machine, packaged as `TimeTrace.exe`. **It works fully without the server.**
  See **[client/README.md](client/README.md)**
- **Server** ([`sowidy/TimeTraceServer`](https://github.com/sowidy/TimeTraceServer)) — FastAPI +
  MySQL. It receives data uploaded by clients and sends daily / weekly report emails to
  subscribers.
- **Android app** ([`sowidy/AppTimeTrace`](https://github.com/sowidy/AppTimeTrace)) — an Android
  app that also uploads usage data to the server.

## Features

**Client** (details in [client/README.md](client/README.md#功能特性))

- **Real-time monitoring / smart idle detection** — checks the foreground window every second for
  precise timing, and automatically stops counting when no input is detected
- **Today / this-week stats** — 24-hour bar chart + 7-day trend chart
- **App ranking** — sorted by duration, with custom app-name mapping and multi-process merged stats
- **Accurate icons** — prefers the icon embedded in the program file, with shortcut support
- **No double counting** — only one instance is allowed to run
- **System tray / pause & resume / ignore list / start on boot**
- **Automatic export** — writes CSVs daily / weekly / monthly, stored in a year/month/day hierarchy
- **Subscribe to the daily report** — enter your email in Settings and the server will send report
  emails based on it (requires a self-hosted server with SMTP configured; see email examples in
  [TimeTraceServer](https://github.com/sowidy/TimeTraceServer))

- **Privacy** — no keystroke logging, no screenshots; app uploads contain only app names and
  durations, and website charts additionally require you to opt in to uploading domains, hourly
  usage, and start/end times — no window titles, page paths, or search terms. Your subscription
  email is only sent after you enter and save it yourself; if you never enter one, nothing is sent
  (see the [privacy statement](#privacy-statement))

## Why TimeTrace instead of Tai

[Tai](https://github.com/Planshit/Tai) is a well-made Windows-only tracker (C#/WPF, MIT-licensed)
that records app and website usage locally and never uploads anything — TimeTrace's website
statistics design takes reference from it. Choose TimeTrace when you want your data to follow you:
its optional self-hosted server syncs the Windows client (and the Android app) into one place and
emails you a daily report at 00:03 — a daily report Monday–Saturday, a weekly report on Sunday —
with charts for both app and website usage, so you can review your time without opening the app.
Everything stays yours: local-first SQLite storage, opt-in website tracking, no account system, and
MIT open source.

| | TimeTrace | Tai |
| --- | --- | --- |
| Platform | Windows client + Android app | Windows desktop only |
| Data | Local SQLite first, optional self-hosted server sync | Local SQLite only, no sync |
| Reports | Daily / weekly emails with charts (via your own SMTP) | In-app charts and .xlsx / .csv export only |
| Website stats | Opt-in upload of domains + hourly usage | Browser extension required |
| Account | None — device ID only | None — fully local |
| License | MIT | MIT |

Tai may be the better fit if you only use one Windows PC and want the simplest possible setup:
there is no server to deploy and no SMTP to configure, and it has a few things TimeTrace does not,
such as an app whitelist, linked processes for multi-screen use, and automatic categorisation by
program directory. (Tai facts verified against its
[README](https://github.com/Planshit/Tai) and release notes, accessed 2026-12-01.)

## Screenshots

The images below were generated with synthetic demo data and contain no real usage records or
recipient email addresses.

App ranking and the website timeline are shown directly in the app, with date switching.

![Client dark UI: app ranking, hourly usage, and website timeline](docs/images/client-dark.png)

<details>
<summary>View light UI</summary>

![Client light UI](docs/images/client-light.png)

</details>

Email examples (daily / weekly reports) live in
[TimeTraceServer](https://github.com/sowidy/TimeTraceServer).

## Directory Structure

```
TimeTrace/
├── client/    Client (packaged as TimeTrace.exe) → client/README.md
├── docs/      Documentation images (UI screenshots)
└── tests/     Client unit tests
```

`client/` is the root of its own import tree, and all imports inside the package are absolute
starting from that root — no relative imports (`from core.storage import ...`).
A wrong import does not raise an error; it just silently breaks, which is why `client/README.md`
explains this separately.

The bootstrap code in `tests/` (`tests/__init__.py`) adds `client/` to `sys.path`, so the tests
can import the client modules directly.

## Quick Start

### Option 1: Download and use

Releases of this project are published on
[sowidy/TimeTrace Releases](https://github.com/sowidy/TimeTrace/releases).
If that page offers a Windows package, unzip it and run `TimeTrace.exe` — no Python environment
needed.
The upstream projects' release packages do not include this project's sync, website-statistics,
and email features.

### Option 2: Run from source

```bash
git clone https://github.com/sowidy/TimeTrace.git
cd TimeTrace
pip install -r client/requirements.txt
python client/main.py
```

(The `.venv` lives in the repository root.)

### Option 3: Build it yourself

```bash
pip install -r client/requirements.txt
pip install pyinstaller

cd client
python tools/generate_icon.py
pyinstaller app.spec --clean
```

Build output goes to `client/dist/TimeTrace/`; you can also just double-click `client/build.bat`
to do it in one step.
For packaging notes, see [client/README.md](client/README.md#方式三自行打包).

### Server

The server lives in its own repository,
[`sowidy/TimeTraceServer`](https://github.com/sowidy/TimeTraceServer); deployment steps are in
that repo's README. The client works fully without a server.

## Tests

```bash
.venv/Scripts/python.exe -m unittest discover -s tests -t . -v
.venv/Scripts/python.exe -m compileall -q client tests
```

> Use the Python in the `.venv` at the repository root.

## Tech Stack

| | Used |
| --- | --- |
| **Client** | PySide6 (Qt for Python) · SQLite (WAL) · psutil + Win32 API · standard-library `urllib` · PyInstaller |

## Privacy Statement

This section describes **what the code actually does**, not what it aspires to. When the related
features change, update this section — and the explanation in the UI under
"Settings → Privacy & Security", which changes its wording at runtime based on state: the upload
line follows the upload switch, and the email line follows the subscription state (see
`dashboard._privacy_mail_line`).

**Data on your machine:**

- Data lives in a local SQLite database (`client/usage.db` when run from source,
  `%APPDATA%\TimeTrace\usage.db` when packaged), and can be deleted at any time
- What is collected is "which app was used, when, and for how long", derived from the foreground
  window handle and process name
- Keyboard input is **not** recorded
- Screenshots are **not** taken
- Window titles are **not** saved by default; they are only written to the local database after
  you actively enable "record window titles" in the first-run wizard
- Your subscription email (if you entered one) is stored in the local settings table, in the same
  database as the data above

**Requests that leave your machine:**

1. **Daily upload** (`client/net/uploader.py`). The first launch asks you whether to enable it;
   afterwards it can be turned off in Settings at any time.
   The fields sent are **limited to**: device ID, host name, operating system, client version, an
   optional subscription email, and each day's "app name / display name / seconds used / launch
   count".
   They contain **no** window titles, full exe paths, document names, URLs, or any other content
   information, and no username.
   The email field **only has a value if you subscribed to the daily email**; otherwise it is
   null — merely entering an email without ticking the subscription does not send the email along
   with your usage records.
2. **Saving subscription settings**. When you actively click "Save", one
   `POST /api/v1/subscription/{device ID}` is sent, carrying only the `email` and `subscribed`
   fields.
   If that attempt fails (offline, or the server has no record for this device yet), it is
   automatically retried once **after the next successful upload** — this is the cost of
   "local-first": settings are stored on your machine first, and syncing may arrive late. When
   there is nothing pending to sync, this request is not sent again.
3. **The "Test connection" button**. Only sends one `GET /api/v1/health` when you actively click
   it, carrying no data.
4. **Optional website-chart upload**. After enabling "include website charts in emails", you can
   upload manually; with automatic upload enabled, website domains, daily durations, hourly usage,
   and visit start/end times are also sent to the server periodically; full URLs, page titles, and
   search terms are not sent.
   The software-usage chart is a separate, independent opt-in upload setting, containing app names,
   real usage start/end times, and per-15-minute usage, used for the daily time chart and the
   weekly heatmaps.
5. **Delete my device data**. A button in Settings calls the server
   `DELETE /api/v1/device-data/{device ID}` with the device Bearer token; it can only delete your
   own device's data.

After turning off "automatic upload", the program makes no network requests on its own — the only
remaining paths are manually clicking "Upload now", "Save subscription", or "Test connection".

**Server:** data lives in a MySQL database you host yourself and is not passed on to any third
party. The website and timeline endpoints use a per-device Bearer credential; the older basic
endpoints still use the device ID as the access credential, so neither the device ID nor the token
should be shared.

When the server **itself** is configured with email delivery, it compiles your uploaded "app name
+ daily duration" into a message sent to the email you entered when subscribing. Sending uses an
SMTP account you configure yourself (QQ / 163 / self-hosted all work) and goes through no
third-party analytics service; without SMTP configured, none of this happens. Details are in
[TimeTraceServer](https://github.com/sowidy/TimeTraceServer).

Uploads support HTTP or HTTPS; HTTP traffic is unencrypted, and HTTPS requires you to configure a
certificate or a reverse proxy yourself. The client shows a warning in Settings for a public
plain-HTTP server address.
**Not yet built (don't assume it exists):** a real account system (right now it is direct device-ID
access, with no registration / login / password recovery).

## License

New contributions to this project use the [MIT License](LICENSE). Upstream sources, original
copyrights, and third-party dependency licenses are listed in [NOTICE](NOTICE),
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and [licenses/](licenses/).
`DABIAN-afk/usagetime`'s README states MIT, but its complete upstream license record is still to
be filled in; Qt and other dependencies have their own license requirements, so the whole set of
binary dependencies cannot be treated as uniformly MIT.
