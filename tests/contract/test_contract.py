import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jsonschema
import jwt
import pytest
import yaml

from recipes.api import auth, recipes, search, system
from recipes.api.contract import CREATE, RID
from recipes.services.auth_service import check_password, decode, hasher, issue

BASE = "/api/v1/recipes"
AUTH = "/api/v1/auth/"


def test_examples(client):
    spec = yaml.safe_load(
        Path(__file__).resolve().parents[2].joinpath("docs/api/openapi.yaml").read_text()
    )
    assert spec == client.app.openapi()
    resources = Path(__file__).resolve().parents[2].joinpath("docs/api/resources.md").read_text()
    operations = {
        (method.upper(), path) for path, methods in spec["paths"].items() for method in methods
    }
    expected = {
        (method, "/api/v1" + path)
        for method, path in re.findall(r"^\| (GET|POST) (\S+) ", resources, re.M)
    }
    handlers = {
        (method, route.path)
        for module in (auth, recipes, search, system)
        for route in module.router.routes
        if route.path.startswith("/api/v1/")
        for method in route.methods
    }
    assert len(operations) == 9 and handlers == operations == expected
    for methods in spec["paths"].values():
        for op in methods.values():
            assert {"500", "503"} <= set(op["responses"])
            for param in op.get("parameters", []):
                jsonschema.validate(param["example"], param["schema"])
            if "requestBody" in op:
                validate_example(spec, op["requestBody"]["content"]["application/json"])
            for status, response in op["responses"].items():
                if status == "204":
                    assert "content" not in response
                    continue
                error = int(status) >= 400
                media = response["content"][
                    "application/problem+json" if error else "application/json"
                ]
                validate_example(spec, media)
                if error:
                    assert media["example"]["status"] == int(status)
    header = spec["paths"][BASE]["post"]["parameters"][0]
    assert header["required"] and header["schema"]["format"] == "uuid"
    assert spec["paths"][AUTH + "refresh"]["post"]["security"] == [{"RefreshCookie": []}]


def validate_example(spec, media):
    jsonschema.validate(media["example"], {**media["schema"], "components": spec["components"]})


def test_validated_numbers(client, database):
    body = {"ingredients": ["рис"], "limit": 1.0, "max_kcal": 500.0}
    assert client.post(BASE + "/search", json=body).status_code == 200
    for field in ("limit", "offset", "min_protein_g", "max_kcal"):
        for bad in (False, True, "1", 1.25):
            assert client.post(BASE + "/search", json={**body, field: bad}).status_code == 422


def test_coordinate_pair(client, database):
    for query, status in (("", 200), ("&lat=55", 422), ("&lon=73", 422), ("&lat=55&lon=73", 200)):
        assert client.get("/api/v1/prices?ingredients=ing-egg" + query).status_code == status


def test_author_validation(client, accounts):
    headers = login(client, accounts[0])
    assert (
        client.post(
            BASE, json=CREATE, headers={"Authorization": headers["Authorization"]}
        ).status_code
        == 422
    )
    for invalid in (
        {"servings": True},
        {"title": " "},
        {"ingredients": []},
        {"ingredients": [{"ingredient_id": "ing-egg", "amount_g": "100"}]},
    ):
        res = client.post(BASE, json={**CREATE, **invalid}, headers=headers)
        assert res.status_code == 422 and res.json()["fields"]
    assert client.post(BASE, json=CREATE, headers=headers).status_code == 201


def test_passwords_tokens(settings):
    key = settings.signing_key.get_secret_value()
    assert hasher.hash("sample").startswith("$argon2id$")
    assert not check_password(None, "sample")
    token = issue(key, "a", "reader", "s", "access")
    with pytest.raises(jwt.InvalidTokenError):
        decode(key, token, "refresh")
    claims = decode(key, token, "access")
    claims["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    with pytest.raises(jwt.ExpiredSignatureError):
        decode(key, jwt.encode(claims, key, algorithm="HS256"), "access")


def login(client, user):
    return {
        "Authorization": "Bearer " + client.post(AUTH + "login", json=user).json()["access_token"],
        "Idempotency-Key": str(uuid4()),
    }


def test_rights(client, accounts):
    assert client.post(BASE, json=CREATE).status_code == 401
    first, second, reader = [login(client, u) for u in accounts]
    assert client.post(BASE, json=CREATE, headers=reader).status_code == 403
    for extra in ({"role": "author"}, {"owner_id": str(uuid4())}):
        assert client.post(BASE, json={**CREATE, **extra}, headers=first).status_code == 422
    with ThreadPoolExecutor(2) as executor:
        a, b = executor.map(lambda _: client.post(BASE, json=CREATE, headers=first), [1, 2])
    assert a.status_code == b.status_code == 201
    assert a.json() == b.json()
    path = a.headers["Location"]
    for suffix in ("", "/steps"):
        assert client.get(path + suffix, headers=first).status_code == 200
        assert client.get(path + suffix, headers=second).status_code == 404
        assert client.get(path + suffix).status_code == 404
    assert client.get(path + "/steps", headers=first).json()["warning"] == "INSTRUCTION_EMPTY"
    assert client.post(BASE, json={**CREATE, "title": "Новое"}, headers=first).status_code == 422
    second["Idempotency-Key"] = first["Idempotency-Key"]
    assert client.post(BASE, json=CREATE, headers=second).json()["id"] != a.json()["id"]


def test_session(client, accounts):
    headers = login(client, accounts[0])
    old = client.cookies["refresh"]
    assert client.post(AUTH + "refresh").status_code == 200
    assert client.cookies["refresh"] != old
    assert client.post(AUTH + "refresh", headers={"Cookie": "refresh=" + old}).status_code == 401
    assert client.post(AUTH + "logout").status_code == 204
    assert client.post(AUTH + "refresh").status_code == 401
    assert client.post(BASE, json=CREATE, headers=headers).status_code == 401


def test_limit(client, accounts):
    client.app.state.settings.login_limit = 2
    for name in (accounts[0]["login"], "unknown"):
        res = client.post(AUTH + "login", json={"login": name, "password": "wrong"})
        assert res.status_code == 401 and res.json()["detail"] == "Unauthorized"
    res = client.post(AUTH + "login", json=accounts[0])
    assert res.status_code == 429 and int(res.headers["Retry-After"]) > 0


def test_errors(client):
    @client.app.get("/broken")
    def broken():
        raise ValueError("private")

    res = client.get("/broken")
    assert res.status_code == 500 and "private" not in res.text
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["X-Request-Id"] == res.json()["request_id"]
    assert res.headers["content-type"] == "application/problem+json"
    assert client.get("/docs").status_code == 404
    assert (
        "access-control-allow-origin"
        not in client.get("/health", headers={"Origin": "http://bad"}).headers
    )


def test_search(client, database):
    res = client.post(
        BASE + "/search",
        json={"ingredients": ["Курица", "рис"], "max_kcal": 500, "min_protein_g": 30},
    )
    match = next(x for x in res.json()["items"] if x["id"] == RID)
    assert match["nutrition_per_portion"]["kcal"] == 341.5
    assert match["missing_ingredients"][0]["id"] == "ing-tomato"
    assert client.get(BASE + "/" + RID).json()["nutrition_per_portion"]["kcal"] == 341.5
    assert len(client.get(BASE + "/" + RID + "/steps").json()["steps"]) == 3
    assert client.get("/api/v1/prices?ingredients=ing-tomato").status_code == 200
    assert client.get("/api/v1/health").status_code == 200
