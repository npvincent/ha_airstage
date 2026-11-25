"""Optimistic state layer for the Airstage API.

Every write made through pyairstage goes through ``AirstageApi.set_parameter``
and every read through ``AirstageApi.get_devices``. Wrapping the API object
lets us reflect a command in the coordinator data (and therefore the UI)
immediately, instead of waiting for the device round trip and the next poll.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from pyairstage.airstageApi import AirstageApi, ApiError

_LOGGER = logging.getLogger(__name__)

_MISSING = object()


@dataclass
class _PendingValue:
    value: str
    expires: float


def _to_device_value(value: Any) -> str:
    """Convert a value to the string form the device reports."""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):  # includes IntEnum
        return str(int(value))
    return str(value)


class OptimisticApi(AirstageApi):
    """Wrap an Airstage API so writes are reflected in coordinator data at once."""

    def __init__(self, inner: AirstageApi, ttl_seconds: float) -> None:
        self.inner = inner
        self.ttl_seconds = ttl_seconds
        # Set once the coordinator has been created (it needs get_devices first).
        self.coordinator: Any = None
        self._pending: dict[tuple[str, str], _PendingValue] = {}

    def __getattr__(self, name: str) -> Any:
        # Delegate anything we don't override (e.g. device_id) to the real API.
        return getattr(self.inner, name)

    async def get_devices(self) -> dict[str, dict]:
        devices = await self.inner.get_devices()
        self._apply_pending(devices)
        return devices

    async def set_parameter(self, dsn: str, name: str, value: Any):
        key = (dsn, str(name))
        new_value = _to_device_value(value)
        pending = _PendingValue(new_value, time.monotonic() + self.ttl_seconds)

        previous = self._patch(dsn, str(name), new_value)
        self._pending[key] = pending
        self._notify()

        try:
            response = await self.inner.set_parameter(dsn, name, value)
        except Exception as err:
            await self._revert(key, pending, previous)
            if isinstance(err, ApiError):
                raise
            raise ApiError(f"Failed to set {name}: {err}") from err

        if not isinstance(response, dict) or response.get("result") != "OK":
            await self._revert(key, pending, previous)
            raise ApiError(f"Device rejected setting {name} to {new_value}: {response}")

        return response

    def _apply_pending(self, devices: dict[str, dict]) -> None:
        now = time.monotonic()
        for key, pending in list(self._pending.items()):
            dsn, name = key
            if pending.expires <= now:
                del self._pending[key]
                continue
            param = _find_param(devices, dsn, name)
            if param is None:
                continue
            if str(param.get("value")) == pending.value:
                # Device has caught up; stop overriding.
                del self._pending[key]
            else:
                param["value"] = pending.value

    async def _revert(
        self, key: tuple[str, str], pending: _PendingValue, previous: Any
    ) -> None:
        # Only undo if no newer command for the same parameter has superseded us.
        if self._pending.get(key) is not pending:
            return
        del self._pending[key]
        if previous is not _MISSING:
            self._patch(key[0], key[1], previous)
            self._notify()
        if self.coordinator is not None:
            # Resync with the device's real state.
            await self.coordinator.async_request_refresh()

    def _patch(self, dsn: str, name: str, value: Any) -> Any:
        """Set a parameter value in coordinator data, returning the old value."""
        if self.coordinator is None or not self.coordinator.data:
            return _MISSING
        param = _find_param(self.coordinator.data, dsn, name)
        if param is None:
            return _MISSING
        old = param.get("value", _MISSING)
        param["value"] = value
        return old

    def _notify(self) -> None:
        if self.coordinator is not None and self.coordinator.data is not None:
            self.coordinator.async_set_updated_data(self.coordinator.data)


def _find_param(devices: dict[str, dict], dsn: str, name: str) -> dict | None:
    device = devices.get(dsn)
    if not device:
        return None
    for param in device.get("parameters", []):
        if param.get("name") == name:
            return param
    return None
