import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from foods.models import FoodNutrient

DATA_FILE = Path(__file__).resolve().parents[4] / "data" / "recipe_foods.csv"


class Command(BaseCommand):
    def handle(self, **options):
        foods = FoodNutrient.objects.filter(
            nutrient__code="n4"
        ).order_by("food__food_code").values_list(
            "food__food_code",
            "food__name",
            "food__category_name",
            "amount"
        )

        with open(DATA_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["food_code", "name", "category_name", "amount"])
            writer.writerows(foods)