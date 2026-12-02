from django.test import TestCase
from django.urls import reverse
from foods.models import Food, FoodIngredient, FoodNutrient, Ingredient, Nutrient, Recipe, RecipeIngredient
from nutrition.energy import ree, tdee, bmi
from nutrition.forms import NutritionForm
from nutrition.rules import activate_rules
from nutrition.preferences import calculate_preference, calculate_recipe_preference
from nutrition.scoring import normalize_values, saw
from nutrition.food_ranking import get_food_data, rank_foods
from nutrition.recipe_ranking import get_recipe_data, rank_recipes
from nutrition.mealplan_generator import generate_daily_mealplans

class NutritionTests(TestCase):
    def setUp(self):
        self.profile = {"age": 30, "sex": "F", "weight_kg": 65, "height_cm": 165, "activity_level": 1.6, "ferritin": 30}
        self.profile2 = {"age": 30, "sex": "F", "weight_kg": 53, "height_cm": 165, "activity_level": 1.6, "ferritin": 10, "preferred_categories": ["Fruit"], "allergies": ["peanuts"]}
        self.fruit = Food.objects.create(food_code=1, name="Banana", category_code=6302)
        self.grain = Food.objects.create(food_code=2, name="Oats", category_code=4202)
        self.cereal = Food.objects.create(food_code=3, name="Cereal", category_code=4202)
        peanut = Ingredient.objects.create(ingredient_code=1, name="Peanut flour")
        FoodIngredient.objects.create(food=self.cereal, ingredient=peanut, amount_g=10)
        energy = Nutrient.objects.create(code="n4", name="Energy", unit="kcal")
        iron = Nutrient.objects.create(code="n40", name="Iron", unit="mg")
        for food, kcal, mg in [(self.fruit, 100, 1), (self.grain, 200, 4), (self.cereal, 400, 1.5)]:
            FoodNutrient.objects.create(food=food, nutrient=energy, amount=kcal)
            FoodNutrient.objects.create(food=food, nutrient=iron, amount=mg)

        self.breakfast1 = Recipe.objects.create(name="Fruit oats", meal_type="breakfast", preparation_time_min=10)
        RecipeIngredient.objects.create(recipe=self.breakfast1, food=self.fruit, amount_g=100)
        RecipeIngredient.objects.create(recipe=self.breakfast1, food=self.grain, amount_g=200)
        self.breakfast2 = Recipe.objects.create(name="Oats", meal_type="breakfast", preparation_time_min=10)
        RecipeIngredient.objects.create(recipe=self.breakfast2, food=self.grain, amount_g=250)
        self.breakfast3 = Recipe.objects.create(name="Cereal bowl", meal_type="breakfast", preparation_time_min=5)
        RecipeIngredient.objects.create(recipe=self.breakfast3, food=self.cereal, amount_g=125)
        lunch = Recipe.objects.create(name="Lunch", meal_type="lunch", preparation_time_min=10)
        RecipeIngredient.objects.create(recipe=lunch, food=self.grain, amount_g=400)
        dinner = Recipe.objects.create(name="Dinner", meal_type="dinner", preparation_time_min=5)
        RecipeIngredient.objects.create(recipe=dinner, food=self.fruit, amount_g=500)

    def test_form(self):
        self.assertTrue(NutritionForm(self.profile).is_valid())
        self.assertFalse(NutritionForm({}).is_valid())

        invalid_data = self.profile.copy()
        invalid_data["age"] = 17
        form = NutritionForm(invalid_data)
        self.assertFalse(form.is_valid())
        self.assertIn("age", form.errors)

        invalid_data2 = self.profile.copy()
        del invalid_data2["ferritin"]
        self.assertFalse(NutritionForm(invalid_data2).is_valid())

        print("\nForm: OK")

    def test_energy(self):
        ree_result = ree(30, "F", 65, 165)
        tdee_result = tdee(self.profile)
        bmi_result = bmi(self.profile)
        self.assertAlmostEqual(ree_result, 1370.25)
        self.assertEqual(tdee_result, 2192)
        self.assertAlmostEqual(bmi_result, 23.88, places=2)
        print("\nEnergy: REE", round(ree_result, 2), "TDEE", tdee_result, "BMI", round(bmi_result, 2))

    def test_rules(self):
        normal_results = {
            "ferritin": 30, "vitamin_d": 30, "vitamin_b12": 400,
            "folate": 5, "ldl": 90, "triglycerides": 100, "hba1c": 5.2,
        }
        self.assertEqual(activate_rules(normal_results), [])
        data = {"ferritin": 10, "vitamin_d": 10, "vitamin_b12": 100,
                "folate": 2, "ldl": 130, "triglycerides": 200, "hba1c": 6}
        expected = {"ferritin": ["n40"], "vitamin_d": ["n33"], "vitamin_b12": ["n30"],
                    "folate": ["n27"], "ldl": ["n61"], "triglycerides": ["n65", "n67"], "hba1c": ["n8"]}
        result = {}
        for rule in activate_rules(data):
            result[rule["biomarker"]] = rule["nutrients"]
        self.assertEqual(result, expected)
        print("\nRules: active", len(result))

    def test_saw(self):
        normalized = normalize_values([2, 4, 8])
        normalized2 = normalize_values([2000, 4000, 8000])

        self.assertEqual(normalized, normalized2)
        self.assertEqual(normalized, [0.25, 0.5, 1])
        self.assertEqual(normalize_values([0, 0]), [0, 0])

        score = saw({"k1": 0.5, "k2": 1}, {"k1": 0.8, "k2": 0.2})
        self.assertAlmostEqual(score, 0.6)
        print("\nSAW:", round(score, 4))

    def test_filtering(self):
        restrictions = {"allergies": ["peanuts"]}
        foods, _ = get_food_data({}, restrictions)
        self.assertCountEqual(foods, [self.fruit, self.grain])

        data = get_recipe_data(Recipe.objects.all(), {}, [], restrictions)
        breakfasts = [item["recipe"] for item in data["breakfast"]]

        self.assertCountEqual(breakfasts, [self.breakfast1, self.breakfast2])

    def test_preferences(self):
        self.assertEqual(calculate_preference(self.fruit, ["Fruit"]), 1)
        self.assertEqual(calculate_preference(self.grain, ["Fruit"]), 0)
        ingredients = self.breakfast1.recipeingredient_set.all()
        preference = calculate_recipe_preference(ingredients, ["Fruit"])
        self.assertAlmostEqual(preference, 1 / 3)
        print("\nPreferences:", round(preference, 4))

    def test_food_ranking(self):
        rules = activate_rules({"ferritin": 10})
        ranking = rank_foods(rules, ["Fruit"], {"allergies": ["peanuts"]})

        self.assertEqual(len(ranking), 2)
        self.assertEqual(ranking[0]["food_id"], self.grain.id)
        self.assertEqual(ranking[1]["food_id"], self.fruit.id)
        self.assertAlmostEqual(ranking[0]["score"], 0.8)
        self.assertAlmostEqual(ranking[1]["score"], 0.4)
        self.assertEqual(rank_foods([], []), [])
        ranking2 = rank_foods([], ["Fruit"], {})
        self.assertEqual(len(ranking2), 1)
        self.assertEqual(ranking2[0]["food_id"], self.fruit.id)
        self.assertAlmostEqual(ranking2[0]["score"], 1)

        print("\nFood ranking:", round(ranking[0]["score"], 4),
            round(ranking[1]["score"], 4))
        print("\nFood ranking 2:", ranking2[0]["food_name"],
            round(ranking2[0]["score"], 4))

    def test_food_ranking_set_change(self):
        b12 = Nutrient.objects.create(code="n30", name="Vitamin B12", unit="ug")

        for food, amount in [(self.fruit, 4), (self.grain, 0), (self.cereal, 8)]:
            FoodNutrient.objects.create(food=food, nutrient=b12, amount=amount)

        rules = activate_rules({"ferritin": 10, "vitamin_b12": 150})

        before = rank_foods(rules, [], {})
        after = rank_foods(rules, [], {"allergies": ["peanuts"]})


        self.assertEqual(
            [item["food_id"] for item in before],
            [self.cereal.id, self.grain.id, self.fruit.id]
        )
        self.assertEqual(
            [item["food_id"] for item in after],
            [self.fruit.id, self.grain.id]
        )

        print("\nBefore:", [item["score"] for item in before])
        print("\nAfter:", [item["score"] for item in after])

    def test_recipe_ranking(self):
        rules = activate_rules(self.profile2)
        daily_energy = tdee(self.profile2)

        energy_targets = {"breakfast": daily_energy * 0.35, "lunch": daily_energy * 0.40, "dinner": daily_energy * 0.25}

        ranking = rank_recipes(
            recipes=Recipe.objects.all(),
            activated_rules=rules,
            preferred_categories=self.profile2["preferred_categories"],
            energy_targets=energy_targets,
            nutrient_weight=0.8,
            preference_weight=0.1,
            energy_weight=0.1,
            user_restrictions={"allergies": self.profile2["allergies"]},
        )["breakfast"]

        self.assertEqual(daily_energy, 2000)
        self.assertEqual(len(ranking), 2)
        self.assertEqual(ranking[0]["recipe_id"], self.breakfast2.id)
        self.assertEqual(ranking[1]["recipe_id"], self.breakfast1.id)
        self.assertAlmostEqual(ranking[1]["energy_kcal"], 500)
        self.assertAlmostEqual(ranking[1]["nutrient_values"]["ferritin"], 9)
        self.assertAlmostEqual(ranking[0]["score"], 0.8714, places=4)
        self.assertAlmostEqual(ranking[1]["score"], 0.8248, places=4)

        print("\nRecipe ranking:", round(ranking[0]["score"], 4), round(ranking[1]["score"], 4))

    def test_mealplans(self):
        rules = activate_rules(self.profile2)
        daily_energy = tdee(self.profile2)
        preferences = self.profile2["preferred_categories"]
        restrictions = {"allergies": self.profile2["allergies"]}

        plans = generate_daily_mealplans(
            rules, preferences, daily_energy, restrictions
        )
        plans2 = generate_daily_mealplans(
            rules, preferences, 4000, restrictions
        )
        self.assertEqual(plans2, [])
        expected = {
            "Nutritional Priority": (self.breakfast2.id, 0.9238),
            "Balanced": (self.breakfast1.id, 0.7914),
            "Preference Priority": (self.breakfast1.id, 0.6932),
        }

        self.assertCountEqual(
            [plan["name"] for plan in plans], list(expected)
        )

        for plan in plans:
            expected_id, expected_score = expected[plan["name"]]

            self.assertEqual(set(plan["meals"]), {"breakfast", "lunch", "dinner"})
            self.assertIn(expected_id, plan["recipe_ids"])
            self.assertNotIn(self.breakfast3.id, plan["recipe_ids"])
            self.assertAlmostEqual(plan["total_energy_kcal"], 1800)
            self.assertAlmostEqual(plan["energy_difference_percent"], -10)
            self.assertAlmostEqual(plan["average_saw_score"], expected_score, places=4)
            self.assertAlmostEqual(sum(plan["scenario_weights"].values()), 1)

        self.assertEqual(
            generate_daily_mealplans(rules, preferences, 4000, restrictions), []
        )
    def test_integration(self):
        response = self.client.post("/", self.profile2)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "results.html")
        self.assertEqual(response.context["tdee"], 2000)
        self.assertEqual(len(response.context["food_rankings"]), 2)

        plans = response.context["mealplans"]
        self.assertEqual(len(plans), 3)

        plan = plans[0]
        content = plan["name"]
        for meal in plan["meals"].values():
            content += "\n" + meal["recipe_name"]

        pdf = self.client.post(reverse("download_mealplan"), {"content": content})
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")

        with open("test_mealplan.pdf", "wb") as file:
            file.write(b"".join(pdf.streaming_content))