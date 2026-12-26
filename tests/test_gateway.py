"""Tests unitaires purs de gateway.py : zéro publication, refus typés, journal borné."""
from __future__ import annotations

import ast
import asyncio
import sys
import unittest
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_loader import boundaries, golden_states  # noqa: E402
from pure_import import PACKAGE_DIR, load_pure  # noqa: E402

gateway_mod = load_pure("gateway")
flags_mod = load_pure("flags")
protocol = load_pure("protocol")

CommandGateway = gateway_mod.CommandGateway
GatewayResult = gateway_mod.GatewayResult
CapabilityFlags = flags_mod.CapabilityFlags


class _Awaitable:
    def __init__(self, exc=None):
        self._exc = exc

    def __await__(self):
        if self._exc is not None:
            raise self._exc
        if False:  # pragma: no cover - rend la méthode génératrice/awaitable
            yield None
        return None


class SpyPublisher:
    """Spy à la fois synchrone (enregistre immédiatement) et awaitable."""

    def __init__(self, exc=None):
        self.calls = []
        self._exc = exc

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return _Awaitable(self._exc)


def _tokens():
    data = golden_states()
    return {
        "override/set": '{"v":1,"id":"ord-1","action":"stop"}',
        "authority/set": '{"v":1,"mode":"esp","auto_ignite":false}',
        "time/set": '{"epoch":1767000000,"admin":true}',
        "schedule/set": next(
            c["payload"]
            for c in data["topics"]["schedule/state"]["cases"]
            if c["name"] == "valid_default_crc32_c32cac64"
        ),
    }


def _make_gateway(
    authority_mode="shadow",
    *,
    observe=None,
    auto_ignite=False,
    publisher=None,
    journal=None,
    bridge_id="322707E4",
    **flag_overrides,
):
    if observe is None:
        observe = True
    flags = CapabilityFlags(
        observe=observe,
        auto_ignite=auto_ignite,
        **flag_overrides,
    )
    spy = publisher if publisher is not None else SpyPublisher()
    gateway = CommandGateway(
        flags,
        authority_mode,
        spy,
        bridge_id=bridge_id,
        journal=journal,
    )
    return gateway, spy


def _counter(gateway, kind):
    names = {
        "publishes": (
            "publishes",
            "publish_count",
            "published_count",
            "published",
            "publish",
            "publishes_count",
        ),
        "refused": (
            "refused",
            "refused_count",
            "refusals",
            "refuse_count",
            "refused_total",
        ),
    }[kind]
    for name in names:
        if hasattr(gateway, name):
            value = getattr(gateway, name)
            if callable(value):
                value = value()
            if isinstance(value, int):
                return value
    for attr in ("counters", "stats", "metrics"):
        container = getattr(gateway, attr, None)
        if isinstance(container, dict):
            for name in names:
                if name in container and isinstance(container[name], int):
                    return container[name]
    raise AssertionError(
        f"compteur {kind!r} introuvable sur CommandGateway: {dir(gateway)}"
    )


def _journal_entries(gateway):
    for name in ("journal", "_journal", "history", "events", "journal_entries"):
        if hasattr(gateway, name):
            value = getattr(gateway, name)
            if isinstance(value, (list, deque, tuple)):
                return list(value)
            if isinstance(value, dict):
                for key in ("entries", "events", "items", "journal", "records"):
                    inner = value.get(key)
                    if isinstance(inner, (list, deque, tuple)):
                        return list(inner)
    raise AssertionError(
        f"journal introuvable sur CommandGateway: {dir(gateway)}"
    )


class GatewayContractTest(unittest.TestCase):
    def test_gateway_result_defaults(self):
        result = GatewayResult(ok=False, reason="observe_read_only")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "observe_read_only")
        self.assertIsNone(result.topic)
        self.assertIsNone(result.payload)
        self.assertFalse(result.published)

    def test_no_homeassistant_import(self):
        source = (PACKAGE_DIR / "gateway.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name.split(".")[0], "homeassistant")
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "homeassistant")


class ZeroPublishTest(unittest.IsolatedAsyncioTestCase):
    async def test_default_observe_refuses_all_commands_without_publish(self):
        tokens = _tokens()
        gateway, spy = _make_gateway(authority_mode="shadow", observe=True)
        for suffix, payload in tokens.items():
            with self.subTest(suffix=suffix):
                result = await gateway.async_send(suffix, payload)
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "observe_read_only")
        self.assertEqual(spy.calls, [])
        self.assertEqual(_counter(gateway, "publishes"), 0)
        self.assertEqual(_counter(gateway, "refused"), len(tokens))

    async def test_all_states_never_call_publisher(self):
        tokens = _tokens()
        cases = [
            ("boot_default_shadow", {"authority_mode": "shadow", "observe": True}, "observe_read_only"),
            ("boot_default_esp", {"authority_mode": "esp", "observe": True}, "observe_read_only"),
            ("boot_default_ha", {"authority_mode": "ha", "observe": True}, "observe_read_only"),
            ("reload_shadow", {"authority_mode": "shadow", "observe": False}, "shadow_read_only"),
            ("reconnect_shadow", {"authority_mode": "shadow", "observe": False}, "shadow_read_only"),
            ("ha_authority", {"authority_mode": "ha", "observe": False}, "authority_ha"),
            ("unknown_authority", {"authority_mode": "weird", "observe": False}, "authority_not_esp"),
            ("none_authority", {"authority_mode": None, "observe": False}, "authority_not_esp"),
        ]
        for label, kwargs, expected in cases:
            for suffix, payload in tokens.items():
                with self.subTest(state=label, suffix=suffix):
                    gateway, spy = _make_gateway(**kwargs)
                    result = await gateway.async_send(suffix, payload)
                    self.assertFalse(result.ok)
                    self.assertFalse(result.published)
                    self.assertEqual(
                        result.reason,
                        expected,
                        f"{label}/{suffix}: {result!r}",
                    )
                    self.assertEqual(spy.calls, [])
                    self.assertEqual(_counter(gateway, "publishes"), 0)
                    self.assertGreaterEqual(_counter(gateway, "refused"), 1)

    async def test_forged_flags_auto_ignite_true_refused(self):
        gateway, spy = _make_gateway(
            authority_mode="esp", observe=False, auto_ignite=True
        )
        result = await gateway.async_send(
            "authority/set", '{"v":1,"mode":"esp","auto_ignite":false,"id":"auth-1"}'
        )
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])
        self.assertEqual(_counter(gateway, "publishes"), 0)

    async def test_auto_ignite_true_in_authority_payload_refused(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        payload = '{"v":1,"mode":"esp","auto_ignite":true,"id":"auth-1"}'
        result = await gateway.async_send("authority/set", payload)
        self.assertFalse(result.ok)
        self.assertFalse(result.published)
        self.assertEqual(result.reason, "auto_ignite_locked")
        self.assertEqual(spy.calls, [])
        self.assertEqual(_counter(gateway, "publishes"), 0)

    async def test_auto_ignite_never_published_even_future_flags(self):
        for suffix, payload in (
            ("authority/set", '{"v":1,"mode":"esp","auto_ignite":true}'),
            (
                "authority/set",
                '{"v":1,"mode":"esp","auto_ignite": true,"id":"auth-1"}',
            ),
            ("override/set", '{"v":1,"id":"ord-1","action":"boost","auto_ignite":true}'),
        ):
            with self.subTest(suffix=suffix, payload=payload):
                gateway, spy = _make_gateway(
                    authority_mode="esp",
                    observe=False,
                    parent_actions=True,
                    admin_planning=True,
                )
                result = await gateway.async_send(suffix, payload)
                self.assertFalse(result.ok)
                self.assertEqual(result.reason, "auto_ignite_locked")
                self.assertEqual(spy.calls, [])

    async def test_non_esp_authorities_refuse_with_typed_reason(self):
        for mode, expected in (
            ("shadow", "shadow_read_only"),
            ("ha", "authority_ha"),
            ("owner", "authority_not_esp"),
            ("", "authority_not_esp"),
        ):
            with self.subTest(mode=mode):
                gateway, spy = _make_gateway(authority_mode=mode, observe=False)
                result = await gateway.async_send(
                    "override/set", '{"v":1,"id":"a","action":"stop"}'
                )
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, expected)
                self.assertEqual(spy.calls, [])


class RefusalTypedTest(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_suffix(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        for suffix in ("planner/state", "authority/state", "homeassistant/status", "bogus"):
            with self.subTest(suffix=suffix):
                result = await gateway.async_send(suffix, "{}")
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "unknown_command")
        self.assertEqual(spy.calls, [])

    async def test_empty_payload(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        for payload in ("", "   "):
            with self.subTest(payload=repr(payload)):
                result = await gateway.async_send("override/set", payload)
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "empty_payload")
        self.assertEqual(spy.calls, [])

    async def test_payload_too_large_boundaries(self):
        data = boundaries()
        for case in data["cases"]:
            suffix = case["suffix"]
            with self.subTest(suffix=suffix, boundary=case["limit"]):
                gateway, spy = _make_gateway(authority_mode="esp", observe=False)
                result = await gateway.async_send(suffix, case["above_limit"])
                self.assertFalse(result.ok)
                self.assertFalse(result.published)
                self.assertEqual(result.reason, "payload_too_large")
                self.assertEqual(spy.calls, [])

    async def test_plain_epoch_17_refused(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        result = await gateway.async_send(
            "time/set", boundaries()["extra"]["time/set_plain_epoch_17"]
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "payload_too_large")
        self.assertEqual(spy.calls, [])


class FutureSinglePublishTest(unittest.IsolatedAsyncioTestCase):
    async def test_esp_non_observe_publishes_once_qos0_retain_false(self):
        tokens = _tokens()
        for suffix in ("override/set", "authority/set", "time/set", "schedule/set"):
            with self.subTest(suffix=suffix):
                gateway, spy = _make_gateway(
                    authority_mode="esp",
                    observe=False,
                    bridge_id="322707E4",
                )
                result = await gateway.async_send(suffix, tokens[suffix])
                self.assertTrue(result.ok, f"{suffix}: {result!r}")
                self.assertTrue(result.published)
                self.assertEqual(
                    result.topic, f"edilkamin/322707E4/{suffix}"
                )
                self.assertEqual(len(spy.calls), 1)
                args, kwargs = spy.calls[0]
                topic_called = args[0] if args else kwargs.get("topic")
                payload_called = args[1] if len(args) > 1 else kwargs.get("payload")
                self.assertEqual(topic_called, f"edilkamin/322707E4/{suffix}")
                self.assertEqual(payload_called, tokens[suffix])
                qos = kwargs["qos"] if "qos" in kwargs else (args[2] if len(args) > 2 else None)
                retain = (
                    kwargs["retain"]
                    if "retain" in kwargs
                    else (args[3] if len(args) > 3 else None)
                )
                self.assertIsNotNone(qos, "qos doit être explicite")
                self.assertEqual(qos, 0)
                self.assertIsNotNone(retain, "retain doit être explicite")
                self.assertIs(retain, False)
                self.assertEqual(_counter(gateway, "publishes"), 1)
                self.assertEqual(_counter(gateway, "refused"), 0)

    async def test_at_limit_payload_accepted_in_future_scenario(self):
        data = boundaries()
        for case in data["cases"]:
            suffix = case["suffix"]
            with self.subTest(suffix=suffix):
                gateway, spy = _make_gateway(authority_mode="esp", observe=False)
                result = await gateway.async_send(suffix, case["at_limit"])
                self.assertTrue(result.ok, f"{suffix}: {result!r}")
                self.assertEqual(len(spy.calls), 1)
                self.assertEqual(_counter(gateway, "publishes"), 1)

    async def test_no_retry_when_publisher_raises(self):
        spy = SpyPublisher(exc=RuntimeError("broker down"))
        gateway, _ = _make_gateway(
            authority_mode="esp", observe=False, publisher=spy
        )
        try:
            await gateway.async_send(
                "override/set", '{"v":1,"id":"a","action":"stop"}'
            )
        except Exception:
            pass
        self.assertEqual(len(spy.calls), 1)

    async def test_no_internal_retry_on_repeated_calls(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        for i in range(3):
            result = await gateway.async_send(
                "time/set", f'{{"epoch":{1767000000 + i},"admin":true}}'
            )
            self.assertTrue(result.ok)
            self.assertEqual(len(spy.calls), i + 1)


class JournalAndCountersTest(unittest.IsolatedAsyncioTestCase):
    async def test_journal_bounded_to_200(self):
        gateway, spy = _make_gateway(authority_mode="shadow", observe=True)
        for i in range(260):
            result = await gateway.async_send(
                "override/set", f'{{"v":1,"id":"ord-{i}","action":"stop"}}'
            )
            self.assertFalse(result.ok)
        self.assertEqual(spy.calls, [])
        entries = _journal_entries(gateway)
        self.assertGreater(len(entries), 0)
        self.assertLessEqual(len(entries), 200)
        self.assertEqual(_counter(gateway, "refused"), 260)
        self.assertEqual(_counter(gateway, "publishes"), 0)

    async def test_journal_does_not_store_oversized_secret_payload(self):
        gateway, spy = _make_gateway(authority_mode="esp", observe=False)
        secret = "TOPSECRET-" + "x" * 300
        result = await gateway.async_send("override/set", secret)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "payload_too_large")
        self.assertEqual(spy.calls, [])
        entries = _journal_entries(gateway)
        self.assertNotIn("TOPSECRET", repr(entries))
        self.assertNotIn("TOPSECRET", repr(vars(gateway)))

    async def test_custom_journal_receives_events(self):
        journal = deque(maxlen=200)
        gateway, spy = _make_gateway(
            authority_mode="shadow", observe=False, journal=journal
        )
        result = await gateway.async_send(
            "override/set", '{"v":1,"id":"a","action":"stop"}'
        )
        self.assertFalse(result.ok)
        self.assertEqual(spy.calls, [])
        self.assertEqual(len(journal), 1)


class PublishIsolationASTTest(unittest.TestCase):
    def _iter_python_files(self):
        return sorted(p for p in PACKAGE_DIR.rglob("*.py"))

    def test_only_gateway_may_reference_async_publish(self):
        files = self._iter_python_files()
        self.assertTrue(files, "custom_components/edilkamin_heat introuvable ou vide")
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        if alias.name == "async_publish":
                            self.assertEqual(
                                path.name,
                                "gateway.py",
                                f"async_publish importé dans {path.name}",
                            )
                        self.assertFalse(
                            module.split(".")[0] in {"paho", "aiomqtt", "gmqtt", "mosquitto"},
                            f"client MQTT direct interdit dans {path.name}",
                        )
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertNotIn(
                            root,
                            {"paho", "aiomqtt", "gmqtt", "mosquitto"},
                            f"client MQTT direct interdit dans {path.name}",
                        )
                elif isinstance(node, ast.Attribute):
                    if node.attr == "async_publish":
                        self.assertEqual(
                            path.name,
                            "gateway.py",
                            f"async_publish référencé dans {path.name}",
                        )
                    if node.attr == "publish" and isinstance(node.value, ast.Name):
                        if node.value.id in {"mqtt", "mqtt_client", "client"}:
                            self.assertEqual(
                                path.name,
                                "gateway.py",
                                f"publish MQTT direct dans {path.name}",
                            )
                elif isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Attribute) and func.attr == "async_publish":
                        self.assertEqual(
                            path.name,
                            "gateway.py",
                            f"appel async_publish dans {path.name}",
                        )

    def test_no_write_platforms_in_m0(self):
        for forbidden in ("climate.py", "number.py", "time.py", "select.py", "button.py"):
            self.assertFalse(
                (PACKAGE_DIR / forbidden).exists(),
                f"plateforme d'écriture interdite en M0: {forbidden}",
            )


if __name__ == "__main__":
    unittest.main()
