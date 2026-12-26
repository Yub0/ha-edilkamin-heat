"""Garde d'import pour les tests HA : skippés si homeassistant/pytest absents."""
from __future__ import annotations

import unittest

try:  # pragma: no cover - dépend de l'environnement
    import pytest  # noqa: F401
    import homeassistant  # noqa: F401

    HAS_HA = True
except Exception:  # pragma: no cover - poste local sans HA/pytest
    HAS_HA = False

SKIP_REASON = (
    "tests Home Assistant requis (CI Python 3.14.2 / HA 2026.12.3 / pytest-homeassistant)"
)


if not HAS_HA:

    class TestRequiresHomeAssistant(unittest.TestCase):
        @unittest.skip(SKIP_REASON)
        def test_requires_homeassistant(self):
            self.assertTrue(True)
