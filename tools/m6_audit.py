#!/usr/bin/env python3
"""M6 offline audit: local exports only, zero network, zero write except --report.

Exit codes: 0 = no violation, 2 = violations detected, 4 = invalid input/usage.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m6_common as m6  # noqa: E402


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        sys.stderr.write("{prog}: erreur: {message}\n".format(prog=self.prog, message=message))
        raise SystemExit(m6.EXIT_INPUT)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="m6_audit.py",
        description=(
            "Audit M6 strictement hors ligne: legacy v2/26, collisions d'entités, "
            "topics hors allowlist/interdits, diff de mapping. Aucun accès HA/réseau."
        ),
    )
    parser.add_argument("--entities", type=Path, help="Export JSON/YAML du registre d'entités HA")
    parser.add_argument("--states", type=Path, help="Snapshot JSON/YAML des états HA")
    parser.add_argument("--topics", type=Path, help="Snapshot JSON/YAML des topics MQTT retenus/candidats")
    parser.add_argument("--inventory", type=Path, help="Inventaire v2 exporté JSON/YAML")
    parser.add_argument("--dashboards", type=Path, help="Export JSON/YAML lovelace/dashboards/list")
    parser.add_argument(
        "--allowlist",
        type=Path,
        default=m6.DEFAULT_ALLOWLIST_PATH,
        help="Allowlist M6 des 26 topics discovery legacy (défaut: tools/m6_legacy_allowlist.json)",
    )
    parser.add_argument("--bridge-id", default=m6.DEFAULT_BRIDGE_ID, help="ID pont MQTT (défaut 322707E4)")
    parser.add_argument("--report", type=Path, help="Fichier JSON de rapport à écrire (seule écriture autorisée)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Autorise l'écrasement d'un rapport JSON existant (jamais un chemin protégé)",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not any((args.entities, args.states, args.topics)):
        sys.stderr.write("m6_audit.py: au moins une source locale (--entities/--states/--topics) est requise\n")
        return m6.EXIT_INPUT
    try:
        m6.ensure_report_not_input(
            args.report,
            (
                args.entities,
                args.states,
                args.topics,
                args.inventory,
                args.dashboards,
                args.allowlist,
            ),
        )
        allowlist = m6.load_allowlist(args.allowlist)
        entities = m6.load_entities(args.entities)
        states = m6.load_states(args.states)
        topics = m6.load_topics(args.topics)
        inventory = m6.load_inventory(args.inventory)
        dashboards = m6.load_dashboards(args.dashboards) if args.dashboards else None
        report = m6.audit_data(
            entities=entities,
            states=states,
            topics=topics,
            inventory=inventory,
            allowlist=allowlist,
            dashboards=dashboards,
            bridge_id=args.bridge_id,
        )
        if args.report is not None:
            m6.write_report(args.report, report, force=args.force)
    except (m6.InputError, OSError) as exc:
        sys.stderr.write("m6_audit.py: erreur d'entrée: {exc}\n".format(exc=exc))
        return m6.EXIT_INPUT
    sys.stdout.write(m6.format_audit_summary(report) + "\n")
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
