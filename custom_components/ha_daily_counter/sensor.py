import logging
from datetime import datetime
from typing import Any

from homeassistant.components.recorder import DOMAIN as RECORDER_DOMAIN
from homeassistant.components.recorder.statistics import async_update_statistics_metadata
from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNKNOWN, EntityCategory, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device import async_entity_id_to_device
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import (
    async_track_entity_registry_updated_event,
    async_track_point_in_utc_time,
    async_track_state_change_event,
)
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.setup import async_when_setup
from homeassistant.util import dt as dt_util

from .const import (
    CONF_COUNT_MODE,
    CONF_DIAGNOSTIC,
    CONF_MAX_CHANGES,
    CONF_RESET_CYCLE,
    CONF_TRACK_USAGE_TIME,
    CONF_USAGE_STATE,
    DEFAULT_COUNT_MODE,
    DEFAULT_DIAGNOSTIC,
    DEFAULT_MAX_CHANGES,
    DEFAULT_RESET_CYCLE,
    DOMAIN,
    RESET_CYCLES,
)
from .counting import can_increment
from .device_link import source_registry_update_requires_sync, sync_device_link
from .entity_cache import cache_entity, rekey_cached_entity, remove_cached_entity
from .reset import current_period_start, next_reset_time
from .trigger import entered_target_state, event_trigger_matches
from .usage_sensor import HAUsageTimeEntity
from .usage_time import usage_time_cache_key

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up HA Daily Counter sensors from config entry."""
    counters = entry.options.get("counters", [])

    # Fallback for entries created before v1.5.2: triggers were stored in entry.data
    # instead of entry.options, so no entities were ever registered.
    if not counters and entry.data.get("triggers"):
        counters = [
            {
                "id": entry.entry_id,
                "name": entry.title,
                "triggers": entry.data.get("triggers", []),
                "logic": entry.data.get("logic", "OR"),
            }
        ]
        _LOGGER.warning(
            "Entry '%s' was created before v1.5.2 and has no counters in options. "
            "Loaded from entry.data as fallback. Re-create the entry to migrate.",
            entry.title,
        )

    enabled_usage_unique_ids = {
        f"{entry.entry_id}_{cfg.get('id', 'unknown')}_usage_time"
        for cfg in counters
        if cfg.get(CONF_TRACK_USAGE_TIME, False) and cfg.get(CONF_USAGE_STATE)
    }
    entity_registry = er.async_get(hass)
    for registry_entry in er.async_entries_for_config_entry(
        entity_registry, entry.entry_id
    ):
        if (
            registry_entry.domain == Platform.SENSOR
            and registry_entry.platform == DOMAIN
            and registry_entry.unique_id.endswith("_usage_time")
            and registry_entry.unique_id not in enabled_usage_unique_ids
        ):
            entity_registry.async_remove(registry_entry.entity_id)

    entities: list[SensorEntity] = []

    for cfg in counters:
        entity = HADailyCounterEntity(hass, entry.entry_id, cfg)
        entities.append(entity)
        if cfg.get(CONF_TRACK_USAGE_TIME, False) and cfg.get(CONF_USAGE_STATE):
            entities.append(HAUsageTimeEntity(hass, entry.entry_id, cfg))

    if entities:
        async_add_entities(entities)


class HADailyCounterEntity(SensorEntity, RestoreEntity):
    """Sensor that counts trigger events and resets on a configured cycle."""

    _attr_icon = "mdi:counter"
    # A supported state class makes the integer state eligible for Recorder
    # long-term statistics without exposing a display unit.
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_should_poll = False

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        counter_config: dict[str, Any],
    ) -> None:
        self.hass = hass
        self._entry_id = entry_id

        # Build the canonical triggers list from whatever format the config uses.
        # v1.3.0 stored a single trigger_entity / trigger_state pair.
        # v1.3.1+ stores a "triggers" list.
        if "triggers" in counter_config and isinstance(counter_config["triggers"], list):
            self._triggers_list: list[dict[str, str]] = counter_config["triggers"]
        elif "trigger_entity" in counter_config:
            self._triggers_list = [
                {
                    "entity": counter_config.get("trigger_entity", ""),
                    "state": counter_config.get("trigger_state", ""),
                }
            ]
        else:
            _LOGGER.warning("Invalid counter config: %s", counter_config)
            self._triggers_list = []

        self._logic: str = counter_config.get("logic", "OR")
        self._reset_cycle: str = counter_config.get(
            CONF_RESET_CYCLE, DEFAULT_RESET_CYCLE
        )
        self._count_mode: str = counter_config.get(
            CONF_COUNT_MODE, DEFAULT_COUNT_MODE
        )
        self._attr_entity_category = (
            EntityCategory.DIAGNOSTIC
            if counter_config.get(CONF_DIAGNOSTIC, DEFAULT_DIAGNOSTIC)
            else None
        )
        try:
            self._max_changes = max(
                1, int(counter_config.get(CONF_MAX_CHANGES, DEFAULT_MAX_CHANGES))
            )
        except (TypeError, ValueError):
            self._max_changes = DEFAULT_MAX_CHANGES

        # Keep a single _trigger_entity / _trigger_state for backward-compat
        # code paths that still reference these attributes.
        first = self._triggers_list[0] if self._triggers_list else {}
        self._trigger_entity: str = first.get("entity", "")
        self._trigger_state: str = first.get("state", "")
        self.device_entry = (
            async_entity_id_to_device(hass, self._trigger_entity)
            if len(self._triggers_list) == 1 and self._trigger_entity
            else None
        )

        self._unique_id = f"{entry_id}_{counter_config.get('id', 'unknown')}"
        self._name: str = counter_config.get("name", "Unnamed Counter")
        self._attr_native_value: int = 0
        self._cancel_reset: Any = None

    @property
    def unique_id(self) -> str:
        return self._unique_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def native_value(self) -> int:
        return self._attr_native_value

    @property
    def device_info(self) -> DeviceInfo | None:
        """Return fallback device information for Home Assistant UI.

        Single-trigger counters link directly to the source entity's device
        through device_entry. Counters without a source device, or with
        triggers from multiple devices, use an independent virtual device.
        """
        if self.device_entry is not None:
            return None

        return DeviceInfo(
            identifiers={(DOMAIN, self._unique_id)},
            name=self._name,
            manufacturer="Geek-MD",
            model="HA Daily Counter",
        )

    async def async_added_to_hass(self) -> None:
        """Restore state, subscribe to triggers, schedule reset, and cache entity."""
        await super().async_added_to_hass()

        # Restore last state
        if (last := await self.async_get_last_state()) and last.state.isdigit():
            period_start = current_period_start(dt_util.now(), self._reset_cycle)
            if period_start is None or last.last_updated >= period_start:
                self._attr_native_value = int(last.state)
                _LOGGER.debug(
                    "Restored state for '%s': %d",
                    self._name,
                    self._attr_native_value,
                )
            else:
                _LOGGER.info(
                    "Counter '%s' started a new %s period while Home Assistant "
                    "was offline; previous value was not restored",
                    self._name,
                    self._reset_cycle,
                )

        # Subscribe to ALL configured trigger entities
        trigger_entities = [t["entity"] for t in self._triggers_list if t.get("entity")]
        if trigger_entities:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass,
                    trigger_entities,
                    self._handle_trigger_state_change,
                )
            )
            _LOGGER.debug(
                "Subscribed to %d trigger(s) for '%s': %s",
                len(trigger_entities),
                self._name,
                trigger_entities,
            )
        else:
            _LOGGER.warning("Counter '%s' has no valid trigger entities", self._name)

        # Schedule the configured reset cycle. Entries created before this option
        # existed retain the original daily behaviour.
        next_reset = self._get_next_reset_time()
        self.async_on_remove(self._cancel_scheduled_reset)
        if next_reset is not None:
            self._schedule_reset(next_reset)
            _LOGGER.debug("Scheduled reset for '%s' at %s", self._name, next_reset)

        # Publish the restored value explicitly. Besides making it immediately
        # available, this creates a Recorder state after a Home Assistant restart.
        self.async_write_ha_state()

        # Remove the legacy "events" unit from Recorder metadata after the
        # recorder component is ready, preserving existing long-term statistics.
        async_when_setup(
            self.hass,
            RECORDER_DOMAIN,
            self._async_migrate_statistics_unit,
        )

        # A source integration can temporarily remove and later recreate its
        # device during a failed reload. Home Assistant then detaches this entity
        # from the removed device. Follow the source entity's registry entry so
        # the counter is linked to the replacement device without being reloaded.
        if len(self._triggers_list) == 1 and self._trigger_entity:
            self._sync_device_link()
            self.async_on_remove(
                async_track_entity_registry_updated_event(
                    self.hass,
                    self._trigger_entity,
                    self._handle_source_registry_update,
                )
            )

        # Cache this entity for service and reset-button access. The entity ID can
        # change in place, while the unique ID remains a stable internal lookup.
        cache_entity(
            self.hass.data.setdefault(DOMAIN, {}),
            self.entity_id,
            self._unique_id,
            self,
        )
        self.async_on_remove(self._remove_from_service_cache)
        _LOGGER.debug("Cached entity '%s' for services", self.entity_id)

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Re-key service access after an in-place entity registry rename."""
        super().async_entity_id_changed(old_entity_id)
        rekey_cached_entity(
            self.hass.data.setdefault(DOMAIN, {}),
            old_entity_id,
            self.entity_id,
            self,
        )
        _LOGGER.debug(
            "Updated service cache for renamed counter '%s' -> '%s'",
            old_entity_id,
            self.entity_id,
        )

    @callback
    def _remove_from_service_cache(self) -> None:
        """Remove this counter's mutable and stable service-cache keys."""
        cache = self.hass.data.get(DOMAIN)
        if cache is None:
            return
        remove_cached_entity(cache, self.entity_id, self._unique_id, self)

    async def _async_migrate_statistics_unit(
        self, hass: HomeAssistant, _component: str
    ) -> None:
        """Migrate legacy Recorder metadata to a unitless numeric statistic."""
        async_update_statistics_metadata(
            hass,
            self.entity_id,
            new_unit_class=None,
            new_unit_of_measurement=None,
        )

    @callback
    def _handle_source_registry_update(self, event: Any) -> None:
        """Relink when the source entity is created or changes device."""
        if source_registry_update_requires_sync(event.data):
            self._sync_device_link()

    @callback
    def _sync_device_link(self) -> None:
        """Keep a single-trigger counter on its source entity's device."""
        ent_reg = er.async_get(self.hass)
        if not sync_device_link(
            ent_reg,
            self._trigger_entity,
            self.entity_id,
        ):
            return

        _LOGGER.debug(
            "Relinking counter '%s' to the device of '%s'",
            self.entity_id,
            self._trigger_entity,
        )

    def _schedule_reset(self, reset_at: datetime) -> None:
        """Schedule the next reset."""
        self._cancel_reset = async_track_point_in_utc_time(
            self.hass,
            self._reset_counter,
            reset_at,
        )

    @callback
    def _cancel_scheduled_reset(self) -> None:
        """Cancel the currently scheduled reset when the entity is unloaded."""
        if self._cancel_reset is not None:
            self._cancel_reset()
            self._cancel_reset = None

    @callback
    def _handle_trigger_state_change(self, event: Any) -> None:
        """Increment counter when trigger conditions are met.

        OR logic (default): increment when ANY configured trigger entity
        transitions to its specified state.

        AND logic: increment only when the entity that just changed satisfies
        its trigger state AND every other trigger entity is already in its
        required state simultaneously.
        """
        new_state = event.data.get("new_state")
        if not new_state or new_state.state in (STATE_UNKNOWN, None):
            return

        old_state = event.data.get("old_state")
        changed_entity: str = event.data.get("entity_id", "")

        if changed_entity.startswith("event."):
            if any(
                trigger.get("entity") == changed_entity
                and event_trigger_matches(
                    old_state.state if old_state else None,
                    new_state.state,
                    new_state.attributes.get("event_type"),
                    trigger.get("state", ""),
                    old_state.last_updated if old_state else None,
                )
                for trigger in self._triggers_list
            ):
                self._increment_counter("OR")
            return

        if self._logic == "AND":
            # All triggers must be satisfied at the same time.
            for trigger in self._triggers_list:
                t_entity = trigger.get("entity", "")
                t_state = trigger.get("state", "")
                if t_entity == changed_entity:
                    if not entered_target_state(
                        old_state.state if old_state else None,
                        new_state.state,
                        t_state,
                    ):
                        return  # The changed entity didn't enter its trigger state
                else:
                    current = self.hass.states.get(t_entity)
                    if not current or current.state != t_state:
                        return  # Another trigger is not in its required state
            # All conditions met
            self._increment_counter("AND")
        else:
            # OR logic: increment when the changed entity matches any trigger.
            for trigger in self._triggers_list:
                if (
                    trigger.get("entity") == changed_entity
                    and entered_target_state(
                        old_state.state if old_state else None,
                        new_state.state,
                        trigger.get("state", ""),
                    )
                ):
                    self._increment_counter("OR")
                    break

    @callback
    def _increment_counter(self, logic: str) -> None:
        """Increment once unless the configured cycle limit has been reached."""
        if not can_increment(
            self._attr_native_value, self._count_mode, self._max_changes
        ):
            _LOGGER.debug(
                "Counter '%s' ignored a matching transition because its "
                "per-cycle limit of %d was reached",
                self._name,
                self._max_changes,
            )
            return

        self._attr_native_value += 1
        self.async_write_ha_state()
        _LOGGER.debug(
            "Counter '%s' incremented to %d (%s logic)",
            self._name,
            self._attr_native_value,
            logic,
        )

    @callback
    def _reset_counter(self, now: datetime) -> None:
        """Reset the counter to 0 and reschedule next reset."""
        self.async_reset_counter()
        _LOGGER.info("Counter '%s' reset to 0", self._name)

        next_reset = self._get_next_reset_time()
        if next_reset is not None:
            self._schedule_reset(next_reset)
            _LOGGER.debug("Next reset for '%s' scheduled at %s", self._name, next_reset)

    @callback
    def async_reset_counter(self) -> None:
        """Reset the counter from a button, service, or scheduled callback."""
        self._attr_native_value = 0
        self.async_write_ha_state()
        usage_sensor = self.hass.data.get(DOMAIN, {}).get(
            usage_time_cache_key(self._unique_id)
        )
        if usage_sensor is not None:
            usage_sensor.async_reset_usage_time()

    def _get_next_reset_time(self) -> datetime | None:
        """Return the next reset boundary in Home Assistant's local timezone."""
        if self._reset_cycle not in RESET_CYCLES:
            _LOGGER.warning(
                "Unknown reset cycle '%s' for '%s'; using daily",
                self._reset_cycle,
                self._name,
            )
        return next_reset_time(dt_util.now(), self._reset_cycle)
