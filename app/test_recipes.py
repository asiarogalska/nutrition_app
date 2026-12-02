import csv
import json
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from foods.models import Food, FoodIngredient
from nutrition.restrictions import RESTRICTION_KEYWORDS, check_restrictions

MEALS = ("breakfast", "lunch", "dinner")
RECIPE_STRUCTURE = {"id", "name", "meal_type", "preparation_time_min", "instructions", "ingredients"}
INGREDIENT_STRUCTURE = {"food_code", "food_name", "amount_g"}

def test_complete(recipes):
    errors = []

    for number, recipe in enumerate(recipes, 1):
        if type(recipe) is not dict:
            errors.append(number)
            continue

        recipe_id = recipe.get("id", number)

        if set(recipe) != RECIPE_STRUCTURE:
            errors.append(recipe_id)
            continue

        if recipe["id"] is None:
            errors.append(recipe_id)
            continue

        if not recipe["name"]:
            errors.append(recipe_id)
            continue

        if not recipe["meal_type"]:
            errors.append(recipe_id)
            continue

        if recipe["preparation_time_min"] is None:
            errors.append(recipe_id)
            continue

        if type(recipe["ingredients"]) is not list:
            errors.append(recipe_id)
            continue

        if not recipe["ingredients"]:
            errors.append(recipe_id)
            continue

        if type(recipe["instructions"]) is not list:
            errors.append(recipe_id)
            continue

        if not recipe["instructions"]:
            errors.append(recipe_id)
            continue

        for item in recipe["ingredients"]:
            if type(item) is not dict:
                errors.append(recipe_id)
                break

            if set(item) != INGREDIENT_STRUCTURE:
                errors.append(recipe_id)
                break

            if item["food_code"] is None:
                errors.append(recipe_id)
                break

            if not item["food_name"]:
                errors.append(recipe_id)
                break

            if item["amount_g"] is None:
                errors.append(recipe_id)
                break

    return errors

def test_count(recipes):
    errors = []
    counts = {"breakfast": 0, "lunch": 0, "dinner": 0}
    for recipe in recipes:
        meal = recipe["meal_type"]
        if meal in MEALS:
            counts[meal] += 1
        else:
            errors.append(recipe["id"])
    return counts, errors

def test_fndds(recipes, foods):
    errors = []
    ids = set()

    for recipe in recipes:
        recipe_id = recipe["id"]

        if recipe_id in ids:
            errors.append(recipe_id)
            continue

        ids.add(recipe_id)
        codes = set()

        for item in recipe["ingredients"]:
            code = item["food_code"]

            if code not in foods:
                errors.append(recipe_id)
                break

            if code in codes:
                errors.append(recipe_id)
                break

            if item["food_name"] != foods[code]:
                errors.append(recipe_id)
                break

            codes.add(code)

    return errors

def test_unique(recipes):
    errors = []
    names = set()
    combinations = set()

    for recipe in recipes:
        name = recipe["name"].strip().lower()
        codes = []

        for item in recipe["ingredients"]:
            codes.append(item["food_code"])

        combination = tuple(sorted(codes))

        if name in names or combination in combinations:
            errors.append(recipe["id"])

        names.add(name)
        combinations.add(combination)

    return errors

def test_realism(recipes):
    errors = []

    for recipe in recipes:
        invalid = not 1 <= recipe["preparation_time_min"] <= 180

        for item in recipe["ingredients"]:
            if not 0 < item["amount_g"] <= 1000:
                invalid = True

        for step in recipe["instructions"]:
            if not step:
                invalid = True

        if invalid:
            errors.append(recipe["id"])

    return errors

def test_restrictions(recipes):
    codes = set()

    for recipe in recipes:
        for item in recipe["ingredients"]:
            codes.add(item["food_code"])

    foods = {}
    food_ids = []

    for food in Food.objects.filter(food_code__in=codes):
        foods[food.food_code] = food
        food_ids.append(food.id)

    if len(foods) != len(codes):
        return {}, sorted(codes - set(foods))

    ingredient_names = {}

    records = FoodIngredient.objects.filter(
        food_id__in=food_ids
    ).values_list("food_id", "ingredient__name")

    for food_id, name in records:
        ingredient_names.setdefault(food_id, []).append(name)

    counts = {}
    errors = []

    for restriction in RESTRICTION_KEYWORDS:
        user_restrictions = {"allergies": [restriction], "diets": []}

        if restriction == "vegetarian":
            user_restrictions = {"allergies": [], "diets": ["vegetarian"]}

        allowed_codes = set()

        for code, food in foods.items():
            if check_restrictions(food, user_restrictions, ingredient_names.get(food.id, [])):
                allowed_codes.add(code)

        counts[restriction] = {"breakfast": 0, "lunch": 0, "dinner": 0}

        for recipe in recipes:
            allowed = True

            for item in recipe["ingredients"]:
                if item["food_code"] not in allowed_codes:
                    allowed = False
                    break

            if allowed:
                counts[restriction][recipe["meal_type"]] += 1

        for meal in MEALS:
            if counts[restriction][meal] == 0:
                errors.append((restriction, meal))

    return counts, errors

def test_energy_statistics(recipes, energy):
    energy_by_meal = {"breakfast": [], "lunch": [], "dinner": []}

    for recipe in recipes:
        total = 0
        for item in recipe["ingredients"]:
            total += energy[item["food_code"]] * item["amount_g"] / 100

        energy_by_meal[recipe["meal_type"]].append(total)

    for meal, values in energy_by_meal.items():
        if values:
            print(meal)
            print("Minimum:", round(min(values)), "kcal")
            print("Average:", round(sum(values) / len(values)), "kcal")
            print("Maximum:", round(max(values)), "kcal")

foods = {}
energy = {}

with open("../data/recipe_foods.csv", encoding="utf-8") as file:
    for row in csv.DictReader(file):
        code = int(row["food_code"])
        foods[code] = row["name"]
        energy[code] = float(row["amount"])

with open("../data/recipes.json", encoding="utf-8") as file:
    recipes = json.load(file)

errors = test_complete(recipes)
print("T1:", errors)

if not errors:
    counts, count_errors = test_count(recipes)
    print("T2:", counts, count_errors)
    print("T3:", test_fndds(recipes, foods))
    print("T4:", test_unique(recipes))
    print("T5:", test_realism(recipes))
    test_energy_statistics(recipes, energy)

restriction_counts, restriction_errors = test_restrictions(recipes)
print("T6:", restriction_errors)
for restriction, counts in restriction_counts.items():
    print(restriction, counts)
