"""Run with uvx --from schemathesis@4.36.5 python on a disposable test instance."""

import os
import uuid

import requests
import schemathesis


def main():
    base_url = "http://127.0.0.1:" + str(int(os.getenv("PORT", "8080")))

    schema = schemathesis.openapi.from_path("docs/api/openapi.yaml")
    session = requests.Session()

    def run(path, code=200, method="POST", **kw):
        op = schema["/api/v1/" + path][method]
        headers = kw.pop("headers", {})
        c = op.Case(**kw)
        r = c.call(
            base_url=base_url, session=session, headers=headers, cookies=session.cookies.get_dict()
        )
        print(method, path, r.status_code, flush=True)
        assert r.status_code == code
        c.validate_response(r, transport_kwargs={"base_url": base_url})
        return r

    run(
        "auth/login",
        body={"login": os.environ["SAMPLE_USER"], "password": os.environ["SAMPLE_PASS"]},
    )
    old = session.cookies["refresh"]
    token = run("auth/refresh").json()["access_token"]
    assert old != session.cookies["refresh"]
    headers = {"Authorization": "Bearer " + token, "Idempotency-Key": str(uuid.uuid4())}
    payload = schema.raw_schema["paths"]["/api/v1/recipes"]["post"]["requestBody"]["content"][
        "application/json"
    ]["example"]

    def create(body=payload, status=201):
        return run("recipes", status, body=body, headers=headers)

    one = create()
    assert one.json() == create().json()
    assert one.json()["id"] in one.headers["location"][0]
    for suffix in ("", "/steps"):
        run(
            "recipes/{recipe_id}" + suffix,
            method="GET",
            path_parameters={"recipe_id": one.json()["id"]},
            headers=headers,
        )
    create({**payload, "servings": True}, 422)
    create({**payload, "ingredients": []}, 422)
    headers["Idempotency-Key"] = str(uuid.uuid4())
    create({**payload, "ingredients": [{"ingredient_id": "unknown", "amount_g": 10}]}, 422)
    run("auth/logout", 204)
    run("auth/refresh", 401)
    create(status=401)
    print("Session, idempotency, Location and contract verified")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # A Schemathesis reproduction command can include private request bodies.
        raise SystemExit(f"Session check failed ({type(exc).__name__})") from None
