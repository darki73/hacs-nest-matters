"""Diagnostic sensor platform for Nest Matters integration."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.components.climate import HVACAction

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import (
    EventStateChangedData,
    async_track_state_change_event,
)

from . import NestMattersConfigEntry
from .const import DOMAIN

def _has_fan_modes(attrs: Mapping[str, Any]) -> bool:
    return bool(attrs.get("fan_modes"))


def _has_valid_hvac_action(attrs: Mapping[str, Any]) -> bool:
    # Same check the climate entity uses before exposing hvac_action
    return attrs.get("hvac_action") in HVACAction._value2member_map_


# (key, display name, primary source, fallback source or None,
#  check that the source actually provides the data, or None)
_SOURCE_SENSORS: list[
    tuple[str, str, str, str | None, Callable[[Mapping[str, Any]], bool] | None]
] = [
    ("temperature_source", "Temperature Source", "matter", "google", None),
    ("hvac_source", "HVAC Source", "google", "matter", None),
    ("fan_source", "Fan Source", "google", None, _has_fan_modes),
    ("hvac_action_source", "HVAC Action Source", "google", None, _has_valid_hvac_action),
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: NestMattersConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up diagnostic sensors for Nest Matters."""
    data = config_entry.runtime_data

    async_add_entities(
        [
            NestMattersSourceSensor(
                matter_entity_id=data.matter_entity,
                google_entity_id=data.google_entity,
                entry_id=config_entry.entry_id,
                device_name=data.name,
                sensor_key=key,
                sensor_name=name,
                primary=primary,
                fallback=fallback,
                provides_data=provides_data,
            )
            for key, name, primary, fallback, provides_data in _SOURCE_SENSORS
        ]
    )


class NestMattersSourceSensor(SensorEntity):
    """Diagnostic sensor showing which source entity is active."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        matter_entity_id: str,
        google_entity_id: str,
        entry_id: str,
        device_name: str,
        sensor_key: str,
        sensor_name: str,
        primary: str,
        fallback: str | None,
        provides_data: Callable[[Mapping[str, Any]], bool] | None = None,
    ) -> None:
        """Initialize the diagnostic sensor."""
        self._matter_entity_id = matter_entity_id
        self._google_entity_id = google_entity_id
        self._primary = primary
        self._fallback = fallback
        self._provides_data = provides_data

        self._attr_unique_id = f"{DOMAIN}_{entry_id}_{sensor_key}"
        self._attr_name = sensor_name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
        )
        self._attr_native_value: str = "unavailable"

    async def async_added_to_hass(self) -> None:
        """Subscribe to source entity state changes."""
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                [self._matter_entity_id, self._google_entity_id],
                self._handle_source_state_change,
            )
        )
        self._async_update_value()

    @callback
    def _handle_source_state_change(
        self, event: Event[EventStateChangedData]
    ) -> None:
        """Handle state changes from source entities."""
        self._async_update_value()
        self.async_write_ha_state()

    def _is_source_available(self, source: str) -> bool:
        """Check if a named source (matter/google) is available."""
        entity_id = (
            self._matter_entity_id if source == "matter"
            else self._google_entity_id
        )
        state = self.hass.states.get(entity_id)
        if state is None or state.state == "unavailable":
            return False
        return self._provides_data is None or self._provides_data(state.attributes)

    @callback
    def _async_update_value(self) -> None:
        """Compute which source is active."""
        if self._is_source_available(self._primary):
            self._attr_native_value = self._primary
        elif self._fallback and self._is_source_available(self._fallback):
            self._attr_native_value = f"{self._fallback} (fallback)"
        else:
            self._attr_native_value = "unavailable"
