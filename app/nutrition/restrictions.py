import re
from foods.models import FoodIngredient

RESTRICTION_KEYWORDS = {
    "fish": [
        "fish", "salmon", "tuna", "cod", "trout", "herring",
        "sardine", "anchovy", "mackerel", "tilapia", "pollock",
        "haddock", "halibut", "surimi"
    ],
    "peanuts": [
        "peanut", "groundnut"
    ],
    "tree_nuts": [
        "almond", "walnut", "hazelnut", "cashew", "pistachio",
        "pecan", "brazil nut", "macadamia", "mixed nuts",
        "pine nut", "chestnut", "nuts, NFS"
    ],
    "eggs": [
        "egg", "albumen", "egg yolk", "egg white", "egg powder"
    ],
    "crustaceans": [
        "shrimp", "prawn", "crab", "lobster", "crayfish", "crawfish"
    ],
    "vegetarian": [
        "meat", "beef", "pork", "chicken", "turkey", "lamb",
        "veal", "duck", "bacon", "ham", "sausage", "gelatin",
        "lard", "oyster", "mussel", "clam", "scallop", "squid",
        "octopus", "bison", "ostrich", "dove", "squab",
        "quail, cooked", "pheasant", "frog legs", "turtle",
        "abalone", "escargot", "snail"
    ]
}

RESTRICTION_KEYWORDS["vegetarian"] += RESTRICTION_KEYWORDS["fish"]
RESTRICTION_KEYWORDS["vegetarian"] += RESTRICTION_KEYWORDS["crustaceans"]

def matches_keyword(name, keyword):
    return re.search(rf"\b{re.escape(keyword)}s?\b", name, re.IGNORECASE) is not None

def check_restrictions(food, user_restrictions, ingredient_names=None):
    restrictions = user_restrictions.get("allergies", []) + user_restrictions.get("diets", [])

    if not restrictions:
        return True

    if ingredient_names is None:
        ingredient_names = FoodIngredient.objects.filter(
            food_id=food.id
        ).values_list("ingredient__name", flat=True)

    names = [food.name]
    names.extend(ingredient_names)

    for restriction in restrictions:
        for keyword in RESTRICTION_KEYWORDS.get(restriction, []):
            for name in names:
                if matches_keyword(name, keyword):
                    return False

    return True