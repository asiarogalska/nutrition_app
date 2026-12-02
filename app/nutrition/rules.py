import operator

BIOMARKER_RULES = {
    "ferritin": {"threshold": 15, "math_sign": operator.lt, "nutrients": ["n40"]},
    "vitamin_d": {"threshold": 20, "math_sign": operator.lt, "nutrients": ["n33"]},
    "vitamin_b12": {"threshold": 200, "math_sign": operator.lt, "nutrients": ["n30"]},
    "folate": {"threshold": 3, "math_sign": operator.le, "nutrients": ["n27"]},
    "ldl": {"threshold": 100, "math_sign": operator.ge, "nutrients": ["n61"]},
    "triglycerides": {"threshold": 150, "math_sign": operator.ge, "nutrients": ["n65", "n67"]},
    "hba1c": {"threshold": 5.7, "math_sign": operator.ge, "nutrients": ["n8"]},
}

def activate_rules(user_data):
    activated = []

    for biomarker, rule in BIOMARKER_RULES.items():
        value = user_data.get(biomarker)

        if value is None:
            continue

        if rule["math_sign"](value, rule["threshold"]):
            activated.append({
                "biomarker": biomarker,
                "value": value,
                "threshold": rule["threshold"],
                "math_sign": rule["math_sign"].__name__,
                "nutrients": rule["nutrients"]
            })

    return activated
