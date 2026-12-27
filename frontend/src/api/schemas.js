// Generated from docs/api/openapi.yaml by npm run schemas.
export default {
  "CreateRecipeRequest": {
    "properties": {
      "title": {
        "type": "string",
        "maxLength": 200,
        "minLength": 1,
        "pattern": "\\S",
        "title": "Title",
        "description": "Непустое название"
      },
      "kind": {
        "$ref": "#/$defs/RecipeKind"
      },
      "servings": {
        "type": "integer",
        "maximum": 10000,
        "minimum": 1,
        "title": "Servings"
      },
      "cooking_time_min": {
        "type": "integer",
        "maximum": 120,
        "minimum": 1,
        "title": "Cooking Time Min"
      },
      "ingredients": {
        "items": {
          "$ref": "#/$defs/RecipeIngredientModel"
        },
        "type": "array",
        "minItems": 1,
        "title": "Ingredients",
        "description": "Идентификаторы из каталога, без повторов"
      },
      "steps": {
        "items": {
          "$ref": "#/$defs/RecipeStepModel"
        },
        "type": "array",
        "maxItems": 500,
        "title": "Steps",
        "description": "Шаги с позициями от 1 без пропусков"
      }
    },
    "additionalProperties": false,
    "type": "object",
    "required": [
      "title",
      "kind",
      "servings",
      "cooking_time_min",
      "ingredients",
      "steps"
    ],
    "title": "CreateRecipeRequest"
  },
  "Credentials": {
    "properties": {
      "login": {
        "type": "string",
        "maxLength": 64,
        "minLength": 1,
        "title": "Login"
      },
      "password": {
        "type": "string",
        "maxLength": 128,
        "minLength": 1,
        "format": "password",
        "title": "Password",
        "writeOnly": true
      }
    },
    "additionalProperties": false,
    "type": "object",
    "required": [
      "login",
      "password"
    ],
    "title": "Credentials"
  },
  "HealthResponse": {
    "properties": {
      "status": {
        "type": "string",
        "const": "ok",
        "title": "Status",
        "default": "ok"
      }
    },
    "type": "object",
    "title": "HealthResponse",
    "description": "Liveness answer. Deliberately free of external dependencies."
  },
  "Match": {
    "properties": {
      "id": {
        "type": "string",
        "format": "uuid",
        "title": "Id"
      },
      "title": {
        "type": "string",
        "title": "Title"
      },
      "kind": {
        "$ref": "#/$defs/RecipeKind"
      },
      "servings": {
        "type": "integer",
        "title": "Servings"
      },
      "cooking_time_min": {
        "type": "integer",
        "title": "Cooking Time Min"
      },
      "match_score": {
        "type": "number",
        "title": "Match Score"
      },
      "nutrition_per_portion": {
        "anyOf": [
          {
            "$ref": "#/$defs/PortionNutrition"
          },
          {
            "type": "null"
          }
        ]
      },
      "missing_ingredients": {
        "items": {
          "$ref": "#/$defs/MissingIngredient"
        },
        "type": "array",
        "title": "Missing Ingredients"
      },
      "prices_available": {
        "type": "boolean",
        "title": "Prices Available"
      }
    },
    "type": "object",
    "required": [
      "id",
      "title",
      "kind",
      "servings",
      "cooking_time_min",
      "match_score",
      "nutrition_per_portion",
      "missing_ingredients",
      "prices_available"
    ],
    "title": "Match"
  },
  "MissingIngredient": {
    "properties": {
      "id": {
        "type": "string",
        "title": "Id"
      },
      "name": {
        "type": "string",
        "title": "Name"
      },
      "amount_g": {
        "type": "number",
        "title": "Amount G"
      },
      "price": {
        "anyOf": [
          {
            "$ref": "#/$defs/Price"
          },
          {
            "type": "null"
          }
        ]
      }
    },
    "type": "object",
    "required": [
      "id",
      "name",
      "amount_g",
      "price"
    ],
    "title": "MissingIngredient"
  },
  "Offer": {
    "properties": {
      "value": {
        "type": "number",
        "title": "Value"
      },
      "currency": {
        "type": "string",
        "const": "RUB",
        "title": "Currency",
        "default": "RUB"
      },
      "collected_at": {
        "type": "string",
        "format": "date-time",
        "title": "Collected At"
      },
      "demonstration": {
        "type": "boolean",
        "const": true,
        "title": "Demonstration",
        "default": true
      },
      "ingredient_id": {
        "type": "string",
        "title": "Ingredient Id"
      },
      "store": {
        "type": "string",
        "title": "Store"
      },
      "distance_km": {
        "anyOf": [
          {
            "type": "number"
          },
          {
            "type": "null"
          }
        ],
        "title": "Distance Km"
      }
    },
    "type": "object",
    "required": [
      "value",
      "collected_at",
      "ingredient_id",
      "store",
      "distance_km"
    ],
    "title": "Offer"
  },
  "PortionNutrition": {
    "properties": {
      "kcal": {
        "type": "number",
        "title": "Kcal"
      },
      "protein_g": {
        "type": "number",
        "title": "Protein G"
      },
      "fat_g": {
        "type": "number",
        "title": "Fat G"
      },
      "carbs_g": {
        "type": "number",
        "title": "Carbs G"
      }
    },
    "type": "object",
    "required": [
      "kcal",
      "protein_g",
      "fat_g",
      "carbs_g"
    ],
    "title": "PortionNutrition",
    "description": "Nutrition per serving. Computed from Nutrition and amounts, never stored."
  },
  "Price": {
    "properties": {
      "value": {
        "type": "number",
        "title": "Value"
      },
      "currency": {
        "type": "string",
        "const": "RUB",
        "title": "Currency",
        "default": "RUB"
      },
      "collected_at": {
        "type": "string",
        "format": "date-time",
        "title": "Collected At"
      },
      "demonstration": {
        "type": "boolean",
        "const": true,
        "title": "Demonstration",
        "default": true
      }
    },
    "type": "object",
    "required": [
      "value",
      "collected_at"
    ],
    "title": "Price"
  },
  "Prices": {
    "properties": {
      "items": {
        "items": {
          "$ref": "#/$defs/Offer"
        },
        "type": "array",
        "title": "Items"
      },
      "snapshot_collected_at": {
        "anyOf": [
          {
            "type": "string",
            "format": "date-time"
          },
          {
            "type": "null"
          }
        ],
        "title": "Snapshot Collected At"
      }
    },
    "type": "object",
    "required": [
      "items",
      "snapshot_collected_at"
    ],
    "title": "Prices"
  },
  "Problem": {
    "properties": {
      "type": {
        "type": "string",
        "title": "Type"
      },
      "title": {
        "type": "string",
        "title": "Title"
      },
      "status": {
        "type": "integer",
        "title": "Status"
      },
      "detail": {
        "type": "string",
        "title": "Detail"
      },
      "instance": {
        "type": "string",
        "title": "Instance"
      },
      "request_id": {
        "type": "string",
        "title": "Request Id"
      },
      "fields": {
        "items": {
          "type": "string"
        },
        "type": "array",
        "title": "Fields"
      }
    },
    "type": "object",
    "required": [
      "type",
      "title",
      "status",
      "detail",
      "instance",
      "request_id",
      "fields"
    ],
    "title": "Problem"
  },
  "RecipeIngredientModel": {
    "properties": {
      "ingredient_id": {
        "type": "string",
        "maxLength": 64,
        "minLength": 1,
        "title": "Ingredient Id"
      },
      "amount_g": {
        "type": "number",
        "maximum": 1000000,
        "exclusiveMinimum": 0,
        "title": "Amount G"
      }
    },
    "additionalProperties": false,
    "type": "object",
    "required": [
      "ingredient_id",
      "amount_g"
    ],
    "title": "RecipeIngredientModel"
  },
  "RecipeKind": {
    "type": "string",
    "title": "RecipeKind",
    "description": "Kind of recipe. Limits for each kind live in the strategy table."
  },
  "RecipeResponse": {
    "properties": {
      "nutrition_per_portion": {
        "anyOf": [
          {
            "$ref": "#/$defs/PortionNutrition"
          },
          {
            "type": "null"
          }
        ]
      },
      "ingredient_names": {
        "additionalProperties": {
          "type": "string"
        },
        "type": "object",
        "title": "Ingredient Names"
      },
      "id": {
        "type": "string",
        "title": "Id"
      },
      "title": {
        "type": "string",
        "title": "Title"
      },
      "kind": {
        "$ref": "#/$defs/RecipeKind"
      },
      "servings": {
        "type": "integer",
        "maximum": 10000,
        "minimum": 1,
        "title": "Servings"
      },
      "cooking_time_min": {
        "type": "integer",
        "maximum": 120,
        "minimum": 1,
        "title": "Cooking Time Min"
      },
      "ingredients": {
        "items": {
          "$ref": "#/$defs/RecipeIngredientModel"
        },
        "type": "array",
        "title": "Ingredients"
      },
      "steps": {
        "items": {
          "$ref": "#/$defs/RecipeStepModel"
        },
        "type": "array",
        "title": "Steps"
      }
    },
    "type": "object",
    "required": [
      "nutrition_per_portion",
      "ingredient_names",
      "id",
      "title",
      "kind",
      "servings",
      "cooking_time_min",
      "ingredients",
      "steps"
    ],
    "title": "RecipeResponse"
  },
  "RecipeStepModel": {
    "properties": {
      "position": {
        "type": "integer",
        "maximum": 500,
        "minimum": 1,
        "title": "Position"
      },
      "instruction": {
        "type": "string",
        "minLength": 1,
        "pattern": "\\S",
        "title": "Instruction"
      }
    },
    "additionalProperties": false,
    "type": "object",
    "required": [
      "position",
      "instruction"
    ],
    "title": "RecipeStepModel"
  },
  "Results": {
    "properties": {
      "items": {
        "items": {
          "$ref": "#/$defs/Match"
        },
        "type": "array",
        "title": "Items"
      },
      "total": {
        "type": "integer",
        "title": "Total"
      },
      "warning": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ],
        "title": "Warning"
      },
      "suggest_reset_filters": {
        "type": "boolean",
        "title": "Suggest Reset Filters"
      }
    },
    "type": "object",
    "required": [
      "items",
      "total",
      "warning",
      "suggest_reset_filters"
    ],
    "title": "Results"
  },
  "SearchRequest": {
    "properties": {
      "ingredients": {
        "items": {
          "type": "string",
          "maxLength": 40,
          "minLength": 1,
          "pattern": "^[а-яёА-ЯЁa-zA-Z][а-яёА-ЯЁa-zA-Z -]*$"
        },
        "type": "array",
        "maxItems": 3,
        "minItems": 1,
        "uniqueItems": true,
        "title": "Ingredients"
      },
      "min_kcal": {
        "anyOf": [
          {
            "type": "integer",
            "maximum": 100000,
            "minimum": 1
          },
          {
            "type": "null"
          }
        ],
        "title": "Min Kcal"
      },
      "max_kcal": {
        "anyOf": [
          {
            "type": "integer",
            "maximum": 100000,
            "minimum": 1
          },
          {
            "type": "null"
          }
        ],
        "title": "Max Kcal"
      },
      "min_protein_g": {
        "anyOf": [
          {
            "type": "integer",
            "maximum": 100000,
            "minimum": 1
          },
          {
            "type": "null"
          }
        ],
        "title": "Min Protein G"
      },
      "max_protein_g": {
        "anyOf": [
          {
            "type": "integer",
            "maximum": 100000,
            "minimum": 1
          },
          {
            "type": "null"
          }
        ],
        "title": "Max Protein G"
      },
      "limit": {
        "type": "integer",
        "maximum": 50,
        "minimum": 1,
        "title": "Limit",
        "default": 12
      },
      "offset": {
        "type": "integer",
        "maximum": 1000000,
        "minimum": 0,
        "title": "Offset",
        "default": 0
      }
    },
    "additionalProperties": false,
    "type": "object",
    "required": [
      "ingredients"
    ],
    "title": "SearchRequest",
    "description": "Калории и белок на порцию. Границы включены. Минимум выше максимума даёт 422."
  },
  "Steps": {
    "properties": {
      "recipe_id": {
        "type": "string",
        "title": "Recipe Id"
      },
      "steps": {
        "items": {
          "$ref": "#/$defs/RecipeStepModel"
        },
        "type": "array",
        "title": "Steps"
      },
      "warning": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "null"
          }
        ],
        "title": "Warning"
      }
    },
    "type": "object",
    "required": [
      "recipe_id",
      "steps",
      "warning"
    ],
    "title": "Steps"
  },
  "Tokens": {
    "properties": {
      "access_token": {
        "type": "string",
        "title": "Access Token"
      },
      "expires_in": {
        "type": "integer",
        "title": "Expires In",
        "default": 900
      }
    },
    "type": "object",
    "required": [
      "access_token"
    ],
    "title": "Tokens"
  }
}
