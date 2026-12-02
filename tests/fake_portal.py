"""A local fake of www.pensiinonstop.ro reproducing the real quirks.

* LoginAjax sends the ``anspusr`` auth cookie four times (expired delete,
  value, expired delete, value) - which breaks aiohttp's cookie jar.
* Protected pages redirect to ``/home/index?ReturnUrl=...`` when the cookie
  is missing; the graph endpoint answers JSON with a text/html content type.
* Contributions are a jTable endpoint paged via ``jtStartIndex``/``jtPageSize``.
* A wrong password yields ``{"Result": "MODALWND", "Type": 1, ...}``.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta

from aiohttp import web

USER, PASSWORD = "testuser", "secret"
TOKEN = "A" * 192
FUND = "VITAL"

FIRST = date(2020, 1, 20)
VUAN_DAYS = [(FIRST - timedelta(days=30) + timedelta(days=i)) for i in range(800)]
VUAN = {d: round(30 + i * 0.005, 6) for i, d in enumerate(VUAN_DAYS)}
LAST_DAY = VUAN_DAYS[-1]


def _ms(day: date) -> str:
    # .NET JSON dates are local (Romania) midnight.
    local_midnight = datetime(day.year, day.month, day.day, tzinfo=UTC) - timedelta(hours=2)
    return f"/Date({int(local_midnight.timestamp() * 1000)})/"


CONTRIBUTIONS = []
for i in range(25):
    day = FIRST + timedelta(days=30 * i)
    gross, fee = 600.0, 15.0
    net = gross - fee
    CONTRIBUTIONS.append(
        {
            "CNTRB_ID": 1000 + i,
            "CNTRB_DT": _ms(day),
            "GROSS_AMT": gross,
            "COMS": fee,
            "NET_AMT": net,
            "VUAN": VUAN[day],
            "UF_NO": round(net / VUAN[day], 6),
        }
    )
UNITS = round(sum(c["UF_NO"] for c in CONTRIBUTIONS), 6)
VALUE = round(UNITS * VUAN[LAST_DAY], 2)
TOTAL_GROSS = 600.0 * len(CONTRIBUTIONS)


def _ro(num: float, decimals: int) -> str:
    return f"{num:.{decimals}f}".replace(".", ",")


DETAIL_PAGE = f"""<html><body>
<div class="col-md-4">
    <h4>Pensia privat&#259; obligatorie {FUND}</h4>
    <table class="table">
        <tr><td>Num&#259;r total UF de&#539;inute </td>
            <td><span id="userVuanSum">{_ro(UNITS, 6)}</span></td></tr>
        <tr><td>Valoarea UF la {LAST_DAY:%d.%m.%Y}</td>
            <td><span id="valUnit">{_ro(VUAN[LAST_DAY], 6)}</span></td></tr>
        <tr><td><b>Valoarea contului</b></td>
            <td><b><span id="valCont">{_ro(VALUE, 2)} lei</span></b></td></tr>
    </table>
</div></body></html>"""


class FakePortal:
    """State + handlers."""

    def __init__(self) -> None:
        self.logins = 0
        self.down = False
        self.layout_changed = False
        self.page_sizes: list[int] = []
        self.app = web.Application()
        self.app.router.add_get("/", self.home)
        self.app.router.add_post("/Account/LoginAjax", self.login)
        self.app.router.add_get("/DetailPilon2", self.detail)
        self.app.router.add_post("/DetailPilon2/GetVuanGraphDataSource", self.graph)
        self.app.router.add_post(
            "/DetailPilon2/GetAccountTransactionsPilon2", self.transactions
        )
        self.app.router.add_post("/home/GetVuanGraphDataSource", self.public_vuan)

    @staticmethod
    def _authed(request: web.Request) -> bool:
        return request.cookies.get("anspusr") == TOKEN

    @staticmethod
    def _bounce(request: web.Request) -> web.Response:
        raise web.HTTPFound(f"/home/index?ReturnUrl={request.path}")

    async def home(self, request: web.Request) -> web.Response:
        resp = web.Response(text="<html>home</html>", content_type="text/html")
        resp.headers.add("Set-Cookie", "__RequestVerificationToken=abc-def_1; path=/; HttpOnly")
        return resp

    async def login(self, request: web.Request) -> web.Response:
        form = await request.post()
        if form.get("UserName") != USER or form.get("Password") != PASSWORD:
            return web.json_response(
                {"Result": "MODALWND", "Type": 1,
                 "Msg": "Utilizator/Parola incorecte. Vă rugăm să ne contactați."}
            )
        self.logins += 1
        resp = web.json_response(
            {"Result": "OK", "UsrSessionInfo": "x", "NextPage": "/MyAccount"}
        )
        expired = "anspusr=; expires=Mon, 11-Oct-1999 21:00:00 GMT; path=/; HttpOnly; SameSite=Lax"
        valid = f"anspusr={TOKEN}; path=/; HttpOnly; SameSite=Lax"
        for header in (expired, valid, expired, valid):
            resp.headers.add("Set-Cookie", header)
        return resp

    async def detail(self, request: web.Request) -> web.Response:
        if self.down:
            raise web.HTTPServiceUnavailable
        if not self._authed(request):
            self._bounce(request)
        page = DETAIL_PAGE
        if self.layout_changed:
            page = page.replace('id="valCont"', 'id="totalValue"')
        return web.Response(text=page, content_type="text/html")

    async def graph(self, request: web.Request) -> web.Response:
        if not self._authed(request):
            self._bounce(request)
        units = 0.0
        points = []
        for c in CONTRIBUTIONS:
            units += c["UF_NO"]
            day = datetime.fromtimestamp(
                int(c["CNTRB_DT"][6:-2]) / 1000 + 7200, tz=UTC
            ).date()
            points.append([day.isoformat(), round(units * VUAN[day], 2)])
        points.append([LAST_DAY.isoformat(), VALUE])
        return web.Response(text=json.dumps(points), content_type="text/html")

    async def transactions(self, request: web.Request) -> web.Response:
        if not self._authed(request):
            self._bounce(request)
        start = int(request.query.get("jtStartIndex", -1))
        size = min(int(request.query.get("jtPageSize", 0)), 10)  # server caps pages
        self.page_sizes.append(size)
        rows = CONTRIBUTIONS[::-1]  # newest first, like the portal table
        records = rows[start : start + size] if start >= 0 else []
        return web.json_response(
            {"Result": "OK", "Records": records,
             "TotalRecordCount": len(rows), "UserVuanSum": UNITS}
        )

    async def public_vuan(self, request: web.Request) -> web.Response:
        return web.json_response(
            {"Data": [{"Item1": d.isoformat(), "Item2": v} for d, v in VUAN.items()]}
        )
