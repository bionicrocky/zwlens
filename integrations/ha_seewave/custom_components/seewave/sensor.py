from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory

from .entity import SeeWaveEntity


@dataclass(frozen=True, kw_only=True)
class SeeWaveSensorDescription(SensorEntityDescription):
    value: Callable[[dict], object]


def _live(d: dict) -> dict:
    return d.get("live") or {}


SENSORS = (
    SeeWaveSensorDescription(key="state", translation_key="state", icon="mdi:access-point",
                             value=lambda d: _live(d).get("state") or "idle"),
    SeeWaveSensorDescription(key="frames", translation_key="frames", icon="mdi:counter",
                             state_class=SensorStateClass.MEASUREMENT, value=lambda d: _live(d).get("frames", 0)),
    SeeWaveSensorDescription(key="nodes", translation_key="nodes", icon="mdi:lan",
                             state_class=SensorStateClass.MEASUREMENT, value=lambda d: d.get("nodes")),
    SeeWaveSensorDescription(key="msgs_per_min", translation_key="msgs_per_min", icon="mdi:speedometer",
                             native_unit_of_measurement="msg/min", state_class=SensorStateClass.MEASUREMENT,
                             value=lambda d: d.get("msgs_per_min")),
    SeeWaveSensorDescription(key="last_error", translation_key="last_error", icon="mdi:alert-circle-outline",
                             entity_category=EntityCategory.DIAGNOSTIC,
                             value=lambda d: (_live(d).get("error") or "none")[:250]),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(SeeWaveSensor(entry.runtime_data, d) for d in SENSORS)


class SeeWaveSensor(SeeWaveEntity, SensorEntity):
    def __init__(self, coordinator, description: SeeWaveSensorDescription):
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        return self.entity_description.value(self.coordinator.data or {})

    @property
    def extra_state_attributes(self):
        if self.entity_description.key != "state":
            return None
        live = _live(self.coordinator.data or {})
        return {"source_url": live.get("url"), "kind": live.get("kind"), "info": live.get("info"),
                "server_messages": live.get("messages"), "log_events": live.get("log_events"),
                "last_message_age_s": live.get("last_message_age")}
