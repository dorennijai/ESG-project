
# Unit Conversion Engine

# Conversion factors to the base unit of each category.
UNIT_GROUPS = {
    "energy": {
        "kWh": 1,
        "MWh": 1000
    },
    "volume": {
        "litre": 1,
        "litres": 1,
        "L": 1,
        "kL": 1000,
        "kilolitre": 1000,
        "kilolitres": 1000
    },
    "mass": {
        "kg": 1,
        "tonne": 1000,
        "tonnes": 1000,
        "t": 1000
    }
}


def find_unit(unit):
    """Find a supported unit and its conversion category."""

    for category, units in UNIT_GROUPS.items():
        for supported_unit, factor in units.items():
            if supported_unit.lower() == unit.strip().lower():
                return category, factor, supported_unit

    raise ValueError(f"Unsupported unit: {unit}")


def convert_activity_unit(activity_value, from_unit, to_unit):
    """
    Convert activity data between compatible units.
    """

    if not isinstance(activity_value, (int, float)):
        raise ValueError("Activity value must be numeric.")

    if activity_value < 0:
        raise ValueError("Activity value cannot be negative.")

    from_category, from_factor, _ = find_unit(from_unit)
    to_category, to_factor, standard_to_unit = find_unit(to_unit)

    if from_category != to_category:
        raise ValueError(
            f"Incompatible units: {from_unit} and {to_unit}"
        )

    # Convert through the category's base unit.
    base_value = activity_value * from_factor
    converted_value = base_value / to_factor

    return {
        "original_value": activity_value,
        "original_unit": from_unit,
        "converted_value": converted_value,
        "converted_unit": standard_to_unit,
        "status": "Conversion Successful"
    }
