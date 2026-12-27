"""Document examples and the common error envelope alongside response models."""

from http import HTTPStatus
from typing import Any

RID = "00000000-0000-4000-8000-000000000001"
CREATE = {
    "title": "Омлет",
    "kind": "everyday",
    "servings": 1,
    "cooking_time_min": 10,
    "ingredients": [{"ingredient_id": "ing-egg", "amount_g": 100}],
    "steps": [],
}
RECIPE = {
    **CREATE,
    "id": RID,
    "ingredient_names": {"ing-egg": "яйца"},
    "nutrition_per_portion": {"kcal": 155, "protein_g": 13, "fat_g": 11, "carbs_g": 1.1},
}
AUTH = {"access_token": "example", "expires_in": 900}
EXAMPLES: dict[str, Any] = {
    "login": AUTH,
    "refresh": AUTH,
    "health": {"status": "ok"},
    "prices": {"items": [], "snapshot_collected_at": None},
    "search": {"items": [], "total": 0, "warning": "NO_MATCH", "suggest_reset_filters": False},
    "recipes": RECIPE,
    "{recipe_id}": RECIPE,
    "steps": {"recipe_id": RID, "steps": [], "warning": "INSTRUCTION_EMPTY"},
}
REQUESTS = {
    "search": {"ingredients": ["груша", "рис"]},
    "login": {"login": "demo", "password": "example"},
    "recipes": CREATE,
}


ERRORS = {
    "health": set(),
    "login": {400, 401, 422, 429},
    "refresh": {401},
    "logout": set(),
    "prices": {422},
    "search": {400, 422},
    "recipes": {400, 401, 403, 409, 422},
    "{recipe_id}": {401, 404, 422},
    "steps": {401, 404, 422},
}


def enrich(spec: dict[str, Any]) -> None:
    spec["servers"] = [{"url": "/"}]
    spec["security"] = []
    spec["info"]["license"] = {"name": "MIT", "identifier": "MIT"}
    spec["components"]["securitySchemes"]["RefreshCookie"] = {
        "type": "apiKey",
        "in": "cookie",
        "name": "refresh",
    }
    for path, methods in spec["paths"].items():
        name = path.split("/")[-1]
        for op in methods.values():
            if name in ("refresh", "logout"):
                op["security"] = [{"RefreshCookie": []}]
                if name == "logout":
                    op["security"].append({})
            if name in ("{recipe_id}", "steps"):
                op["security"].append({})
            if "requestBody" in op:
                op["requestBody"]["content"]["application/json"]["example"] = REQUESTS[name]
            for param in op.get("parameters", []):
                param["example"] = {"ingredients": "ing-egg", "lat": 55, "lon": 73}.get(
                    param["name"], RID
                )
                if param["name"].lower() == "idempotency-key":
                    param["schema"] = {
                        "type": "string",
                        "format": "uuid",
                        "pattern": r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$",
                    }
                    param["required"] = True
            for status, resp in list(op["responses"].items()):
                if int(status) >= 400 and int(status) not in ERRORS[name] | {500, 503}:
                    del op["responses"][status]
                    continue
                if status == "401":
                    resp["headers"] = {
                        "WWW-Authenticate": {"schema": {"type": "string", "const": "Bearer"}}
                    }
                if status == "204":
                    resp["description"] = "Сессия закрыта. Тело отсутствует."
                if int(status) >= 400:
                    content = resp["content"]
                    media = content.pop("application/json")
                    content["application/problem+json"] = media
                    title = HTTPStatus(int(status)).phrase
                    resp["description"] = title
                    media["example"] = {
                        "type": "urn:recipes:error:" + status,
                        "title": title,
                        "detail": title,
                        "status": int(status),
                        "instance": path.replace("{recipe_id}", RID),
                        "request_id": RID,
                        "fields": [],
                    }
                    if status == "429":
                        resp["headers"] = {
                            "Retry-After": {
                                "schema": {"type": "integer", "minimum": 1},
                                "description": "Секунды до следующей попытки",
                            }
                        }
                elif "content" in resp:
                    resp["content"]["application/json"]["example"] = EXAMPLES[name]
