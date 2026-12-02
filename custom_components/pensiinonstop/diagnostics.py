"""Diagnostics for PensiiNonStop (credentials are redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .coordinator import PensiiNonStopConfigEntry

TO_REDACT = {CONF_USERNAME, CONF_PASSWORD, "unique_id", "title"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PensiiNonStopConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    diag: dict[str, Any] = {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "last_exception": repr(coordinator.last_exception)
            if coordinator.last_exception
            else None,
            "update_interval": str(coordinator.update_interval),
        },
    }
    if data is None:
        return diag

    contributions = data.contributions
    diag["data"] = {
        "summary": {
            "fund": data.summary.fund,
            "unit_value": data.summary.unit_value,
            "unit_value_date": str(data.summary.unit_value_date),
            # Amounts are rounded so a shared diagnostics file reveals little.
            "units_rounded": round(data.summary.units, -1),
            "value_rounded": round(data.summary.value, -3),
        },
        "account_history": {
            "points": len(data.account_history),
            "first": str(data.account_history[0][0]) if data.account_history else None,
            "last": str(data.account_history[-1][0]) if data.account_history else None,
        },
        "contributions": {
            "count": len(contributions),
            "first": str(contributions[0].date) if contributions else None,
            "last": str(contributions[-1].date) if contributions else None,
            "missing_gross": sum(c.gross is None for c in contributions),
            "missing_units": sum(c.units is None for c in contributions),
            "units_sum_matches_summary": abs(
                sum(c.units or 0 for c in contributions) - data.summary.units
            )
            < 0.01
            if contributions
            else None,
        },
        "fund_unit_history": {
            "used": data.fund_unit_history is not None,
            "points": len(data.fund_unit_history or []),
        },
        "statistic_ids": [
            coordinator.statistic_id(k) for k in ("account_value", "contributions", "vuan")
        ],
    }
    return diag
