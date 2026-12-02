def get_food_group(category_code):
    if category_code is None:
        return None

    code = category_code

    if 1000 <= code < 2000:
        return "Milk and Dairy"
    if 2000 <= code < 3000:
        return "Protein Foods"
    if 3000 <= code < 4000:
        return None #Mixed Dishes 
    if 4000 <= code < 5000:
        return "Grains"
    if 5000 <= code < 6000:
        return "Snacks and Sweets"
    if 6000 <= code < 6400:
        return "Fruit"
    if 6400 <= code < 7000:
        return "Vegetables"
    if 7000 <= code < 7700:
        return "Beverages"
    if 7700 <= code < 8000:
        return "Water"
    if 8000 <= code < 8400:
        return "Fats and Oils"
    if 8400 <= code < 8800:
        return "Condiments and Sauces"
    if 8800 <= code < 9000:
        return "Sugars"

    return None

def calculate_preference(food, preferred_categories):
    group = get_food_group(food.category_code)

    if group in (preferred_categories or []):
        return 1
    return 0

def calculate_recipe_preference(recipe_ingredients, preferred_categories):
    if not preferred_categories:
        return 0.0

    total_amount = 0.0
    preferred_amount = 0.0

    for item in recipe_ingredients:
        amount = float(item.amount_g)
        group = get_food_group(item.food.category_code)

        total_amount += amount
        if group in preferred_categories:
            preferred_amount += amount

    if total_amount == 0:
        return 0.0
    return preferred_amount / total_amount
