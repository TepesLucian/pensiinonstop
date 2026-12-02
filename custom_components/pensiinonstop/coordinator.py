"""Data update coordinator for PensiiNonStop."""

from __future__ import annotations

import logging
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    get_last_statistics,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    AccountSummary,
    Contribution,
    InvalidAuth,
    LoginBlocked,
    PensiiNonStopClient,
    PensiiNonStopError,
    PortalChanged,
    Series,
)
from .const import (
    CURRENCY,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ISSUES_URL,
    PORTAL_CHANGED_THRESHOLD,
    RETRY_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type PensiiNonStopConfigEntry = ConfigEntry[PensiiNonStopCoordinator]

# Points newer than (last imported - window) are re-imported (upserted) on
# every refresh so late corrections on the portal are picked up.
_REIMPORT_WINDOW = timedelta(days=62)
_VUAN_MATCH_TOLERANCE = 1e-5


def value_at(series: Series, day: date) -> float | None:
    """Last known value on or before ``day``."""
    idx = bisect_right(series, (day, float("inf"))) - 1
    return series[idx][1] if idx >= 0 else None


@dataclass(slots=True)
class PensionData:
    """Everything the entities need."""

    summary: AccountSummary
    account_history: Series
    contributions: list[Contribution]
    # Public daily VUAN; only set when it matches the account's own VUAN.
    fund_unit_history: Series | None

    @property
    def total_gross(self) -> float | None:
        vals = [c.gross for c in self.contributions if c.gross is not None]
        return round(sum(vals), 2) if vals else None

    @property
    def total_net(self) -> float | None:
        vals = [c.net for c in self.contributions if c.net is not None]
        return round(sum(vals), 2) if vals else None

    @property
    def total_fees(self) -> float | None:
        vals = [c.fee for c in self.contributions if c.fee is not None]
        return round(sum(vals), 2) if vals else None

    @property
    def gain(self) -> float | None:
        if self.total_gross is None:
            return None
        return round(self.summary.value - self.total_gross, 2)

    @property
    def return_pct(self) -> float | None:
        if self.gain is None or not self.total_gross:
            return None
        return round(self.gain / self.total_gross * 100, 2)

    @property
    def last_contribution(self) -> Contribution | None:
        return self.contributions[-1] if self.contributions else None

    @property
    def contributions_history(self) -> Series:
        """Cumulative gross contributions per contribution date."""
        total = 0.0
        by_day: dict[date, float] = {}
        for c in self.contributions:
            total += c.gross or 0.0
            by_day[c.date] = round(total, 2)
        return sorted(by_day.items())

    def vuan_change_pct(self, days: int | None = None, *, ytd: bool = False) -> float | None:
        """Percent change of VUAN vs. ``days`` ago (or vs. the last day of last year)."""
        series = self.fund_unit_history
        ref_date = self.summary.unit_value_date
        if not series or ref_date is None:
            return None
        if ytd:
            then = date(ref_date.year - 1, 12, 31)
        else:
            then = ref_date - timedelta(days=days or 0)
        if then < series[0][0]:
            return None
        ref = value_at(series, then)
        if not ref:
            return None
        return round((self.summary.unit_value / ref - 1) * 100, 2)


def matches_fund(series: Series, summary: AccountSummary) -> bool:
    """True when the public VUAN series is the account's fund."""
    if not series or summary.unit_value_date is None:
        return False
    idx = bisect_right(series, (summary.unit_value_date, float("inf"))) - 1
    if idx < 0 or series[idx][0] != summary.unit_value_date:
        return False
    return abs(series[idx][1] - summary.unit_value) <= _VUAN_MATCH_TOLERANCE


class PensiiNonStopCoordinator(DataUpdateCoordinator[PensionData]):
    """Polls the portal and keeps long-term statistics in sync."""

    config_entry: PensiiNonStopConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PensiiNonStopConfigEntry,
        client: PensiiNonStopClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client = client
        self._warned_fund_mismatch = False
        self._portal_changed_count = 0

    @property
    def portal_issue_id(self) -> str:
        return f"portal_changed_{self.config_entry.entry_id}"

    def statistic_id(self, key: str) -> str:
        """External statistic id, e.g. ``pensiinonstop:01jabc..._account_value``."""
        return f"{DOMAIN}:{self.config_entry.entry_id.lower()}_{key}"

    async def _async_update_data(self) -> PensionData:
        try:
            data = await self._async_fetch()
        except UpdateFailed:
            # Transient failure: retry in an hour instead of waiting a full day.
            # (Auth failures are not retried; they start a reauth flow instead.)
            if self.update_interval != RETRY_INTERVAL:
                _LOGGER.info(
                    "PensiiNonStop refresh failed; retrying in %s", RETRY_INTERVAL
                )
            self.update_interval = RETRY_INTERVAL
            raise
        self.update_interval = DEFAULT_SCAN_INTERVAL
        if self._portal_changed_count:
            _LOGGER.info("PensiiNonStop portal is readable again")
        self._portal_changed_count = 0
        ir.async_delete_issue(self.hass, DOMAIN, self.portal_issue_id)
        return data

    def _portal_changed(self, err: PortalChanged) -> None:
        """Count consecutive layout/format failures; raise a Repairs issue."""
        self._portal_changed_count += 1
        _LOGGER.error(
            "PensiiNonStop could not understand the portal's response (%d/%d): %s",
            self._portal_changed_count,
            PORTAL_CHANGED_THRESHOLD,
            err,
        )
        if self._portal_changed_count >= PORTAL_CHANGED_THRESHOLD:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.portal_issue_id,
                is_fixable=False,
                is_persistent=False,
                severity=ir.IssueSeverity.ERROR,
                learn_more_url=ISSUES_URL,
                translation_key="portal_changed",
                translation_placeholders={"error": str(err), "url": ISSUES_URL},
            )

    async def _async_fetch(self) -> PensionData:
        try:
            summary = await self.client.async_get_summary()
            history = await self.client.async_get_account_history()
            contributions = await self.client.async_get_contributions()
        except (InvalidAuth, LoginBlocked) as err:
            _LOGGER.warning("PensiiNonStop login rejected, re-authentication needed: %s", err)
            raise ConfigEntryAuthFailed(str(err)) from err
        except PortalChanged as err:
            self._portal_changed(err)
            raise UpdateFailed(str(err)) from err
        except PensiiNonStopError as err:
            raise UpdateFailed(str(err)) from err

        fund_history: Series | None = None
        try:
            public = await self.client.async_get_fund_unit_history()
        except PensiiNonStopError as err:
            _LOGGER.debug("Public VUAN history unavailable: %s", err)
        else:
            if matches_fund(public, summary):
                fund_history = public
                self._warned_fund_mismatch = False
            elif not self._warned_fund_mismatch:
                self._warned_fund_mismatch = True
                _LOGGER.warning(
                    "Public VUAN history (last %s) does not match your fund's VUAN %s on %s; "
                    "VUAN history and change %% attributes are disabled until it does",
                    public[-1] if public else "empty",
                    summary.unit_value,
                    summary.unit_value_date,
                )

        # Make sure the latest account value is part of the history.
        if summary.unit_value_date and (
            not history or history[-1][0] < summary.unit_value_date
        ):
            history = [*history, (summary.unit_value_date, summary.value)]

        _LOGGER.debug(
            "Update OK: value=%s VUAN=%s (%s), %d history points, %d contributions, "
            "fund history %s",
            summary.value,
            summary.unit_value,
            summary.unit_value_date,
            len(history),
            len(contributions),
            "used" if fund_history else "not used",
        )
        data = PensionData(
            summary=summary,
            account_history=history,
            contributions=contributions,
            fund_unit_history=fund_history,
        )
        try:
            await self._async_import_statistics(data)
        except Exception:  # never let a statistics problem break the sensors
            _LOGGER.exception("Failed to import PensiiNonStop statistics")
        return data

    async def _async_import_statistics(self, data: PensionData) -> None:
        """Push the history into HA long-term statistics."""
        fund = data.summary.fund
        label = f"Pilon II {fund}" if fund else "Pilon II"
        series: dict[str, tuple[str, str | None, Series]] = {
            "account_value": (f"{label} account value", CURRENCY, data.account_history),
            "contributions": (f"{label} contributions", CURRENCY, data.contributions_history),
        }
        if data.fund_unit_history:
            series["vuan"] = (f"{label} VUAN", CURRENCY, data.fund_unit_history)
        for key, (name, unit, points) in series.items():
            if points:
                await self._async_import_series(self.statistic_id(key), name, unit, points)

    async def _async_import_series(
        self, statistic_id: str, name: str, unit: str | None, points: Series
    ) -> None:
        last = await get_instance(self.hass).async_add_executor_job(
            get_last_statistics, self.hass, 1, statistic_id, False, {"mean"}
        )
        cutoff: float | None = None
        if rows := last.get(statistic_id):
            cutoff = rows[0]["start"] - _REIMPORT_WINDOW.total_seconds()

        tz = dt_util.get_default_time_zone()
        stats: list[StatisticData] = []
        for day, value in points:
            start = datetime.combine(day, time.min, tzinfo=tz)
            if cutoff is not None and start.timestamp() < cutoff:
                continue
            stats.append(StatisticData(start=start, mean=value, min=value, max=value))
        if not stats:
            return

        metadata = StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=name,
            source=DOMAIN,
            statistic_id=statistic_id,
            unit_class=None,
            unit_of_measurement=unit,
        )
        _LOGGER.debug("Importing %d points into %s", len(stats), statistic_id)
        async_add_external_statistics(self.hass, metadata, stats)
