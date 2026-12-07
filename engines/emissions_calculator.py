
def calculate_emissions(
    indicator,
    activity_value,
    activity_unit,
    emission_factor,
    factor_unit,
    scope,
    factor_source,
    factor_year,
    factor_basis="CO2e"
):
    """
    Calculate greenhouse gas emissions.

    factor_basis:
        CO2  = Carbon dioxide
        CO2e = Carbon dioxide equivalent
    """

    # Validate numerical inputs
    if activity_value < 0:
        raise ValueError("Activity value cannot be negative.")

    if emission_factor < 0:
        raise ValueError("Emission factor cannot be negative.")

    # Validate required fields
    if not activity_unit or not factor_unit:
        raise ValueError("Activity unit and factor unit are required.")

    if factor_basis not in ("CO2", "CO2e"):
        raise ValueError("Factor basis must be CO2 or CO2e.")

    # Validate factor unit
    expected_factor_unit = (
        f"kg{factor_basis} per {activity_unit}"
    )

    if factor_unit.strip().lower() != expected_factor_unit.lower():
        raise ValueError(
            f"Unit mismatch. Expected '{expected_factor_unit}', "
            f"but received '{factor_unit}'."
        )

    # Calculate emissions
    emissions_kg = activity_value * emission_factor
    emissions_tonnes = emissions_kg / 1000

    result = {
        "indicator": indicator,
        "scope": scope,
        "activity_value": activity_value,
        "activity_unit": activity_unit,
        "emission_factor": emission_factor,
        "factor_unit": factor_unit,
        "emissions_basis": factor_basis,
        "emissions_kg": round(emissions_kg, 3),
        "emissions_tonnes": round(emissions_tonnes, 6),
        "factor_source": factor_source,
        "factor_year": factor_year,
        "status": "Pending Human Review"
    }

    # Add an explicitly labelled result
    if factor_basis == "CO2e":
        result["emissions_kgCO2e"] = round(emissions_kg, 3)
        result["emissions_tCO2e"] = round(emissions_tonnes, 6)
    else:
        result["emissions_kgCO2"] = round(emissions_kg, 3)
        result["emissions_tCO2"] = round(emissions_tonnes, 6)

    return result
