"""Tests offline des scripts M6 (audit + dry-run), sans réseau ni Home Assistant."""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
sys.path.insert(0, str(TOOLS_DIR))
import m6_common as m6  # noqa: E402

AUDIT_SCRIPT = TOOLS_DIR / "m6_audit.py"
DRY_RUN_SCRIPT = TOOLS_DIR / "m6_dry_run.py"
ALLOWLIST_PATH = TOOLS_DIR / "m6_legacy_allowlist.json"
ALLOWED_IMPORT_ROOTS = {
    "__future__",
    "argparse",
    "datetime",
    "json",
    "m6_common",
    "pathlib",
    "re",
    "shlex",
    "sys",
    "typing",
}


def _write_json(path: Path, data) -> Path:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _snapshot_tree(root: Path):
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _run(script: Path, *args: str, cwd: Path):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=30,
    )


def _inventory_dict() -> dict:
    return {
        "helpers": list(m6.V2_HELPER_ENTITIES),
        "scripts": list(m6.V2_SCRIPTS),
        "automations": list(m6.V2_AUTOMATIONS),
        "dashboards": [{"id": i, "url_path": u} for i, u in m6.V2_DASHBOARDS],
    }


def _base_attestation() -> dict:
    return {
        "backup": {
            "verified": True,
            "restore_tested": True,
            "path": "/backups/m6.tar",
            "sha256_manifest": "abc123",
        },
        "stability": {"stable_since": "2026-12-12", "stable_days": 14, "incidents": 0},
        "confirmation": {
            "explicit": True,
            "user": "admin",
            "confirmed_at": "2026-12-26T18:05:00+01:00",
        },
        "gates": {"m3_m4_stable": True, "rollback_ready": True},
        "integration": {"authority_mode": "esp", "esp_autonomous": True, "auto_ignite": False},
    }


def _clean_entities() -> list:
    return [
        {
            "entity_id": "sensor.edilkamin_heat_autorite",
            "unique_id": "edilkamin_heat_322707E4_authority_mode",
            "platform": "edilkamin_heat",
        },
        {
            "entity_id": "binary_sensor.edilkamin_heat_pont_en_ligne",
            "unique_id": "edilkamin_heat_322707E4_bridge_online",
            "platform": "edilkamin_heat",
        },
        {
            "entity_id": "sensor.edilkamin_autorite",
            "unique_id": "322707E4_edilkamin_autorite",
            "platform": "mqtt",
        },
        {
            "entity_id": "sensor.edilkamin_status",
            "unique_id": "322707E4_edilkamin_status",
            "platform": "mqtt",
        },
    ]


def _clean_topics() -> dict:
    return {
        "topics": [
            {"topic": "edilkamin/322707E4/schedule/state", "payload": '{"valid":true}', "retain": True},
            {"topic": "edilkamin/322707E4/schedule/status", "payload": '{"status":"validated"}', "retain": True},
            {"topic": "edilkamin/322707E4/next_action/state", "payload": '{"at":"2026-12-26T21:00:00+01:00"}', "retain": True},
            {"topic": "edilkamin/322707E4/bridge/availability", "payload": "ONLINE", "retain": True},
            {"topic": "edilkamin/322707E4/bridge/last_seen", "payload": '{"at":"2026-12-26T18:00:00Z"}', "retain": True},
            {"topic": "homeassistant/status", "payload": "online", "retain": True},
            {"topic": "homeassistant/sensor/edilkamin_322707E4_diag_fallback/config", "payload": "", "retain": True},
        ],
        "clear_candidates": [],
    }


# ---------------------------------------------------------------------------
# Static scan: pure stdlib, no network/HA, no destructive write
# ---------------------------------------------------------------------------


def test_tools_static_scan_no_network_ha_and_only_report_write():
    scripts = sorted(TOOLS_DIR.glob("m6_*.py"))
    assert {p.name for p in scripts} >= {"m6_common.py", "m6_audit.py", "m6_dry_run.py"}
    for path in scripts:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".", 1)[0]
                    assert root in ALLOWED_IMPORT_ROOTS, f"{path.name}: import interdit {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".", 1)[0]
                assert root in ALLOWED_IMPORT_ROOTS, f"{path.name}: import interdit {node.module}"
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    assert node.func.id not in {"eval", "exec", "__import__", "open"}, (
                        f"{path.name}: appel interdit {node.func.id}"
                    )
                elif isinstance(node.func, ast.Attribute):
                    assert node.func.attr not in {
                        "unlink",
                        "rmdir",
                        "mkdir",
                        "write_text",
                        "write_bytes",
                        "remove",
                        "rmtree",
                        "system",
                        "popen",
                    }, f"{path.name}: appel destructeur {node.func.attr}"
                    if node.func.attr in {"open", "replace"}:
                        # Path.open is allowed only inside m6_common.write_report.
                        if node.func.attr == "open":
                            parents = {}
                            for parent in ast.walk(tree):
                                for child in ast.iter_child_nodes(parent):
                                    parents[child] = parent
                            cur = node
                            func_name = None
                            while cur in parents:
                                cur = parents[cur]
                                if isinstance(cur, ast.FunctionDef):
                                    func_name = cur.name
                            assert path.name == "m6_common.py" and func_name == "write_report", (
                                f"{path.name}: écriture hors write_report"
                            )
        for forbidden in (
            "import homeassistant",
            "from homeassistant",
            "import paho",
            "import mqtt",
            "import socket",
            "import urllib",
            "import requests",
            "import subprocess",
            "async_publish",
            "mqtt.publish",
        ):
            assert forbidden not in source, f"{path.name}: motif interdit {forbidden}"


def test_tools_help_exits_zero_and_mentions_offline():
    for script in (AUDIT_SCRIPT, DRY_RUN_SCRIPT):
        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "hors ligne" in result.stdout.lower() or "offline" in result.stdout.lower()


def test_allowlist_and_mapping_invariants():
    allowlist = m6.load_allowlist(ALLOWLIST_PATH)
    assert allowlist["count"] == 26
    assert allowlist["valid"] is True
    assert allowlist["errors"] == []
    topics = [entry["topic"] for entry in allowlist["entries"]]
    assert len(topics) == len(set(topics)) == 26
    for entry in allowlist["entries"]:
        assert entry["topic"].endswith("/config")
        assert not m6.is_forbidden_topic(entry["topic"])
        assert entry["unique_id"].startswith("322707E4_edilkamin_")
    inv = m6.default_inventory()
    assert inv["counts"]["helper_ids"] == 17
    assert inv["counts"]["helper_entities"] == 18
    assert inv["counts"]["scripts"] == 15
    assert inv["counts"]["automations"] == 17
    assert inv["counts"]["dashboards"] == 2
    assert len(m6.PLANNER_ENTITY_MAP) == 20
    for targets in m6.PLANNER_ENTITY_MAP.values():
        for target in targets:
            domain, key = target.split(":", 1)
            assert m6.INTEGRATION_DOMAIN_BY_KEY[key] == domain
    assert set(m6.V2_SCRIPT_MAPPING) == set(m6.V2_SCRIPTS)
    assert set(m6.V2_AUTOMATION_MAPPING) == set(m6.V2_AUTOMATIONS)
    assert set(m6.V2_HELPER_MAPPING) == set(m6.V2_HELPER_ENTITIES)
    for topic in (
        "edilkamin/322707E4/schedule/state",
        "edilkamin/322707E4/schedule/status",
        "edilkamin/322707E4/next_action/state",
        "edilkamin/322707E4/bridge/availability",
        "edilkamin/322707E4/bridge/last_seen",
        "homeassistant/status",
        "edilkamin/322707E4/override/set",
    ):
        assert m6.is_forbidden_topic(topic), topic


# ---------------------------------------------------------------------------
# Audit offline
# ---------------------------------------------------------------------------


def test_audit_clean_fixture_exit_zero_and_report_only(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    entities = _write_json(inputs / "entities.json", _clean_entities())
    states = _write_json(inputs / "states.json", {"sensor.edilkamin_heat_autorite": {"state": "esp"}})
    topics = _write_json(inputs / "topics.json", _clean_topics())
    inventory = _write_json(inputs / "inventory.json", _inventory_dict())
    dashboards = _write_json(inputs / "dashboards.json", [{"id": "map", "url_path": "map"}])
    report_path = inputs / "report.json"
    before_inputs = _snapshot_tree(inputs)
    result = _run(
        AUDIT_SCRIPT,
        "--entities",
        str(entities),
        "--states",
        str(states),
        "--topics",
        str(topics),
        "--inventory",
        str(inventory),
        "--dashboards",
        str(dashboards),
        "--report",
        str(report_path),
        cwd=cwd,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert "M6 AUDIT offline — OK" in result.stdout
    assert list(cwd.rglob("*")) == []
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is True
    assert report["exit_code"] == 0
    assert report["executed_actions"] == []
    assert report["summary"]["violations"] == 0
    assert report["summary"]["allowlist_count"] == 26
    assert report["summary"]["firmware_planner_entities_present"] == 1
    assert report["summary"]["firmware_other_entities_present"] == 1
    assert report["summary"]["legacy_26_entities_present"] == 0
    assert report["summary"]["legacy_26_topics_present"] == 0
    assert report["legacy_v2_present"] == {
        "helpers": [],
        "scripts": [],
        "automations": [],
        "dashboards": [],
    }
    assert report["mapping_diff"][0]["status"] == "coexistence_firmware_discovery"
    assert "homeassistant/status" in report["topics"]["protected_snapshot_topics"]
    assert report["topics"]["forbidden_candidates"] == []
    after_inputs = _snapshot_tree(inputs)
    assert set(after_inputs) - set(before_inputs) == {"report.json"}
    for name, digest in before_inputs.items():
        assert after_inputs[name] == digest


def test_audit_without_report_writes_nothing(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    entities = _write_json(inputs / "entities.json", _clean_entities())
    before = _snapshot_tree(tmp_path)
    result = _run(AUDIT_SCRIPT, "--entities", str(entities), cwd=cwd)
    assert result.returncode == 0
    assert _snapshot_tree(tmp_path) == before
    assert list(cwd.rglob("*")) == []


def test_audit_detects_legacy_v2_26_collisions_topics_and_mapping(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    entities = [
        {
            "entity_id": "input_datetime.tranche_1_debut",
            "unique_id": "input_datetime.tranche_1_debut",
            "platform": "input_datetime",
        },
        {
            "entity_id": "script.chauffage_arreter",
            "unique_id": "script.chauffage_arreter",
            "platform": "script",
        },
        {
            "entity_id": "automation.chauffage_planning_publication",
            "unique_id": "automation.chauffage_planning_publication",
            "platform": "automation",
        },
        {
            "entity_id": "sensor.edilkamin_planning_de_secours",
            "unique_id": "322707E4_edilkamin_diag_fallback",
            "platform": "mqtt",
        },
        {
            "entity_id": "sensor.edilkamin_autorite",
            "unique_id": "322707E4_edilkamin_autorite",
            "platform": "mqtt",
        },
        {
            "entity_id": "sensor.collision_a",
            "unique_id": "edilkamin_heat_322707E4_bridge_online",
            "platform": "edilkamin_heat",
        },
        {
            "entity_id": "sensor.collision_b",
            "unique_id": "edilkamin_heat_322707E4_bridge_online",
            "platform": "edilkamin_heat",
        },
        {
            "entity_id": "sensor.collision_c",
            "unique_id": "edilkamin_heat_322707E4_bridge_online",
            "platform": "mqtt",
        },
    ]
    states = {
        "input_datetime.tranche_1_debut": {"state": "07:00:00"},
        "script.chauffage_arreter": {"state": "off"},
        "automation.chauffage_planning_publication": {"state": "on"},
    }
    topics = {
        "topics": [
            {
                "topic": "homeassistant/sensor/edilkamin_322707E4_diag_fallback/config",
                "payload": '{"name":"Planning de secours"}',
                "retain": True,
            },
            {
                "topic": "homeassistant/sensor/edilkamin_322707E4_alarm_label/config",
                "payload": '{"name":"Alarm"}',
                "retain": True,
            },
            {
                "topic": "homeassistant/sensor/edilkamin_322707E4_not_in_allowlist/config",
                "payload": '{"name":"Unknown"}',
                "retain": True,
            },
        ],
        "clear_candidates": [
            "edilkamin/322707E4/schedule/state",
            "edilkamin/322707E4/bridge/availability",
            "homeassistant/status",
            "homeassistant/sensor/edilkamin_322707E4_not_in_allowlist/config",
            "homeassistant/sensor/edilkamin_322707E4_diag_fallback/config",
        ],
    }
    entities_path = _write_json(inputs / "entities.json", entities)
    states_path = _write_json(inputs / "states.json", states)
    topics_path = _write_json(inputs / "topics.json", topics)
    inventory_path = _write_json(inputs / "inventory.json", _inventory_dict())
    dashboards_path = _write_json(
        inputs / "dashboards.json",
        [{"id": "chauffage_parents", "url_path": "chauffage-parents"}],
    )
    report_path = inputs / "report.json"
    result = _run(
        AUDIT_SCRIPT,
        "--entities",
        str(entities_path),
        "--states",
        str(states_path),
        "--topics",
        str(topics_path),
        "--inventory",
        str(inventory_path),
        "--dashboards",
        str(dashboards_path),
        "--report",
        str(report_path),
        cwd=tmp_path,
    )
    assert result.returncode == 2, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is False
    codes = {finding["code"] for finding in report["violations"]}
    assert "legacy_v2_helper_present" in codes
    assert "legacy_v2_script_present" in codes
    assert "legacy_v2_automation_present" in codes
    assert "legacy_v2_dashboard_present" in codes
    assert "legacy_26_entity_present" in codes
    assert "legacy_26_topic_present" in codes
    assert "forbidden_clear_topic" in codes
    assert "clear_topic_outside_allowlist" in codes
    assert "entity_id_collision" in codes or "unique_id_collision" in codes
    assert "integration_unique_id_collision" in codes
    assert "mapping_target_missing" in codes
    assert report["summary"]["forbidden_candidates"] == 3
    assert report["summary"]["outside_allowlist_candidates"] == 1
    assert report["summary"]["legacy_v2_helpers_present"] == 1
    assert report["summary"]["legacy_v2_scripts_present"] == 1
    assert report["summary"]["legacy_v2_automations_present"] == 1
    assert report["summary"]["legacy_v2_dashboards_present"] == 1
    assert report["summary"]["legacy_26_entities_present"] >= 1
    assert report["summary"]["legacy_26_topics_present"] == 2
    assert any(c["type"] == "duplicate_unique_id" for c in report["collisions"])
    # Allowed candidate in allowlist is accepted and listed, not a violation by itself.
    assert report["topics"]["allowed_candidates"] == [
        "homeassistant/sensor/edilkamin_322707E4_diag_fallback/config"
    ]


def test_audit_accepts_simple_yaml_inventory(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    entities = _write_json(inputs / "entities.json", _clean_entities())
    yaml_path = inputs / "inventory.yaml"
    yaml_path.write_text(
        "\n".join(
            [
                "helpers:",
                "  - input_datetime.tranche_1_debut",
                "scripts:",
                "  - chauffage_arreter",
                "automations:",
                "  - chauffage_alerte_alarme",
                "dashboards:",
                "  - id: chauffage_parents",
                "    url_path: chauffage-parents",
                "",
            ]
        ),
        encoding="utf-8",
    )
    report_path = inputs / "report.json"
    result = _run(
        AUDIT_SCRIPT,
        "--entities",
        str(entities),
        "--inventory",
        str(yaml_path),
        "--report",
        str(report_path),
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["inventory"]["counts"]["helper_entities"] == 1
    assert report["inventory"]["counts"]["helper_ids"] == 1
    assert report["inventory"]["counts"]["scripts"] == 1
    assert report["inventory"]["counts"]["automations"] == 1
    assert report["inventory"]["counts"]["dashboards"] == 1


def test_audit_invalid_input_returns_4(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    result = _run(AUDIT_SCRIPT, "--entities", str(bad), cwd=tmp_path)
    assert result.returncode == 4
    assert "erreur" in result.stderr.lower()


# ---------------------------------------------------------------------------
# Dry-run: prerequisites refusals
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutator, expected_blocker",
    [
        (lambda c: c.pop("backup"), "backup_not_verified"),
        (lambda c: c["backup"].__setitem__("restore_tested", False), "backup_restore_not_tested"),
        (lambda c: c["backup"].__setitem__("verified", "yes"), "backup_not_verified"),
        (lambda c: c["stability"].__setitem__("stable_days", 6), "stability_window_insufficient"),
        (
            lambda c: (
                c["stability"].pop("stable_days"),
                c["stability"].__setitem__("stable_since", "2026-12-20"),
                c["stability"].__setitem__("as_of", "2026-12-26"),
            ),
            "stability_window_insufficient",
        ),
        (lambda c: c["stability"].__setitem__("incidents", 1), "defects_reported"),
        (lambda c: c.pop("confirmation"), "explicit_user_confirmation_missing"),
        (lambda c: c["confirmation"].__setitem__("explicit", False), "explicit_user_confirmation_missing"),
        (lambda c: c["gates"].__setitem__("rollback_ready", False), "rollback_not_ready"),
        (lambda c: c["gates"].__setitem__("m3_m4_stable", False), "gates_m3_m4_not_ready"),
        (lambda c: c["integration"].__setitem__("authority_mode", "shadow"), "esp_not_autonomous"),
        (lambda c: c["integration"].__setitem__("esp_autonomous", False), "esp_not_autonomous"),
    ],
)
def test_dry_run_refuses_missing_prerequisites(tmp_path, mutator, expected_blocker):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    config = _base_attestation()
    mutator(config)
    config_path = _write_json(inputs / "attestation.json", config)
    inventory = _write_json(inputs / "inventory.json", _inventory_dict())
    report_path = inputs / "plan.json"
    result = _run(
        DRY_RUN_SCRIPT,
        "--backup-config",
        str(config_path),
        "--inventory",
        str(inventory),
        "--report",
        str(report_path),
        cwd=tmp_path,
    )
    assert result.returncode == 3, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is False
    assert report["dry_run"] is True
    assert report["executed"] is False
    assert report["actions"] == []
    assert expected_blocker in report["blockers"]
    assert expected_blocker in report["prerequisites"]["blockers"]


def test_dry_run_accepts_minimum_7_days_and_attestation_alias(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    config = _base_attestation()
    config["stability"] = {"stable_since": "2026-12-19", "stable_days": 7, "incidents": 0}
    config_path = _write_json(inputs / "attestation.json", config)
    result = _run(
        DRY_RUN_SCRIPT,
        "--attestation",
        str(config_path),
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PLAN PRÊT" in result.stdout
    assert "aucune action exécutée" in result.stdout


# ---------------------------------------------------------------------------
# Dry-run: valid plan, manual-only, no forbidden topic, no side effect
# ---------------------------------------------------------------------------


def test_dry_run_valid_plan_manual_only_deterministic_and_no_side_effect(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    config_path = _write_json(inputs / "attestation.json", _base_attestation())
    inventory_path = _write_json(inputs / "inventory.json", _inventory_dict())
    topics_path = _write_json(inputs / "topics.json", _clean_topics())
    report1 = inputs / "plan1.json"
    report2 = inputs / "plan2.json"
    before = _snapshot_tree(inputs)

    result = _run(
        DRY_RUN_SCRIPT,
        "--backup-config",
        str(config_path),
        "--inventory",
        str(inventory_path),
        "--topics",
        str(topics_path),
        "--report",
        str(report1),
        cwd=cwd,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert list(cwd.rglob("*")) == []
    after1 = _snapshot_tree(inputs)
    assert set(after1) - set(before) == {"plan1.json"}
    for name, digest in before.items():
        assert after1[name] == digest

    result2 = _run(
        DRY_RUN_SCRIPT,
        "--backup-config",
        str(config_path),
        "--inventory",
        str(inventory_path),
        "--topics",
        str(topics_path),
        "--report",
        str(report2),
        cwd=cwd,
    )
    assert result2.returncode == 0
    assert report1.read_text(encoding="utf-8") == report2.read_text(encoding="utf-8")

    report = json.loads(report1.read_text(encoding="utf-8"))
    assert report["ok"] is True
    assert report["dry_run"] is True
    assert report["executed"] is False
    assert report["executes_now"] is False
    assert report["manual_phase"] == "M6-manual-only"
    actions = report["actions"]
    assert actions
    for action in actions:
        assert action["manual_required"] is True
        assert action["executes_now"] is False
        assert action["phase"] == "M6-manual-only"
        assert action["action"] != "execute"
        topic = action.get("topic")
        if topic:
            assert not m6.is_forbidden_topic(topic)
            assert topic in set(m6.load_allowlist(ALLOWLIST_PATH)["by_topic"])
    assert report["summary"]["helper_actions"] == 18
    assert report["summary"]["script_actions"] == 15
    assert report["summary"]["automation_actions"] == 17
    assert report["summary"]["dashboard_actions"] == 2
    assert report["summary"]["legacy_topic_clear_actions"] == 26
    assert report["summary"]["archive_actions"] == 1
    assert report["summary"]["verification_actions"] == 2
    assert report["inventory"]["counts"]["helper_ids"] == 17
    clear_actions = [a for a in actions if a["category"] == "legacy_topic_clear"]
    assert len(clear_actions) == 26
    assert {a["topic"] for a in clear_actions} == set(
        m6.load_allowlist(ALLOWLIST_PATH)["by_topic"]
    )
    for action in clear_actions:
        assert action["payload"] == ""
        assert action["qos"] == 1
        assert action["retain"] is True
        assert "mosquitto_pub" in action["command"]
        assert "*/state" not in action["command"]
        assert "homeassistant/status" not in action["command"]
    protected = set(report["protected_guardrails"]["snapshot_protected_topics_untouched"])
    assert "edilkamin/322707E4/schedule/state" in protected
    assert "edilkamin/322707E4/bridge/availability" in protected
    assert "edilkamin/322707E4/bridge/last_seen" in protected
    assert "homeassistant/status" in protected
    assert report["protected_guardrails"]["forbidden_action_topics"] == []
    action_topics = {a.get("topic") for a in actions if a.get("topic")}
    assert action_topics.isdisjoint(protected)


def test_dry_run_refuses_forbidden_topic_in_custom_allowlist(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    allowlist_data = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    forbidden_topic = "edilkamin/322707E4/schedule/state"
    allowlist_data["topics"].append(
        {
            "topic": forbidden_topic,
            "component": "sensor",
            "legacy_key": "schedule_state",
            "entity_id": "sensor.schedule_state",
            "unique_id": "322707E4_edilkamin_schedule_state",
        }
    )
    allowlist_data["count"] = len(allowlist_data["topics"])
    allowlist_path = _write_json(inputs / "allowlist_bad.json", allowlist_data)
    config_path = _write_json(inputs / "attestation.json", _base_attestation())
    report_path = inputs / "plan.json"
    result = _run(
        DRY_RUN_SCRIPT,
        "--backup-config",
        str(config_path),
        "--allowlist",
        str(allowlist_path),
        "--report",
        str(report_path),
        cwd=tmp_path,
    )
    assert result.returncode == 2, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["ok"] is False
    assert report["actions"] == []
    assert any(
        forbidden_topic in str(v.get("detail", "")) or forbidden_topic == v.get("topic")
        for v in report["violations"]
    )
    assert any(v["code"] == "forbidden_topic_in_allowlist" for v in report["violations"])


def test_dry_run_refuses_allowlist_with_forbidden_state_even_if_count_matches(tmp_path):
    """Guardrail absolu: même une allowlist valide en apparence ne peut cibler */state."""
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    allowlist = m6.load_allowlist(ALLOWLIST_PATH)
    # Simulate a corrupted in-memory allowlist bypassing load_allowlist validation.
    bad = dict(allowlist)
    bad_topics = dict(allowlist["by_topic"])
    bad_topics["edilkamin/322707E4/schedule/status"] = {
        "topic": "edilkamin/322707E4/schedule/status",
        "entity_id": "sensor.bad",
        "unique_id": "322707E4_edilkamin_bad",
    }
    bad["by_topic"] = bad_topics
    report = m6.build_dry_run(
        config=_base_attestation(),
        inventory=m6.default_inventory(),
        allowlist=bad,
        topics={"snapshot": [], "candidates": []},
    )
    assert report["ok"] is False
    assert report["exit_code"] == 2
    assert report["actions"] == []
    assert any(v["code"] == "forbidden_topic_in_allowlist" for v in report["violations"])


def test_dry_run_invalid_input_returns_4(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    result = _run(DRY_RUN_SCRIPT, "--backup-config", str(bad), cwd=tmp_path)
    assert result.returncode == 4


def test_report_input_collision_refused_with_force_audit_and_dry_run(tmp_path):
    """--report equal to any input file is refused even with --force, no write."""
    audit_inputs = {
        "entities": lambda path: _write_json(path, _clean_entities()),
        "states": lambda path: _write_json(
            path, {"sensor.edilkamin_heat_autorite": {"state": "esp"}}
        ),
        "topics": lambda path: _write_json(path, _clean_topics()),
        "inventory": lambda path: _write_json(path, _inventory_dict()),
        "dashboards": lambda path: _write_json(
            path, [{"id": "map", "url_path": "map"}]
        ),
        "allowlist": lambda path: _write_json(
            path, json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        ),
    }
    for target in audit_inputs:
        case_dir = tmp_path / f"audit-{target}"
        case_dir.mkdir()
        files = {}
        for name, writer in audit_inputs.items():
            path = case_dir / f"{name}.json"
            writer(path)
            files[name] = path
        before = _snapshot_tree(case_dir)
        report_path = files[target]
        result = _run(
            AUDIT_SCRIPT,
            "--entities",
            str(files["entities"]),
            "--states",
            str(files["states"]),
            "--topics",
            str(files["topics"]),
            "--inventory",
            str(files["inventory"]),
            "--dashboards",
            str(files["dashboards"]),
            "--allowlist",
            str(files["allowlist"]),
            "--report",
            str(report_path),
            "--force",
            cwd=case_dir,
        )
        assert result.returncode != 0, (target, result.stdout, result.stderr)
        assert result.returncode == 4, (target, result.returncode, result.stderr)
        assert "report_path_input_collision" in result.stderr, (target, result.stderr)
        assert _snapshot_tree(case_dir) == before, target

    dry_inputs = {
        "backup_config": lambda path: _write_json(path, _base_attestation()),
        "inventory": lambda path: _write_json(path, _inventory_dict()),
        "topics": lambda path: _write_json(path, _clean_topics()),
        "allowlist": lambda path: _write_json(
            path, json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        ),
    }
    for target in dry_inputs:
        case_dir = tmp_path / f"dry-{target}"
        case_dir.mkdir()
        files = {}
        for name, writer in dry_inputs.items():
            path = case_dir / f"{name}.json"
            writer(path)
            files[name] = path
        before = _snapshot_tree(case_dir)
        result = _run(
            DRY_RUN_SCRIPT,
            "--backup-config",
            str(files["backup_config"]),
            "--inventory",
            str(files["inventory"]),
            "--topics",
            str(files["topics"]),
            "--allowlist",
            str(files["allowlist"]),
            "--report",
            str(files[target]),
            "--force",
            cwd=case_dir,
        )
        assert result.returncode != 0, (target, result.stdout, result.stderr)
        assert result.returncode == 4, (target, result.returncode, result.stderr)
        assert "report_path_input_collision" in result.stderr, (target, result.stderr)
        assert _snapshot_tree(case_dir) == before, target

