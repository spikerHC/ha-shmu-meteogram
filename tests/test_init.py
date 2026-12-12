"""Tests for SHMÚ Meteogram."""
import re
from datetime import datetime, timezone

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.shmu_meteogram.const import DOMAIN, PRODUCTS
from custom_components.shmu_meteogram.coordinator import candidate_runs

PNG = b"\x89PNG" + b"0" * 5000
ANY_SHMU = re.compile(r"https://www\.shmu\.sk/data/datanwp/v2/.*")


def test_candidate_runs():
    now = datetime(2026, 12, 12, 5, 10, tzinfo=timezone.utc)
    runs = candidate_runs(6, now, 3)
    assert [r.hour for r in runs] == [0, 18, 12]
    assert runs[1].day == 11
    assert candidate_runs(12, now, 2)[1] == datetime(2026, 12, 11, 12, tzinfo=timezone.utc)


async def test_config_flow_and_entities(hass: HomeAssistant, aioclient_mock, hass_client):
    aioclient_mock.get(ANY_SHMU, content=PNG, headers={"Content-Type": "image/png"})

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"location_name": "Banská Štiavnica",
         "location_id": "https://www.shmu.sk/sk/?page=2673&nwp_mesto=31444#ecmwf"},
    )
    assert result["type"] == "create_entry"
    assert result["data"]["location_id"] == 31444
    await hass.async_block_till_done()

    states = [s for s in hass.states.async_all("image")]
    assert len(states) == len(PRODUCTS), [s.entity_id for s in states]
    for s in states:
        print(s.entity_id, s.state, dict(s.attributes))
        assert s.state != "unavailable"
        assert s.attributes["location_id"] == 31444

    client = await hass_client()
    resp = await client.get(f"/api/image_proxy/{states[0].entity_id}")
    assert resp.status == 200
    assert await resp.read() == PNG

    # card static path
    resp = await client.get("/shmu_meteogram/shmu-meteogram-card.js")
    assert resp.status == 200

    # duplicate is aborted
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location_name": "x", "location_id": "31444"}
    )
    assert result["type"] == "abort"


async def test_fallback_to_older_run(hass: HomeAssistant, aioclient_mock):
    """Newest runs 404, older run exists."""
    from custom_components.shmu_meteogram.coordinator import async_find_latest
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    aladin = next(p for p in PRODUCTS if p.key == "aladin")
    now = datetime(2026, 12, 12, 7, 0, tzinfo=timezone.utc)
    aioclient_mock.get(re.compile(r".*-20261212-0600-.*"), status=404)
    aioclient_mock.get(re.compile(r".*-20261212-0000-.*"), content=PNG, headers={"Content-Type": "image/png"})
    found = await async_find_latest(async_get_clientsession(hass), aladin, 31444, now)
    assert found[0].hour == 0
    # known run -> no re-download
    found2 = await async_find_latest(async_get_clientsession(hass), aladin, 31444, now, found[0])
    assert found2[2] is None


async def test_unknown_location(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(ANY_SHMU, status=404)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location_name": "x", "location_id": "99999"}
    )
    assert result["errors"] == {"location_id": "unknown_location"}
