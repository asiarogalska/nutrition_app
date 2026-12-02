
from pathlib import Path

from openpyxl import load_workbook
from django.core.management.base import BaseCommand
from django.db import transaction

from foods.models import Food, Nutrient, FoodNutrient, Ingredient, FoodIngredient


DATA_DIR = Path(__file__).resolve().parents[4] / "data"

EXCLUDED_CATEGORIES = {
    "Baby food: cereals",
    "Baby food: fruit",
    "Baby food: vegetable",
    "Baby food: vegetables",
    "Baby food: mixtures",
    "Baby food: meat and dinners",
    "Baby food: yogurt",
    "Baby food: snacks and sweets",
    "Baby juice",
    "Baby water",
    "Formula, ready-to-feed",
    "Formula, prepared from powder",
    "Formula, prepared from concentrate",
    "Human milk",
    "Protein and nutritional powders",
}


def import_foods():
    file = load_workbook(DATA_DIR / "Foods_and_Beverages.xlsx", read_only=True, data_only=True)

    try:
        for row in file.active.iter_rows(min_row=3, values_only=True):
            if not row[0] or row[4] in EXCLUDED_CATEGORIES:
                continue

            Food.objects.update_or_create(
                food_code=int(row[0]),
                defaults={
                    "name": row[1],
                    "category_code": int(row[3]) if row[3] is not None else None,
                    "category_name": row[4],
                },
            )
    finally:
        file.close()


def import_nutrients(sheet):
    headers = next(sheet.iter_rows(min_row=2, max_row=2, values_only=True))
    nutrients = []

    for index, header in enumerate(headers[4:], start=4):
        if not header or "(" not in header:
            nutrients.append(None)
            continue

        name, unit = header.rsplit("(", 1)

        nutrient, _ = Nutrient.objects.update_or_create(
            code=f"n{index}",
            defaults={"name": name.strip(), "unit": unit.strip(") ")},
        )
        nutrients.append(nutrient.id)

    return nutrients


def import_values(sheet, nutrients):
    foods = dict(Food.objects.values_list("food_code", "id"))
    values = []

    FoodNutrient.objects.all().delete()

    for row in sheet.iter_rows(min_row=3, values_only=True):
        if not row[0]:
            continue

        food_id = foods.get(int(row[0]))
        if food_id is None:
            continue

        for nutrient_id, amount in zip(nutrients, row[4:]):
            if nutrient_id is not None and isinstance(amount, (int, float)):
                values.append(FoodNutrient(food_id=food_id, nutrient_id=nutrient_id, amount=amount))

        if len(values) >= 2000:
            FoodNutrient.objects.bulk_create(values)
            values = []

    if values:
        FoodNutrient.objects.bulk_create(values)


def import_ingredients():
    file = load_workbook(DATA_DIR / "FNDDS_Ingredients.xlsx", read_only=True, data_only=True)
    foods = dict(Food.objects.values_list("food_code", "id"))

    try:
        FoodIngredient.objects.all().delete()

        for row in file.active.iter_rows(min_row=3, values_only=True):
            if row[0] is None or row[5] is None or row[6] is None or row[7] is None:
                continue

            food_id = foods.get(int(row[0]))
            if food_id is None:
                continue

            ingredient, _ = Ingredient.objects.update_or_create(
                ingredient_code=int(row[5]),
                defaults={"name": row[6]},
            )

            FoodIngredient.objects.create(
                food_id=food_id,
                ingredient=ingredient,
                amount_g=row[7],
            )
    finally:
        file.close()


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **options):
        import_foods()

        file = load_workbook(DATA_DIR / "FNDDS_Nutrient_Values.xlsx", read_only=True, data_only=True)

        try:
            nutrients = import_nutrients(file.active)
            import_values(file.active, nutrients)
        finally:
            file.close()

        import_ingredients()
