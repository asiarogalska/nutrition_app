
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from foods.models import Food, Recipe, RecipeIngredient


DATA_FILE = Path(__file__).resolve().parents[4] / "data" / "recipes.json"


def load_recipes():
    with open(DATA_FILE, encoding="utf-8") as file:
        return json.load(file)


def validate_ingredients(recipes, foods):
    for data in recipes:
        for item in data["ingredients"]:
            food = foods.get(item["food_code"])

            if food is None or food.name != item["food_name"]:
                raise ValueError(f"Wrong food code: {item['food_code']}")


def save_recipe(data, foods):
    recipe = Recipe.objects.create(
        name=data["name"],
        meal_type=data["meal_type"],
        preparation_time_min=data["preparation_time_min"],
        instructions=data["instructions"],
    )

    ingredients = []

    for item in data["ingredients"]:
        ingredients.append(
            RecipeIngredient(
                recipe=recipe,
                food=foods[item["food_code"]],
                amount_g=item["amount_g"],
            )
        )

    RecipeIngredient.objects.bulk_create(ingredients)

class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **options):
        recipes = load_recipes()
        foods = {}

        for food in Food.objects.all():
            foods[food.food_code] = food

        validate_ingredients(recipes, foods)

        Recipe.objects.all().delete()

        for data in recipes:
            save_recipe(data, foods)
