"""Scene platform for Gira X1 Scene functions."""
from __future__ import annotations

import logging

from homeassistant.components.scene import Scene
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, FUNCTION_SCENE
from .entity import GiraX1Entity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    entities = [
        GiraX1Scene(coordinator, function)
        for function in data["functions"]
        if function.get("functionType") == FUNCTION_SCENE
    ]
    async_add_entities(entities)


class GiraX1Scene(GiraX1Entity, Scene):
    """Covers both SceneSet ('Execute') and SceneControl ('Scene') channels.

    A SceneControl ("scene extension") function recalls a specific scene
    number. That number is configured in the GPA project and is exposed by
    GET /api/v2/uiconfig?expand=parameters as a function parameter with key
    "Scene" (1-64). It must be written to the "Scene" data point; writing a
    fixed 1 would always recall scene 1.
    """

    def __init__(self, coordinator, function) -> None:
        super().__init__(coordinator, function)
        self._scene_number = self._find_scene_number(function)
        if self._dp_uid("Scene") is not None and self._scene_number is None:
            _LOGGER.warning(
                "Scene '%s' (%s) is a scene extension but no scene number was "
                "found in its parameters (%s); activating it is disabled. "
                "Please report this with the parameters shown here.",
                self._attr_name,
                self._uid,
                function.get("parameters"),
            )

    @staticmethod
    def _find_scene_number(function: dict) -> int | None:
        """Return the configured scene number from the function parameters."""
        for param in function.get("parameters") or []:
            if str(param.get("key", "")).lower() == "scene":
                try:
                    return int(float(param["value"]))
                except (KeyError, TypeError, ValueError):
                    return None
        return None

    async def async_activate(self, **kwargs) -> None:
        if self._dp_uid("Execute") is not None:
            await self._async_set_value("Execute", 1)
        elif self._dp_uid("Scene") is not None:
            if self._scene_number is None:
                _LOGGER.error(
                    "Cannot activate scene '%s': unknown scene number",
                    self._attr_name,
                )
                return
            await self._async_set_value("Scene", self._scene_number)
