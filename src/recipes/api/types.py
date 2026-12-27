from typing import Annotated

from pydantic import BeforeValidator, Field


def json_integer(value: object) -> object:
    # JSON Schema treats 16 and 16.0 as integers, but never strings or booleans.
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


Integer = Annotated[int, Field(strict=True), BeforeValidator(json_integer)]


NutritionLimit = Annotated[int, Field(strict=True, ge=1, le=100000), BeforeValidator(json_integer)]
