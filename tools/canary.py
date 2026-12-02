"""Daily canary: has pensiinonstop.ro changed in a way that breaks the integration?

Uses only public pages and never logs in, so it needs no credentials and
cannot lock or affect any account. It checks:

* the login form and the ``/Account/LoginAjax`` call the integration mimics;
* that the private endpoints still exist and still require a login
  (i.e. redirect to ``/home/index``);
* that the public daily VUAN series still parses with the integration's own
  parser and is recent.

Run from the repo root (Home Assistant must be installed, because the
integration package imports it):  python tools/canary.py
Exit code 0 = all good, 1 = something changed.
"""

from __future__ import annotations

import asyncio
import re
import sys
from datetime import date
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custom_components.pensiinonstop import api

MAX_VUAN_AGE_DAYS = 14  # holidays + the portal's own publishing lag
MIN_VUAN_POINTS = 1000

results: list[tuple[bool, str]] = []


def check(ok: bool, msg: str) -> None:
    results.append((ok, msg))
    print(f"[{'PASS' if ok else 'FAIL'}] {msg}")


async def main() -> int:
    async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as session:
        client = api.PensiiNonStopClient(session, "", "")

        # 1. Login form + the AJAX login call the integration replicates.
        status, home, _ = await client._request("GET", "/", ajax=False)
        check(status == 200, f"home page loads (HTTP {status})")
        check('name="UserName"' in home and 'name="Password"' in home,
              "login form still has UserName / Password fields")
        check("__RequestVerificationToken" in client._cookies,
              "home page still sets the __RequestVerificationToken cookie")
        scripts = re.findall(r'src="(/content/js/home-[^"]+\.js[^"]*)"', home)
        check(bool(scripts), "home page still loads the home-*.js login script")
        if scripts:
            _, js, _ = await client._request("GET", scripts[0].replace("&amp;", "&"), ajax=False)
            check("/Account/LoginAjax" in js, "login still posts to /Account/LoginAjax")
            check("MODALWND" in js and '"OK"' in js,
                  "login response still uses Result OK / MODALWND")

        # 2. Private endpoints still exist and still require a login.
        for method, path in (
            ("GET", "/DetailPilon2"),
            ("POST", "/DetailPilon2/GetVuanGraphDataSource"),
            ("POST", "/DetailPilon2/GetAccountTransactionsPilon2"),
        ):
            status, _, location = await client._request(method, path)
            check(status in (301, 302, 303) and "/home/index" in (location or ""),
                  f"{method} {path} exists and requires login "
                  f"(HTTP {status} -> {location})")

        # 3. Public VUAN series parses with the integration's parser and is fresh.
        try:
            series = await client.async_get_fund_unit_history()
        except api.PensiiNonStopError as err:
            check(False, f"public VUAN series parses: {err}")
        else:
            check(len(series) >= MIN_VUAN_POINTS,
                  f"public VUAN series parses ({len(series)} points)")
            if series:
                last_day, last_val = series[-1]
                age = (date.today() - last_day).days
                check(age <= MAX_VUAN_AGE_DAYS,
                      f"latest VUAN is recent ({last_day}, {age} days old)")
                check(1 < last_val < 1000, f"latest VUAN value is plausible ({last_val})")

    failed = sum(not ok for ok, _ in results)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
