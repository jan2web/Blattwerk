"""The plants: storage, readings, devices."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
from typing import Any, NotRequired, TypedDict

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
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.uuid import random_uuid_hex

from . import care, light, logic, measuring, phone, plan, reminders, room_logic
from .catalog import Species
from .const import (
    CONF_HEATING,
    DOMAIN,
    SIGNAL_CHANGED,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .photo import Photo
from .plantbook import Plantbook
from .rooms import Reading, Rooms, number

TICK = timedelta(minutes=10)
SAVE_DELAY = 60
# A plant with a sensor remembers for so long how fast its room usually dries.
USUAL_OVER = timedelta(days=3)
# After a restart the message of the day is still worth sending for so long.
LATE = timedelta(hours=3)
# A noticed watering is shown for so long.
NOTICED_FOR = timedelta(hours=18)
# After "got it" the warning about wet soil comes again, if nothing has changed.
SOAKED_AGAIN = timedelta(days=5)


class PlantError(Exception):
    """A refused change. The reason is shown on the page."""

    def __init__(self, reason: str) -> None:
        """Remember the reason."""
        super().__init__(reason)
        self.reason = reason


class Own(TypedDict):
    """What a person set for a plant that is not in the catalogue.

    When to water it is in `threshold` and `interval` of the plant.
    """

    picture: str
    light: str
    # Weeks between two feeds, 0 for never.
    feed: int
    # The temperatures it can stand.
    min: int
    max: int
    # Only from the Open Plantbook: the air it likes, and the name it has there.
    air: NotRequired[str]
    book: NotRequired[str]


# For plants of the first betas that were added without the catalogue.
OWN = Own(picture="eche", light="half", feed=4, min=12, max=30)


class Place(TypedDict):
    """A place on the plan of a room. It means nothing in another room."""

    area_id: str
    cell: int


class Noticed(TypedDict):
    """A watering that nobody tapped, the sensor showed it."""

    at: str
    # False: some water came, but the plant is still thirsty.
    enough: bool
    # The last watering before that, if somebody says it is wrong.
    before: str | None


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
    noticed: Noticed | None
    # The warning about wet soil was read and is silent until then.
    soaked_until: float
    # Without a sensor: the days of the interval that are used up, counted until when,
    # and the day it became due. A due day does not move any more.
    used: float
    counted_at: float
    due: str | None
    # Where it stands, one of room_logic.SPOTS.
    spot: str | None
    place: Place | None
    # Only for plants that are not in the catalogue.
    own: Own | None
    # The day it was added. None: before Blattwerk knew about care.
    added: str | None
    # The last day of every task of care.TASKS.
    care: dict[str, str]
    # The memory of the pot, only with a sensor.
    pot: dict[str, Any] | None


class Room(TypedDict):
    """What a person told once about a room: door, windows and heating."""

    # Spot on the plan and direction in degrees of every window.
    windows: list[list[int]]
    heating: str
    # The spot of the door. It only shows from where to look at the plan.
    door: NotRequired[int | None]
    # What measuring found out: the fields of light.Correction, `share` and `at`.
    light: NotRequired[dict[str, Any]]


class House(TypedDict):
    """What a person told once about messages."""

    # When the phones get a message on days with something to do. None: never.
    time: str | None
    # Config entries of the Home Assistant app.
    phones: list[str]
    # The day of the last message.
    sent: str | None
    # What the button of the last message stands for.
    asked: dict[str, list[str]]
    # What was already told and is still true.
    told: list[str]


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
        # By area ID, only the rooms that were set up.
        self.rooms: dict[str, Room] = {}
        # None: nobody was asked yet.
        self.house: House | None = None
        # The look of the page, one of LOOKS. None: like the Nordlicht dashboard.
        self.look: str | None = None
        self.reminders: dict[str, reminders.Reminder] = {}
        self.measuring = measuring.Measuring(self, None)
        self.book = Plantbook(hass, entry)
        self.photo = Photo(hass, entry, catalog)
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
        stored = await self._store.async_load() or {}
        self.rooms = stored.get("rooms", {})
        for room in self.rooms.values():
            plan.upgrade(room)  # type: ignore[arg-type]
        self.house = stored.get("house")
        self.look = stored.get("look")
        self.reminders = {item["id"]: item for item in stored.get("reminders", [])}
        self.measuring = measuring.Measuring(self, stored.get("measuring"))
        for plant in stored.get("plants", []):
            pot = plant["pot"]
            if "counted_at" not in plant:
                # Stored by the first beta, which knew the last watering only.
                self._start_counting(plant)
            plant.setdefault("spot", None)
            plant.setdefault("place", None)
            plant.setdefault("added", None)
            plant.setdefault("care", {})
            plant.setdefault("noticed", None)
            plant.setdefault("soaked_until", 0)
            plant.setdefault("own", None if plant["species"] else Own(**OWN))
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
            async_track_time_interval(self.hass, self.async_measure, TICK)
        )
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self.async_minute, second=0)
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen(phone.EVENT_ACTION, self._async_tapped)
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

    async def _async_started(self, hass: HomeAssistant) -> None:
        self._read_rooms()
        await self.measuring.async_tidy()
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
            ],
            "rooms": self.rooms,
            "house": self.house,
            "look": self.look,
            "reminders": list(self.reminders.values()),
            "measuring": self.measuring.data,
        }

    async def async_save(self) -> None:
        """Save at once."""
        await self._store.async_save(self._data())

    @callback
    def async_notify(self) -> None:
        """Tell entities and open pages that something changed."""
        async_dispatcher_send(self.hass, SIGNAL_CHANGED)

    async def _async_changed(self) -> None:
        """After every change by a person: listen, tell and save at once."""
        self._async_listen()
        self._read_rooms()
        self.async_notify()
        await self.async_save()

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
        pot = self._pots[plant["id"]]
        before = pot.watered_at
        logic.add_sample(
            pot, self.threshold(plant), state.last_reported.timestamp(), raw
        )
        if pot.watered_at is not None and pot.watered_at != before:
            self._notice(plant, pot, pot.watered_at)
        return True

    def _notice(self, plant: Plant, pot: logic.Pot, when: float) -> None:
        """Tick off a watering that nobody tapped."""
        last = dt_util.parse_datetime(plant["last_watered"] or "")
        if last and when - last.timestamp() < logic.RISE_QUIET:
            return
        at = dt_util.utc_from_timestamp(when).isoformat()
        enough = logic.enough_water(pot, self.threshold(plant))
        plant["noticed"] = Noticed(at=at, enough=enough, before=plant["last_watered"])
        if enough:
            plant["last_watered"] = at
            self._start_counting(plant)

    async def async_measure(self, now: datetime) -> None:
        """Go on with measuring the light. Pausing needs the automations to be there."""
        if not self.measuring.running or not self.hass.is_running:
            return
        assert self.measuring.data
        key = self.measuring.data["plant"]
        if (result := await self.measuring.async_tick(now)) is None:
            self._async_save_soon()
            self.async_notify()
            return
        await self._async_changed()
        await self._async_send(
            phone.text(
                self.hass,
                "measured" if result == "done" else "not_measured",
                [self.name(key)],
            ),
            tag="_light",
            path=f"/plant/{key}",
        )

    # --- Messages and reminders

    async def _async_send(self, message: str, **more: Any) -> int:
        """Send a message to all phones that were chosen."""
        phones = self.house["phones"] if self.house else []
        return await phone.async_send(self.hass, phones, message, **more)

    async def async_minute(self, now: datetime) -> None:
        """Send what is due at this time of the day."""
        local = dt_util.now()
        for reminder in list(self.reminders.values()):
            at = dt_util.parse_datetime(reminder["next"] or "")
            if at is None or at > local:
                continue
            reminder["due"] = True
            following = reminders.next_at(dict(reminder), local)
            reminder["next"] = following.isoformat() if following else None
            self.async_notify()
            await self.async_save()
            await self._async_send(
                reminder["text"],
                title=self.name(reminder["plant"]),
                tag=f"_{reminder['id']}",
                path=f"/plant/{reminder['plant']}",
                actions=[
                    (phone.TICKED + reminder["id"], phone.text(self.hass, "ticked"))
                ],
            )
        if self.house and self._time_passed(local):
            self.house["sent"] = local.date().isoformat()
            at = datetime.combine(
                local.date(), time.fromisoformat(self.house["time"] or ""), local.tzinfo
            )
            message = self._message_of_the_day() if local - at < LATE else None
            await self.async_save()
            if message:
                await self._async_send(message[0], actions=message[1])

    def _time_passed(self, local: datetime) -> bool:
        """Return whether the message of today is still to be sent."""
        return bool(
            self.house
            and self.house["time"]
            and self.house["sent"] != local.date().isoformat()
            and local.time() >= time.fromisoformat(self.house["time"])
        )

    def _message_of_the_day(self) -> tuple[str, list[tuple[str, str]]] | None:
        """Return what is to do today. None: nothing, then the phone stays silent."""
        assert self.house

        def say(kind: str, keys: list[str]) -> str:
            return phone.text(self.hass, kind, [self.name(key) for key in keys])

        parts = []
        actions = []
        thirsty = [key for key in self.plants if self.state(key) == "thirsty"]
        self.house["asked"] = {}
        if thirsty:
            many = len(thirsty) > 1
            parts.append(say("thirsty_many" if many else "thirsty_one", thirsty))
            # A button of an older message must not water the plants of today.
            token = random_uuid_hex()[:8]
            self.house["asked"] = {token: thirsty}
            actions.append(
                (
                    phone.WATERED + token,
                    phone.text(self.hass, "watered_all" if many else "watered"),
                )
            )
        # Everything else is said once, not again every day.
        open_now: dict[str, list[str]] = {}
        for key in self.plants:
            kinds = [task["task"] for task in self.care(key)]
            kinds += [
                hint for hint in self._room_dict(key)["hints"] if hint in ("cold", "hot")
            ]
            if self.state(key) == "check":
                kinds.append("check")
            if self.soaked(key):
                kinds.append("soaked")
            for kind in kinds:
                open_now.setdefault(kind, []).append(key)
        told = set(self.house["told"])
        for kind in ("check", "soaked", "cold", "hot", *care.TASKS):
            keys = [k for k in open_now.get(kind, []) if f"{kind} {k}" not in told]
            if keys:
                parts.append(say(kind, keys))
        self.house["told"] = [f"{kind} {k}" for kind in open_now for k in open_now[kind]]
        return ("\n".join(parts), actions) if parts else None

    async def _async_tapped(self, event: Event) -> None:
        """Somebody tapped a button of a message."""
        action = str(event.data.get("action", ""))
        if action.startswith(phone.WATERED) and self.house:
            keys = self.house["asked"].pop(action.removeprefix(phone.WATERED), [])
            for key in keys:
                # Not twice, if somebody was faster on the page.
                if key in self.plants and self.state(key) == "thirsty":
                    await self.async_water(key)
        elif action.startswith(phone.TICKED):
            key = action.removeprefix(phone.TICKED)
            if key in self.reminders:
                await self.async_tick_reminder(key)

    async def async_set_house(self, at: str | None, phones: list[str]) -> None:
        """Choose when which phones get a message."""
        now = dt_util.now()
        passed = at is not None and now.time() >= time.fromisoformat(at)
        self.house = {
            "asked": {},
            "told": [],
            **(self.house or {}),  # type: ignore[typeddict-item]
            "time": at,
            "phones": phones,
            # A time that is already over counts from tomorrow on.
            "sent": now.date().isoformat() if passed else None,
        }
        await self._async_changed()

    async def async_test_message(self, phones: list[str]) -> int:
        """Send a message to try it out."""
        return await phone.async_send(
            self.hass, phones, phone.text(self.hass, "test"), tag="_test"
        )

    async def async_set_reminder(self, key: str | None, values: dict[str, Any]) -> str:
        """Add or change a reminder."""
        self._plant(values["plant"])
        if key is not None and key not in self.reminders:
            raise PlantError("no_reminder")
        if not (text := values["text"].strip()):
            raise PlantError("no_text")
        first = reminders.next_at(values, dt_util.now())
        if first is None:
            raise PlantError("past")
        key = key or random_uuid_hex()
        self.reminders[key] = {
            **values,  # type: ignore[typeddict-item]
            "id": key,
            "text": text,
            "due": False,
            "next": first.isoformat(),
        }
        await self._async_changed()
        return key

    async def async_tick_reminder(self, key: str) -> None:
        """A reminder is done until the next time."""
        if key not in self.reminders:
            raise PlantError("no_reminder")
        self.reminders[key]["due"] = False
        if self.reminders[key]["next"] is None:
            del self.reminders[key]
        await self._async_changed()

    async def async_delete_reminder(self, key: str) -> None:
        """Forget a reminder."""
        self.reminders.pop(key, None)
        await self._async_changed()

    # --- The room

    def lamp_on(self, area_id: str) -> bool:
        """Return whether a lamp in the room is on."""
        return self._rooms.lamp_on(area_id)

    async def async_light(
        self, windows: list[list[int]], need: str, area_id: str | None
    ) -> dict[str, Any]:
        """Return how much light every place of a room gets."""
        return await self.hass.async_add_executor_job(
            plan.grid,
            windows,
            need,
            self.hass.config.latitude,
            self._correction(area_id, windows),
        )

    def _correction(
        self, area_id: str | None, windows: list[list[int]]
    ) -> light.Correction:
        """Return what was measured in a room, if its windows are still the same."""
        room = self.rooms.get(area_id or "")
        if (
            room is None
            or "light" not in room
            or room["windows"] != sorted(windows)
        ):
            return light.Correction()
        found = room["light"]
        return light.Correction(
            **{key: found[key] for key in ("sky", "sun", "spread", "days", "turned")}
        )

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
        """Return how most of the home is heated: the suggestion for every room."""
        return self.entry.options.get(CONF_HEATING)

    def _room(self, key: str) -> Room | None:
        """Return the room of a plant, if it was set up."""
        device = self._device(key)
        return self.rooms.get(device.area_id or "") if device else None

    def spot(self, key: str) -> str | None:
        """Return where the plant stands, as it fits the heating of its room."""
        spot = self.plants[key]["spot"]
        room = self._room(key)
        heating = room["heating"] if room else self.heating
        return room_logic.SPOT_AFTER.get(heating or "", {}).get(spot or "", spot)

    def _cell(self, key: str) -> int | None:
        """Return the place on the plan of the room it is in now."""
        place = self.plants[key]["place"]
        device = self._device(key)
        if place is None or device is None or place["area_id"] != device.area_id:
            return None
        return place["cell"]

    def _window(self, key: str) -> int | None:
        """Return the light of the windows. A light sensor knows better."""
        room = self._room(key)
        if room is None or self._readings.get(key, Reading()).lux is not None:
            return None
        return room_logic.window_light(
            [faces for _, faces in room["windows"]],
            self.hass.config.latitude,
        )

    def _spot_warmth(self, key: str) -> float:
        """Return how much warmer than the room the pot is where it stands."""
        reading = self._readings.get(key, Reading())
        heated = reading.heated
        if heated is None:
            heated = room_logic.heating_season(
                dt_util.now().month, self.hass.config.latitude
            )
        return room_logic.spot_warmth(
            self.spot(key), reading.climate, heated=heated
        )

    def demand(self, key: str) -> float:
        """Return how fast the plant uses water in its room. 1 is normal."""
        return room_logic.demand(
            self._climate(key),
            self._daylight(),
            resting=self._resting(key),
            extra=self._spot_warmth(key),
            window=self._window(key),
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
        if old:
            self.measuring.renamed(old, event.data["entity_id"])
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

    def name(self, key: str) -> str:
        """Return the name of a plant, also one that was set in Home Assistant."""
        device = self._device(key)
        return (device and device.name_by_user) or self.plants[key]["name"]

    def needs(self, key: str) -> care.Needs:
        """Return the care a plant needs."""
        plant = self.plants[key]
        if species := self.catalog.get(plant["species"] or ""):
            return care.Needs(
                feed=species["feed"],
                prune=species["prune"],
                prune_month=species.get("prune_month", 0),
                repot=species["repot"],
                dust=species.get("dust", False),
                rest="rest" in species,
            )
        return care.Needs(feed=plant["own"]["feed"] if plant["own"] else 0)

    def care(self, key: str) -> list[dict[str, Any]]:
        """Return what is to do now besides watering."""
        plant = self.plants[key]
        return care.due(
            self.needs(key),
            dt_util.now().date(),
            plant["care"],
            plant["added"],
            self.hass.config.latitude,
        )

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

    def soaked(self, key: str) -> int | None:
        """Return for how many days the soil stays too wet, unless that was read."""
        plant = self.plants[key]
        now = dt_util.utcnow().timestamp()
        if key not in self._pots or now < plant["soaked_until"]:
            return None
        slower = min(1.0, max(logic.SOAKED_SLOWEST, self.demand(key)))
        days = logic.SOAKED_DAYS[plant["watering"]] / slower
        return logic.soaked(self._pots[key], now, days)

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

        likes = self._likes(plant)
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
                **likes,
                resting=resting,
                extra=extra,
                window=self._window(key),
            )
            if likes
            else [],
        }

    def _likes(self, plant: Plant) -> dict[str, Any] | None:
        """Return warmth, light and air that suit a plant."""
        if species := self.catalog.get(plant["species"] or ""):
            return {key: species[key] for key in ("soil", "light", "air")}  # type: ignore[literal-required]
        if (own := plant["own"]) is None:
            return None
        # So that the hints come exactly outside of what the person set.
        low = own["min"] + room_logic.COOL_BELOW
        high = own["max"] - room_logic.HOT_ABOVE
        air = own.get("air", "dry")
        return {"soil": [own["min"], low, high], "light": own["light"], "air": air}

    @staticmethod
    def _noticed(plant: Plant, now: float) -> dict[str, Any] | None:
        """Return the watering that was noticed today, as the page shows it."""
        if (noticed := plant["noticed"]) is None:
            return None
        at = dt_util.parse_datetime(noticed["at"])
        if at is None or now - at.timestamp() > NOTICED_FOR.total_seconds():
            return None
        return {"at": noticed["at"], "enough": noticed["enough"]}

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
            "name": self.name(key),
            "area_id": device.area_id if device else None,
            "spot": self.spot(key),
            "cell": self._cell(key),
            "own": plant["own"],
            "care": self.care(key),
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
            "noticed": self._noticed(plant, now),
            "soaked": self.soaked(key),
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
        cell: int | None = None,
        own: Own | None = None,
        threshold: int | None = None,
        interval: int | None = None,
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
            threshold=threshold,
            interval=interval,
            sensor=sensor,
            last_watered=now.isoformat() if watered else None,
            noticed=None,
            soaked_until=0,
            used=0.0,
            counted_at=now.timestamp(),
            due=None,
            spot=spot,
            place=self._place(area_id, cell),
            own=None if species else own or Own(**OWN),
            added=dt_util.now().date().isoformat(),
            care={},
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

    @staticmethod
    def _place(area_id: str | None, cell: int | None) -> Place | None:
        return None if area_id is None or cell is None else Place(
            area_id=area_id, cell=cell
        )

    def _check_measuring(self, key: str) -> None:
        """The sensor lies next to the plant, so it cannot move now."""
        if self.measuring.running and self.measuring.data["plant"] == key:  # type: ignore[index]
            raise PlantError("measuring")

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
            new["own"] = None if new["species"] else plant["own"] or Own(**OWN)
        if "own" in changes and not new["species"]:
            new["own"] = changes["own"]
        if "sensor" in changes:
            new["sensor"] = changes["sensor"]
        if new["watering"] == "calendar":
            new["sensor"] = None
        if new["sensor"] and new["sensor"] != plant["sensor"]:
            self._check_sensor(new["sensor"], key)
        if "area_id" in changes:
            self._check_area(changes["area_id"])
        if "area_id" in changes or "cell" in changes:
            device = self._device(key)
            area_id = changes.get("area_id", device.area_id if device else None)
            place = self._place(area_id, changes.get("cell"))
            if place != plant["place"]:
                self._check_measuring(key)
            new["place"] = place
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

    async def async_set_room(
        self,
        area_id: str,
        windows: list[list[int]],
        heating: str,
        door: int | None = None,
    ) -> None:
        """Remember the door, the windows and the heating of a room."""
        self._check_area(area_id)
        before = self.rooms.get(area_id)
        # Where a window is there is no door.
        if door in (spot for spot, _ in windows):
            door = None
        room = Room(windows=sorted(windows), heating=heating, door=door)
        if before and before["windows"] == room["windows"]:
            if "light" in before:
                room["light"] = before["light"]
        elif self.measuring.running and self.measuring.data["area_id"] == area_id:  # type: ignore[index]
            raise PlantError("measuring")
        self.rooms[area_id] = room
        for key in self.plants:
            if (device := self._device(key)) and device.area_id == area_id:
                self._usual.pop(key, None)
        await self._async_changed()

    async def async_set_look(self, look: str | None) -> None:
        """Choose the look of the page. None: like the Nordlicht dashboard."""
        self.look = look
        await self._async_changed()

    async def async_delete(self, key: str) -> None:
        """Delete a plant with its device."""
        self._plant(key)
        if self.measuring.data and self.measuring.data["plant"] == key:
            await self.measuring.async_stop()
        self.reminders = {
            number: item for number, item in self.reminders.items() if item["plant"] != key
        }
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
        plant["noticed"] = None
        self._start_counting(plant)
        if (pot := self._pots.get(key)) is not None:
            if pot.wet is None:
                logic.start_calibration(pot, now.timestamp())
            else:
                logic.mute(pot, now.timestamp())
        await self._async_changed()

    async def async_not_watered(self, key: str) -> None:
        """Nobody watered the plant, the sensor was wrong."""
        plant = self._plant(key)
        if (noticed := plant["noticed"]) is None:
            return
        plant["noticed"] = None
        if noticed["enough"]:
            plant["last_watered"] = noticed["before"]
            self._start_counting(plant)
        await self._async_changed()

    async def async_soaked_seen(self, key: str) -> None:
        """Somebody read the warning about wet soil."""
        until = dt_util.utcnow() + SOAKED_AGAIN
        self._plant(key)["soaked_until"] = until.timestamp()
        await self._async_changed()

    async def async_recalibrate(self, key: str) -> None:
        """Learn the pot anew, after repotting or with another sensor in it."""
        self._plant(key)
        if key not in self._pots:
            raise PlantError("no_sensor")
        self._pots[key] = logic.Pot(last_seen=dt_util.utcnow().timestamp())
        await self._async_changed()

    async def async_care(self, items: list[tuple[str, str]]) -> None:
        """Something else than watering was done."""
        today = dt_util.now().date().isoformat()
        for key, _ in items:
            self._plant(key)
        for key, task in items:
            self.plants[key]["care"][task] = today
        await self._async_changed()

    async def async_start_measuring(
        self, key: str, sensor: str, outdoors: str | None, pause: list[str]
    ) -> None:
        """Measure the light with a sensor that lies next to the plant."""
        self._plant(key)
        if self.measuring.running:
            raise PlantError("measuring")
        room, cell = self._room(key), self._cell(key)
        if room is None or cell is None or not room["windows"]:
            raise PlantError("no_place")
        if not any(
            found["entity_id"] == sensor and found["lux"]
            for found in measuring.sensors(self.hass)
        ):
            raise PlantError("no_sensor")
        device = self._device(key)
        assert device and device.area_id
        await self.measuring.async_start(
            key, device.area_id, cell, sensor, outdoors, pause
        )
        await self._async_changed()

    async def async_stop_measuring(self) -> None:
        """Cancel measuring or put the result away."""
        await self.measuring.async_stop()
        await self._async_changed()
