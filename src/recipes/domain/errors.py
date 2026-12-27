"""Domain errors. Carry no HTTP status codes."""


class DomainError(Exception):
    """Base class for rule violations."""


class InvalidTitle(DomainError):
    """The recipe title is empty."""


class InvalidNutrition(DomainError):
    """A nutrition value is negative (И-1)."""


class InvalidCookingTime(DomainError):
    """Cooking time is not positive (И-2)."""


class InvalidServings(DomainError):
    """Servings is not a positive integer (И-3)."""


class InvalidAmount(DomainError):
    """Ingredient amount is not positive (И-4)."""


class InvalidStepOrder(DomainError):
    """Step positions are not contiguous or repeat (И-5)."""


class InvalidStep(DomainError):
    """A cooking step has no instruction."""


class DuplicateIngredient(DomainError):
    """The same ingredient is listed twice (И-6)."""


class EmptyComposition(DomainError):
    """The recipe has no ingredients."""


class UnknownIngredient(DomainError):
    """The ingredient is not in the nutrition catalog."""


class CookingTimeTooLong(DomainError):
    """Cooking time exceeds the limit of the recipe kind."""


class KcalLimitExceeded(DomainError):
    """Calories per portion exceed the limit of the recipe kind."""


class RecipeNotFound(DomainError):
    """No recipe with the given id."""


class RecipeConflict(DomainError):
    """The recipe key is already taken."""
