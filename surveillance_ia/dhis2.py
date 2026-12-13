"""Client minimal, en lecture seule, pour l'API Web de DHIS2."""

from __future__ import annotations

import requests


class Dhis2Error(RuntimeError):
    """Erreur renvoyée par le serveur DHIS2 ou réponse inattendue."""


class Dhis2Client:
    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        session: requests.Session | None = None,
        timeout: float = 120,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.session.auth = (username, password)
        self.timeout = timeout

    def _get(self, path: str, params=None) -> dict:
        url = f"{self.base_url}/api/{path}"
        resp = self.session.get(url, params=params, timeout=self.timeout)
        if resp.status_code == 401:
            raise Dhis2Error("Identifiants refusés par le serveur DHIS2.")
        if not resp.ok:
            raise Dhis2Error(f"Erreur {resp.status_code} sur {path} : {resp.text[:300]}")
        # Sans authentification valide, DHIS2 redirige vers sa page de connexion (HTML).
        if "json" not in resp.headers.get("Content-Type", ""):
            raise Dhis2Error(
                f"Réponse non JSON sur {path} : vérifiez l'URL du serveur et les identifiants."
            )
        return resp.json()

    def search_data_elements(self, term: str) -> list[dict]:
        """Éléments de données dont le nom contient `term` (insensible à la casse)."""
        data = self._get(
            "dataElements",
            {"filter": f"name:ilike:{term}", "fields": "id,name", "paging": "false"},
        )
        return sorted(data["dataElements"], key=lambda d: d["name"])

    def org_unit_levels(self) -> list[dict]:
        """Niveaux de la pyramide sanitaire (pays, région, district…)."""
        data = self._get(
            "organisationUnitLevels",
            {"fields": "level,name", "paging": "false"},
        )
        return sorted(data["organisationUnitLevels"], key=lambda d: d["level"])

    def fetch_analytics(
        self, data_element_ids: list[str], periods: str, level: int
    ) -> list[dict]:
        """Valeurs agrégées par période et unité d'organisation d'un niveau donné.

        `periods` accepte les périodes relatives DHIS2 (LAST_52_WEEKS, LAST_12_MONTHS…)
        ou une liste séparée par « ; » (2025W1;2025W2…).
        """
        if not data_element_ids:
            raise ValueError("Au moins un élément de données est requis.")
        params = [
            ("dimension", "dx:" + ";".join(data_element_ids)),
            ("dimension", f"pe:{periods}"),
            ("dimension", f"ou:USER_ORGUNIT;LEVEL-{level}"),
            ("displayProperty", "NAME"),
        ]
        data = self._get("analytics", params)
        return parse_analytics(data)


def parse_analytics(data: dict) -> list[dict]:
    """Transforme une réponse /api/analytics en lignes à plat."""
    columns = [h["name"] for h in data["headers"]]
    items = data.get("metaData", {}).get("items", {})

    def name(uid: str) -> str:
        return items.get(uid, {}).get("name", uid)

    rows = []
    for raw in data.get("rows", []):
        r = dict(zip(columns, raw))
        rows.append(
            {
                "periode": r["pe"],
                "unite_id": r["ou"],
                "unite": name(r["ou"]),
                "element_id": r["dx"],
                "element": name(r["dx"]),
                "valeur": float(r["value"]),
            }
        )
    rows.sort(key=lambda r: (r["element"], r["unite"], r["periode"]))
    return rows
