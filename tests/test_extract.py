import csv

import pytest

from surveillance_ia import extract
from surveillance_ia.dhis2 import Dhis2Client, Dhis2Error

ANALYTICS = {
    "headers": [{"name": "dx"}, {"name": "pe"}, {"name": "ou"}, {"name": "value"}],
    "metaData": {
        "items": {
            "de1": {"name": "Méningite cas"},
            "ouB": {"name": "Bamako"},
            "ouK": {"name": "Kayes"},
        }
    },
    "rows": [
        ["de1", "2025W2", "ouK", "3"],
        ["de1", "2025W1", "ouK", "1.0"],
        ["de1", "2025W1", "ouB", "7"],
    ],
}


class FakeResponse:
    def __init__(self, payload=None, status=200, content_type="application/json"):
        self._payload = payload
        self.status_code = status
        self.ok = status < 400
        self.headers = {"Content-Type": content_type}
        self.text = "" if payload is None else str(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.auth = None

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return self.responses[url.split("/api/", 1)[1]]


def make_client(responses):
    session = FakeSession(responses)
    return Dhis2Client("https://dhis2.test/", "u", "p", session=session), session


def test_fetch_analytics_flattens_and_sorts_rows():
    client, session = make_client({"analytics": FakeResponse(ANALYTICS)})

    rows = client.fetch_analytics(["de1"], "LAST_52_WEEKS", 3)

    assert [(r["unite"], r["periode"], r["valeur"]) for r in rows] == [
        ("Bamako", "2025W1", 7.0),
        ("Kayes", "2025W1", 1.0),
        ("Kayes", "2025W2", 3.0),
    ]
    assert rows[0]["element"] == "Méningite cas"
    url, params = session.calls[0]
    assert url == "https://dhis2.test/api/analytics"
    assert ("dimension", "ou:USER_ORGUNIT;LEVEL-3") in params
    assert session.auth == ("u", "p")


def test_search_data_elements_sorted_by_name():
    payload = {"dataElements": [{"id": "b", "name": "Paludisme grave"}, {"id": "a", "name": "Paludisme confirmé"}]}
    client, _ = make_client({"dataElements": FakeResponse(payload)})

    assert [d["id"] for d in client.search_data_elements("palu")] == ["a", "b"]


def test_bad_credentials_raise():
    client, _ = make_client({"organisationUnitLevels": FakeResponse(status=401)})
    with pytest.raises(Dhis2Error, match="Identifiants"):
        client.org_unit_levels()


def test_login_page_redirect_raises():
    client, _ = make_client({"organisationUnitLevels": FakeResponse("<html>", content_type="text/html")})
    with pytest.raises(Dhis2Error, match="non JSON"):
        client.org_unit_levels()


def test_cli_extraire_writes_csv(tmp_path, monkeypatch):
    client, _ = make_client({"analytics": FakeResponse(ANALYTICS)})
    monkeypatch.setattr(extract, "client_from_env", lambda: client)
    out = tmp_path / "sortie" / "brut.csv"

    code = extract.main(["extraire", "--elements", "de1", "--niveau", "3", "--sortie", str(out)])

    assert code == 0
    with out.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3
    assert rows[0] == {
        "periode": "2025W1", "unite_id": "ouB", "unite": "Bamako",
        "element_id": "de1", "element": "Méningite cas", "valeur": "7.0",
    }


def test_cli_missing_env_vars(monkeypatch):
    for k in ("DHIS2_URL", "DHIS2_USER", "DHIS2_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(SystemExit, match="DHIS2_URL"):
        extract.main(["niveaux"])
