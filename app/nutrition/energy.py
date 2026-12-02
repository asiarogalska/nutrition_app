def ree(age, sex, weight_kg, height_cm):
    energy = 10 * weight_kg + 6.25 * height_cm - 5 * age

    if sex == "F":
        return energy - 161

    if sex == "M":
        return energy + 5

    raise ValueError("Invalid sex")


def tdee(user_data):
    resting_energy = ree(
        age=user_data["age"],
        sex=user_data["sex"],
        weight_kg=user_data["weight_kg"],
        height_cm=user_data["height_cm"]
    )

    pal = user_data["activity_level"]

    return round(resting_energy * pal)


def bmi(user_data):
    weight_kg = user_data["weight_kg"]
    height_m = user_data["height_cm"] / 100

    return weight_kg / height_m ** 2
