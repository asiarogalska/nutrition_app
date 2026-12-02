import io
from django.http import FileResponse
from reportlab.pdfgen import canvas
from textwrap import wrap
from django.shortcuts import render
from nutrition.forms import NutritionForm
from nutrition.energy import tdee, bmi
from nutrition.rules import activate_rules
from nutrition.food_ranking import rank_foods
from nutrition.mealplan_generator import generate_daily_mealplans

def user_form(request):
    data = request.POST if request.method == "POST" else None
    form = NutritionForm(data)

    if request.method == "POST" and form.is_valid():
        user_data = form.cleaned_data

        preferences = user_data["preferred_categories"]
        restrictions = {
            "allergies": user_data["allergies"],
            "diets": user_data["diets"],
        }

        daily_energy = tdee(user_data)
        user_bmi = bmi(user_data)
        rules = activate_rules(user_data)
        foods = rank_foods(rules, preferences, restrictions)

        mealplans = generate_daily_mealplans(
            activated_rules=rules,
            preferred_categories=preferences,
            tdee=daily_energy,
            user_restrictions=restrictions,
        )

        return render(
            request,
            "results.html",
            {
                "tdee": daily_energy,
                "bmi": user_bmi,
                "mealplans": mealplans,
                "food_rankings": foods,
            },
        )

    return render(request, "form.html", {"form": form})

def download_mealplan(request):
    content = request.POST.get("content", "")

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    y = 790

    for line in content.splitlines():
        for text in wrap(line, width=60) or [""]:
            if y < 50:
                p.showPage()
                y = 790

            p.drawString(50, y, text)
            y -= 16

    p.showPage()
    p.save()

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename="meal_plan.pdf")
