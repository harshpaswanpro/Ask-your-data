"""Single source of truth: which columns, synonyms and aliases the tool understands.

Every identifier that ends up in SQL comes from these whitelists - never from user text.
"""

# numeric measures: column -> regex for how people refer to it (order matters: specific first)
FIELDS = [
    ("injury_claim", r"injury claims?(?: amounts?)?"),
    ("property_claim", r"property claims?(?: amounts?)?"),
    ("vehicle_claim", r"vehicle claims?(?: amounts?)?"),
    ("policy_annual_premium", r"premiums?"),
    ("policy_deductable", r"deductibles?"),
    ("months_as_customer", r"months as (?:a )?customers?|tenure"),
    ("total_claim_amount", r"claim amounts?|claim values?|claim sizes?|claims? paid|claim costs?|payouts?|amount"),
]
AMOUNT_WORDS = r"amount|value|paid|cost|payout|size"

# grouping dimensions: column -> phrases (already normalised: lowercase, hyphen -> space)
DIMENSIONS = {
    "incident_severity": ["incident severity", "severity", "damage level"],
    "incident_type": ["incident type", "type of incident", "accident type", "type of accident"],
    "collision_type": ["collision type", "type of collision"],
    "policy_state": ["policy state"],
    "incident_state": ["incident state", "state"],
    "incident_city": ["city", "cities"],
    "insured_sex": ["gender", "sex"],
    "insured_education_level": ["education level", "education"],
    "insured_occupation": ["occupation", "job", "profession"],
    "insured_hobbies": ["hobby", "hobbies"],
    "auto_make": ["car make", "auto make", "vehicle make", "make", "manufacturer", "brand"],
    "auto_model": ["car model", "auto model", "vehicle model", "model"],
    "auto_year": ["auto year", "car year", "vehicle year", "model year"],
    "age_group": ["age group", "age band", "age bracket", "age range", "age"],
    "time_of_day": ["time of day", "part of day"],
    "incident_hour_of_the_day": ["hour of the day", "hour of day", "hour"],
    "incident_month": ["month"],
    "incident_weekday": ["day of the week", "day of week", "weekday"],
    "authorities_contacted": ["authorities contacted", "authority contacted", "authority", "authorities"],
    "police_report_available": ["police report"],
    "property_damage": ["property damage"],
    "policy_csl": ["policy limit", "coverage limit", "csl"],
    "policy_deductable": ["deductible"],
    "fraud_status": ["fraud status", "fraud vs non fraud", "fraud vs legitimate",
                     "fraudulent vs legitimate", "fraudulent vs non fraudulent"],
    "number_of_vehicles_involved": ["number of vehicles", "vehicles involved"],
    "bodily_injuries": ["bodily injuries"],
    "witnesses": ["witnesses", "witness"],
    "insured_relationship": ["relationship"],
}

# groups whose natural order is not "metric descending"
ORDERED_DIMS = {"age_group", "time_of_day", "incident_month", "incident_weekday", "auto_year",
                "policy_deductable", "policy_csl", "number_of_vehicles_involved", "bodily_injuries",
                "witnesses", "incident_hour_of_the_day"}
ORDER_EXPR = {"incident_weekday": "MIN(weekday_num)", "time_of_day": "MIN(incident_hour_of_the_day)"}

# categorical columns whose VALUES can be recognised inside a question
FILTER_COLS = ["incident_severity", "incident_type", "collision_type", "incident_state", "incident_city",
               "insured_sex", "insured_education_level", "insured_occupation", "insured_hobbies",
               "auto_make", "auto_model", "authorities_contacted"]
IGNORE_VALUES = {"unknown", "other", "none", "yes", "no", "y", "n"}

STATE_NAMES = {"south carolina": "SC", "north carolina": "NC", "west virginia": "WV",
               "new york": "NY", "virginia": "VA", "ohio": "OH", "pennsylvania": "PA"}

# extra phrases people use -> (column, canonical value)
ALIASES = {
    "theft": ("incident_type", "Vehicle Theft"), "thefts": ("incident_type", "Vehicle Theft"),
    "parked": ("incident_type", "Parked Car"),
    "single vehicle": ("incident_type", "Single Vehicle Collision"),
    "multi vehicle": ("incident_type", "Multi-vehicle Collision"),
    "women": ("insured_sex", "Female"), "woman": ("insured_sex", "Female"),
    "men": ("insured_sex", "Male"), "man": ("insured_sex", "Male"),
    "acura": ("auto_make", "Accura"), "subaru": ("auto_make", "Suburu"),
}

# columns allowed in WHERE clauses (categorical + numeric + fraud flag)
NUMERIC_FILTER_COLS = {"total_claim_amount", "injury_claim", "property_claim", "vehicle_claim",
                       "policy_annual_premium", "policy_deductable", "months_as_customer", "age"}
ALLOWED_FILTER_COLS = set(FILTER_COLS) | NUMERIC_FILTER_COLS | {"fraud_flag", "police_report_available", "property_damage"}

FRIENDLY = {
    "fraud_rate_pct": "Fraud rate (%)", "claims": "Number of claims", "n_claims": "Claims in group",
    "incident_severity": "Incident severity", "incident_type": "Incident type", "collision_type": "Collision type",
    "incident_state": "Incident state", "policy_state": "Policy state", "incident_city": "City",
    "insured_sex": "Gender", "insured_education_level": "Education", "insured_occupation": "Occupation",
    "insured_hobbies": "Hobby", "auto_make": "Car make", "auto_model": "Car model", "auto_year": "Car year",
    "age_group": "Age group", "time_of_day": "Time of day", "incident_hour_of_the_day": "Hour of day",
    "incident_month": "Month", "incident_weekday": "Weekday", "authorities_contacted": "Authorities contacted",
    "police_report_available": "Police report", "property_damage": "Property damage",
    "policy_csl": "Policy limit", "policy_deductable": "Deductible", "fraud_status": "Fraud status",
    "number_of_vehicles_involved": "Vehicles involved", "bodily_injuries": "Bodily injuries",
    "witnesses": "Witnesses", "insured_relationship": "Relationship",
    "total_claim_amount": "claim amount", "injury_claim": "injury claim", "property_claim": "property claim",
    "vehicle_claim": "vehicle claim", "policy_annual_premium": "annual premium",
    "months_as_customer": "months as customer", "age": "age",
}
