#!/usr/bin/env python3
"""M6 offline dry-run: emits a manual-only decommissioning plan, never executes.

Exit codes: 0 = plan ready (manual only), 2 = violation/guardrail, 3 = prerequisites
refused, 4 = invalid input/usage. No network, no HA, no MQTT publish/clear, no delete.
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
        prog="m6_dry_run.py",
        description=(
            "Dry-run M6 strictement hors ligne: produit un plan d'actions manuelles "
            "(archivage/désactivation/suppression ciblée, clear des 26 topics d'allowlist "
            "un par un) SANS rien exécuter. Refuse si les prérequis 7-14 j/backup/confirmation/"
            "gates/ESP autonome ne sont pas attestés."
        ),
    )
    parser.add_argument(
        "--backup-config",
        "--attestation",
        "--config",
        dest="backup_config",
        type=Path,
        required=True,
        help="Attestation JSON/YAML (backup vérifié/restauré, stabilité, confirmation, gates, ESP autonome)",
    )
    parser.add_argument("--inventory", type=Path, help="Inventaire v2 exporté JSON/YAML (défaut: inventaire gelé)")
    parser.add_argument("--topics", type=Path, help="Snapshot optionnel des topics retenus/candidats")
    parser.add_argument(
        "--allowlist",
        type=Path,
        default=m6.DEFAULT_ALLOWLIST_PATH,
        help="Allowlist M6 des 26 topics discovery legacy (défaut: tools/m6_legacy_allowlist.json)",
    )
    parser.add_argument(
        "--min-days",
        type=int,
        default=m6.MIN_STABILITY_DAYS,
        help="Fenêtre minimale de stabilité sans défaut en jours (défaut 7, recommandé 14)",
    )
    parser.add_argument("--report", type=Path, help="Fichier JSON du plan à écrire (seule écriture autorisée)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Autorise l'écrasement d'un rapport JSON existant (jamais un chemin protégé)",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_days < 1:
        sys.stderr.write("m6_dry_run.py: --min-days doit être >= 1\n")
        return m6.EXIT_INPUT
    try:
        m6.ensure_report_not_input(
            args.report,
            (
                args.backup_config,
                args.inventory,
                args.topics,
                args.allowlist,
            ),
        )
        config = m6.load_json_or_yaml(args.backup_config)
        allowlist = m6.load_allowlist(args.allowlist)
        inventory = m6.load_inventory(args.inventory)
        topics = m6.load_topics(args.topics)
        report = m6.build_dry_run(
            config=config,
            inventory=inventory,
            allowlist=allowlist,
            topics=topics,
            min_days=float(args.min_days),
        )
        if args.report is not None:
            m6.write_report(args.report, report, force=args.force)
    except (m6.InputError, OSError) as exc:
        sys.stderr.write("m6_dry_run.py: erreur d'entrée: {exc}\n".format(exc=exc))
        return m6.EXIT_INPUT
    sys.stdout.write(m6.format_dry_run_summary(report) + "\n")
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
