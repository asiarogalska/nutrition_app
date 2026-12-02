from django import forms
from django.core.exceptions import ValidationError

ALLERGY_CHOICES = [
    ("fish", "Fish"),
    ("peanuts", "Peanuts"),
    ("tree_nuts", "Tree nuts"),
    ("eggs", "Eggs"),
    ("crustaceans", "Crustaceans"),
]

DIET_CHOICES = [
    ("vegetarian", "Vegetarian"),
]

CATEGORY_CHOICES = [
    ("Milk and Dairy", "Milk and Dairy"),
    ("Protein Foods", "Protein Foods"),
    ("Grains", "Grains"),
    ("Snacks and Sweets", "Snacks and Sweets"),
    ("Fruit", "Fruit"),
    ("Vegetables", "Vegetables"),
    ("Beverages", "Beverages"),
    ("Water", "Water"),
    ("Fats and Oils", "Fats and Oils"),
    ("Condiments and Sauces", "Condiments and Sauces"),
    ("Sugars", "Sugars"),
]

def validate_positive(value):
    if value <= 0:
        raise ValidationError("Value must be greater than zero.")


bootstrap_widget = forms.NumberInput(attrs={"class": "form-control", "step": "any"})


class NutritionForm(forms.Form):

    age = forms.IntegerField(
        min_value=18, max_value=100, label="Age",
        widget=forms.NumberInput(attrs={"class": "form-control"})
    )

    sex = forms.ChoiceField(
        choices=[("F", "Female"), ("M", "Male")], label="Sex",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    weight_kg = forms.FloatField(
        min_value=30, max_value=300, label="Weight (kg)", widget=bootstrap_widget
    )

    height_cm = forms.FloatField(
        min_value=120, max_value=250, label="Height (cm)", widget=bootstrap_widget
    )

    activity_level = forms.TypedChoiceField(
        choices=[
            (1.4, "Sedentary lifestyle"),
            (1.6, "Moderately active"),
            (1.8, "Active"),
            (2.0, "Very active"),
        ],
        coerce=float, label="Physical activity level",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    ferritin = forms.FloatField(
        required=False, max_value=1000, validators=[validate_positive],
        label="Ferritin (ng/mL)", widget=bootstrap_widget
    )

    vitamin_d = forms.FloatField(
        required=False, max_value=150, validators=[validate_positive],
        label="Vitamin D - 25(OH)D (ng/mL)", widget=bootstrap_widget
    )

    vitamin_b12 = forms.FloatField(
        required=False, max_value=800, validators=[validate_positive],
        label="Vitamin B12 (pg/mL)", widget=bootstrap_widget
    )

    folate = forms.FloatField(
        required=False, max_value=20, validators=[validate_positive],
        label="Folate (ng/mL)", widget=bootstrap_widget
    )

    ldl = forms.FloatField(
        required=False, max_value=500, validators=[validate_positive],
        label="LDL cholesterol (mg/dL)", widget=bootstrap_widget
    )

    triglycerides = forms.FloatField(
        required=False, max_value=1000, validators=[validate_positive],
        label="Triglycerides (mg/dL)", widget=bootstrap_widget
    )

    hba1c = forms.FloatField(
        required=False, max_value=20, validators=[validate_positive],
        label="HbA1c (%)", widget=bootstrap_widget
    )

    allergies = forms.MultipleChoiceField(
        choices=ALLERGY_CHOICES, required=False, label="Allergies",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"})
    )

    diets = forms.MultipleChoiceField(
        choices=DIET_CHOICES, required=False, label="Dietary restrictions",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"})
    )

    preferred_categories = forms.MultipleChoiceField(
        choices=CATEGORY_CHOICES, required=False, label="Preferred food categories",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"})
    )

    def clean(self):
        cleaned_data = super().clean()
        biomarkers = ["ferritin", "vitamin_d", "vitamin_b12", "folate", "ldl", "triglycerides", "hba1c" ]

        if not any(cleaned_data.get(name) is not None for name in biomarkers):
            raise ValidationError("At least one laboratory result is required.")

        return cleaned_data
