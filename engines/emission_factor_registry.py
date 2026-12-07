
# Emission Factor Registry
# Demonstration data only - not official reporting factors.


EMISSION_FACTORS = [
    {
        "activity": "Electricity Consumption",
        "factor": 0.5,
        "activity_unit": "kWh",
        "factor_unit": "kgCO2e per kWh",
        "factor_basis": "CO2e",
        "country": "India",
        "year": "2026",
        "source": "Demonstration factor - not official",
        "version": "1.0"
    },
    {
        "activity": "Diesel Consumption",
        "factor": 1.0,
        "activity_unit": "litres",
        "factor_unit": "kgCO2e per litres",
        "factor_basis": "CO2e",
        "country": "India",
        "year": "2026",
        "source": "Demonstration factor - not official",
        "version": "1.0"
    },
    {
        "activity": "LPG Consumption",
        "factor": 1.0,
        "activity_unit": "kg",
        "factor_unit": "kgCO2e per kg",
        "factor_basis": "CO2e",
        "country": "India",
        "year": "2026",
        "source": "Demonstration factor - not official",
        "version": "1.0"
    }
]




def get_emission_factor(
    activity,
    activity_unit=None,
    country=None,
    year=None
):
    """
    Find an emission factor by activity, country and year.

    Activity unit is optional because the unit converter
    can convert compatible units before calculation.
    """

    matching_records = []

    for record in EMISSION_FACTORS:
        if (
            record["activity"].lower() == activity.lower()
            and record["country"].lower() == country.lower()
            and record["year"] == str(year)
        ):
            if (
                activity_unit is None
                or record["activity_unit"].lower() == activity_unit.lower()
            ):
                matching_records.append(record)

    if len(matching_records) > 1:
        raise ValueError(
            "Multiple emission factors found. "
            "A more specific factor selection is required."
        )

    if matching_records:
        return matching_records[0].copy()

    return None


def get_all_emission_factors():
    """
    Return all registered emission factors.
    """

    return [record.copy() for record in EMISSION_FACTORS]
