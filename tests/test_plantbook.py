"""Tests for the Open Plantbook, with a made-up server."""

from contextlib import asynccontextmanager

from aiohttp import ClientError
import pytest

from custom_components.blattwerk import plantbook
from custom_components.blattwerk.plantbook import Plantbook, PlantbookError
from tests.test_plants import entry  # noqa: F401

PLANT = {
    "pid": "exempla plantae", "display_pid": "Exempla plantae", "alias": "Beispiel",
    "min_light_lux": 1500, "min_soil_moist": 15, "min_env_humid": 40,
    "min_temp": 12, "max_temp": 32,
}  # fmt: skip


class Server:
    """Answers like the Open Plantbook."""

    def __init__(self):
        self.asked = []
        self.answers = {}
        self.tokens = 0
        self.error = None

    @asynccontextmanager
    async def request(self, method, url, **more):
        if self.error:
            raise self.error
        path = url.removeprefix(plantbook.URL)
        self.asked.append((method, path, more))
        status, body = self.answers.get(path, (404, {}))
        if path == "token/" and status == 200:
            self.tokens += 1
        if callable(status):
            status = status()

        class Response:
            async def json(self):
                return body

        Response.status = status
        yield Response()


@pytest.fixture
def server(monkeypatch):
    server = Server()
    server.answers["token/"] = (200, {"access_token": "t", "expires_in": 86400})
    monkeypatch.setattr(plantbook, "async_get_clientsession", lambda hass: server)
    return server


@pytest.fixture
async def book(hass, entry, server):  # noqa: F811
    book = Plantbook(hass, entry)
    await book.async_connect(" id ", "secret")
    return book


async def reason(awaitable):
    with pytest.raises(PlantbookError) as err:
        await awaitable
    return err.value.reason


async def test_connect_and_forget(hass, entry, server, book):  # noqa: F811
    assert book.connected
    assert server.asked[0][2]["data"]["client_id"] == "id"
    await book.async_disconnect()
    assert not book.connected
    assert "plantbook" not in entry.data


async def test_wrong_access_data_are_not_kept(hass, entry, server):  # noqa: F811
    server.answers["token/"] = (401, {})
    book = Plantbook(hass, entry)
    assert await reason(book.async_connect("id", "wrong")) == "book_login"
    assert not book.connected
    assert await reason(book.async_search("abc")) == "book_login"


async def test_search_sends_only_the_text(server, book):
    server.answers["plant/search"] = (200, {"results": [PLANT, {"alias": "no pid"}]})
    assert await book.async_search(" beispiel ") == [
        {"pid": "exempla plantae", "bot": "Exempla plantae", "name": "Beispiel"}
    ]
    method, _, more = server.asked[-1]
    assert method == "get"
    assert more["params"] == {"alias": "beispiel", "limit": "30", "userplant": "false"}
    await book.async_search("beispiel")
    assert server.tokens == 1


async def test_a_plant(server, book):
    server.answers["plant/detail/exempla%20plantae/"] = (200, PLANT)
    plant = await book.async_plant("exempla plantae")
    assert plant["name"] == "Beispiel"
    assert (plant["light"], plant["water"]) == ("bright", "dry_well")
    assert (plant["air"], plant["warmth"]) == ("normal", [12, 32])


def test_unknown_values():
    nothing = {"light": None, "water": None, "air": None, "warmth": None}
    assert plantbook.values({}) == nothing
    zero = {"min_light_lux": 0, "min_soil_moist": 0, "min_env_humid": 0}
    assert plantbook.values({**zero, "min_temp": 20, "max_temp": 25}) == nothing
    assert plantbook.values({"min_temp": -5, "max_temp": 60})["warmth"] == [0, 45]


async def test_an_old_token_is_renewed_once(server, book):
    answers = iter([401, 200])
    server.answers["plant/search"] = (lambda: next(answers), {"results": []})
    assert await book.async_search("abc") == []
    assert server.tokens == 2
    server.answers["plant/search"] = (401, {})
    assert await reason(book.async_search("abc")) == "book_login"


@pytest.mark.parametrize(
    ("status", "why"), [(404, "book_gone"), (429, "book_busy"), (500, "book_offline")]
)
async def test_refusals(server, book, status, why):
    server.answers["plant/search"] = (status, {})
    assert await reason(book.async_search("abc")) == why


@pytest.mark.parametrize("error", [ClientError(), TimeoutError()])
async def test_no_internet(server, book, error):
    server.error = error
    assert await reason(book.async_search("abc")) == "book_offline"
