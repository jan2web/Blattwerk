"""Tests for recognising a plant, with a made-up AI and a made-up Pl@ntNet."""

from base64 import b64encode
from contextlib import asynccontextmanager
import sys
from types import ModuleType, SimpleNamespace

from aiohttp import ClientError
import probatio
import pytest

from custom_components.blattwerk import photo as module
from custom_components.blattwerk.catalog import load_catalog
from custom_components.blattwerk.photo import Names, Photo, PhotoError
from homeassistant.exceptions import HomeAssistantError
from tests.test_plants import entry  # noqa: F401

CATALOG = load_catalog()
JPEG = b"\xff\xd8\xff\xe0 made up"
SENT = b64encode(JPEG).decode()
AI = "ai_task.beispiel"


def test_every_plant_is_found_by_its_own_name():
    names = Names(CATALOG)
    for key, plant in CATALOG.items():
        assert names.find(plant["bot"]) == key
        assert names.find(f" {plant['bot'].upper()} ") == key


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Monstera deliciosa 'Thai Constellation'", "monstera_deliciosa"),
        ("Philodendron ‘Birkin’", "philodendron_birkin"),
        ("Philodendron birkin", "philodendron_birkin"),
        ("Alocasia x amazonica", "alocasia_amazonica"),
        ("Sansevieria trifasciata", "dracaena_trifasciata"),
        ("Dracaena trifasciata subsp. sikawae", "dracaena_trifasciata"),
        ("Calathea orbifolia", "goeppertia_orbifolia"),
        ("Schefflera arboricola", "heptapleurum_arboricola"),
        ("Senecio rowleyanus", "curio_rowleyanus"),
        ("Philodendron bipinnatifidum", "thaumatophyllum_bipinnatifidum"),
        ("Phalaenopsis amabilis", "phalaenopsis"),
        ("Hoya bella", "hoya_bella"),
        ("Streptocarpus ionanthus", "streptocarpus_ionanthus"),
        ("Philodendron squamiferum", None),
        ("Ficus altissima", None),
        ("Bromelie", None),
        ("", None),
    ],
)
def test_other_names(name, key):
    assert Names(CATALOG).find(name) == key


def test_old_names_lead_to_the_catalogue():
    assert set(module.OLD_NAME.values()) <= set(CATALOG)


class Server:
    """Answers like Pl@ntNet."""

    def __init__(self):
        self.asked = []
        self.answers = {"languages": (200, [])}
        self.error = None

    @asynccontextmanager
    async def request(self, method, url, **more):
        if self.error:
            raise self.error
        path = url.removeprefix(module.URL)
        self.asked.append((method, path, more))
        status, body = self.answers[path]

        class Response:
            async def json(self):
                return body

        Response.status = status
        yield Response()


@pytest.fixture
def server(monkeypatch):
    server = Server()
    monkeypatch.setattr(module, "async_get_clientsession", lambda hass: server)
    return server


@pytest.fixture
def photo(hass, entry):  # noqa: F811
    hass.config.language = "de"
    return Photo(hass, entry, CATALOG)


async def reason(awaitable):
    with pytest.raises(PhotoError) as err:
        await awaitable
    return err.value.reason


def result(score, bot, *common, family="Araceae"):
    return {
        "score": score,
        "species": {
            "scientificNameWithoutAuthor": bot,
            "commonNames": list(common),
            "family": {"scientificNameWithoutAuthor": family},
        },
    }


# --- Who looks at the photos


def an_ai(hass, entity=AI, features=3, state="unknown"):
    attributes = {"supported_features": features, "friendly_name": entity[8:].title()}
    hass.states.async_set(entity, state, attributes)


async def test_nobody_is_chosen_without_an_ai(hass, photo):
    assert photo.as_dict() == {"by": None}
    an_ai(hass, features=1)
    an_ai(hass, "ai_task.weg", state="unavailable")
    assert photo.as_dict() == {"by": None}
    assert photo.options() == []
    assert await reason(photo.async_look(SENT)) == "photo_nobody"


async def test_the_ai_of_the_house_is_used_until_somebody_chooses(hass, entry, photo):  # noqa: F811
    an_ai(hass)
    an_ai(hass, "ai_task.zweite", features=7)
    assert photo.as_dict() == {"by": "ai", "entity": AI, "name": "Beispiel"}
    hass.data["ai_task_preferences"] = SimpleNamespace(gen_data_entity_id="ai_task.zweite")
    assert photo.as_dict()["entity"] == "ai_task.zweite"
    await photo.async_choose("ai", AI)
    assert photo.as_dict()["entity"] == AI
    # The chosen one is gone: better another one than none.
    hass.states.async_remove(AI)
    assert photo.as_dict()["entity"] == "ai_task.zweite"
    assert await reason(photo.async_choose("ai", AI)) == "photo_ai"
    await photo.async_choose("off")
    assert photo.as_dict() == {"by": "off"}
    assert await reason(photo.async_look(SENT)) == "photo_nobody"


async def test_the_key_is_tried_and_forgotten(entry, server, photo):  # noqa: F811
    server.answers["languages"] = (401, {})
    assert await reason(photo.async_choose("plantnet", key="wrong")) == "photo_key"
    assert "photo" not in entry.data
    server.answers["languages"] = (200, [])
    await photo.async_choose("plantnet", key=" key ")
    assert server.asked[-1][2]["params"] == {"api-key": "key"}
    # The page never gets the key.
    assert photo.as_dict() == {"by": "plantnet"}
    await photo.async_choose("off")
    assert entry.data["photo"] == {"by": "off"}


# --- Pl@ntNet


@pytest.fixture
async def plantnet(server, photo):
    await photo.async_choose("plantnet", key="key")
    return photo


async def look(server, photo, *results):
    server.answers["identify/all"] = (200, {"results": list(results)})
    return await photo.async_look(SENT)


async def test_plantnet_is_sure(server, plantnet):
    answer = await look(
        server,
        plantnet,
        result(0.8, "Monstera deliciosa", "Fensterblatt"),
        result(0.1, "Monstera adansonii"),
        result(0.01, "Strelitzia nicolai"),
    )
    assert answer["sure"]
    assert [one["id"] for one in answer["found"]] == [
        "monstera_deliciosa",
        "monstera_adansonii",
    ]
    assert answer["found"][0]["name"] == "Fensterblatt"
    method, _, more = server.asked[-1]
    assert method == "post"
    assert more["params"] == {"lang": "de", "nb-results": "10", "api-key": "key"}
    options = [field[0]["name"] for field in more["data"]._fields]
    assert options == ["images", "organs"]


async def test_plantnet_is_not_sure(server, plantnet):
    names = ("Epipremnum aureum", "Scindapsus pictus", "Hedera helix", "Ficus altissima")
    answer = await look(server, plantnet, *(result(0.2, name) for name in names))
    assert not answer["sure"]
    assert len(answer["found"]) == 3


async def test_species_of_one_genus_add_up(server, plantnet):
    answer = await look(
        server,
        plantnet,
        result(0.35, "Epipremnum aureum"),
        result(0.3, "Phalaenopsis amabilis"),
        result(0.3, "Phalaenopsis aphrodite"),
    )
    assert [one["id"] for one in answer["found"]] == ["phalaenopsis", "epipremnum_aureum"]
    assert answer["found"][0]["bot"] == "Phalaenopsis"


async def test_unknown_plants_and_other_cacti(server, plantnet):
    answer = await look(
        server,
        plantnet,
        result(0.6, "Ficus altissima", "Hoher Feigenbaum", family="Moraceae"),
        result(0.2, "Cleistocactus strausii", family="Cactaceae"),
    )
    assert answer["found"] == [
        {"id": None, "bot": "Ficus altissima", "name": "Hoher Feigenbaum"},
        {"id": "cactaceae", "bot": "Cactaceae", "name": None},
    ]


async def test_nothing_in_the_photo(server, plantnet):
    nothing = {"found": [], "sure": False}
    assert await look(server, plantnet, result(0.02, "Monstera deliciosa")) == nothing
    server.answers["identify/all"] = (404, {})
    assert await plantnet.async_look(SENT) == nothing


@pytest.mark.parametrize(
    ("status", "expected"),
    [(400, "photo_bad"), (401, "photo_key"), (429, "photo_busy"), (500, "photo_offline")],
)
async def test_plantnet_refuses(server, plantnet, status, expected):
    server.answers["identify/all"] = (status, {})
    assert await reason(plantnet.async_look(SENT)) == expected


async def test_an_error_does_not_tell_the_key(server, plantnet):
    server.error = ClientError("https://…?api-key=key")
    with pytest.raises(PhotoError) as err:
        await plantnet.async_look(SENT)
    assert err.value.reason == "photo_offline"
    assert err.value.__cause__ is None
    assert err.value.__suppress_context__


async def test_only_photos(plantnet, server):
    asked = len(server.asked)
    for wrong in ("no base64!", b64encode(b"<svg/>").decode(), ""):
        assert await reason(plantnet.async_look(wrong)) == "photo_bad"
    assert len(server.asked) == asked


# --- An AI


class Images:
    """Keeps photos like Home Assistant."""

    def __init__(self):
        self.data = {}
        self.seen = []

    async def async_create_item(self, data):
        content = data["file"].file.read()
        if b"broken" in content:
            raise probatio.Invalid("Unable to identify image file")
        self.data["abc"] = content
        return {"id": "abc"}

    async def async_delete_item(self, key):
        self.seen.append(self.data.pop(key))


@pytest.fixture
def ai(hass, photo, monkeypatch):
    an_ai(hass)
    images = hass.data["image_upload"] = Images()
    ai = SimpleNamespace(images=images, asked=[], answer={}, error=None, photo=photo)

    async def generate(hass, **task):
        ai.asked.append(task)
        assert images.data == {"abc": JPEG}
        if ai.error:
            raise ai.error
        return SimpleNamespace(data=ai.answer)

    fake = ModuleType("homeassistant.components.ai_task")
    fake.async_generate_data = generate
    monkeypatch.setitem(sys.modules, "homeassistant.components.ai_task", fake)
    import homeassistant.components as components  # noqa: PLC0415

    monkeypatch.setattr(components, "ai_task", fake, raising=False)
    return ai


async def test_the_ai_is_sure(ai):
    ai.answer = {
        "plant": True, "certain": True, "first": "Monstera deliciosa",
        "common": "Fensterblatt", "second": "Monstera Deliciosa ", "third": "Strelitzia nicolai",
    }  # fmt: skip
    answer = await ai.photo.async_look(SENT)
    assert answer["sure"]
    assert [one["id"] for one in answer["found"]] == [
        "monstera_deliciosa",
        "strelitzia_nicolai",
    ]
    task = ai.asked[0]
    assert task["entity_id"] == AI
    assert "Peperomia rotundifolia" in task["instructions"]
    assert task["attachments"][0]["media_content_id"] == "media-source://image_upload/abc"
    task["structure"](ai.answer)


async def test_the_ai_sees_no_plant(ai):
    ai.answer = {"plant": False, "certain": True, "first": "Monstera deliciosa"}
    assert await ai.photo.async_look(SENT) == {"found": [], "sure": False}


@pytest.mark.parametrize("answer", ["Monstera", None, {}, {"plant": True, "first": 5}])
async def test_the_ai_talks_nonsense(ai, answer):
    ai.answer = answer
    assert await ai.photo.async_look(SENT) == {"found": [], "sure": False}


async def test_a_long_answer_is_cut(ai):
    ai.answer = {"plant": True, "first": "Ignota " + "x" * 500, "common": "y" * 500}
    found = (await ai.photo.async_look(SENT))["found"][0]
    assert len(found["bot"]) == len(found["name"]) == 80


@pytest.mark.parametrize("error", [None, HomeAssistantError("no money"), TimeoutError()])
async def test_the_photo_is_always_deleted(ai, error):
    ai.error = error
    if error:
        assert await reason(ai.photo.async_look(SENT)) == "photo_ai"
    else:
        await ai.photo.async_look(SENT)
    assert ai.images.data == {}
    assert ai.images.seen == [JPEG]


async def test_a_broken_photo(ai):
    broken = b64encode(JPEG + b"broken").decode()
    assert await reason(ai.photo.async_look(broken)) == "photo_bad"
    assert not ai.asked
