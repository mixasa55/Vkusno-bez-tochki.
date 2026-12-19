"""System clock and UUID identifiers."""

from datetime import UTC, datetime
from uuid import uuid4

from recipes.domain.models import RecipeId


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class UuidIdGenerator:
    def next_id(self) -> RecipeId:
        return RecipeId(str(uuid4()))
