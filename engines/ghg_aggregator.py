
def aggregate_emissions(calculation_results):
    """
    Aggregate calculated emissions by scope and basis.

    CO2 and CO2e are kept separate.
    """

    if not calculation_results:
        return {
            "scope_totals": [],
            "overall_totals": [],
            "status": "No emissions data available"
        }

    scope_totals = {}
    overall_totals = {}

    for record in calculation_results:

        scope = record.get("scope")
        basis = record.get("emissions_basis")
        emissions = record.get("emissions_tonnes")

        if scope not in ("Scope 1", "Scope 2", "Scope 3"):
            raise ValueError(f"Invalid emissions scope: {scope}")

        if basis not in ("CO2", "CO2e"):
            raise ValueError(f"Invalid emissions basis: {basis}")

        if not isinstance(emissions, (int, float)) or emissions < 0:
            raise ValueError("Invalid emissions value.")

        # Group by scope and emissions basis
        key = (scope, basis)

        if key not in scope_totals:
            scope_totals[key] = {
                "scope": scope,
                "emissions_basis": basis,
                "total_tonnes": 0,
                "record_count": 0
            }

        scope_totals[key]["total_tonnes"] += emissions
        scope_totals[key]["record_count"] += 1

        # Calculate overall totals separately by basis
        if basis not in overall_totals:
            overall_totals[basis] = 0

        overall_totals[basis] += emissions

    # Round totals
    scope_results = []

    for record in scope_totals.values():
        record["total_tonnes"] = round(record["total_tonnes"], 6)
        scope_results.append(record)

    overall_results = [
        {
            "emissions_basis": basis,
            "total_tonnes": round(total, 6)
        }
        for basis, total in overall_totals.items()
    ]

    return {
        "scope_totals": scope_results,
        "overall_totals": overall_results,
        "status": "Aggregation Successful"
    }

