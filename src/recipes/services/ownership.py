from recipes.domain.errors import RecipeNotFound


def require_visible(owner: str | None, viewer: str | None) -> None:
    if owner is not None and owner != viewer:
        raise RecipeNotFound("Рецепт не найден")
