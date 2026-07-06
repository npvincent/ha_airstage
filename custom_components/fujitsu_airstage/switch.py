"""Switch platform for Airstage integration."""

import logging
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pyairstage import constants

from .const import DOMAIN as AIRSTAGE_DOMAIN
from .entity import AirstageAcEntity
from .models import AirstageData


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up AdvantageAir switch platform."""

    instance: AirstageData = hass.data[AIRSTAGE_DOMAIN][config_entry.entry_id]

    entities: list[SwitchEntity] = []
    if devices := instance.coordinator.data:
        for ac_key in devices:
            entities.append(AirstagePowerSwitch(instance, ac_key))
            data = {x["name"]: x for x in devices[ac_key]["parameters"]}
            if data["iu_economy"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstageEcoSwitch(instance, ac_key))
            if data["iu_powerful"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstagePowerfulSwitch(instance, ac_key))
            if data["ou_low_noise"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstageOutdoorLowNoiseSwitch(instance, ac_key))
            if data["iu_fan_ctrl"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstageEnergySaveFanSwitch(instance, ac_key))
            if data["iu_fan_spd"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstageQuietFanSwitch(instance, ac_key))
            if data["iu_wifi_led"]["value"] != constants.CAPABILITY_NOT_AVAILABLE:
                entities.append(AirstageIndoorLedSwitch(instance, ac_key))
            if (
                data["iu_hmn_det_auto_save"]["value"]
                != constants.CAPABILITY_NOT_AVAILABLE
            ):
                entities.append(AirstageHumanDetectionAutoSaveSwitch(instance, ac_key))

    async_add_entities(entities)


class AirstageEcoSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage eco mode switch."""

    _attr_icon = "mdi:sprout"
    _attr_name = "Economy mode"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage eco mode control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-eco"
        self._reconcilers = {"eco": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the eco mode status."""
        return self._optimistic_or("eco", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the eco mode status reported by the device."""
        return self._ac.get_economy_mode() == constants.BooleanDescriptors.ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn eco mode on."""
        await self._optimistic_write(
            {"eco": True},
            lambda: self._ac.set_economy_mode(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn eco mode off."""
        await self._optimistic_write(
            {"eco": False},
            lambda: self._ac.set_economy_mode(constants.BooleanProperty.OFF),
        )


class AirstagePowerfulSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage powerful switch."""

    _attr_name = "Powerful"
    _attr_icon = "mdi:wind-power"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage powerful control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-powerful"
        self._reconcilers = {"powerful": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the powerful status."""
        return self._optimistic_or("powerful", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the powerful status reported by the device."""
        return self._ac.get_powerful_mode() == constants.BooleanDescriptors.ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn powerful on."""
        await self._optimistic_write(
            {"powerful": True},
            lambda: self._ac.set_powerful_mode(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn powerful off."""
        await self._optimistic_write(
            {"powerful": False},
            lambda: self._ac.set_powerful_mode(constants.BooleanProperty.OFF),
        )


class AirstageOutdoorLowNoiseSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage Outdoor unit low noise switch."""

    _attr_name = "Outdoor unit low noise"
    _attr_icon = "mdi:volume-off"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage outdoor unit low noise" control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-low-noise"
        self._reconcilers = {"low_noise": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the outdoor unit low noise" status."""
        return self._optimistic_or("low_noise", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the outdoor unit low noise status reported by the device."""
        return self._ac.get_outdoor_low_noise() == constants.BooleanDescriptors.ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn outdoor unit low noise" on."""
        await self._optimistic_write(
            {"low_noise": True},
            lambda: self._ac.set_outdoor_low_noise(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn outdoor unit low noise" off."""
        await self._optimistic_write(
            {"low_noise": False},
            lambda: self._ac.set_outdoor_low_noise(constants.BooleanProperty.OFF),
        )


class AirstageEnergySaveFanSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage Energy saving fan switch."""

    _attr_name = "Energy saving fan"
    _attr_icon = "mdi:fan"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage energy saving fan control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-energy-save"
        self._reconcilers = {"energy_save": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the energy saving fan status."""
        return self._optimistic_or("energy_save", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the energy saving fan status reported by the device."""
        return self._ac.get_energy_save_fan() == constants.BooleanDescriptors.ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn energy saving fan on."""
        await self._optimistic_write(
            {"energy_save": True},
            lambda: self._ac.set_energy_save_fan(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn energy saving fan off."""
        await self._optimistic_write(
            {"energy_save": False},
            lambda: self._ac.set_energy_save_fan(constants.BooleanProperty.OFF),
        )


class AirstageQuietFanSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage quiet fan switch."""

    _attr_name = "Quiet fan"
    _attr_icon = "mdi:fan-minus"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage quiet fan control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-quiet"
        self._reconcilers = {"quiet": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the quiet fan status."""
        return self._optimistic_or("quiet", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the quiet fan status reported by the device."""
        return self._ac.get_fan_speed() == constants.FanSpeedDescriptors.QUIET

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn quiet fan on."""
        await self._optimistic_write(
            {"quiet": True},
            lambda: self._ac.set_fan_speed(constants.FanSpeed.QUIET),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn quiet fan off."""
        await self._optimistic_write(
            {"quiet": False},
            lambda: self._ac.set_fan_speed(constants.FanSpeed.AUTO),
        )


class AirstageIndoorLedSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage Energy saving fan switch."""

    _attr_name = "Indoor LED"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage energy saving fan control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-indoor-led"
        self._reconcilers = {"led": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the indoor LED status."""
        return self._optimistic_or("led", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the indoor LED status reported by the device."""
        return self._ac.get_indoor_led() == constants.BooleanDescriptors.ON

    @property
    def icon(self) -> str:
        """Return a representative icon of the switch."""
        if self.is_on:
            return "mdi:led-on"
        return "mdi:led-variant-off"

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn indoor LED on."""
        await self._optimistic_write(
            {"led": True},
            lambda: self._ac.set_indoor_led(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn indoor LED off."""
        await self._optimistic_write(
            {"led": False},
            lambda: self._ac.set_indoor_led(constants.BooleanProperty.OFF),
        )


class AirstagePowerSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage power switch."""

    _attr_name = "Power"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize an Airstage power control."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-power"
        self._reconcilers = {"power": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the power status."""
        return self._optimistic_or("power", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the power status reported by the device."""
        return self._ac.get_device_on_off_state() == constants.BooleanDescriptors.ON

    @property
    def icon(self) -> str:
        """Return a representative icon of the switch."""
        if self.is_on:
            return "mdi:power"
        return "mdi:power-off"

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn power on."""
        await self._optimistic_write({"power": True}, self._ac.turn_on)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn power off."""
        await self._optimistic_write({"power": False}, self._ac.turn_off)


class AirstageHumanDetectionAutoSaveSwitch(AirstageAcEntity, SwitchEntity):
    """Representation of Airstage Human Detection Auto Save switch."""

    _attr_name = "Human Detection"
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:account-eye"

    def __init__(self, instance: AirstageData, ac_key: str) -> None:
        """Initialize Airstage Human Detection Auto Save switch."""
        super().__init__(instance, ac_key)
        self._attr_unique_id += "-human-auto-save"
        self._reconcilers = {"human": self._device_is_on}

    @property
    def is_on(self) -> bool:
        """Return the Human Detection Auto Save status."""
        return self._optimistic_or("human", self._device_is_on())

    def _device_is_on(self) -> bool:
        """Return the Human Detection Auto Save status reported by the device."""
        return self._ac.get_hmn_detection_auto_save() == constants.BooleanDescriptors.ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn Human Detection Auto Save on."""
        await self._optimistic_write(
            {"human": True},
            lambda: self._ac.set_hmn_detection_auto_save(constants.BooleanProperty.ON),
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn Human Detection Auto Save off."""
        await self._optimistic_write(
            {"human": False},
            lambda: self._ac.set_hmn_detection_auto_save(constants.BooleanProperty.OFF),
        )
