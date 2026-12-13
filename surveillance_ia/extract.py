"""Ligne de commande d'extraction des données DHIS2.

Identifiants lus dans l'environnement : DHIS2_URL, DHIS2_USER, DHIS2_PASSWORD.

    python -m surveillance_ia.extract elements paludisme
    python -m surveillance_ia.extract niveaux
    python -m surveillance_ia.extract extraire --elements ID1,ID2 --niveau 3 \\
        --periodes LAST_52_WEEKS --sortie data/brut.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

from .dhis2 import Dhis2Client, Dhis2Error

COLUMNS = ["periode", "unite_id", "unite", "element_id", "element", "valeur"]


def client_from_env() -> Dhis2Client:
    missing = [k for k in ("DHIS2_URL", "DHIS2_USER", "DHIS2_PASSWORD") if not os.environ.get(k)]
    if missing:
        raise SystemExit(
            f"Variables d'environnement manquantes ou vides : {', '.join(missing)}. "
            "Renseignez-les dans .env puis rechargez-le (set -a; source .env; set +a)."
        )
    return Dhis2Client(
        os.environ["DHIS2_URL"], os.environ["DHIS2_USER"], os.environ["DHIS2_PASSWORD"]
    )


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="surveillance_ia.extract", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="commande", required=True)

    p_el = sub.add_parser("elements", help="chercher des éléments de données par nom")
    p_el.add_argument("terme")

    sub.add_parser("niveaux", help="lister les niveaux d'unités d'organisation")

    p_ex = sub.add_parser("extraire", help="extraire les valeurs agrégées vers un CSV")
    p_ex.add_argument("--elements", required=True, help="identifiants séparés par des virgules")
    p_ex.add_argument("--niveau", type=int, required=True, help="niveau d'agrégation (ex. district)")
    p_ex.add_argument("--periodes", default="LAST_52_WEEKS")
    p_ex.add_argument("--sortie", type=Path, default=Path("data/brut.csv"))

    args = parser.parse_args(argv)
    client = client_from_env()

    try:
        if args.commande == "elements":
            for el in client.search_data_elements(args.terme):
                print(f"{el['id']}  {el['name']}")
        elif args.commande == "niveaux":
            for lvl in client.org_unit_levels():
                print(f"{lvl['level']}  {lvl['name']}")
        else:
            ids = [i.strip() for i in args.elements.split(",") if i.strip()]
            rows = client.fetch_analytics(ids, args.periodes, args.niveau)
            if not rows:
                print(
                    "Aucune donnée. Vérifiez la périodicité des éléments "
                    "(données mensuelles → --periodes LAST_12_MONTHS).",
                    file=sys.stderr,
                )
                return 1
            write_csv(rows, args.sortie)
            print(f"{len(rows)} lignes écrites dans {args.sortie}")
    except Dhis2Error as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
