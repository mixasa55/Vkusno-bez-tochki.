"""Generate valid cross-field pairs. Invalid pairs have dedicated API tests."""

import schemathesis


@schemathesis.hook
def before_call(ctx, case, kwargs):
    if not case.meta or not case.meta.generation.mode.is_positive:
        return
    # OpenAPI describes individual bounds, but cannot compare two property values.
    if case.operation.path == "/api/v1/recipes/search" and isinstance(case.body, dict):
        for low, high in (("min_kcal", "max_kcal"), ("min_protein_g", "max_protein_g")):
            a, b = case.body.get(low), case.body.get(high)
            if a is not None and b is not None and a > b:
                case.body[low], case.body[high] = b, a
    if case.operation.path == "/api/v1/prices":
        params = case.query or {}
        if ("lat" in params) != ("lon" in params):
            params.setdefault("lat", 55)
            params.setdefault("lon", 73)
