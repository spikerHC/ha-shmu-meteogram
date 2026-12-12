"""Image entities with SHMÚ meteograms."""

from __future__ import annotations

from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ShmuConfigEntry
from .const import ATTRIBUTION, CONF_LOCATION_NAME, DOMAIN, PAGE_URL, PRODUCTS, Product
from .coordinator import ShmuCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ShmuConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the image entities."""
    coordinator = entry.runtime_data
    async_add_entities(ShmuChartImage(coordinator, product) for product in PRODUCTS)


class ShmuChartImage(CoordinatorEntity[ShmuCoordinator], ImageEntity):
    """One SHMÚ chart for one location."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_content_type = "image/png"

    def __init__(self, coordinator: ShmuCoordinator, product: Product) -> None:
        """Initialize."""
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, coordinator.hass)
        self._product = product
        location_id = coordinator.location_id
        entry = coordinator.config_entry
        self._attr_translation_key = product.key
        self._attr_unique_id = f"{location_id}_{product.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(location_id))},
            name=f"SHMÚ {entry.data[CONF_LOCATION_NAME]}",
            manufacturer="SHMÚ",
            model="Meteogramy",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=PAGE_URL.format(page=1186, location_id=location_id),
        )
        self._run = None
        self._sync_from_data()

    @property
    def available(self) -> bool:
        """Available when the chart has been downloaded at least once."""
        return super().available and self._chart is not None

    @property
    def _chart(self):
        return (self.coordinator.data or {}).get(self._product.key)

    def _sync_from_data(self) -> None:
        chart = self._chart
        if chart is not None and chart.run != self._run:
            self._run = chart.run
            self._attr_image_last_updated = chart.fetched

    @callback
    def _handle_coordinator_update(self) -> None:
        """Mark the image as changed when a new model run arrives."""
        self._sync_from_data()
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        """Return the PNG bytes."""
        chart = self._chart
        return chart.content if chart else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Extra info for cards and automations."""
        chart = self._chart
        attrs: dict[str, Any] = {
            "shmu_product": self._product.key,
            "location_id": self.coordinator.location_id,
            "shmu_page": PAGE_URL.format(
                page=self._product.page, location_id=self.coordinator.location_id
            ),
        }
        if chart:
            attrs["model_run"] = chart.run.isoformat()
            attrs["source_url"] = chart.url
        return attrs
