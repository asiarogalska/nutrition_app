BIOMARKERS = {
    "ferritin": {
        "name": "Ferritin", "unit": "ng/mL",
        "nutrient": "Iron", "nutrient_unit": "mg"
    },
    "vitamin_d": {
        "name": "25(OH)D", "unit": "ng/mL",
        "nutrient": "Vitamin D", "nutrient_unit": "µg"
    },
    "vitamin_b12": {
        "name": "Vitamin B12", "unit": "pg/mL",
        "nutrient": "Vitamin B12", "nutrient_unit": "µg"
    },
    "folate": {
        "name": "Folate", "unit": "ng/mL",
        "nutrient": "Folate (DFE)", "nutrient_unit": "µg DFE"
    },
    "ldl": {
        "name": "LDL cholesterol", "unit": "mg/dL",
        "nutrient": "Linoleic acid (LA)", "nutrient_unit": "g"
    },
    "triglycerides": {
        "name": "Triglycerides", "unit": "mg/dL",
        "nutrient": "EPA + DHA", "nutrient_unit": "g"
    },
    "hba1c": {
        "name": "HbA1c", "unit": "%",
        "nutrient": "Dietary fiber", "nutrient_unit": "g"
    }
}

CRITERIA = {
    "nutrition": "Nutritional suitability",
    "preferences": "Food preferences",
    "energy": "Energy alignment"
}

def _rule_text(activated_rules):
    results = []

    for rule in activated_rules:
        biomarker_id = rule["biomarker"]
        results.append("- " + BIOMARKERS[biomarker_id]["name"])

    return "Laboratory parameters that activated nutritional criteria:\n" + "\n".join(results)

def _nutrient_facts(activated_rules, nutrient_values):
    facts = []

    for rule in activated_rules:
        biomarker_id = rule["biomarker"]
        biomarker = BIOMARKERS[biomarker_id]
        amount = nutrient_values[biomarker_id]

        facts.append(
            f"{biomarker['nutrient']}: {float(amount):.2f} {biomarker['nutrient_unit']}"
        )

    return facts

def _criterion_rows(values, weights, weighted_values):
    rows = []

    for criteria_id, normalized_value in values.items():
        if criteria_id in BIOMARKERS:
            name = BIOMARKERS[criteria_id]["nutrient"]
        elif criteria_id == "preference":
            name = CRITERIA["preferences"]
        else:
            name = CRITERIA.get(criteria_id, criteria_id)

        rows.append({
            "criteria_id": criteria_id,
            "name": name,
            "value": round(float(normalized_value), 4),
            "weight": round(float(weights[criteria_id]), 4),
            "weighted_value": round(float(weighted_values[criteria_id]), 4),
        })

    return rows

def explain_food(food_result):
    activated_rules = food_result["activated_rules"]
    sentences = []

    if activated_rules:
        sentences.append(_rule_text(activated_rules))
        facts = _nutrient_facts(activated_rules, food_result["nutrient_values"])
        sentences.append(f"Nutrient content per 100 g: {'; '.join(facts)}.")

    preference = food_result["normalized_values"].get("preference")

    if preference is not None:
        if preference > 0:
            sentences.append("This product belongs to a preferred food category.")
        else:
            sentences.append("This product does not belong to the selected preferred categories.")

    if not sentences:
        sentences.append("This product was ranked using the active criteria.")

    rows = _criterion_rows(
        food_result["normalized_values"],
        food_result["weights"],
        food_result["contributions"]
    )

    return {
        "why": "\n\n".join(sentences),
        "calculation": {
            "criteria": rows,
            "score": round(float(food_result["score"]), 4),
        },
    }

def explain_recipe(recipe_result):
    activated_rules = recipe_result["activated_rules"]
    sections = []

    if activated_rules:
        sections.append(_rule_text(activated_rules))
        facts = _nutrient_facts(activated_rules, recipe_result["nutrient_values"])

        nutrient_list = []
        for fact in facts:
            nutrient_list.append("- " + fact)

        sections.append("Relevant nutrients per serving:\n" + "\n".join(nutrient_list))

    values = recipe_result["criterion_values"]
    weights = recipe_result["weights"]

    if weights.get("preferences", 0) > 0:
        share = 100 * float(values["preferences"])
        sections.append(
            f"Preferred-category ingredients account for {share:.1f}% "
            "of the recipe's ingredient mass."
        )

    if not sections:
        sections.append("This recipe was ranked using the energy alignment criterion.")

    nutrient_details = []
    for biomarker_id, normalized_value in recipe_result["normalized_nutrients"].items():
        biomarker = BIOMARKERS[biomarker_id]
        nutrient_details.append({
            "nutrient": biomarker["nutrient"],
            "unit": biomarker["nutrient_unit"],
            "amount_in_recipe": round(float(recipe_result["nutrient_values"][biomarker_id]), 4),
            "normalized_value": round(float(normalized_value), 4),
        })

    rows = _criterion_rows(values, weights, recipe_result["contributions"])

    return {
        "why": "\n\n".join(sections),
        "calculation": {
            "criteria": rows,
            "score": round(float(recipe_result["score"]), 4),
            "nutrient_details": nutrient_details,
        },
    }

def explain_mealplan(plan, tdee):
    tdee = float(tdee)
    if tdee <= 0:
        raise ValueError("TDEE must be positive.")

    activated_rules = []
    for meal in plan["meals"].values():
        activated_rules = meal["activated_rules"]
        break

    selection_text = (
        "This meal plan achieved the highest mean SAW score among the "
        "considered combinations for this scenario that met the energy tolerance."
    )

    if activated_rules:
        descriptions = []
        for rule in activated_rules:
            biomarker_id = rule["biomarker"]
            biomarker = BIOMARKERS[biomarker_id]

            total_amount = 0.0
            for meal in plan["meals"].values():
                total_amount += float(meal["nutrient_values"][biomarker_id])

            descriptions.append(
                f"- {biomarker['name']} - {biomarker['nutrient']}: "
                f"{total_amount:.2f} {biomarker['nutrient_unit']}"
            )

        why = (
            selection_text
            + "\n\nActive nutritional criteria and total nutrient content of the meal plan:\n"
            + "\n".join(descriptions)
        )
    else:
        why = (
            selection_text
            + "\n\nNo nutritional criteria were activated for this meal plan."
        )

  
    recipe_scores = []
    for meal_type, meal in plan["meals"].items():
        recipe_scores.append({
            "meal_type": meal_type,
            "score": round(float(meal["score"]), 4),
        })

    return {
        "why": why,
        "calculation": {
            "recipe_scores": recipe_scores,
            "score": round(float(plan["average_saw_score"]), 4),
            "tdee_kcal": round(tdee, 1),
            "total_energy_kcal": round(float(plan["total_energy_kcal"]), 1),
        },
    }
