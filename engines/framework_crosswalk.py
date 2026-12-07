"""
Preliminary crosswalk from extracted indicators to other frameworks.

These references are orientation aids. They are not complete official
mappings for GRI, IFRS S1, IFRS S2, ESRS or the GHG Protocol.
"""


FRAMEWORK_CROSSWALK = {
    "Electricity Consumption": [
        {
            "framework": "GRI",
            "reference": "GRI 302-1 Energy consumption within the organization",
            "completeness": "Preliminary"
        },
        {
            "framework": "IFRS S2",
            "reference": "Climate-related metrics, energy activity data",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E1 energy consumption disclosure area",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Scope 2 activity data, not a finished inventory",
            "completeness": "Activity data only"
        }
    ],
    "Diesel Consumption": [
        {
            "framework": "GRI",
            "reference": "GRI 302-1 Fuel consumption",
            "completeness": "Preliminary"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Scope 1 mobile or stationary combustion activity data",
            "completeness": "Activity data only"
        },
        {
            "framework": "IFRS S2",
            "reference": "Climate-related metric input",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E1 energy and GHG input",
            "completeness": "Preliminary and incomplete"
        }
    ],
    "LPG Consumption": [
        {
            "framework": "GRI",
            "reference": "GRI 302-1 Fuel consumption",
            "completeness": "Preliminary"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Scope 1 stationary combustion activity data",
            "completeness": "Activity data only"
        }
    ],
    "Water Withdrawal": [
        {
            "framework": "GRI",
            "reference": "GRI 303-3 Water withdrawal",
            "completeness": "Preliminary"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E3 water withdrawal area",
            "completeness": "Preliminary and incomplete"
        }
    ],
    "Waste Generated": [
        {
            "framework": "GRI",
            "reference": "GRI 306-3 Waste generated",
            "completeness": "Preliminary"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E5 waste area",
            "completeness": "Preliminary and incomplete"
        }
    ],
    "Waste Recycled": [
        {
            "framework": "GRI",
            "reference": "GRI 306-4 Waste diverted from disposal",
            "completeness": "Preliminary"
        }
    ],
    "Scope 1 Emissions": [
        {
            "framework": "GRI",
            "reference": "GRI 305-1 Direct (Scope 1) GHG emissions",
            "completeness": "Preliminary"
        },
        {
            "framework": "IFRS S2",
            "reference": "Scope 1 greenhouse gas emissions metric",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E1 Scope 1 GHG emissions",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Reported Scope 1 total. Not recalculated here.",
            "completeness": "Reported figure only"
        }
    ],
    "Scope 2 Location-Based Emissions": [
        {
            "framework": "GRI",
            "reference": "GRI 305-2 Energy indirect (Scope 2) GHG emissions",
            "completeness": "Preliminary"
        },
        {
            "framework": "IFRS S2",
            "reference": "Scope 2 greenhouse gas emissions metric",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS E1 Scope 2 GHG emissions",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Reported location-based Scope 2 figure",
            "completeness": "Reported figure only"
        }
    ],
    "Scope 3 Emissions": [
        {
            "framework": "GRI",
            "reference": "GRI 305-3 Other indirect (Scope 3) GHG emissions",
            "completeness": "Preliminary and incomplete"
        },
        {
            "framework": "GHG Protocol",
            "reference": "Scope 3 category coverage is not established",
            "completeness": "Incomplete"
        }
    ],
    "Total Employees": [
        {
            "framework": "GRI",
            "reference": "GRI 2-7 Employees",
            "completeness": "Preliminary"
        },
        {
            "framework": "ESRS",
            "reference": "ESRS S1 own workforce area",
            "completeness": "Preliminary and incomplete"
        }
    ]
}

FRAMEWORK_LIMITATION = (
    "GRI, IFRS S1, IFRS S2, ESRS and GHG Protocol links are "
    "preliminary. BRSR principle references in the mapper are also "
    "review mappings, not a certified BRSR filing."
)


def attach_framework_crosswalk(records):
    """Attach known preliminary framework references to each record."""

    results = []

    for record in records:
        indicator = record.get("indicator", "")
        references = FRAMEWORK_CROSSWALK.get(indicator, [])
        results.append({
            "indicator": indicator,
            "value": record.get("value"),
            "unit": record.get("unit"),
            "reporting_period": record.get("reporting_period"),
            "filename": record.get("filename"),
            "page": record.get("page"),
            "framework_references": references,
            "mapping_status": (
                "Preliminary crosswalk"
                if references else "No crosswalk available"
            )
        })

    return results
