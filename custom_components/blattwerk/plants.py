"""The plants: storage, readings, devices."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Any, TypedDict

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_UNIT_OF_MEASUREMENT,
    PERCENTAGE,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.uuid import random_uuid_hex

from . import logic, room_logic
from .catalog import Species
from .const import (
    CONF_HEATING,
    DOMAIN,
    SIGNAL_CHANGED,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .rooms import Reading, Rooms, number

TICK = timedelta(minutes=10)
SAVE_DELAY = 60
# A plant with a sensor remembers for so long how fast its room usually dries.
USUAL_OVER = timedelta(days=3)


class PlantError(Exception):
    """A refused change. The reason is shown on the page."""

    def __init__(self, reason: str) -> None:
        """Remember the reason."""
        super().__init__(reason)
        self.reason = reason


class Plant(TypedDict):
    """One plant as it is stored. Name and room are kept by its device."""

    id: str
    name: str
    species: str | None
    watering: str
    # Own values, None means the default of the watering type.
    threshold: int | None
    interval: int | None
    sensor: str | None
    last_watered: str | None
    # Without a sensor: the days of the interval that are used up, counted until when,
    # and the day it became due. A due day does not move any more.
    used: float
    counted_at: float
    due: str | None
    # Where it stands, one of room_logic.SPOTS.
    spot: str | None
    # The memory of the pot, only with a sensor.
    pot: dict[str, Any] | None


class PlantManager:
    """Knows all plants and keeps them up to date."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, catalog: dict[str, Species]
    ) -> None:
        """Start empty."""
        self.hass = hass
        self.entry = entry
        self.catalog = catalog
        self.plants: dict[str, Plant] = {}
        self._pots: dict[str, logic.Pot] = {}
        self._rooms = Rooms(hass)
        self._readings: dict[str, Reading] = {}
        self._usual: dict[str, float] = {}
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, STORAGE_KEY, atomic_writes=True
        )
        self._stop_listening: Callable[[], None] | None = None
        self._save_planned = False

    # --- Start and stop

    async def async_start(self) -> None:
        """Load the plants and start listening."""
        for plant in (await self._store.async_load() or {}).get("plants", []):
            pot = plant["pot"]
            if "counted_at" not in plant:
                # Stored by the first beta, which knew the last watering only.
                self._start_counting(plant)
            plant.setdefault("spot", None)
            self.plants[plant["id"]] = plant
            if pot is not None:
                self._pots[plant["id"]] = logic.Pot(**pot)
            self._async_device(plant)
        self._async_remove_orphans()
        self._async_listen()
        self.entry.async_on_unload(
            async_track_time_interval(self.hass, self._async_tick, TICK)
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, self._async_entity_changed
            )
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen(
                dr.EVENT_DEVICE_REGISTRY_UPDATED, self._async_device_changed
            )
        )
        # Before that most sensors have no value yet.
        self.entry.async_on_unload(async_at_started(self.hass, self._async_started))

    @callback
    def _async_started(self, hass: HomeAssistant) -> None:
        self._read_rooms()
        self.async_notify()

    async def async_stop(self) -> None:
        """Stop listening and save."""
        if self._stop_listening:
            self._stop_listening()
            self._stop_listening = None
        await self._store.async_save(self._data())

    @callback
    def _async_save_soon(self) -> None:
        """Save within a minute. A planned save is not pushed back by new readings."""
        if not self._save_planned:
            self._save_planned = True
            self._store.async_delay_save(self._data, SAVE_DELAY)

    def _data(self) -> dict[str, Any]:
        self._save_planned = False
        return {
            "plants": [
                {**plant, "pot": asdict(self._pots[key]) if plant["sensor"] else None}
                for key, plant in self.plants.items()
            ]
        }

    @callback
    def async_notify(self) -> None:
        """Tell entities and open pages that something changed."""
        async_dispatcher_send(self.hass, SIGNAL_CHANGED)

    async def _async_changed(self) -> None:
        """After every change by a person: listen, tell and save at once."""
        self._async_listen()
        self._read_rooms()
        self.async_notify()
        await self._store.async_save(self._data())

    # --- Readings

    @callback
    def _async_listen(self) -> None:
        """Follow the sensors that are in use now, and read them once."""
        if self._stop_listening:
            self._stop_listening()
            self._stop_listening = None
        sensors = [p["sensor"] for p in self.plants.values() if p["sensor"]]
        if sensors:
            self._stop_listening = async_track_state_change_event(
                self.hass, sensors, self._async_state_changed
            )
        self._read_all()

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        for plant in self.plants.values():
            if plant["sensor"] == event.data["entity_id"]:
                self._read(plant, event.data["new_state"])
        self._async_save_soon()
        self.async_notify()

    @callback
    def _async_tick(self, now: datetime) -> None:
        """Time passes: a sensor falls silent, a calendar day begins."""
        # The time since the last tick belongs to the air of the last tick.
        counted = self._count()
        self._read_rooms(remember=True)
        if self._read_all() or counted:
            self._async_save_soon()
        self.async_notify()

    def _read_all(self) -> bool:
        """Take in readings that did not change and so raised no event."""
        read = [
            self._read(plant, self.hass.states.get(plant["sensor"]))
            for plant in self.plants.values()
            if plant["sensor"]
        ]
        return any(read)

    def _read(self, plant: Plant, state: State | None) -> bool:
        if state is None or (raw := number(state.state)) is None:
            return False
        logic.add_sample(
            self._pots[plant["id"]],
            self.threshold(plant),
            state.last_reported.timestamp(),
            raw,
        )
        return True

    # --- The room

    def _read_rooms(self, *, remember: bool = False) -> None:
        """Read the sensors around all plants."""
        now = dt_util.utcnow()
        for key, plant in self.plants.items():
            device = self._device(key)
            self._readings[key] = self._rooms.read(
                device.area_id if device else None,
                plant["sensor"],
                now,
                remember=remember,
            )
            demand = self.demand(key)
            if remember and key in self._usual:
                step = TICK / USUAL_OVER
                self._usual[key] += (demand - self._usual[key]) * step
            else:
                self._usual.setdefault(key, demand)

    def _daylight(self) -> float:
        return room_logic.day_length(
            self.hass.config.latitude, dt_util.now().timetuple().tm_yday
        )

    def _climate(self, key: str) -> room_logic.Climate:
        return self._readings.get(key, Reading()).climate

    def _resting(self, key: str) -> bool:
        """Return whether the plant has its winter rest."""
        plant = self.plants[key]
        species = self.catalog.get(plant["species"] or "")
        return room_logic.is_resting(
            species.get("rest") if species else None,
            plant["watering"],
            self._climate(key),
            self._daylight(),
        )

    @property
    def heating(self) -> str | None:
        """Return how the home is heated. None: not chosen yet."""
        return self.entry.options.get(CONF_HEATING)

    def _spot_warmth(self, key: str) -> float:
        """Return how much warmer than the room the pot is where it stands."""
        reading = self._readings.get(key, Reading())
        heated = reading.heated
        if heated is None:
            heated = room_logic.heating_season(
                dt_util.now().month, self.hass.config.latitude
            )
        return room_logic.spot_warmth(
            self.plants[key]["spot"], reading.climate, heated=heated
        )

    def demand(self, key: str) -> float:
        """Return how fast the plant uses water in its room. 1 is normal."""
        return room_logic.demand(
            self._climate(key),
            self._daylight(),
            resting=self._resting(key),
            extra=self._spot_warmth(key),
        )

    def _start_counting(self, plant: Plant) -> None:
        """Count the days since the last watering, each as one."""
        now = dt_util.utcnow()
        last = dt_util.parse_datetime(plant["last_watered"] or "")
        plant["used"] = (now - last) / timedelta(days=1) if last else 0.0
        plant["counted_at"] = now.timestamp()
        plant["due"] = None

    def _count(self) -> bool:
        """Use up the interval of the plants without a sensor."""
        now = dt_util.utcnow().timestamp()
        counted = False
        for key, plant in self.plants.items():
            if plant["sensor"] or not plant["last_watered"]:
                continue
            due = self.next_watering(key)
            if due and due <= dt_util.now().date():
                plant["due"] = due.isoformat()
            days = max(0.0, now - plant["counted_at"]) / logic.DAY
            plant["used"] += days * self.demand(key)
            plant["counted_at"] = now
            counted = True
        return counted

    # --- Registries

    def _device(self, key: str) -> dr.DeviceEntry | None:
        return dr.async_get(self.hass).async_get_device_by_identifier(
            (DOMAIN, key), self.entry.entry_id
        )

    @callback
    def _async_remove_orphans(self) -> None:
        """Remove devices without a plant, for example after the storage was deleted."""
        devices = dr.async_get(self.hass)
        for device in dr.async_entries_for_config_entry(devices, self.entry.entry_id):
            if not any(key in self.plants for _, key in device.identifiers):
                devices.async_remove_device(device.id)

    def _species_name(self, plant: Plant) -> str | None:
        if (species := self.catalog.get(plant["species"] or "")) is None:
            return None
        return species["de" if self.hass.config.language.startswith("de") else "en"]

    @callback
    def _async_device(self, plant: Plant) -> str:
        """Create or update the device of a plant."""
        return (
            dr.async_get(self.hass)
            .async_get_or_create(
                config_entry_id=self.entry.entry_id,
                identifiers={(DOMAIN, plant["id"])},
                name=plant["name"],
                manufacturer="Blattwerk",
                model=self._species_name(plant),
            )
            .id
        )

    @callback
    def _async_entity_changed(
        self, event: Event[er.EventEntityRegistryUpdatedData]
    ) -> None:
        """Follow a sensor that got another entity ID."""
        old = event.data.get("old_entity_id")
        for plant in self.plants.values():
            if old and plant["sensor"] == old:
                plant["sensor"] = event.data["entity_id"]
                self._async_listen()
                self._store.async_delay_save(self._data, 0)
                self.async_notify()

    @callback
    def _async_device_changed(
        self, event: Event[dr.EventDeviceRegistryUpdatedData]
    ) -> None:
        """Show a new name or room that was set in Home Assistant."""
        if event.data["action"] == "update":
            self._read_rooms()
            self.async_notify()

    # --- What the plants look like

    def threshold(self, plant: Plant) -> int:
        """Return the moisture below which the plant needs water."""
        if plant["threshold"] is not None:
            return plant["threshold"]
        # A plant that runs by calendar has no threshold of its own.
        return logic.WATERING[plant["watering"]][0] or 0

    def interval(self, plant: Plant) -> int:
        """Return the days between waterings without a sensor."""
        return plant["interval"] or logic.WATERING[plant["watering"]][1]

    def state(self, key: str) -> str:
        """Return learning, good, thirsty or check."""
        plant = self.plants[key]
        if plant["sensor"]:
            return logic.pot_state(self._pots[key], dt_util.utcnow().timestamp())
        due = self.next_watering(key)
        return "good" if due and dt_util.now().date() < due else "thirsty"

    def moisture(self, key: str) -> float | None:
        """Return the moisture in percent of the pot's own scale."""
        if (pot := self._pots.get(key)) is None:
            return None
        if logic.trouble(pot, dt_util.utcnow().timestamp()):
            return None
        return logic.percent(pot)

    def next_watering(self, key: str) -> date | None:
        """Return the day of the next watering, with a sensor an estimate."""
        plant = self.plants[key]
        now = dt_util.utcnow().timestamp()
        if plant["sensor"]:
            if self.state(key) != "good":
                return None
            demand = self.demand(key)
            left = logic.days_left(
                self._pots[key],
                self.threshold(plant),
                now,
                demand / self._usual.get(key, demand),
            )
            if left is None:
                return None
            due = now + left * logic.DAY
        elif plant["last_watered"] is None:
            return None
        elif plant["due"]:
            return date.fromisoformat(plant["due"])
        else:
            due = logic.calendar_due(
                plant["counted_at"],
                plant["used"],
                self.interval(plant),
                self.demand(key),
            )
        return dt_util.as_local(dt_util.utc_from_timestamp(due)).date()

    def _room_dict(self, key: str) -> dict[str, Any]:
        """Return the room of a plant as the page shows it."""
        plant = self.plants[key]
        reading = self._readings.get(key, Reading())
        climate = reading.climate

        def rounded(value: float | None, digits: int = 0) -> float | None:
            return None if value is None else round(value, digits or None)

        species = self.catalog.get(plant["species"] or "")
        resting = self._resting(key)
        extra = self._spot_warmth(key)
        guessed = (
            climate.temperature + extra
            if extra
            and climate.temperature is not None
            and climate.soil_temperature is None
            else None
        )
        return {
            "temperature": rounded(climate.temperature, 1),
            "humidity": rounded(climate.humidity),
            "light": rounded(reading.lux),
            "soil_temperature": rounded(climate.soil_temperature, 1),
            # The soil on a warm spot without a sensor in it, and whether it is warm.
            "soil_guess": rounded(guessed),
            "warm_spot": extra > 0,
            "sources": reading.sources,
            # In steps of 5 %, so that the page does not move all the time.
            "demand": round(self.demand(key) * 20) * 5,
            "resting": resting,
            "hints": room_logic.hints(
                climate,
                soil=species["soil"],
                light=species["light"],
                air=species["air"],
                resting=resting,
                extra=extra,
            )
            if species
            else [],
        }

    def history(self, key: str) -> list[list[float]]:
        """Return the hourly moisture."""
        self._plant(key)
        return logic.history(self._pots[key]) if key in self._pots else []

    def as_dict(self, key: str) -> dict[str, Any]:
        """Return a plant as the page shows it."""
        plant = self.plants[key]
        pot = self._pots.get(key)
        device = self._device(key)
        moisture = self.moisture(key)
        due = self.next_watering(key)
        now = dt_util.utcnow().timestamp()
        return {
            "id": key,
            "name": (device and device.name_by_user) or plant["name"],
            "area_id": device.area_id if device else None,
            "spot": plant["spot"],
            "species": plant["species"],
            "watering": plant["watering"],
            "sensor": plant["sensor"],
            "state": self.state(key),
            "trouble": logic.trouble(pot, now) if pot else None,
            "moisture": None if moisture is None else round(moisture),
            "threshold": self.threshold(plant) if pot else None,
            "interval": None if pot else self.interval(plant),
            "next": due.isoformat() if due else None,
            "last_watered": plant["last_watered"],
            "room": self._room_dict(key),
            "calibrating_since": pot.calibrating_since if pot else None,
            "calibration_failed": pot.calibration_failed if pot else False,
            "calibrated": pot is not None and pot.wet is not None,
        }

    def sensors(self) -> list[dict[str, Any]]:
        """Return every sensor that can be put into a pot."""
        areas = ar.async_get(self.hass)
        devices = dr.async_get(self.hass)
        entities = er.async_get(self.hass)
        used = {p["sensor"]: p["id"] for p in self.plants.values() if p["sensor"]}
        found = []
        for state in self.hass.states.async_all("sensor"):
            if not self._fits(state):
                continue
            entry = entities.async_get(state.entity_id)
            device = (
                devices.async_get(entry.device_id)
                if entry and entry.device_id
                else None
            )
            area_id = (entry and entry.area_id) or (device and device.area_id)
            found.append(
                {
                    "entity_id": state.entity_id,
                    "name": state.name,
                    "area_id": area_id if areas.async_get_area(area_id or "") else None,
                    "value": number(state.state),
                    "used_by": used.get(state.entity_id),
                }
            )
        return sorted(found, key=lambda sensor: sensor["name"].casefold())

    def _fits(self, state: State | None) -> bool:
        """Only soil moisture in percent, and never a value from Blattwerk itself."""
        if (
            state is None
            or state.attributes.get(ATTR_DEVICE_CLASS) != SensorDeviceClass.MOISTURE
            or state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) != PERCENTAGE
        ):
            return False
        entry = er.async_get(self.hass).async_get(state.entity_id)
        return entry is None or entry.platform != DOMAIN

    # --- Changes

    def _plant(self, key: str) -> Plant:
        if (plant := self.plants.get(key)) is None:
            raise PlantError("not_found")
        return plant

    def _check_sensor(self, sensor: str, key: str | None = None) -> None:
        if not self._fits(self.hass.states.get(sensor)):
            raise PlantError("no_sensor")
        for plant in self.plants.values():
            if plant["sensor"] == sensor and plant["id"] != key:
                raise PlantError("sensor_used")

    def _check_name(self, name: str) -> str:
        if not (name := name.strip()):
            raise PlantError("no_name")
        return name

    def _check_area(self, area_id: str | None) -> None:
        if area_id and not ar.async_get(self.hass).async_get_area(area_id):
            raise PlantError("no_area")

    def _watering(self, species: str | None, watering: str | None) -> str:
        """Return the watering type: the one of the species, or the chosen one."""
        if species is not None:
            if species not in self.catalog:
                raise PlantError("no_species")
            return self.catalog[species]["water"]
        if watering is None:
            raise PlantError("no_species")
        return watering

    async def async_add(
        self,
        name: str,
        *,
        species: str | None = None,
        watering: str | None = None,
        sensor: str | None = None,
        area_id: str | None = None,
        spot: str | None = None,
        watered: bool = False,
    ) -> str:
        """Add a plant. `watered` means: watered well just now."""
        name = self._check_name(name)
        watering = self._watering(species, watering)
        self._check_area(area_id)
        if watering == "calendar":
            sensor = None
        if sensor:
            self._check_sensor(sensor)
        now = dt_util.utcnow()
        key = random_uuid_hex()
        plant = self.plants[key] = Plant(
            id=key,
            name=name,
            species=species,
            watering=watering,
            threshold=None,
            interval=None,
            sensor=sensor,
            last_watered=now.isoformat() if watered else None,
            used=0.0,
            counted_at=now.timestamp(),
            due=None,
            spot=spot,
            pot=None,
        )
        if sensor:
            self._pots[key] = logic.Pot(last_seen=now.timestamp())
            if watered:
                logic.start_calibration(self._pots[key], now.timestamp())
        device_id = self._async_device(plant)
        dr.async_get(self.hass).async_update_device(device_id, area_id=area_id)
        await self._async_changed()
        return key

    async def async_update(self, key: str, changes: dict[str, Any]) -> None:
        """Change a plant. Only what is in `changes`."""
        plant = self._plant(key)
        new = dict(plant)
        if "name" in changes:
            new["name"] = self._check_name(changes["name"])
        if "species" in changes or "watering" in changes:
            new["species"] = changes.get("species")
            new["watering"] = self._watering(new["species"], changes.get("watering"))
            new["threshold"] = new["interval"] = None
        if "sensor" in changes:
            new["sensor"] = changes["sensor"]
        if new["watering"] == "calendar":
            new["sensor"] = None
        if new["sensor"] and new["sensor"] != plant["sensor"]:
            self._check_sensor(new["sensor"], key)
        if "area_id" in changes:
            self._check_area(changes["area_id"])
        for field in ("threshold", "interval", "spot"):
            if field in changes:
                new[field] = changes[field]
        if new["spot"] != plant["spot"]:
            self._usual.pop(key, None)

        if new["sensor"] != plant["sensor"]:
            self._pots.pop(key, None)
            if new["sensor"]:
                self._pots[key] = logic.Pot(last_seen=dt_util.utcnow().timestamp())
        interval, sensor = self.interval(plant), plant["sensor"]
        plant.update(new)  # type: ignore[typeddict-item]
        if plant["sensor"] != sensor:
            self._start_counting(plant)
        elif self.interval(plant) != interval:
            plant["due"] = None
        if key in self._pots:
            logic.threshold_changed(self._pots[key], self.threshold(plant))

        device_id = self._async_device(plant)
        devices = dr.async_get(self.hass)
        if "name" in changes:
            devices.async_update_device(device_id, name_by_user=None)
        if "area_id" in changes:
            devices.async_update_device(device_id, area_id=changes["area_id"])
        await self._async_changed()

    async def async_set_heating(self, heating: str) -> None:
        """Remember how the home is heated. Pots on the floor follow."""
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, CONF_HEATING: heating}
        )
        for key, plant in self.plants.items():
            spot = plant["spot"]
            plant["spot"] = room_logic.SPOT_AFTER[heating].get(spot or "", spot)
            if plant["spot"] != spot:
                self._usual.pop(key, None)
        await self._async_changed()

    async def async_delete(self, key: str) -> None:
        """Delete a plant with its device."""
        self._plant(key)
        self.plants.pop(key)
        self._pots.pop(key, None)
        self._readings.pop(key, None)
        self._usual.pop(key, None)
        if device := self._device(key):
            dr.async_get(self.hass).async_remove_device(device.id)
        await self._async_changed()

    async def async_water(self, key: str) -> None:
        """The plant was watered."""
        plant = self._plant(key)
        now = dt_util.utcnow()
        plant["last_watered"] = now.isoformat()
        self._start_counting(plant)
        if (pot := self._pots.get(key)) is not None:
            if pot.wet is None:
                logic.start_calibration(pot, now.timestamp())
            else:
                logic.mute(pot, now.timestamp())
        await self._async_changed()

    async def async_recalibrate(self, key: str) -> None:
        """Learn the pot anew, after repotting or with another sensor in it."""
        self._plant(key)
        if key not in self._pots:
            raise PlantError("no_sensor")
        self._pots[key] = logic.Pot(last_seen=dt_util.utcnow().timestamp())
        await self._async_changed()
