"""Airstage parent entity class."""

from collections.abc import Awaitable, Callable
from functools import partial
from typing import Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from pyairstage.airstageAC import AirstageAC
from pyairstage.airstageApi import ApiError

from .const import AIRSTAGE_OPTIMISTIC_TIMEOUT, DOMAIN
from .models import AirstageData


class AirstageEntity(CoordinatorEntity):
    """Parent class for Airstage Entities."""

    _attr_has_entity_name = True

    def __init__(self, instance: AirstageData) -> None:
        """Initialize common aspects of an Airstage entity."""
        super().__init__(instance.coordinator)
        # self._attr_unique_id: str = self.coordinator.data["system"]["rid"]

    def update_handle_factory(self, func, *keys):
        """Return the provided API function wrapped.

        Adds an error handler and coordinator refresh, and presets keys.
        """

        async def update_handle(*values):
            try:
                if await func(*keys, *values):
                    await self.coordinator.async_refresh()
            except ApiError as err:
                raise HomeAssistantError(err) from err

        return update_handle


class AirstageAcEntity(AirstageEntity):
    """Parent class for Airstage AC Entities."""

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize common aspects of an Airstage ac entity."""
        super().__init__(instance)
        self.instance = instance

        self.ac_key: str = ac_key
        self._attr_unique_id = f"{ac_key}"

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._attr_unique_id)},
            manufacturer="Fujitsu Airstage",
            model=self.coordinator.data[self.ac_key]["model"],
            name=self.coordinator.data[self.ac_key]["deviceName"],
        )

        self.async_update_ac = self.update_handle_factory(instance.api.get_devices)

        # Optimistic state: HA-semantic values shown until the device confirms
        # them or a revert timer fires. Subclasses register a reconciler per key
        # returning the device-derived value for early confirmation.
        self._optimistic: dict[str, Any] = {}
        self._optimistic_unsub: dict[str, CALLBACK_TYPE] = {}
        self._reconcilers: dict[str, Callable[[], Any]] = {}

    @property
    def _ac(self) -> AirstageAC:
        return AirstageAC(self.ac_key, self.instance.api).refresh_parameters(
            data=self.coordinator.data[self.ac_key]
        )

    def _optimistic_or(self, key: str, device_value: Any) -> Any:
        """Prefer a pending optimistic value over the device-derived value."""
        return self._optimistic.get(key, device_value)

    @callback
    def _set_optimistic(self, key: str, value: Any) -> None:
        """Store an optimistic value, push it to HA, and arm a revert timer."""
        self._optimistic[key] = value
        self._cancel_revert(key)
        self._optimistic_unsub[key] = async_call_later(
            self.hass, AIRSTAGE_OPTIMISTIC_TIMEOUT, partial(self._revert, key)
        )
        self.async_write_ha_state()

    @callback
    def _revert(self, key: str, _now: Any = None) -> None:
        """Drop an optimistic value and fall back to the device state."""
        self._cancel_revert(key)
        if self._optimistic.pop(key, None) is not None:
            self.async_write_ha_state()

    def _cancel_revert(self, key: str) -> None:
        """Cancel a pending revert timer for a key, if any."""
        if unsub := self._optimistic_unsub.pop(key, None):
            unsub()

    async def _optimistic_write(
        self,
        optimistic: dict[str, Any],
        action: Callable[[], Awaitable[Any]],
    ) -> None:
        """Apply optimistic values, run the device write(s), revert on failure.

        ``optimistic`` maps optimistic key -> HA value; ``action`` performs all
        pyairstage ``set_*`` calls for the operation. When optimistic mode is
        disabled this falls back to the legacy blocking-refresh behavior.
        """
        if not self.instance.optimistic:
            try:
                await action()
            except ApiError as err:
                raise HomeAssistantError(err) from err
            await self.coordinator.async_refresh()
            return

        for key, value in optimistic.items():
            self._set_optimistic(key, value)
        try:
            await action()
        except ApiError as err:
            for key in optimistic:
                self._revert(key)
            raise HomeAssistantError(err) from err
        # Confirm in the background without blocking on a full refresh.
        await self.coordinator.async_request_refresh()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Clear optimistic values the device has now confirmed, then update."""
        for key, device_value in self._reconcilers.items():
            if key in self._optimistic and self._optimistic[key] == device_value():
                self._cancel_revert(key)
                self._optimistic.pop(key, None)
        super()._handle_coordinator_update()

    async def async_will_remove_from_hass(self) -> None:
        """Cancel any pending revert timers on removal."""
        for key in list(self._optimistic_unsub):
            self._cancel_revert(key)
        await super().async_will_remove_from_hass()

    @property
    def extra_state_attributes(self) -> dict:
        devices = self.instance.coordinator.data
        return {
            str(x["name"]).replace("iu_", ""): x["value"]
            for x in devices[self.ac_key]["parameters"]
        }
