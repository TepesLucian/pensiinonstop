<p align="center">
  <img src="https://raw.githubusercontent.com/TepesLucian/pensiinonstop/main/custom_components/pensiinonstop/brand/icon@2x.png" alt="PensiiNonStop icon" width="160">
</p>

<h1 align="center">PensiiNonStop for Home Assistant</h1>

<p align="center">
  <b>English</b> | <a href="README.ro.md">Română</a> | <a href="README.hu.md">Magyar</a>
</p>

<p align="center">
  Track your Romanian <b>Pillar II private pension</b> (<i>Pensia privată obligatorie</i>, administered by Carpathia Pensii, <b>formerly Aegon Pensii</b>) in Home Assistant, using the same account you use on <a href="https://www.pensiinonstop.ro/">pensiinonstop.ro</a>.
</p>

<p align="center">
  <a href="https://hacs.xyz/docs/faq/custom_repositories"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/pensiinonstop" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/pensiinonstop" alt="License: MIT"></a>
</p>

> **Were you with Aegon?** Aegon Pensii became **Carpathia Pensii** after it was acquired by
> the Vienna Insurance Group (VIG). The fund (VITAL), your account and the pensiinonstop.ro
> login stayed the same, so this integration works for former Aegon clients too.

- 📈 **Full account history as a graph**, back to when the account was opened, not just since
  you installed the integration
- 💰 Account value, units held, unit value (VUAN) with 1-day / 30-day / 1-year / YTD change
- 🧾 Contributions: total gross, fees, gain and return %, plus the last contribution
- 🔒 Read-only. It never changes anything on your account.

> Unofficial integration, not affiliated with Carpathia Pensii, Aegon or VIG. The values shown are
> read from the portal for information only; always check the official site before making
> financial decisions.

> 🤖 **Built with AI.** This project was written with [Claude](https://claude.ai) (Anthropic),
> under human direction, and tested against a real account. If you'd rather not use
> AI-assisted software, this integration isn't for you.

---

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=pensiinonstop&category=integration)

Click the button above, then **Download** and **restart Home Assistant**.

<details>
<summary>Without the button</summary>

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/TepesLucian/pensiinonstop`, type **Integration**.
2. Search for **PensiiNonStop**, download it, and restart Home Assistant.

</details>

### Manual

Copy `custom_components/pensiinonstop` into `<config>/custom_components/` and restart Home
Assistant.

Tested on Home Assistant **2026.2** and **2026.10**; also loads on **2026.12**. Newer releases are checked automatically every day (see [Automatic checks](#automatic-checks)).

## Configuration

[![Open your Home Assistant instance and start setting up PensiiNonStop.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pensiinonstop)

Click the button above (or go to **Settings → Devices & services → Add integration →
PensiiNonStop**) and enter your pensiinonstop.ro **username** and **password**.

If the password changes later, Home Assistant shows a **Re-authenticate** notification.
Enter the new password there; nothing else needs to be set up again.

## Entities

Everything is grouped under one device, **Pensie Pilon II**:

| Sensor | Example | Notes |
|---|---|---|
| Account value | `25000.00 RON` | Attributes: `fund`, `units`, `vuan`, `date` |
| Unit value (VUAN) | `40.123456 RON` | Attributes: `date`, `change_1d_pct`, `change_30d_pct`, `change_1y_pct`, `change_ytd_pct` |
| VUAN date | `2026-01-15` | The day the VUAN and account value refer to |
| Units held | `623.076923` | Fund units (UF) in your account |
| Total contributions | `RON` | Gross total. Attributes: `net`, `fees`, `count`, `first_date` |
| Total fees | `RON` | Administration fees deducted from contributions |
| Gain | `RON` | Account value − total gross contributions |
| Return | `%` | Gain as a percentage of total gross contributions |
| Last contribution | `RON` | Gross. Attributes: `date`, `net`, `fee`, `vuan`, `units` |
| Last contribution date | date | |

Data refreshes **once a day**; the fund's VUAN is published once per working day anyway.
If a refresh fails (portal down, network problem), it is retried after an hour until it
succeeds. To refresh at a specific time instead, turn off *Enable polling for updates* in
the integration's **System options** and call `homeassistant.update_entity` on any of its
sensors from an automation (all sensors and statistics update together).

## Graphs 📈

On every refresh the integration writes the history into Home Assistant's **long-term
statistics**, so a graph shows years of data immediately:

| Statistic | What it is |
|---|---|
| `pensiinonstop:<id>_account_value` | Account value over time (the same data as the portal's *Evoluția contului* chart) |
| `pensiinonstop:<id>_contributions` | Cumulative gross contributions |
| `pensiinonstop:<id>_vuan` | Daily VUAN of your fund |

`<id>` is specific to your installation. The full id is in the `statistic_id` attribute of
the *Account value*, *Total contributions* and *Unit value* sensors.

### Add the graph to a dashboard

Edit dashboard → **Add card** → **Statistics graph** → choose the statistics. Or paste this
YAML, replacing `<id>`:

```yaml
type: statistics-graph
title: Pensie Pilon II
chart_type: line
period: month
days_to_show: 5000
stat_types: [mean]
entities:
  - entity: pensiinonstop:<id>_account_value
    name: Valoarea contului
  - entity: pensiinonstop:<id>_contributions
    name: Contribuții
```

```yaml
type: statistics-graph
title: VUAN
chart_type: line
period: day
days_to_show: 365
stat_types: [mean]
entities:
  - pensiinonstop:<id>_vuan
```

Plotting the account value against contributions shows how much of your balance is
investment gain.

## Security & privacy 🔒

- Your username and password are kept in Home Assistant's config entry storage
  (`<config>/.storage/core.config_entries`), the same way every Home Assistant integration
  stores credentials. Home Assistant has no encrypted secret store, so treat that folder and
  your **backups** as sensitive: enable backup encryption and restrict access to the config
  directory.
- Credentials are sent **only** to `https://www.pensiinonstop.ro`, over HTTPS with
  certificate verification. Redirects are never followed automatically.
- The password field is masked, is never shown back in the form, and is **never written to
  the logs**, not even at debug level. Tests check this.
- The session cookie lives only in memory and is never saved to disk.
- **Diagnostics** downloads redact the username and password, and round the account balance
  so the file is safe to attach to a bug report.
- The integration only reads data. It never submits forms or changes settings on your
  account.

## Troubleshooting 🛠️

| Symptom | What to do |
|---|---|
| *Invalid username or password* | Check that you can log in at pensiinonstop.ro with the same credentials. |
| *The portal requires an action in the browser* | Log in once at pensiinonstop.ro, accept or complete what it asks (new terms, password change…), then retry. |
| Sensors unavailable | The portal may be down. The integration retries every hour and logs `Error fetching pensiinonstop data: …`, then `Fetching pensiinonstop data recovered` once it works again. |
| **Repairs** notice *"PensiiNonStop can no longer read the portal"* | Shown after 3 failed attempts in a row to read the portal, which usually means the website changed. Check for an update of the integration, or [open an issue](https://github.com/TepesLucian/pensiinonstop/issues) and attach diagnostics. The notice clears itself once the portal can be read again. |
| `Could not read … from /DetailPilon2; the portal layout may have changed` | The website changed. Please [open an issue](https://github.com/TepesLucian/pensiinonstop/issues) and attach diagnostics. |
| No VUAN graph / no change % attributes | A warning in the log explains why. These features only appear when the public VUAN series matches your fund's VUAN. |

### Debug logs

**Settings → Devices & services → PensiiNonStop → ⋮ → Enable debug logging**, wait for a
refresh (or reload the integration), then **Disable debug logging** to download the log.
Or set it permanently in `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.pensiinonstop: debug
```

Debug logs show each request (path, HTTP status, size, duration), the login outcome, the
number of contributions fetched, and the statistics imported. They never contain your
password or session cookie.

### Diagnostics

**Settings → Devices & services → PensiiNonStop → ⋮ → Download diagnostics.** The file
shows the last error, refresh status, the size and date range of the data, and consistency
checks. Credentials are redacted.

## How it works

| Request | Used for |
|---|---|
| `POST /Account/LoginAjax` (`UserName`, `Password`) | Login. The auth cookie `anspusr` arrives as alternating delete/set `Set-Cookie` headers, which aiohttp's cookie jar mishandles, so the client applies them itself in order, as a browser does. |
| `GET /DetailPilon2` | Fund, units held, VUAN and date, account value |
| `POST /DetailPilon2/GetVuanGraphDataSource` | Account value history |
| `POST /DetailPilon2/GetAccountTransactionsPilon2?jtStartIndex=&jtPageSize=` | Contributions (paged) |
| `POST /home/GetVuanGraphDataSource` (public) | Daily fund VUAN |

When the session expires, the client logs in again transparently. Statistics are imported
incrementally: the last 62 days are re-imported on each refresh so corrections on the portal
are picked up.

## Development

```bash
uv venv -p 3.14 .venv
uv pip install --python .venv homeassistant pytest-homeassistant-custom-component
.venv/bin/python -m pytest            # runs against a local fake portal, no network

# Live check of the real client against your account.
# Prompts for username and password (hidden input); nothing is stored.
.venv/bin/python tools/verify.py
```

### Automatic checks

| Workflow | When | What it catches |
|---|---|---|
| **Validate** | every push, PR, and weekly | HACS and hassfest validation, lint, and the test suite on the newest Home Assistant the test framework supports |
| **Daily checks** | every day | `tools/canary.py` checks that pensiinonstop.ro hasn't changed (login form and call, private endpoints still exist, public VUAN data parses and is recent); also checks that the **newest** Home Assistant release still loads the integration |
| **Release** | when a `v*` tag is pushed | checks the tag matches `version` in `manifest.json` and publishes the GitHub release that HACS offers as an update |

The canary uses only public pages and **never logs in**, so it needs no credentials. GitHub
emails you when a scheduled run fails. In public repositories GitHub pauses scheduled
workflows after 60 days without commits; re-enable them from the *Actions* tab if that
happens.

`tools/verify.py` prints every value the sensors would show and runs consistency checks:
contribution units add up to units held, gross − fee = net, units × VUAN = account value.
Raw responses are saved to `tools/out/` (git-ignored, contains personal data).

### Releasing

Bump `version` in `custom_components/pensiinonstop/manifest.json`, commit, then
`git tag v0.2.0 && git push origin v0.2.0`. The *Release* workflow publishes the release.

## License

[MIT](LICENSE). You are free to use, modify and redistribute this code. It is provided
**"as is", without warranty of any kind**; the authors are not liable for any damage or
loss arising from its use.
