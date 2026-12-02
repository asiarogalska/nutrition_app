def normalize_values(values):
    if not values:
        return []

    maximum = max(values)

    if maximum == 0:
        return [0 for value in values]

    return [value / maximum for value in values]

def saw(normalized_values, weights):
    score = 0

    for criterion, normalized_value in normalized_values.items():
        score += normalized_value * weights[criterion]

    return score
