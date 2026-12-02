"""Tests for the PensiiNonStop integration (against a local fake portal)."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import date
from unittest.mock import patch

import aiohttp
import pytest
from aiohttp.test_utils import TestServer
from homeassistant import config_entries
from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.pensiinonstop import api
from custom_components.pensiinonstop.const import DOMAIN

from . import fake_portal as fp


@pytest.fixture
async def portal(socket_enabled: None) -> AsyncGenerator[fp.FakePortal]:
    fake = fp.FakePortal()
    server = TestServer(fake.app, host="127.0.0.1")
    await server.start_server()
    base = str(server.make_url("")).rstrip("/")
    with patch.object(api, "BASE_URL", base):
        yield fake
    await server.close()


def _entry(password: str = fp.PASSWORD) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=fp.USER,
        title=f"Pilon II ({fp.USER})",
        data={CONF_USERNAME: fp.USER, CONF_PASSWORD: password},
    )


# --------------------------------------------------------------------------- #
# Pure parsing
# --------------------------------------------------------------------------- #


def test_parsers() -> None:
    assert api.parse_date("/Date(1579471200000)/") == date(2020, 1, 20)  # RO midnight
    assert api.parse_date("/Date(1579478400000)/") == date(2020, 1, 20)  # UTC midnight
    assert api.parse_date("/Date(1742421600000)/") == date(2025, 3, 20)  # RO midnight (EET)
    assert api.parse_date("2024-01-31T00:00:00") == date(2024, 1, 31)
    assert api.parse_date("31.01.2024") == date(2024, 1, 31)
    assert api.parse_number("25123,45 lei") == 25123.45
    assert api.parse_number("612,345678") == 612.345678
    assert api.parse_number("1.234,56") == 1234.56
    assert api.parse_number("1,234.56") == 1234.56
    assert api.parse_series([["2015-03-10", 1500.5], ["2015-04-20", 1720.25]]) == [
        (date(2015, 3, 10), 1500.5),
        (date(2015, 4, 20), 1720.25),
    ]
    assert api.parse_series(
        {"Data": [{"Item1": "2008-05-21", "Item2": 10.0025},
                  {"Item1": "2008-05-20", "Item2": 10.0}]}
    ) == [(date(2008, 5, 20), 10.0), (date(2008, 5, 21), 10.0025)]


def test_parse_summary() -> None:
    s = api.parse_summary(fp.DETAIL_PAGE)
    assert s.fund == fp.FUND
    assert s.units == fp.UNITS
    assert s.unit_value == fp.VUAN[fp.LAST_DAY]
    assert s.unit_value_date == fp.LAST_DAY
    assert s.value == fp.VALUE
    with pytest.raises(api.PensiiNonStopError):
        api.parse_summary("<html>nothing here</html>")


def test_cookie_expiry() -> None:
    assert api._cookie_expired(" expires=Mon, 11-Oct-1999 21:00:00 GMT; path=/")
    assert api._cookie_expired(" Max-Age=0; path=/")
    assert not api._cookie_expired(" path=/; HttpOnly; SameSite=Lax")


# --------------------------------------------------------------------------- #
# Client against the fake portal
# --------------------------------------------------------------------------- #


async def test_client(portal: fp.FakePortal) -> None:
    async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as session:
        client = api.PensiiNonStopClient(session, fp.USER, fp.PASSWORD)
        summary = await client.async_get_summary()  # logs in lazily
        assert summary.value == fp.VALUE
        assert client._cookies["anspusr"] == fp.TOKEN

        contributions = await client.async_get_contributions()
        assert len(contributions) == len(fp.CONTRIBUTIONS)
        assert contributions[0].date == fp.FIRST
        assert [c.date for c in contributions] == sorted(c.date for c in contributions)
        assert sum(c.units for c in contributions) == pytest.approx(fp.UNITS)
        assert set(portal.page_sizes) == {10}  # server-side cap was handled

        history = await client.async_get_account_history()
        assert history[-1] == (fp.LAST_DAY, fp.VALUE)
        assert len(await client.async_get_fund_unit_history()) == len(fp.VUAN)

        # Session lost -> transparent re-login.
        client._cookies.pop("anspusr")
        assert (await client.async_get_summary()) == summary
        assert portal.logins == 2

        bad = api.PensiiNonStopClient(session, fp.USER, "wrong")
        with pytest.raises(api.InvalidAuth):
            await bad.async_login()


# --------------------------------------------------------------------------- #
# Home Assistant
# --------------------------------------------------------------------------- #


async def test_config_flow(hass: HomeAssistant, portal: fp.FakePortal) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: fp.USER, CONF_PASSWORD: "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: f" {fp.USER} ", CONF_PASSWORD: fp.PASSWORD}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_USERNAME: fp.USER, CONF_PASSWORD: fp.PASSWORD}
    assert result["result"].state is ConfigEntryState.LOADED

    # Same account twice is refused.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: fp.USER.upper(), CONF_PASSWORD: fp.PASSWORD}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_cannot_connect(hass: HomeAssistant, socket_enabled: None) -> None:
    with patch.object(api, "BASE_URL", "http://127.0.0.1:9"):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: fp.USER, CONF_PASSWORD: fp.PASSWORD}
        )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth(hass: HomeAssistant, portal: fp.FakePortal) -> None:
    entry = _entry(password="old-password")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR

    flows = hass.config_entries.flow.async_progress()
    assert len(flows) == 1 and flows[0]["context"]["source"] == "reauth"
    result = await hass.config_entries.flow.async_configure(
        flows[0]["flow_id"], {CONF_PASSWORD: fp.PASSWORD}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD] == fp.PASSWORD
    assert entry.state is ConfigEntryState.LOADED


async def test_sensors_and_statistics(hass: HomeAssistant, portal: fp.FakePortal) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    def state(key: str):
        entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{fp.USER}_{key}"
        )
        assert entity_id, key
        return hass.states.get(entity_id)

    assert float(state("account_value").state) == fp.VALUE
    assert state("account_value").attributes["fund"] == fp.FUND
    assert float(state("units").state) == fp.UNITS
    assert float(state("vuan").state) == fp.VUAN[fp.LAST_DAY]
    assert state("vuan").attributes["change_1d_pct"] == pytest.approx(
        round((fp.VUAN[fp.LAST_DAY] / (fp.VUAN[fp.LAST_DAY] - 0.005) - 1) * 100, 2)
    )
    assert state("vuan_date").state == fp.LAST_DAY.isoformat()
    assert float(state("contributions").state) == fp.TOTAL_GROSS
    assert state("contributions").attributes["fees"] == 15.0 * len(fp.CONTRIBUTIONS)
    assert float(state("fees").state) == 15.0 * len(fp.CONTRIBUTIONS)
    gain = round(fp.VALUE - fp.TOTAL_GROSS, 2)
    assert float(state("gain").state) == gain
    assert float(state("return_pct").state) == round(gain / fp.TOTAL_GROSS * 100, 2)
    assert float(state("last_contribution").state) == 600.0
    assert state("last_contribution_date").state == max(
        api.parse_date(c["CNTRB_DT"]) for c in fp.CONTRIBUTIONS
    ).isoformat()

    # Long-term statistics hold the full history.
    coordinator = entry.runtime_data
    await async_wait_recording_done(hass)

    async def stats(key: str) -> list:
        sid = coordinator.statistic_id(key)
        res = await get_instance(hass).async_add_executor_job(
            statistics_during_period, hass, dt_util.utc_from_timestamp(0), None,
            {sid}, "hour", None, {"mean"},
        )
        return res.get(sid, [])

    assert state("account_value").attributes["statistic_id"] == coordinator.statistic_id(
        "account_value"
    )
    account = await stats("account_value")
    assert len(account) == len(fp.CONTRIBUTIONS) + 1
    assert account[-1]["mean"] == fp.VALUE
    assert len(await stats("vuan")) == len(fp.VUAN)
    contrib = await stats("contributions")
    assert len(contrib) == len(fp.CONTRIBUTIONS)
    assert contrib[-1]["mean"] == fp.TOTAL_GROSS

    # A second refresh re-imports only the recent window and keeps everything.
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    assert len(await stats("vuan")) == len(fp.VUAN)
    assert len(await stats("account_value")) == len(fp.CONTRIBUTIONS) + 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_diagnostics(hass: HomeAssistant, portal: fp.FakePortal) -> None:
    from custom_components.pensiinonstop.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    assert fp.PASSWORD not in text
    assert fp.USER not in text
    assert diag["entry"]["data"] == {CONF_USERNAME: "**REDACTED**", CONF_PASSWORD: "**REDACTED**"}
    assert diag["coordinator"]["last_update_success"] is True
    assert diag["data"]["contributions"]["count"] == len(fp.CONTRIBUTIONS)
    assert diag["data"]["contributions"]["units_sum_matches_summary"] is True
    assert diag["data"]["fund_unit_history"]["used"] is True


async def test_password_never_logged(
    hass: HomeAssistant, portal: fp.FakePortal, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    caplog.set_level(logging.DEBUG, logger="custom_components.pensiinonstop")
    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert "GET /DetailPilon2 -> HTTP 200" in caplog.text
    assert "Update OK" in caplog.text
    assert fp.PASSWORD not in caplog.text
    assert fp.TOKEN not in caplog.text


async def test_retry_sooner_after_failure(hass: HomeAssistant, portal: fp.FakePortal) -> None:
    from custom_components.pensiinonstop.const import DEFAULT_SCAN_INTERVAL, RETRY_INTERVAL

    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.update_interval == DEFAULT_SCAN_INTERVAL

    portal.down = True
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    assert coordinator.update_interval == RETRY_INTERVAL

    portal.down = False
    await coordinator.async_refresh()
    assert coordinator.last_update_success
    assert coordinator.update_interval == DEFAULT_SCAN_INTERVAL


async def test_repairs_issue_when_portal_changes(
    hass: HomeAssistant, portal: fp.FakePortal
) -> None:
    from homeassistant.helpers import issue_registry as ir

    from custom_components.pensiinonstop.const import PORTAL_CHANGED_THRESHOLD

    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    registry = ir.async_get(hass)

    portal.layout_changed = True
    for attempt in range(1, PORTAL_CHANGED_THRESHOLD + 1):
        await coordinator.async_refresh()
        issue = registry.async_get_issue(DOMAIN, coordinator.portal_issue_id)
        # A single (possibly transient) failure must not raise an alarm.
        assert (issue is not None) == (attempt >= PORTAL_CHANGED_THRESHOLD)
    assert issue.severity is ir.IssueSeverity.ERROR
    assert "valCont" in issue.translation_placeholders["error"]

    # A network outage in between neither raises nor clears the issue.
    portal.down = True
    await coordinator.async_refresh()
    assert registry.async_get_issue(DOMAIN, coordinator.portal_issue_id) is not None

    portal.down = False
    portal.layout_changed = False
    await coordinator.async_refresh()
    assert coordinator.last_update_success
    assert registry.async_get_issue(DOMAIN, coordinator.portal_issue_id) is None
