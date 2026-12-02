from foods.models import Food, FoodIngredient, FoodNutrient
from nutrition.scoring import normalize_values, saw
from nutrition.preferences import calculate_preference
from nutrition.restrictions import check_restrictions
from nutrition.explanations import explain_food

def get_food_data(criteria, restrictions):
    foods = list(Food.objects.all())

    if restrictions.get("allergies") or restrictions.get("diets"):
        ingredient_names = {}

        records = FoodIngredient.objects.values_list("food_id", "ingredient__name")
        for food_id, name in records:
            if food_id not in ingredient_names:
                ingredient_names[food_id] = []
            ingredient_names[food_id].append(name)

        foods = [
            food for food in foods
            if check_restrictions(food, restrictions, ingredient_names.get(food.id, []))
        ]

    if not foods:
        return [], {}
    #Energy(kcal/100g) & nutrient values
    nutrient_codes = {"n4"}
    for codes in criteria.values():
        nutrient_codes.update(codes)

    food_ids = [food.id for food in foods]
    nutrient_records = FoodNutrient.objects.filter(
        food_id__in=food_ids, nutrient__code__in=nutrient_codes
    ).values_list("food_id", "nutrient__code", "amount")

    food_values = {}
    for food_id, code, amount in nutrient_records:
        if food_id not in food_values:
            food_values[food_id] = {}
        food_values[food_id][code] = amount

    return foods, food_values


#0,8/k or 1/k
def calculate_weights(criteria, preferences):
    weights = {}

    if criteria:
        nutrition_weight = 0.8 if preferences else 1.0
        for biomarker in criteria:
            weights[biomarker] = nutrition_weight / len(criteria)

    if preferences:
        weights["preference"] = 0.2 if criteria else 1.0

    return weights


def rank_foods(activated_rules, preferred_categories=None, user_restrictions=None):
    preferences = preferred_categories or []
    restrictions = user_restrictions or {}
    criteria = {rule["biomarker"]: rule["nutrients"] for rule in activated_rules}

    if not criteria and not preferences:
        return []

    foods, food_values = get_food_data(criteria, restrictions)
    if not foods:
        return []

    criterion_values = {}
    for food in foods:
        criterion_values[food.id] = {}
        for biomarker, codes in criteria.items():
            criterion_values[food.id][biomarker] = sum(food_values[food.id][code] for code in codes)

    normalized = {}
    for biomarker in criteria:
        values = [criterion_values[food.id][biomarker] for food in foods]
        normalized[biomarker] = normalize_values(values)

    weights = calculate_weights(criteria, preferences)
    ranking = []

    for index, food in enumerate(foods):
        normalized_values = {biomarker: normalized[biomarker][index] for biomarker in criteria}

        if preferences:
            normalized_values["preference"] = calculate_preference(food, preferences)

        score = saw(normalized_values, weights)
        if score <= 0:
            continue
        
        contributions = {
            criterion: value * weights[criterion]
            for criterion, value in normalized_values.items()
        }

        food_result = {
            "food_id": food.id,
            "food_name": food.name,
            "score": score,
            "nutrient_values": criterion_values[food.id],
            "normalized_values": normalized_values,
            "weights": weights.copy(),
            "contributions": contributions,
            "activated_rules": activated_rules,
            "energy_kcal_100g": food_values[food.id]["n4"],
        }

        food_result["explanation"] = explain_food(food_result)
        ranking.append(food_result)

    return sorted(ranking, key=lambda food: food["score"], reverse=True)
