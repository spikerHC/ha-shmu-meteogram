"""Data coordinator for the SHMÚ Meteogram integration.

SHMÚ publishes every chart as a plain PNG whose file name contains the
location id, the date and the model run hour. The coordinator looks for the
newest run that is already published (falling back to older runs) and keeps
the image bytes in memory, downloading again only when a new run appears.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    BASE_URL,
    CONF_LOCATION_ID,
    DOMAIN,
    MAX_RUNS_BACK,
    PRODUCTS,
    UPDATE_INTERVAL,
    Product,
)

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=30)


@dataclass(slots=True)
class Chart:
    """A downloaded chart."""

    run: datetime
    url: str
    content: bytes
    fetched: datetime


def candidate_runs(cycle_hours: int, now: datetime, count: int) -> list[datetime]:
    """Return the newest `count` model run times (UTC), newest first."""
    now = now.astimezone(timezone.utc)
    hour = (now.hour // cycle_hours) * cycle_hours
    newest = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return [newest - timedelta(hours=cycle_hours * i) for i in range(count)]


def chart_url(product: Product, location_id: int, run: datetime) -> str:
    """Build the image URL for a product and model run."""
    return f"{BASE_URL}/" + product.path.format(
        location_id=location_id,
        date=run.strftime("%Y%m%d"),
        run=run.strftime("%H00"),
    )


async def async_fetch_image(
    session: aiohttp.ClientSession, url: str
) -> bytes | None:
    """Download an image; return None if it does not exist (yet)."""
    try:
        async with session.get(url, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                return None
            if not resp.headers.get("Content-Type", "").startswith("image/"):
                return None
            data = await resp.read()
    except (aiohttp.ClientError, TimeoutError) as err:
        _LOGGER.debug("Error fetching %s: %s", url, err)
        raise
    # A real meteogram is tens of kB; guard against tiny placeholder images.
    return data if len(data) > 1000 else None


async def async_find_latest(
    session: aiohttp.ClientSession,
    product: Product,
    location_id: int,
    now: datetime,
    known_run: datetime | None = None,
) -> tuple[datetime, str, bytes | None] | None:
    """Find the newest published run.

    If the newest published run equals `known_run`, its bytes are not
    downloaded again and None is returned as content.
    """
    for run in candidate_runs(product.cycle_hours, now, MAX_RUNS_BACK):
        url = chart_url(product, location_id, run)
        if known_run is not None and run <= known_run:
            # Nothing newer than what we already have.
            return run, url, None
        content = await async_fetch_image(session, url)
        if content is not None:
            return run, url, content
    return None


class ShmuCoordinator(DataUpdateCoordinator[dict[str, Chart]]):
    """Fetches all SHMÚ charts for one location."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.data[CONF_LOCATION_ID]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.location_id: int = int(entry.data[CONF_LOCATION_ID])
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict[str, Chart]:
        """Update all products."""
        now = datetime.now(timezone.utc)
        old: dict[str, Chart] = self.data or {}
        new: dict[str, Chart] = {}
        errors = 0

        for product in PRODUCTS:
            previous = old.get(product.key)
            try:
                found = await async_find_latest(
                    self._session,
                    product,
                    self.location_id,
                    now,
                    previous.run if previous else None,
                )
            except (aiohttp.ClientError, TimeoutError) as err:
                errors += 1
                _LOGGER.debug("Update of %s failed: %s", product.key, err)
                if previous:
                    new[product.key] = previous
                continue

            if found is None:
                if previous:
                    new[product.key] = previous
                continue

            run, url, content = found
            if content is None and previous:
                new[product.key] = previous
            elif content is not None:
                new[product.key] = Chart(run=run, url=url, content=content, fetched=now)

        if not new and errors:
            raise UpdateFailed("Cannot reach shmu.sk")
        return new
