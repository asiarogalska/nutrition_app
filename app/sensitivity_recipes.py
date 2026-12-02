import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from foods.models import Recipe
from nutrition.rules import activate_rules
from nutrition.recipe_ranking import ( MEAL_TYPES, get_recipe_data, prepare_recipe_scores, rank_recipes)
from nutrition.mealplan_generator import ( SCENARIOS, ENERGY_SHARES, _pick_best_plan )


PROFILE = {"ferritin": 10, "vitamin_b12": 150}
PREFERENCES = ["Fruit"]
RESTRICTIONS = {"allergies": ["peanuts"]}
TDEE = 2000
LIMIT = 10

VARIANTS = {
    "Nutritional Priority": [
        (0.70, 0.15, 0.15),
        (0.90, 0.05, 0.05)
    ],
    "Balanced": [
        (0.30, 0.35, 0.35),
        (0.50, 0.25, 0.25)
    ],
    "Preference Priority": [
        (0.35, 0.40, 0.25),
        (0.25, 0.60, 0.15)
    ]
}


def calculate_results(weights):
    rankings = rank_recipes(
        recipes=recipes,
        activated_rules=rules,
        preferred_categories=PREFERENCES,
        energy_targets=targets,
        user_restrictions=RESTRICTIONS,
        nutrient_weight=weights[0],
        preference_weight=weights[1],
        energy_weight=weights[2],
        prepared_data=prepared_data
    )
    pools = [rankings[meal_type] for meal_type in MEAL_TYPES]
    return rankings, _pick_best_plan(pools, TDEE)


def compare_rankings(baseline, rankings):
    common = 0
    changes = []

    for meal_type in MEAL_TYPES:
        base_ids = [r["recipe_id"] for r in baseline[meal_type][:LIMIT]]
        current_ids = [r["recipe_id"] for r in rankings[meal_type][:LIMIT]]

        for identifier in base_ids:
            if identifier in current_ids:
                common += 1
                changes.append( abs(base_ids.index(identifier) - current_ids.index(identifier)))

    print("common recipes:", common)
    print("position change:", max(changes, default=None))


def compare_plans(baseline, plan):
    if plan is None:
        print("No meal plan")
        return

    meals, energy, _ = plan

    if baseline is not None:
        common = sum(
            1 for base_meal, meal in zip(baseline[0], meals)
            if base_meal["recipe_id"] == meal["recipe_id"]
        )
        print("common meals:", common)

    for criterion in ["nutrition", "preferences", "energy"]:
        average = sum(
            meal["criterion_values"][criterion] for meal in meals
        ) / len(meals)
        print(criterion, round(average, 4))

    print("Total energy:", round(energy, 2))


rules = activate_rules(PROFILE)
recipes = Recipe.objects.all()

criteria = {rule["biomarker"]: rule["nutrients"] for rule in rules}
targets = {meal_type: TDEE * share for meal_type, share in ENERGY_SHARES.items()}

recipe_data = get_recipe_data(recipes, criteria, PREFERENCES, RESTRICTIONS)
prepared_data = prepare_recipe_scores(recipe_data, criteria, targets)


for scenario in SCENARIOS:
    name = scenario["name"]
    base_weights = scenario["weights"]

    print("\nSCENARIO:", name)

    base_rankings, base_plan = calculate_results(base_weights)

    print("\nBase w:", base_weights)
    compare_rankings(base_rankings, base_rankings)
    compare_plans(base_plan, base_plan)

    for weights in VARIANTS[name]:
        print("\nw:", weights)
        rankings, plan = calculate_results(weights)
        compare_rankings(base_rankings, rankings)
        compare_plans(base_plan, plan)