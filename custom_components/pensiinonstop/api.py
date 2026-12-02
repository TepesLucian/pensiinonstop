"""Async client for www.pensiinonstop.ro (no Home Assistant dependencies)."""

from __future__ import annotations

import html
import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import aiohttp

from .const import BASE_URL

_LOGGER = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
_PAGE_HEADERS = {"User-Agent": _UA}
_AJAX_HEADERS = {
    "User-Agent": _UA,
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json, text/javascript, */*; q=0.01",
}
_TIMEOUT = aiohttp.ClientTimeout(total=60)
_PAGE_SIZE = 100
_MAX_PAGES = 100

Series = list[tuple[date, float]]


class PensiiNonStopError(Exception):
    """Generic error talking to the portal."""


class CannotConnect(PensiiNonStopError):
    """Network / HTTP level failure."""


class InvalidAuth(PensiiNonStopError):
    """Username or password rejected."""


class LoginBlocked(PensiiNonStopError):
    """The portal wants user interaction (modal window) before logging in."""


class SessionExpired(PensiiNonStopError):
    """The auth cookie is no longer valid."""


class PortalChanged(PensiiNonStopError):
    """The portal answered, but not in the shape this integration understands."""


@dataclass(slots=True, frozen=True)
class AccountSummary:
    """Header of the Pillar II details page."""

    fund: str | None
    units: float
    unit_value: float
    unit_value_date: date | None
    value: float


@dataclass(slots=True, frozen=True)
class Contribution:
    """One row of the contributions table."""

    id: str | None
    date: date
    gross: float | None
    fee: float | None
    net: float | None
    unit_value: float | None
    units: float | None


# --------------------------------------------------------------------------- #
# Parsing helpers
# --------------------------------------------------------------------------- #

_MS_DATE = re.compile(r"/Date\((-?\d+)(?:[+-]\d{4})?\)/")


def parse_date(value: Any) -> date | None:
    """Parse the date formats the portal uses."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if m := _MS_DATE.fullmatch(text):
        # .NET serialises local midnight; shift to Romania-ish noon before
        # taking the date so the UTC conversion never rolls back a day.
        ts = int(m.group(1)) / 1000 + 12 * 3600
        return datetime.fromtimestamp(ts, tz=UTC).date()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def parse_number(value: Any) -> float | None:
    """Parse numbers, including Romanian formatting (``25123,45 lei``)."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"[^\d,.\-]", "", str(value))
    if not text.strip("-,."):
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def parse_series(payload: Any) -> Series:
    """Parse ``[["2015-03-10", 1500.5], ...]`` or ``{"Data": [{"Item1":..., "Item2":...}]}``."""
    rows = payload.get("Data", []) if isinstance(payload, dict) else payload
    points: dict[date, float] = {}
    for row in rows or []:
        if isinstance(row, dict):
            day, val = parse_date(row.get("Item1")), parse_number(row.get("Item2"))
        elif isinstance(row, (list, tuple)) and len(row) >= 2:
            day, val = parse_date(row[0]), parse_number(row[1])
        else:
            continue
        if day is not None and val is not None:
            points[day] = val
    return sorted(points.items())


def _span(page: str, element_id: str) -> str | None:
    m = re.search(rf'id="{element_id}"[^>]*>(.*?)</', page, re.S)
    return html.unescape(m.group(1)).strip() if m else None


def parse_summary(page: str) -> AccountSummary:
    """Parse the account header of ``/DetailPilon2``."""
    units = parse_number(_span(page, "userVuanSum"))
    unit_value = parse_number(_span(page, "valUnit"))
    value = parse_number(_span(page, "valCont"))
    if units is None or unit_value is None or value is None:
        missing = [
            name
            for name, val in (("userVuanSum", units), ("valUnit", unit_value), ("valCont", value))
            if val is None
        ]
        raise PortalChanged(
            f"Could not read {', '.join(missing)} from /DetailPilon2; "
            "the portal layout may have changed"
        )
    m = re.search(r"Valoarea UF la\s*(\d{2}\.\d{2}\.\d{4})", page)
    fund = re.search(r"Pensia privat\S* obligatorie\s+([^<]+?)\s*</", page)
    return AccountSummary(
        fund=html.unescape(fund.group(1)).strip() if fund else None,
        units=units,
        unit_value=unit_value,
        unit_value_date=parse_date(m.group(1)) if m else None,
        value=value,
    )


def parse_contribution(row: dict[str, Any]) -> Contribution | None:
    """Parse one jTable record of ``GetAccountTransactionsPilon2``."""
    day = parse_date(row.get("CNTRB_DT"))
    if day is None:
        return None
    return Contribution(
        id=str(row["CNTRB_ID"]) if row.get("CNTRB_ID") not in (None, "") else None,
        date=day,
        gross=parse_number(row.get("GROSS_AMT")),
        fee=parse_number(row.get("COMS")),
        net=parse_number(row.get("NET_AMT")),
        unit_value=parse_number(row.get("VUAN")),
        units=parse_number(row.get("UF_NO")),
    )


def _cookie_expired(attrs: str) -> bool:
    for part in attrs.split(";"):
        key, _, val = part.strip().partition("=")
        key = key.lower()
        if key == "max-age":
            try:
                return int(val) <= 0
            except ValueError:
                continue
        if key == "expires":
            try:
                return parsedate_to_datetime(val.replace("-", " ")) <= datetime.now(UTC)
            except (TypeError, ValueError):
                continue
    return False


# --------------------------------------------------------------------------- #
# Client
# --------------------------------------------------------------------------- #


class PensiiNonStopClient:
    """Client around the portal's pages and AJAX endpoints.

    Cookies are handled manually: on login the portal sends the ``anspusr``
    auth cookie several times, alternating an (expired) delete with the real
    value. aiohttp's cookie jar merges those headers and ends up discarding
    the token, so the session must be created with ``aiohttp.DummyCookieJar``.
    """

    def __init__(
        self, session: aiohttp.ClientSession, username: str, password: str
    ) -> None:
        self._session = session
        self._username = username
        self._password = password
        self._cookies: dict[str, str] = {}
        self._logged_in = False

    # -- low level ---------------------------------------------------------- #

    def _absorb_cookies(self, resp: aiohttp.ClientResponse) -> None:
        """Apply Set-Cookie headers in order, exactly like a browser."""
        for header in resp.headers.getall("Set-Cookie", []):
            pair, _, attrs = header.partition(";")
            name, sep, value = pair.partition("=")
            name = name.strip()
            if not sep or not name:
                continue
            if _cookie_expired(attrs) or not value.strip():
                self._cookies.pop(name, None)
            else:
                self._cookies[name] = value.strip()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        ajax: bool = True,
    ) -> tuple[int, str, str | None]:
        headers = dict(_AJAX_HEADERS if ajax else _PAGE_HEADERS)
        started = time.monotonic()
        if self._cookies:
            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self._cookies.items())
        try:
            async with self._session.request(
                method,
                f"{BASE_URL}{path}",
                data=data,
                params=params,
                headers=headers,
                timeout=_TIMEOUT,
                allow_redirects=False,
            ) as resp:
                self._absorb_cookies(resp)
                text = await resp.text()
                _LOGGER.debug(
                    "%s %s -> HTTP %s, %d bytes in %.0f ms",
                    method,
                    path,
                    resp.status,
                    len(text),
                    (time.monotonic() - started) * 1000,
                )
                if resp.status >= 400:
                    raise CannotConnect(f"{method} {path}: HTTP {resp.status}")
                return resp.status, text, resp.headers.get("Location")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise CannotConnect(
                f"{method} {path}: {type(err).__name__}: {err or 'timeout'}"
            ) from err

    async def _authed(
        self,
        method: str,
        path: str,
        *,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        ajax: bool = True,
    ) -> str:
        """Request that needs a session; logs in (again) when bounced."""
        for attempt in range(2):
            if not self._logged_in:
                await self.async_login()
            status, text, location = await self._request(
                method, path, data=data, params=params, ajax=ajax
            )
            if status in (301, 302, 303, 307, 308):
                # Unauthenticated requests are redirected to the home page.
                _LOGGER.debug("%s redirected to %s, logging in again", path, location)
                self._logged_in = False
                if attempt == 0:
                    continue
                raise PortalChanged(
                    f"{path} redirects to {location} right after a successful login; "
                    "the portal's login/session mechanism may have changed"
                )
            return text
        raise SessionExpired(path)  # pragma: no cover

    @staticmethod
    def _json(path: str, text: str) -> Any:
        try:
            return json.loads(text)
        except ValueError as err:
            raise PortalChanged(
                f"{path}: response is not JSON (starts with {text[:40]!r})"
            ) from err

    # -- public API --------------------------------------------------------- #

    async def async_login(self) -> None:
        """Log in; the portal answers with JSON and sets the ``anspusr`` cookie."""
        _LOGGER.debug("Logging in to %s", BASE_URL)
        self._cookies.clear()
        self._logged_in = False
        # Primes the __RequestVerificationToken cookie like a browser would.
        await self._request("GET", "/", ajax=False)
        _, text, _ = await self._request(
            "POST",
            "/Account/LoginAjax",
            data={"UserName": self._username, "Password": self._password},
        )
        body = self._json("/Account/LoginAjax", text)
        if not isinstance(body, dict):
            raise PortalChanged("Unexpected login response (not a JSON object)")
        result = str(body.get("Result", "")).upper()
        msg = str(body.get("Msg") or "")
        if result == "OK":
            if "anspusr" not in self._cookies:
                _LOGGER.warning(
                    "Login succeeded but the portal did not set the 'anspusr' auth "
                    "cookie (got: %s); requests will probably be redirected to login",
                    ", ".join(self._cookies) or "none",
                )
            else:
                _LOGGER.debug("Login OK")
            self._logged_in = True
            return
        _LOGGER.debug("Login rejected: Result=%s Type=%s", result, body.get("Type"))
        if result == "MODALWND":
            # Type 1 is "Utilizator/Parola incorecte" (wrong username/password).
            if str(body.get("Type")) == "1" or "incorect" in msg.lower():
                raise InvalidAuth(msg or "Invalid username or password")
            raise LoginBlocked(
                f"Portal requires an action in the browser (type {body.get('Type')}): {msg}"
            )
        raise InvalidAuth(msg or f"Login failed ({result or 'no result'})")

    async def async_get_summary(self) -> AccountSummary:
        """Units held, unit value (VUAN) and account value."""
        page = await self._authed("GET", "/DetailPilon2", ajax=False)
        return parse_summary(page)

    async def async_get_account_history(self) -> Series:
        """Account value over time, as drawn by the portal's own chart."""
        path = "/DetailPilon2/GetVuanGraphDataSource"
        text = await self._authed("POST", path, data={"startDate": "", "endDate": ""})
        return parse_series(self._json(path, text))

    async def async_get_contributions(self) -> list[Contribution]:
        """All contributions (jTable endpoint, paged)."""
        path = "/DetailPilon2/GetAccountTransactionsPilon2"
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        total: int | None = None
        start = 0
        for _ in range(_MAX_PAGES):
            text = await self._authed(
                "POST",
                path,
                params={"jtStartIndex": start, "jtPageSize": _PAGE_SIZE},
                data={"flStartDt": "", "flEndDt": ""},
            )
            body = self._json(path, text)
            if not isinstance(body, dict) or str(body.get("Result")).upper() != "OK":
                summary = (
                    {k: body.get(k) for k in ("Result", "Message", "TotalRecordCount")}
                    if isinstance(body, dict)
                    else type(body).__name__
                )
                raise PortalChanged(f"{path}: unexpected response {summary}")
            records = [r for r in body.get("Records") or [] if isinstance(r, dict)]
            total = int(body.get("TotalRecordCount") or 0)
            new = 0
            for record in records:
                key = json.dumps(record, sort_keys=True, default=str)
                if key not in seen:
                    seen.add(key)
                    rows.append(record)
                    new += 1
            # Advance by what the server actually returned (it may cap the
            # page size); stop when done or if paging is ignored (no new rows).
            start += len(records)
            if not new or len(rows) >= total:
                break
        if total is not None and len(rows) < total:
            _LOGGER.warning(
                "Portal reports %d contributions but only %d could be fetched; "
                "totals may be incomplete",
                total,
                len(rows),
            )
        result = [c for r in rows if (c := parse_contribution(r)) is not None]
        if len(result) < len(rows):
            _LOGGER.warning(
                "Skipped %d contribution rows without a readable date (CNTRB_DT)",
                len(rows) - len(result),
            )
        _LOGGER.debug("Fetched %d contributions", len(result))
        result.sort(key=lambda c: c.date)
        return result

    async def async_get_fund_unit_history(self) -> Series:
        """Public daily VUAN of the Pillar II fund (home page chart, no login)."""
        path = "/home/GetVuanGraphDataSource"
        _, text, _ = await self._request("POST", path, data={"p": "p2", "period": ""})
        return parse_series(self._json(path, text))
