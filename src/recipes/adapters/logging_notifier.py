"""Writes a structured event. A real channel replaces it in М12."""

import structlog

from recipes.domain.models import RecipeId


class LoggingNotifier:
    """Honest placeholder while there is no notification channel.

    Its presence makes the connection point explicit, and the failure of
    a real channel is no longer swallowed: there is nothing to fail here.
    """

    def recipe_created(self, recipe_id: RecipeId, title: str) -> None:
        structlog.get_logger().info(
            "recipe_created_notified",
            recipe_id=recipe_id,
            title=title,
        )
