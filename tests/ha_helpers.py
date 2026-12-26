"""Helpers de test Home Assistant (importés uniquement quand HAS_HA=True).

Faux broker MQTT en mémoire + création d'entrée via le config flow réel.
Aucun réseau, aucun paho, aucun publish réel : ``FakeMqtt.async_publish``
enregistre les appels et doit rester vide (0 publish en M0).
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from custom_components.edilkamin_heat import config_flow
from custom_components.edilkamin_heat.const import (
    CONF_BRIDGE_ID,
    DOMAIN,
    MIN_FIRMWARE_VERSION,
)

DEFAULT_BRIDGE_ID = "322707E4"
DEFAULT_NAME = "Poêle Salon"
DEFAULT_ROOM = "Salon"

DEFAULT_OPTIONS_INPUT: Dict[str, Any] = {
    "room_temperature_sensor": "",
    "notify_service": "",
    "contact_name": "",
    "contact_phone": "",
    "freshness_timeout": 90,
    "alerts": False,
    "parent_actions": False,
    "admin_planning": False,
    "deadman": False,
    "safe_reset_admin": False,
}


def flow_type(result: Dict[str, Any]) -> str:
    """Retourne le type de résultat de flow en chaîne ('form', 'abort', ...)."""
    value = result.get("type")
    return getattr(value, "value", value)


class FakeMqtt:
    """Broker MQTT factice en mémoire (subscribe/unsubscribe + spy publish)."""

    def __init__(self) -> None:
        self.subscribe_calls: List[Dict[str, Any]] = []
        self.publish_calls: List[Dict[str, Any]] = []
        self._next_id = 0

    async def async_subscribe(
        self,
        hass: HomeAssistant,
        topic: str,
        msg_callback: Any = None,
        qos: int = 0,
        encoding: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        self._next_id += 1
        record = {
            "id": self._next_id,
            "topic": topic,
            "callback": msg_callback,
            "qos": qos,
            "encoding": encoding,
            "active": True,
        }
        self.subscribe_calls.append(record)

        def _unsubscribe() -> None:
            record["active"] = False

        return _unsubscribe

    async def async_publish(
        self,
        hass: HomeAssistant,
        topic: str,
        payload: Any,
        qos: int = 0,
        retain: bool = False,
        **kwargs: Any,
    ) -> None:
        self.publish_calls.append(
            {
                "topic": topic,
                "payload": payload,
                "qos": qos,
                "retain": retain,
                "kwargs": kwargs,
            }
        )

    @property
    def active_subscriptions(self) -> List[Dict[str, Any]]:
        return [rec for rec in self.subscribe_calls if rec["active"]]

    @property
    def active_topics(self) -> List[str]:
        return sorted(rec["topic"] for rec in self.active_subscriptions)

    def feed(self, topic: str, payload: Any) -> int:
        """Injecte un message retenu aux abonnements actifs du topic."""
        delivered = 0
        for rec in self.active_subscriptions:
            if rec["topic"] == topic and rec["callback"] is not None:
                rec["callback"](SimpleNamespace(topic=topic, payload=payload))
                delivered += 1
        return delivered


def install_fake_mqtt(monkeypatch: Any) -> FakeMqtt:
    """Remplace mqtt.async_subscribe/async_publish par le faux broker."""
    import homeassistant.components.mqtt as mqtt

    fake = FakeMqtt()
    monkeypatch.setattr(mqtt, "async_subscribe", fake.async_subscribe)
    monkeypatch.setattr(mqtt, "async_publish", fake.async_publish)

    async def _fake_wait_for_mqtt_client(hass, *args, **kwargs):
        return None

    if hasattr(mqtt, "async_wait_for_mqtt_client"):
        monkeypatch.setattr(mqtt, "async_wait_for_mqtt_client", _fake_wait_for_mqtt_client)
    return fake


def mark_mqtt_loaded(hass: HomeAssistant) -> None:
    """Marque l'intégration MQTT HA comme chargée (évite un vrai broker)."""
    try:
        hass.config.components.add("mqtt")
    except Exception:  # pragma: no cover - defensive
        pass


def default_probe(**overrides: Any) -> Dict[str, Any]:
    probe: Dict[str, Any] = {
        "bridge_id": DEFAULT_BRIDGE_ID,
        "compatible": True,
        "online": True,
        "pending": False,
        "availability": "ONLINE",
        "authority_mode": "shadow",
        "firmware_version": MIN_FIRMWARE_VERSION,
        "received": [
            "authority/state",
            "bridge/availability",
            "bridge/last_seen",
            "schedule/state",
            "firmware_version/state",
        ],
        "timeout_s": 10.0,
    }
    probe.update(overrides)
    return probe


def patch_probe(
    monkeypatch: Any,
    result: Optional[Dict[str, Any]] = None,
    **overrides: Any,
) -> Dict[str, Any]:
    """Remplace config_flow.async_probe_bridge par un probe lecture seule."""
    calls: List[Dict[str, Any]] = []
    fixed = result if result is not None else default_probe(**overrides)

    async def _fake_probe(hass: HomeAssistant, bridge_id: str, timeout: float = 10.0):
        calls.append({"bridge_id": bridge_id, "timeout": timeout})
        value = dict(fixed)
        value["bridge_id"] = bridge_id
        return value

    monkeypatch.setattr(config_flow, "async_probe_bridge", _fake_probe)
    return fixed if result is not None else fixed


def prepare_hass(hass: HomeAssistant, monkeypatch: Any) -> FakeMqtt:
    """Installe faux MQTT + MQTT marqué chargé + langue FR."""
    try:
        hass.config.language = "fr"
    except Exception:  # pragma: no cover - defensive
        pass
    mark_mqtt_loaded(hass)
    return install_fake_mqtt(monkeypatch)


async def create_entry_via_flow(
    hass: HomeAssistant,
    *,
    bridge_id: str = DEFAULT_BRIDGE_ID,
    name: str = DEFAULT_NAME,
    room: str = DEFAULT_ROOM,
    options_input: Optional[Dict[str, Any]] = None,
    create_pending: bool = False,
) -> ConfigEntry:
    """Crée une entrée via le config flow réel (probe déjà patché)."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert flow_type(result) == "form", result
    assert result["step_id"] == "user", result

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_BRIDGE_ID: bridge_id, "name": name, "room": room},
    )
    assert flow_type(result) == "form", result
    assert result["step_id"] == "test", result

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"create_pending": create_pending}
    )
    assert flow_type(result) == "form", result
    assert result["step_id"] == "options", result

    data = dict(DEFAULT_OPTIONS_INPUT)
    if options_input:
        data.update(options_input)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert flow_type(result) == "create_entry", result

    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert entries, "aucune entrée créée par le config flow"
    entry = entries[-1]
    if getattr(entry, "runtime_data", None) is None:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def wait_for_subscriptions(
    fake_mqtt: FakeMqtt, count: int, timeout: float = 1.0
) -> None:
    """Attend que le probe temporaire ait posé ses abonnements."""
    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        if len(fake_mqtt.subscribe_calls) >= count:
            return
        await asyncio.sleep(0.01)
