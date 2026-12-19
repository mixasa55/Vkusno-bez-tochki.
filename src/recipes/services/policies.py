"""Recipe limits per kind: the strategy table."""

from recipes.domain.models import RecipeKind
from recipes.services.recipe_service import RecipePolicy

EVERYDAY_POLICY = RecipePolicy(max_cooking_time_min=120)

# The fitness limit comes from FR-04: a filter "up to 500 kcal" is what the
# athlete persona looks for, so a fitness recipe above it is not created.
FITNESS_POLICY = RecipePolicy(max_cooking_time_min=45, max_kcal_per_portion=500)

_POLICY_BY_KIND: dict[RecipeKind, RecipePolicy] = {
    RecipeKind.EVERYDAY: EVERYDAY_POLICY,
    RecipeKind.FITNESS: FITNESS_POLICY,
}


def policy_for(kind: RecipeKind) -> RecipePolicy:
    return _POLICY_BY_KIND[kind]
