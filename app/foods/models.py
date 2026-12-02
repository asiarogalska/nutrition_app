from django.db import models

class Food(models.Model):
    food_code = models.IntegerField(unique=True)
    name = models.CharField(max_length=500)
    category_code = models.IntegerField(null=True, blank=True)
    category_name = models.CharField(max_length=255, null=True, blank=True)

class Ingredient(models.Model):
    ingredient_code = models.IntegerField(unique=True)
    name = models.CharField(max_length=500)

class FoodIngredient(models.Model):
    food = models.ForeignKey(Food, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    amount_g = models.FloatField()

class Nutrient(models.Model):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    unit = models.CharField(max_length=20)


class FoodNutrient(models.Model):
    food = models.ForeignKey(Food, on_delete=models.CASCADE)
    nutrient = models.ForeignKey(Nutrient, on_delete=models.CASCADE)
    amount = models.FloatField()
    
class Recipe(models.Model):
    name = models.CharField(max_length=255)
    meal_type = models.CharField(max_length=30)
    preparation_time_min = models.PositiveIntegerField()
    instructions = models.JSONField(default=list)

class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    food = models.ForeignKey(Food, on_delete=models.CASCADE)
    amount_g = models.FloatField()

