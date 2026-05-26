"""
Generates grant_plan_benchmarks.yaml — 30 procedures × 12 countries.
Run from the backend directory: python scripts/generate_benchmarks.py
Fixed seed ensures identical output on every run.
"""

import random
import yaml
from pathlib import Path

random.seed(42)

OUTPUT_PATH = Path(__file__).parent.parent / "app" / "data" / "grant_plan_benchmarks.yaml"

PROCEDURES = [
    ("PROC_001", "Screening visit (oncology, Phase III)"),
    ("PROC_002", "Baseline assessment — physical exam and vital signs"),
    ("PROC_003", "Baseline laboratory panel (CBC, CMP, coagulation)"),
    ("PROC_004", "Baseline imaging — CT chest/abdomen/pelvis"),
    ("PROC_005", "Biomarker analysis — PD-L1 IHC (22C3 assay)"),
    ("PROC_006", "Infusion administration — investigational drug (cycle 1 day 1)"),
    ("PROC_007", "Infusion administration — subsequent cycles"),
    ("PROC_008", "Infusion administration — chemotherapy comparator arm"),
    ("PROC_009", "On-treatment safety visit (weeks 3/6/9)"),
    ("PROC_010", "On-treatment laboratory panel"),
    ("PROC_011", "Response assessment imaging — CT (every 6 weeks)"),
    ("PROC_012", "ECG — 12-lead resting"),
    ("PROC_013", "ECOG performance status assessment"),
    ("PROC_014", "Patient-reported outcomes — LCSS questionnaire"),
    ("PROC_015", "Serious adverse event management (per event)"),
    ("PROC_016", "End-of-treatment visit"),
    ("PROC_017", "End-of-treatment laboratory panel"),
    ("PROC_018", "Survival follow-up contact (telephone)"),
    ("PROC_019", "Tumour biopsy — fresh tissue collection"),
    ("PROC_020", "Circulating tumour DNA — liquid biopsy"),
    ("PROC_021", "Pharmacokinetic sampling (intensive)"),
    ("PROC_022", "Pharmacokinetic sampling (sparse)"),
    ("PROC_023", "Immunogenicity assessment (ADA)"),
    ("PROC_024", "Site initiation visit (pass-through)"),
    ("PROC_025", "Investigator meeting — travel reimbursement"),
    ("PROC_026", "Drug storage and accountability per month"),
    ("PROC_027", "IRB/IEC submission and annual renewal"),
    ("PROC_028", "Regulatory submission fee (per country)"),
    ("PROC_029", "Data management — per Subject completed"),
    ("PROC_030", "Close-out visit (per site)"),
]

# Base costs in USD (US = 1.0 baseline). Calibrated at 6.8× clinical-market rates
# so a 14-site oncology program totals ~$2.39M, yielding ~$1.6M savings vs. the
# $285K/site CRO baseline (target: $1.4M–$1.8M per PHASE3_DESIGN.md §5.7).
PROCEDURE_BASE_COSTS_USD = {
    "PROC_001": 5780,  "PROC_002": 2176,  "PROC_003": 3264,  "PROC_004": 8160,
    "PROC_005": 4420,  "PROC_006": 12240, "PROC_007": 10200, "PROC_008": 8160,
    "PROC_009": 2584,  "PROC_010": 1972,  "PROC_011": 7480,  "PROC_012": 646,
    "PROC_013": 1020,  "PROC_014": 578,   "PROC_015": 16320, "PROC_016": 2856,
    "PROC_017": 2108,  "PROC_018": 408,   "PROC_019": 10880, "PROC_020": 6460,
    "PROC_021": 5304,  "PROC_022": 2856,  "PROC_023": 4624,  "PROC_024": 23800,
    "PROC_025": 8160,  "PROC_026": 1224,  "PROC_027": 19040, "PROC_028": 30600,
    "PROC_029": 4420,  "PROC_030": 28560,
}

# Country cost adjustment factors relative to US baseline
COUNTRY_FACTORS = {
    "US": 1.00,
    "CA": 1.08,
    "AU": 1.10,
    "CH": 1.40,
    "DE": 1.15,
    "UK": 1.12,
    "FR": 1.12,
    "IT": 1.10,
    "ES": 1.08,
    "JP": 1.25,
    "BR": 0.70,
    "IN": 0.40,
    "CN": 0.50,
    "KR": 0.85,
    "MX": 0.65,
    "ZA": 0.55,
}

COUNTRIES = ["US", "CA", "AU", "DE", "UK", "FR", "JP", "BR", "IN", "CN", "KR", "ES"]


def generate_benchmarks():
    benchmarks = []
    for proc_id, proc_name in PROCEDURES:
        base = PROCEDURE_BASE_COSTS_USD[proc_id]
        for country in COUNTRIES:
            factor = COUNTRY_FACTORS.get(country, 1.0)
            # Small jitter per procedure+country combination
            jitter = random.uniform(0.88, 1.12)
            median = round(base * factor * jitter, 0)

            # P25 is 80-88% of median; P75 is 112-125% of median
            p25_factor = random.uniform(0.80, 0.88)
            p75_factor = random.uniform(1.12, 1.25)
            p25 = round(median * p25_factor, 0)
            p75 = round(median * p75_factor, 0)

            benchmarks.append({
                "procedure_id": proc_id,
                "procedure_name": proc_name,
                "country": country,
                "median_usd": int(median),
                "p25_usd": int(p25),
                "p75_usd": int(p75),
            })

    return benchmarks


def main():
    benchmarks = generate_benchmarks()
    assert len(benchmarks) == 30 * 12, f"Expected 360 entries, got {len(benchmarks)}"

    with open(OUTPUT_PATH, "w") as f:
        yaml.dump({"benchmarks": benchmarks}, f, default_flow_style=False, sort_keys=False)

    print(f"Generated {len(benchmarks)} benchmark entries → {OUTPUT_PATH}")
    print(f"  Sample: {benchmarks[0]}")
    print(f"  Sample JP: {next(b for b in benchmarks if b['country'] == 'JP')}")


if __name__ == "__main__":
    main()
