# Tests — `edilkamin_heat` (M0 observation pure)

Tous les tests sont **hors ligne** : aucun broker MQTT, aucun réseau, aucune instance
Home Assistant live, aucun publish réel. Le publisher du gateway est toujours un spy
qui doit rester à **0 appel**.

## 1. Tests unitaires purs (locaux, Python ≥ 3.9, stdlib uniquement)

Modules testés sans `homeassistant` : `protocol.py`, `flags.py`, `gateway.py`,
`redaction.py` (chargés via `tests/pure_import.py` qui n'exécute pas
`custom_components/edilkamin_heat/__init__.py`).

Depuis la racine de ce dépôt :

```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

Ou par fichier :

```bash
PYTHONPATH=. python3 -m unittest -v tests/test_protocol.py
PYTHONPATH=. python3 -m unittest -v tests/test_flags.py
PYTHONPATH=. python3 -m unittest -v tests/test_gateway.py
PYTHONPATH=. python3 -m unittest -v tests/test_redaction.py
```

Vérifications syntaxiques et fixtures :

```bash
python3 -m py_compile custom_components/edilkamin_heat/*.py tests/*.py
python3 - <<'PY'
import json, pathlib
for p in pathlib.Path("tests/fixtures").glob("*.json"):
    json.loads(p.read_text(encoding="utf-8"))
    print("JSON OK", p)
PY
```

Sur le poste local sans `pytest`/`homeassistant` (Python 3.9.6), les 4 fichiers de
tests HA (`test_config_flow.py`, `test_coordinator.py`, `test_entities.py`,
`test_diagnostics.py`) sont découverts par `unittest` mais **skippés** proprement
(`homeassistant/pytest requis`). Ils ne bloquent pas la découverte.

## 2. Tests Home Assistant / intégration (CI)

Prérequis CI : **Python 3.14.2**, **HA 2026.12.3**, paquet
**`pytest-homeassistant`** (ne **pas** installer
`pytest-homeassistant-custom-component` — les deux sont incompatibles).

```bash
python3.14 -m pip install -r requirements_test.txt
python3.14 -m pytest -q tests/
```

Les tests HA couvrent :

- `test_config_flow.py` : aborts `already_configured`, `mqtt_required`,
  `unsupported_firmware`, `cannot_connect` ; `unique_id` = bridge_id ; reconfigure /
  options / reload sans fuite ; spy publish = 0 pendant setup, reconfigure, options.
- `test_coordinator.py` : abonnements aux 18 topics d'état §9.2, états retenus rejoués,
  reconnexion, payloads vides/invalides ignorés, fraîcheur (horloge injectée), spy
  publish = 0.
- `test_entities.py` : entités lecture seule, `unique_id` stable
  `edilkamin_heat_<bridge>_<key>`, noms FR, device unique par pont, aucune entité
  d'écriture (`climate`/`number`/`time`/`select`/`button` absents), switch « Mode
  observation » verrouillé, service admin `set_capability_flags` refusé non-admin /
  système et 0 publish.
- `test_diagnostics.py` : export JSON caviardé (`**REDACTED**`), récursif, aucune
  donnée personnelle/secret en clair, journal borné.

## 3. Fixtures golden

`tests/fixtures/` contient les payloads réels dérivés en lecture seule du firmware
(`src/PlannerMqtt.h`, `src/ScheduleModel.h`, `src/PosixTz.h`, `src/main.cpp`,
`tests/planner_mqtt_test.cpp`) : voir `tests/fixtures/README.md`.
