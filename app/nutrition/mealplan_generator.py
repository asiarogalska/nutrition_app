from itertools import product
from foods.models import Recipe
from nutrition.recipe_ranking import MEAL_TYPES, get_recipe_data, prepare_recipe_scores, rank_recipes
from nutrition.explanations import explain_mealplan, explain_recipe

ENERGY_SHARES = {"breakfast": 0.35, "lunch": 0.40, "dinner": 0.25}
ENERGY_TOLERANCE = 0.20

SCENARIOS = (
    {"name": "Nutritional Priority", "weights": (0.8, 0.1, 0.1)},
    {"name": "Balanced", "weights": (0.4, 0.3, 0.3)},
    {"name": "Preference Priority", "weights": (0.3, 0.5, 0.2)},
)

def _pick_best_plan(pools, tdee):
    best_combination = None
    best_score = None
    best_energy = 0.0

    breakfasts, lunches, dinners = pools

    for combination in product(breakfasts, lunches, dinners):
        total_energy = 0.0

        for meal in combination:
            total_energy += meal["energy_kcal"]

        if abs(total_energy - tdee) / tdee > ENERGY_TOLERANCE:
            continue

        score = 0.0
        for meal in combination:
            score += meal["score"]
        score /= len(combination)

        if best_score is None or score > best_score:
            best_combination = combination
            best_score = score
            best_energy = total_energy

    if best_combination is None:
        return None

    return best_combination, best_energy, best_score

def _build_plan_document(scenario, combination, total_energy, score, tdee):
    meals = {}
    recipe_ids = []

    for meal_type, meal in zip(MEAL_TYPES, combination):
        meals[meal_type] = meal
        recipe_ids.append(meal["recipe_id"])

    return {
        "name": scenario["name"],
        "scenario_weights": combination[0]["weights"].copy(),
        "meals": meals,
        "total_energy_kcal": total_energy,
        "energy_difference_percent": 100 * (total_energy - tdee) / tdee,
        "average_saw_score": score,
        "recipe_ids": tuple(recipe_ids),
    }


def _add_recipe_details(mealplans):
    selected_ids = set()

    for plan in mealplans:
        for meal in plan["meals"].values():
            selected_ids.add(meal["recipe_id"])

    if not selected_ids:
        return

    recipes = Recipe.objects.filter(id__in=selected_ids).prefetch_related(
        "recipeingredient_set__food"
    )

    recipe_details = {}

    for recipe in recipes:
        ingredients = []

        for item in recipe.recipeingredient_set.all():
            ingredients.append({
                "name": item.food.name,
                "quantity": item.amount_g,
                "unit": "g",
            })

        instructions = recipe.instructions or ""

        if isinstance(instructions, list):
            steps = []

            for index, step in enumerate(instructions, start=1):
                steps.append(f"{index}. {step}")

            instructions = "\n".join(steps)

        recipe_details[recipe.id] = {
            "ingredients": ingredients,
            "instructions": instructions,
        }

    for plan in mealplans:
        for meal in plan["meals"].values():
            details = recipe_details.get(meal["recipe_id"])

            if details is not None:
                meal["ingredients"] = details["ingredients"]
                meal["instructions"] = details["instructions"]
            else:
                meal["ingredients"] = []
                meal["instructions"] = ""


def generate_daily_mealplans(
    activated_rules,
    preferred_categories,
    tdee,
    user_restrictions=None,
):
    tdee = float(tdee)

    activated_rules = list(activated_rules)
    preferences = preferred_categories or []

    criteria = {}

    for rule in activated_rules:
        criteria[rule["biomarker"]] = rule["nutrients"]

    energy_targets = {}

    for meal_type, share in ENERGY_SHARES.items():
        energy_targets[meal_type] = tdee * share

    recipes = Recipe.objects.all()

    recipe_data = get_recipe_data(
    recipes, criteria, preferences, user_restrictions or {}
    )

    prepared_data = prepare_recipe_scores(
        recipe_data, criteria, energy_targets
    )

    mealplans = []

    for scenario in SCENARIOS:
        nutrition_weight, preference_weight, energy_weight = scenario["weights"]

        rankings = rank_recipes(
            recipes=recipes,
            activated_rules=activated_rules,
            preferred_categories=preferences,
            energy_targets=energy_targets,
            user_restrictions=user_restrictions,
            nutrient_weight=nutrition_weight,
            preference_weight=preference_weight,
            energy_weight=energy_weight,
            prepared_data=prepared_data,
        )

        pools = []

        for meal_type in MEAL_TYPES:
            pools.append(rankings[meal_type])

        if not pools[0] or not pools[1] or not pools[2]:
            continue

        selected = _pick_best_plan(pools, tdee)

        if selected is None:
            continue

        combination, total_energy, score = selected

        plan = _build_plan_document(
            scenario, combination, total_energy, score, tdee
        )

        for meal in plan["meals"].values():
            meal["explanation"] = explain_recipe(meal)

        plan["explanation"] = explain_mealplan(plan, tdee)
        mealplans.append(plan)

    _add_recipe_details(mealplans)

    return mealplans
