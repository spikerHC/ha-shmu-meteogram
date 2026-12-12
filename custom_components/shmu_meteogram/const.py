"""Constants for the SHMÚ Meteogram integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

DOMAIN = "shmu_meteogram"

CONF_LOCATION_ID = "location_id"
CONF_LOCATION_NAME = "location_name"

DEFAULT_LOCATION_ID = 31444
DEFAULT_LOCATION_NAME = "Banská Štiavnica"

BASE_URL = "https://www.shmu.sk/data/datanwp/v2"
PAGE_URL = "https://www.shmu.sk/sk/?page={page}&nwp_mesto={location_id}"

UPDATE_INTERVAL = timedelta(minutes=15)
# How many model runs back to look when the newest one is not published yet.
MAX_RUNS_BACK = 4

ATTRIBUTION = "Data: Slovenský hydrometeorologický ústav (SHMÚ)"

CARD_URL = "/shmu_meteogram/shmu-meteogram-card.js"
VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class Product:
    """One SHMÚ chart product."""

    key: str
    path: str  # URL template, {location_id} {date} {run}
    cycle_hours: int  # model runs every N hours (00 UTC based)
    page: int  # shmu.sk page id for the human-readable page


PRODUCTS: tuple[Product, ...] = (
    Product(
        key="ecmwf",
        path="ecmgram/al-ecmgram_{location_id}-{date}-{run}-nwp-.png",
        cycle_hours=12,
        page=1186,
    ),
    Product(
        key="ecmwf_eps",
        path="epsecmgram/al-epsecmgram_{location_id}-{date}-{run}-nwp-.png",
        cycle_hours=12,
        page=1184,
    ),
    Product(
        key="aladin",
        path="meteogram/al-meteogram_{location_id}-{date}-{run}-nwp-.png",
        cycle_hours=6,
        page=769,
    ),
    Product(
        key="alaef",
        path="epsgram_a-laef/a-laef-epsgram_{location_id}-{date}-{run}-nwp-.png",
        cycle_hours=12,
        page=2656,
    ),
)
