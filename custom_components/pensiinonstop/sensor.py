"""Sensors for PensiiNonStop."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BASE_URL, CURRENCY, DOMAIN
from .coordinator import PensiiNonStopConfigEntry, PensiiNonStopCoordinator, PensionData


@dataclass(frozen=True, kw_only=True)
class PensiiSensorDescription(SensorEntityDescription):
    """Describes a PensiiNonStop sensor."""

    value_fn: Callable[[PensionData], float | date | None]
    attrs_fn: Callable[[PensionData], dict[str, Any]] | None = None
    # Key of the long-term statistic holding this sensor's full history.
    statistic_key: str | None = None
    exists_fn: Callable[[PensionData], bool] = lambda _: True


def _iso(day: date | None) -> str | None:
    return day.isoformat() if day else None


def _account_attrs(d: PensionData) -> dict[str, Any]:
    return {
        "fund": d.summary.fund,
        "units": d.summary.units,
        "vuan": d.summary.unit_value,
        "date": _iso(d.summary.unit_value_date),
    }


def _vuan_attrs(d: PensionData) -> dict[str, Any]:
    attrs: dict[str, Any] = {"fund": d.summary.fund, "date": _iso(d.summary.unit_value_date)}
    if d.fund_unit_history:
        attrs |= {
            "change_1d_pct": d.vuan_change_pct(1),
            "change_30d_pct": d.vuan_change_pct(30),
            "change_1y_pct": d.vuan_change_pct(365),
            "change_ytd_pct": d.vuan_change_pct(ytd=True),
        }
    return attrs


def _contrib_attrs(d: PensionData) -> dict[str, Any]:
    return {
        "net": d.total_net,
        "fees": d.total_fees,
        "count": len(d.contributions),
        "first_date": _iso(d.contributions[0].date) if d.contributions else None,
    }


def _last_contrib_attrs(d: PensionData) -> dict[str, Any]:
    c = d.last_contribution
    if c is None:
        return {}
    return {
        "date": _iso(c.date),
        "net": c.net,
        "fee": c.fee,
        "vuan": c.unit_value,
        "units": c.units,
    }


def _has_contributions(d: PensionData) -> bool:
    return d.total_gross is not None


SENSORS: tuple[PensiiSensorDescription, ...] = (
    PensiiSensorDescription(
        key="account_value",
        translation_key="account_value",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda d: d.summary.value,
        attrs_fn=_account_attrs,
        statistic_key="account_value",
    ),
    PensiiSensorDescription(
        key="vuan",
        translation_key="vuan",
        native_unit_of_measurement=CURRENCY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=6,
        value_fn=lambda d: d.summary.unit_value,
        attrs_fn=_vuan_attrs,
        statistic_key="vuan",
    ),
    PensiiSensorDescription(
        key="vuan_date",
        translation_key="vuan_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda d: d.summary.unit_value_date,
    ),
    PensiiSensorDescription(
        key="units",
        translation_key="units",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=6,
        value_fn=lambda d: d.summary.units,
    ),
    PensiiSensorDescription(
        key="contributions",
        translation_key="contributions",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda d: d.total_gross,
        attrs_fn=_contrib_attrs,
        statistic_key="contributions",
        exists_fn=_has_contributions,
    ),
    PensiiSensorDescription(
        key="fees",
        translation_key="fees",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda d: d.total_fees,
        exists_fn=lambda d: d.total_fees is not None,
    ),
    PensiiSensorDescription(
        key="gain",
        translation_key="gain",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda d: d.gain,
        exists_fn=_has_contributions,
    ),
    PensiiSensorDescription(
        key="return_pct",
        translation_key="return_pct",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: d.return_pct,
        exists_fn=_has_contributions,
    ),
    PensiiSensorDescription(
        key="last_contribution",
        translation_key="last_contribution",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda d: d.last_contribution.gross if d.last_contribution else None,
        attrs_fn=_last_contrib_attrs,
        exists_fn=lambda d: d.last_contribution is not None,
    ),
    PensiiSensorDescription(
        key="last_contribution_date",
        translation_key="last_contribution_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda d: d.last_contribution.date if d.last_contribution else None,
        exists_fn=lambda d: d.last_contribution is not None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PensiiNonStopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        PensiiSensor(coordinator, description)
        for description in SENSORS
        if description.exists_fn(coordinator.data)
    )


class PensiiSensor(CoordinatorEntity[PensiiNonStopCoordinator], SensorEntity):
    """A PensiiNonStop sensor."""

    _attr_has_entity_name = True
    entity_description: PensiiSensorDescription

    def __init__(
        self, coordinator: PensiiNonStopCoordinator, description: PensiiSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        fund = coordinator.data.summary.fund
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="Pensie Pilon II",
            manufacturer="Carpathia Pensii",
            model=f"Fond {fund}" if fund else "Pilon II",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"{BASE_URL}/DetailPilon2",
        )

    @property
    def native_value(self) -> float | date | None:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attrs: dict[str, Any] = {}
        if fn := self.entity_description.attrs_fn:
            attrs.update(fn(self.coordinator.data))
        key = self.entity_description.statistic_key
        if key == "account_value" or (
            key == "contributions" and self.coordinator.data.contributions
        ) or (key == "vuan" and self.coordinator.data.fund_unit_history):
            attrs["statistic_id"] = self.coordinator.statistic_id(key)
        return attrs or None
