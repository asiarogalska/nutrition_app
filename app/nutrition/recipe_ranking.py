import math
from operator import itemgetter
from foods.models import FoodIngredient, FoodNutrient, RecipeIngredient
from nutrition.preferences import calculate_recipe_preference
from nutrition.restrictions import check_restrictions
from nutrition.scoring import saw

ENERGY_CODE = "n4"
MEAL_TYPES = ("breakfast", "lunch", "dinner")

def get_recipe_data(recipes, criteria, preferences, restrictions):
    selected_meal_recipes = []
    recipe_ids = []
    for recipe in recipes:
        if recipe.meal_type in MEAL_TYPES:
            selected_meal_recipes.append(recipe)
            recipe_ids.append(recipe.id)

    data = {}
    for meal_type in MEAL_TYPES:
        data[meal_type] = []
    if not selected_meal_recipes:
        return data
    ingredients_by_recipe = {}
    foods_by_id = {}

    records = RecipeIngredient.objects.filter(
        recipe_id__in=recipe_ids
    ).select_related("food")
    for ingredient in records:
        ingredients_by_recipe.setdefault(ingredient.recipe_id, []).append(ingredient)
        foods_by_id[ingredient.food_id] = ingredient.food

    has_restrictions = bool(restrictions.get("allergies")) or "vegetarian" in restrictions.get("diets", [])
    if has_restrictions:
        ingredient_names = {}
        records = FoodIngredient.objects.filter(
            food_id__in=foods_by_id
        ).values_list("food_id", "ingredient__name")
        for food_id, name in records:
            ingredient_names.setdefault(food_id, []).append(name)

        allowed_foods = {}
        for food_id, food in foods_by_id.items():
            allowed_foods[food_id] = check_restrictions(
                food, restrictions, ingredient_names.get(food_id, [])
            )

    selected_recipes = []
    food_ids = set()
    for recipe in selected_meal_recipes:
        ingredients = ingredients_by_recipe.get(recipe.id, [])
        if not ingredients:
            continue

        if has_restrictions:
            allowed = True
            for item in ingredients:
                if not allowed_foods[item.food_id]:
                    allowed = False
                    break
            if not allowed:
                continue

        selected_recipes.append(recipe)
        for item in ingredients:
            food_ids.add(item.food_id)

    if not selected_recipes:
        return data

    nutrient_codes = {ENERGY_CODE}
    for codes in criteria.values():
        nutrient_codes.update(codes)

    food_values = {}
    records = FoodNutrient.objects.filter(
        food_id__in=food_ids, nutrient__code__in=nutrient_codes
    ).values_list("food_id", "nutrient__code", "amount")
    for food_id, code, amount in records:
        food_values.setdefault(food_id, {})[code] = float(amount)

    for recipe in selected_recipes:
        ingredients = ingredients_by_recipe[recipe.id]
        nutrients = {}
        for item in ingredients:
            for code in nutrient_codes:
                amount = food_values[item.food_id][code] * float(item.amount_g) / 100
                nutrients[code] = nutrients.get(code, 0.0) + amount

        energy = nutrients[ENERGY_CODE]
        nutrient_values = {}
        for biomarker, codes in criteria.items():
            nutrient_values[biomarker] = 0.0
            for code in codes:
                nutrient_values[biomarker] += nutrients[code]

        if not math.isfinite(energy) or energy < 0:
            continue
        valid_nutrients = True
        for value in nutrient_values.values():
            if not math.isfinite(value) or value < 0:
                valid_nutrients = False
                break
        if not valid_nutrients:
            continue

        preference_score = calculate_recipe_preference(ingredients, preferences)
        if not 0 <= preference_score <= 1:
            continue

        data[recipe.meal_type].append({
            "recipe": recipe,
            "energy_kcal": energy,
            "nutrient_values": nutrient_values,
            "preferences": preference_score,
        })

    return data

def prepare_recipe_scores(recipe_data, criteria, energy_targets):
    prepared_data = {}

    for meal_type in MEAL_TYPES:
        prepared_data[meal_type] = []
        target = energy_targets[meal_type]
        candidates = recipe_data[meal_type]
        maxima = {}

        for biomarker in criteria:
            maxima[biomarker] = 0.0
            for item in candidates:
                value = item["nutrient_values"][biomarker]
                if value > maxima[biomarker]:
                    maxima[biomarker] = value

        for item in candidates:
            normalized_nutrients = {}

            for biomarker in criteria:
                if maxima[biomarker] > 0:
                    normalized_nutrients[biomarker] = item["nutrient_values"][biomarker] / maxima[biomarker]
                else:
                    normalized_nutrients[biomarker] = 0.0

            nutrition_score = 0.0
            if criteria:
                nutrition_score = sum(normalized_nutrients.values()) / len(criteria)

            energy_score = 0.0
            if target > 0:
                energy_score = max(0.0, 1.0 - abs(item["energy_kcal"] - target) / target)

            prepared_item = item.copy()
            prepared_item["normalized_nutrients"] = normalized_nutrients
            prepared_item["criterion_values"] = {
                "nutrition": nutrition_score,
                "preferences": item["preferences"],
                "energy": energy_score,
            }

            prepared_data[meal_type].append(prepared_item)

    return prepared_data










def calculate_weights(criteria, preferences, nutrient_weight, preference_weight, energy_weight):
    weights = {
        "nutrition": nutrient_weight if criteria else 0.0,
        "preferences": preference_weight if preferences else 0.0,
        "energy": energy_weight,
    }

    for weight in weights.values():
        if not math.isfinite(float(weight)) or weight < 0:
            raise ValueError("Invalid SAW weights.")

    total = sum(weights.values())
    if total <= 0:
        raise ValueError("No active criteria.")

    for criteria_id in weights:
        weights[criteria_id] /= total
    return weights

def rank_recipes(
    recipes,
    activated_rules,
    preferred_categories,
    energy_targets,
    nutrient_weight,
    preference_weight,
    energy_weight,
    user_restrictions=None,
    prepared_data=None,
):
    preferences = preferred_categories or []
    restrictions = user_restrictions or {}
    activated_rules = list(activated_rules)

    criteria = {}
    for rule in activated_rules:
        criteria[rule["biomarker"]] = rule["nutrients"]

    weights = calculate_weights(
        criteria, preferences, nutrient_weight,
        preference_weight, energy_weight
    )

    if prepared_data is None:
        recipe_data = get_recipe_data(recipes, criteria, preferences, restrictions)
        prepared_data = prepare_recipe_scores(recipe_data, criteria, energy_targets)

    rankings = {}

    for meal_type in MEAL_TYPES:
        rankings[meal_type] = []

        for item in prepared_data[meal_type]:
            normalized = item["criterion_values"]

            contributions = {}
            for criteria_id, value in normalized.items():
                contributions[criteria_id] = value * weights[criteria_id]

            score = saw(normalized, weights)
            recipe = item["recipe"]

            recipe_result = {
                "recipe_id": recipe.id,
                "recipe_name": recipe.name,
                "meal_type": meal_type,
                "energy_kcal": item["energy_kcal"],
                "score": score,
                "criterion_values": normalized,
                "weights": weights.copy(),
                "contributions": contributions,
                "nutrient_values": item["nutrient_values"],
                "normalized_nutrients": item["normalized_nutrients"],
                "activated_rules": activated_rules,
            }

            rankings[meal_type].append(recipe_result)

        rankings[meal_type].sort(key=itemgetter("score"), reverse=True)

    return rankings