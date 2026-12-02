import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from nutrition.rules import activate_rules
from nutrition.food_ranking import rank_foods
from nutrition.scoring import saw


PROFILES = {
    "U1": {"ferritin": 10},
    "U2": {"ferritin": 10, "vitamin_b12": 150}
}

PREFERENCES = ["Fruit"]
RESTRICTIONS = {"allergies": ["peanuts"]}
WEIGHTS = [0.70, 0.75, 0.80, 0.85, 0.90]
BASE_WEIGHT = 0.80
LIMIT = 20


def prepare_weights(profile, nutrition_weight):
    weights = {}

    for biomarker in profile:
        weights[biomarker] = nutrition_weight / len(profile)

    weights["preference"] = 1 - nutrition_weight
    return weights


def get_ranking(foods, weights):
    scored_foods = []

    for food in foods:
        score = saw(food["normalized_values"], weights)
        scored_foods.append((-score, food["food_id"], food))

    scored_foods.sort()

    return [item[2] for item in scored_foods[:LIMIT]]


def calculate_average_nutrition_score(ranking):
    scores = []

    for food in ranking:
        nutrients = [
            value
            for key, value in food["normalized_values"].items()
            if key != "preference"
        ]

        scores.append(sum(nutrients) / len(nutrients))

    return sum(scores) / len(scores)


def analyze(profile):
    rules = activate_rules(profile)
    foods = rank_foods(rules, PREFERENCES, RESTRICTIONS)

    base_weights = prepare_weights(profile, BASE_WEIGHT)
    baseline = get_ranking(foods, base_weights)
    base_ids = [food["food_id"] for food in baseline]

    print("number of products:", len(foods))

    for w in WEIGHTS:
        weights = prepare_weights(profile, w)
        ranking = get_ranking(foods, weights)
        current_ids = [food["food_id"] for food in ranking]

        common = set(base_ids) & set(current_ids)

        changes = [ abs(base_ids.index(i) - current_ids.index(i)) for i in common]

        average_score = calculate_average_nutrition_score(ranking)

        preferred_count = sum(food["normalized_values"]["preference"] for food in ranking)

        print(f"\nw: {w:.2f} / {1-w:.2f}")
        print("common products:", len(common))
        print("position change:", max(changes, default=None))
        print("first product the same:", base_ids[:1] == current_ids[:1])
        print("average nutritional score:", round(average_score, 4))
        print("preferred products:", int(preferred_count))

    difference = max(abs(saw(food["normalized_values"], base_weights)- food["score"]) for food in foods)
    print("\nscore difference:", difference)


for name, profile in PROFILES.items():
    print("\nPROFILE:", name)
    analyze(profile)