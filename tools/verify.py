"""Run the integration's real client against the live portal and report.

Usage (from the repo root, with Home Assistant installed in the venv):
    python tools/verify.py [outdir]          # prompts for username / password
    PNS_USER=... PNS_PASS=... python tools/verify.py [outdir]

Prints every value the sensors would show, runs consistency checks and dumps
raw responses into ``outdir`` (default ``tools/out``, git-ignored).
Credentials are never written anywhere.
"""

from __future__ import annotations

import asyncio
import getpass
import json
import os
import sys
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

LINES: list[str] = []


def out(msg: str = "") -> None:
    print(msg)
    LINES.append(msg)


def check(ok: bool, msg: str) -> bool:
    out(f"[{'PASS' if ok else 'FAIL'}] {msg}")
    return ok


async def main(username: str, password: str) -> int:
    from custom_components.pensiinonstop import api
    from custom_components.pensiinonstop.coordinator import PensionData, matches_fund
    from custom_components.pensiinonstop.sensor import SENSORS

    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "tools/out")
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.iterdir():
        old.unlink()

    async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as session:
        client = api.PensiiNonStopClient(session, username, password)
        await client.async_login()
        out(f"login OK, cookies: {sorted(client._cookies)}")

        # Raw first page of contributions, for format inspection.
        raw = await client._authed(
            "POST",
            "/DetailPilon2/GetAccountTransactionsPilon2",
            params={"jtStartIndex": 0, "jtPageSize": 5},
            data={"flStartDt": "", "flEndDt": ""},
        )
        (outdir / "transactions_page0.json").write_text(raw)
        body = json.loads(raw)
        rec = (body.get("Records") or [{}])[0]
        out(f"transactions raw: TotalRecordCount={body.get('TotalRecordCount')} "
            f"page_len={len(body.get('Records') or [])}")
        out("first record types: " + json.dumps(
            {k: f"{type(v).__name__}:{v!r}"[:40] for k, v in rec.items()}, ensure_ascii=False))

        summary = await client.async_get_summary()
        history = await client.async_get_account_history()
        contributions = await client.async_get_contributions()
        public = await client.async_get_fund_unit_history()

        # Login again and repeat once to prove re-login works.
        client._cookies.pop("anspusr", None)
        summary2 = await client.async_get_summary()

    out()
    out(f"summary: {summary}")
    out(f"account history: {len(history)} points {history[:1]} .. {history[-2:]}")
    out(f"contributions: {len(contributions)}; first {contributions[:1]}")
    out(f"last: {contributions[-1:]}")
    out(f"public VUAN: {len(public)} points, last {public[-1:]}")
    out()

    fails = 0
    fails += not check(summary2 == summary, "re-login after losing the auth cookie")
    fails += not check(len(contributions) == int(body.get("TotalRecordCount") or -1),
                       f"all contributions fetched ({len(contributions)})")
    fails += not check(len({(c.id, c.date) for c in contributions}) == len(contributions),
                       "no duplicate contributions")
    fails += not check(all(c.gross is not None and c.units is not None for c in contributions),
                       "every contribution has gross amount and units")
    units_sum = sum(c.units or 0 for c in contributions)
    fails += not check(abs(units_sum - summary.units) < 0.01,
                       f"sum of contribution units {units_sum:.6f} == units held {summary.units}")
    bad_net = [c for c in contributions
               if None not in (c.gross, c.fee, c.net) and abs(c.gross - c.fee - c.net) > 0.011]
    fails += not check(not bad_net, f"gross - fee == net for all rows ({len(bad_net)} off)")
    bad_units = [c for c in contributions
                 if c.net and c.unit_value and c.units
                 and abs(c.net / c.unit_value - c.units) > 0.001]
    fails += not check(not bad_units, f"net / VUAN == units for all rows ({len(bad_units)} off)")
    fails += not check(abs(summary.units * summary.unit_value - summary.value) < 0.01,
                       "units x VUAN == account value")
    fails += not check(matches_fund(public, summary), "public VUAN series is the account's fund")
    last_hist = history[-1][0] if history else None
    vuan_day = summary.unit_value_date or last_hist
    fails += not check(last_hist is not None and last_hist <= vuan_day,
                       "account history ends at/before VUAN date")
    dates = [c.date for c in contributions]
    fails += not check(dates == sorted(dates) and dates[0].year >= 2007,
                       f"contribution dates sane ({dates[0]} .. {dates[-1]})")

    data = PensionData(summary=summary, account_history=history,
                       contributions=contributions,
                       fund_unit_history=public if matches_fund(public, summary) else None)
    out()
    out("sensor values:")
    for d in SENSORS:
        if d.exists_fn(data):
            attrs = d.attrs_fn(data) if d.attrs_fn else {}
            out(f"  {d.key:24} {d.value_fn(data)!s:>14} {attrs}")
    out(f"contributions statistic: {len(data.contributions_history)} points, "
        f"last {data.contributions_history[-1:]}")
    out()
    out(f"{fails} check(s) failed")
    return 1 if fails else 0


def run() -> int:
    username = os.environ.get("PNS_USER") or input("pensiinonstop.ro username: ").strip()
    password = os.environ.get("PNS_PASS") or getpass.getpass("password (hidden): ")
    if not username or not password:
        print("Username and password are required")
        return 2
    try:
        return asyncio.run(main(username, password))
    except Exception as err:  # keep a trace of failures next to the results
        import traceback

        out(f"ERROR: {type(err).__name__}: {err}")
        out(traceback.format_exc())
        return 2
    finally:
        outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "tools/out")
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "verify.txt").write_text("\n".join(LINES) + "\n")


if __name__ == "__main__":
    sys.exit(run())
