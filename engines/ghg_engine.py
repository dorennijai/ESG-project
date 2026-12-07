
from engines.emission_factor_registry import get_emission_factor
from engines.emissions_calculator import calculate_emissions
from engines.unit_converter import convert_activity_unit


def calculate_ghg_emissions(
    indicator,
    activity_value,
    activity_unit,
    country,
    reporting_year,
    scope
):
    """
    Retrieve an emission factor, convert activity units,
    and calculate GHG emissions.
    """

    # Step 1: Find the emission factor for this activity
    factor_record = get_emission_factor(
        activity=indicator,
        country=country,
        year=reporting_year
    )

    if factor_record is None:
        raise ValueError(
            f"No emission factor found for {indicator}, "
            f"{country}, {reporting_year}."
        )

    # Step 2: Convert activity data into the factor's unit
    conversion = convert_activity_unit(
        activity_value=activity_value,
        from_unit=activity_unit,
        to_unit=factor_record["activity_unit"]
    )

    converted_value = conversion["converted_value"]
    converted_unit = conversion["converted_unit"]

    # Step 3: Calculate emissions
    result = calculate_emissions(
        indicator=indicator,
        activity_value=converted_value,
        activity_unit=converted_unit,
        emission_factor=factor_record["factor"],
        factor_unit=factor_record["factor_unit"],
        scope=scope,
        factor_source=factor_record["source"],
        factor_year=factor_record["year"],
        factor_basis=factor_record["factor_basis"]
    )

    # Step 4: Preserve original and converted activity data
    result["original_activity_value"] = activity_value
    result["original_activity_unit"] = activity_unit
    result["converted_activity_value"] = converted_value
    result["converted_activity_unit"] = converted_unit

    # Step 5: Preserve emission factor metadata
    result["country"] = factor_record["country"]
    result["factor_version"] = factor_record["version"]

    return result
