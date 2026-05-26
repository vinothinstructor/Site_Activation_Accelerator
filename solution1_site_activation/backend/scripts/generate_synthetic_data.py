"""
Generates synthetic site data for the Site Activation Accelerator demo.
Run from the backend directory: python scripts/generate_synthetic_data.py
Fixed seed ensures identical output on every run.
"""

import random
import yaml
from collections import Counter
from pathlib import Path

random.seed(42)

OUTPUT_PATH = Path(__file__).parent.parent / "app" / "data" / "sites.yaml"
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

# Country distribution targets (city pool stays for city assignment; count must not exceed name pool)
COUNTRY_BUCKETS = [
    # (country, city_pool, region, target_count)
    ("US", ["Boston", "Houston", "Chicago", "Los Angeles", "San Francisco", "New York", "Seattle", "Philadelphia", "Baltimore", "Denver"], "US", 70),
    ("DE", ["Berlin", "Munich", "Frankfurt", "Hamburg", "Cologne", "Düsseldorf", "Stuttgart"], "EU5", 18),
    ("FR", ["Paris", "Lyon", "Marseille", "Toulouse", "Bordeaux", "Strasbourg"], "EU5", 14),
    ("UK", ["London", "Manchester", "Birmingham", "Leeds", "Edinburgh", "Bristol"], "EU5", 14),
    ("IT", ["Rome", "Milan", "Turin", "Florence", "Naples", "Bologna"], "EU5", 8),
    ("ES", ["Madrid", "Barcelona", "Seville", "Valencia", "Bilbao"], "EU5", 6),
    ("JP", ["Tokyo", "Osaka", "Kyoto", "Nagoya", "Fukuoka", "Sapporo"], "Japan", 20),
    ("BR", ["São Paulo", "Rio de Janeiro", "Brasília", "Curitiba", "Belo Horizonte"], "Emerging", 10),
    ("IN", ["Mumbai", "New Delhi", "Bangalore", "Chennai", "Hyderabad"], "Emerging", 8),
    ("CN", ["Beijing", "Shanghai", "Guangzhou", "Chengdu", "Shenzhen"], "Emerging", 12),
    ("CA", ["Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa"], "Other", 8),
    ("AU", ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide"], "Other", 6),
    ("KR", ["Seoul", "Busan", "Incheon", "Daejeon"], "Other", 6),
]

# Fixed name pools — sample without replacement per country.
# Each country must have >= its target_count names (enforced at generation time).
HOSPITAL_NAMES_BY_COUNTRY = {
    "US": [
        "Memorial Sloan Kettering",
        "Dana-Farber Cancer Institute",
        "MD Anderson Cancer Center",
        "Mayo Clinic Rochester",
        "Cleveland Clinic",
        "Johns Hopkins Hospital",
        "Massachusetts General Hospital",
        "UCSF Helen Diller Cancer Center",
        "Stanford Cancer Institute",
        "Fred Hutchinson Cancer Center",
        "City of Hope Comprehensive Cancer Center",
        "Memorial Hermann Texas Medical Center",
        "Northwestern Memorial Hospital",
        "Cedars-Sinai Medical Center",
        "NYU Langone Health",
        "Mount Sinai Medical Center",
        "Penn Medicine",
        "Vanderbilt-Ingram Cancer Center",
        "Duke Cancer Institute",
        "Yale Cancer Center",
        "Beth Israel Deaconess Medical Center",
        "Brigham and Women's Hospital",
        "Emory University Hospital",
        "Houston Methodist Hospital",
        "Roswell Park Comprehensive Cancer Center",
        "Moffitt Cancer Center",
        "UC Davis Comprehensive Cancer Center",
        "University of Colorado Cancer Center",
        "University of Michigan Rogel Cancer Center",
        "Ohio State University James Cancer Center",
        "Siteman Cancer Center St. Louis",
        "University of Pittsburgh Medical Center",
        "UVA Cancer Center",
        "VCU Massey Cancer Center",
        "Wake Forest Comprehensive Cancer Center",
        "University of Wisconsin Carbone Cancer Center",
        "Markey Cancer Center Lexington",
        "University of Iowa Hospitals",
        "University of Kansas Cancer Center",
        "University of Minnesota Medical Center",
        "Nebraska Medicine",
        "Rutgers Cancer Institute of New Jersey",
        "Thomas Jefferson University Hospital",
        "Temple University Hospital",
        "Montefiore Medical Center",
        "Tufts Medical Center",
        "Rush University Medical Center",
        "Loyola University Medical Center",
        "Henry Ford Cancer Institute",
        "University of Illinois Hospital",
        "University of Arizona Cancer Center",
        "Banner MD Anderson Cancer Center",
        "Mayo Clinic Scottsdale",
        "Mayo Clinic Jacksonville",
        "Mayo Clinic Phoenix",
        "Baylor Scott and White Temple",
        "UT Southwestern Medical Center",
        "Louisiana State University Health",
        "University of Alabama at Birmingham Hospital",
        "Medical University of South Carolina",
        "Rhode Island Hospital",
        "Maine Medical Center",
        "University of Maryland Greenebaum Cancer Center",
        "Froedtert Hospital Milwaukee",
        "Aurora St. Luke's Medical Center",
        "Oregon Health and Science University",
        "Providence Cancer Institute Portland",
        "University of Washington Medical Center",
        "West Virginia University Cancer Institute",
        "Huntsman Cancer Institute Utah",
        "University of New Mexico Cancer Center",
        "UC San Diego Moores Cancer Center",
        "USC Norris Comprehensive Cancer Center",
        "UCLA Jonsson Comprehensive Cancer Center",
        "Cedars-Sinai Cedars Cancer Center",
        "Allegheny Health Network Cancer Institute",
    ],
    "JP": [
        "National Cancer Center Tokyo",
        "National Cancer Center Sapporo",
        "Hokkaido University Hospital",
        "Tohoku University Hospital",
        "Tokyo Metropolitan Cancer Hospital",
        "Tokyo University Hospital",
        "Keio University Hospital",
        "Osaka International Cancer Institute",
        "Osaka University Hospital",
        "Kyoto University Hospital",
        "Kyushu University Hospital",
        "Nagoya University Hospital",
        "Cancer Institute Hospital of JFCR Tokyo",
        "Aichi Cancer Center",
        "Saitama Medical University Hospital",
        "Chiba Cancer Center",
        "Kanagawa Cancer Center",
        "Hyogo Cancer Center",
        "Shizuoka Cancer Center",
        "Fukuoka University Hospital",
        "Hiroshima University Hospital",
        "Kumamoto University Hospital",
        "Niigata Cancer Center Hospital",
        "Akita University Hospital",
        "Okayama University Hospital",
    ],
    "DE": [
        "Charité — Universitätsmedizin Berlin",
        "Universitätsklinikum Heidelberg",
        "Universitätsklinikum Hamburg-Eppendorf",
        "Universitätsklinikum Köln",
        "LMU Klinikum München",
        "Klinikum der Universität München",
        "Universitätsklinikum Freiburg",
        "Universitätsklinikum Tübingen",
        "Universitätsklinikum Düsseldorf",
        "Universitätsklinikum Frankfurt",
        "Universitätsklinikum Erlangen",
        "Universitätsklinikum Münster",
        "Universitätsklinikum Würzburg",
        "Universitätsklinikum Mainz",
        "Universitätsklinikum Bonn",
        "Universitätsklinikum Leipzig",
        "Universitätsklinikum Jena",
        "Universitätsklinikum Dresden",
        "Universitätsklinikum Aachen",
        "Klinikum Stuttgart",
    ],
    "FR": [
        "Hôpital Necker-Enfants Malades",
        "Hôpital de la Pitié-Salpêtrière",
        "Hôpital Saint-Louis Paris",
        "Hôpital Européen Georges-Pompidou",
        "Institut Gustave Roussy",
        "Institut Curie Paris",
        "Hôpital Cochin Paris",
        "Hôpital Bichat Paris",
        "Hôpital Tenon Paris",
        "Hôpital Lariboisière",
        "Centre Léon Bérard Lyon",
        "Hôpital Édouard Herriot Lyon",
        "Institut Paoli-Calmettes Marseille",
        "CHU de Bordeaux",
        "Institut Bergonié Bordeaux",
        "CHU de Toulouse",
        "CHU de Lille",
        "Centre Oscar Lambret Lille",
        "CHU de Nantes",
        "CHU de Montpellier",
    ],
    "UK": [
        "The Royal Marsden Hospital",
        "University College London Hospital",
        "Guy's and St Thomas' NHS Trust",
        "Imperial College Healthcare NHS Trust",
        "King's College Hospital",
        "Barts Health NHS Trust",
        "Christie NHS Foundation Trust Manchester",
        "Manchester University NHS Trust",
        "Oxford University Hospitals NHS Trust",
        "Cambridge University Hospitals NHS Trust",
        "Addenbrooke's Hospital Cambridge",
        "Edinburgh Cancer Centre",
        "Beatson West of Scotland Cancer Centre Glasgow",
        "Velindre Cancer Centre Cardiff",
        "Royal Liverpool University Hospital",
        "Leeds Teaching Hospitals NHS Trust",
        "Sheffield Teaching Hospitals",
        "Newcastle upon Tyne Hospitals",
        "Nottingham University Hospitals",
        "Bristol Haematology and Oncology Centre",
    ],
    "IT": [
        "Istituto Europeo di Oncologia Milano",
        "Fondazione IRCCS Istituto Nazionale dei Tumori",
        "Istituto Clinico Humanitas Milano",
        "Policlinico Gemelli Roma",
        "Policlinico Umberto I Roma",
        "Istituto Nazionale Tumori Regina Elena Roma",
        "Ospedale San Raffaele Milano",
        "Istituto Oncologico Veneto Padova",
        "Centro di Riferimento Oncologico Aviano",
        "Istituto Nazionale Tumori Napoli",
    ],
    "ES": [
        "Hospital Universitario 12 de Octubre Madrid",
        "Hospital Universitario La Paz Madrid",
        "Hospital Clínico San Carlos Madrid",
        "Hospital Clínic Barcelona",
        "Hospital Vall d'Hebron Barcelona",
        "Hospital Universitario Virgen del Rocío Sevilla",
        "Hospital Universitario La Fe Valencia",
        "Hospital Universitario Marqués de Valdecilla",
        "Hospital del Mar Barcelona",
        "Hospital Donostia San Sebastián",
    ],
    "CN": [
        "Peking Union Medical College Hospital",
        "Cancer Hospital Chinese Academy of Medical Sciences",
        "Peking University Cancer Hospital",
        "Fudan University Shanghai Cancer Center",
        "Sun Yat-sen University Cancer Center",
        "Tianjin Medical University Cancer Hospital",
        "Zhejiang Cancer Hospital",
        "Jiangsu Cancer Hospital",
        "Liaoning Cancer Hospital",
        "Hunan Cancer Hospital",
        "Beijing Hospital",
        "Shanghai Ruijin Hospital",
        "Shanghai Renji Hospital",
        "West China Hospital Chengdu",
        "Xiangya Hospital Central South University",
    ],
    "IN": [
        "Tata Memorial Hospital Mumbai",
        "All India Institute of Medical Sciences Delhi",
        "Apollo Hospitals Chennai",
        "Christian Medical College Vellore",
        "Kidwai Memorial Institute of Oncology Bangalore",
        "Cancer Institute WIA Chennai",
        "Rajiv Gandhi Cancer Institute Delhi",
        "Postgraduate Institute of Medical Education Chandigarh",
        "King George's Medical University Lucknow",
        "Sanjay Gandhi Postgraduate Institute Lucknow",
        "Fortis Memorial Research Institute Gurgaon",
        "Manipal Hospitals Bangalore",
    ],
    "CA": [
        "Princess Margaret Cancer Centre Toronto",
        "Toronto General Hospital",
        "Mount Sinai Hospital Toronto",
        "Sunnybrook Health Sciences Centre",
        "Cross Cancer Institute Edmonton",
        "Tom Baker Cancer Centre Calgary",
        "BC Cancer Vancouver",
        "Vancouver General Hospital",
        "Jewish General Hospital Montreal",
        "McGill University Health Centre Montreal",
        "CHU de Québec-Université Laval",
        "London Regional Cancer Program",
        "Juravinski Cancer Centre Hamilton",
        "The Ottawa Hospital Cancer Centre",
        "Hôpital Maisonneuve-Rosemont Montreal",
    ],
    "AU": [
        "Peter MacCallum Cancer Centre Melbourne",
        "Royal Melbourne Hospital",
        "Monash Medical Centre Melbourne",
        "Royal Prince Alfred Hospital Sydney",
        "Chris O'Brien Lifehouse Sydney",
        "Royal North Shore Hospital Sydney",
        "Westmead Hospital Sydney",
        "St Vincent's Hospital Sydney",
        "Royal Brisbane and Women's Hospital",
        "Princess Alexandra Hospital Brisbane",
        "Royal Adelaide Hospital",
        "Sir Charles Gairdner Hospital Perth",
        "Fiona Stanley Hospital Perth",
        "Royal Hobart Hospital",
        "Canberra Hospital",
    ],
    "KR": [
        "Seoul National University Hospital",
        "Samsung Medical Center Seoul",
        "Asan Medical Center Seoul",
        "Yonsei University Severance Hospital",
        "Korea University Anam Hospital",
        "Catholic University Seoul St. Mary's Hospital",
        "Gachon University Gil Medical Center",
        "Ajou University Hospital Suwon",
        "Pusan National University Hospital",
        "Kyungpook National University Hospital Daegu",
        "National Cancer Center Korea Goyang",
        "Chonnam National University Hwasun Hospital",
    ],
    "BR": [
        "Instituto Nacional de Câncer Rio de Janeiro",
        "AC Camargo Cancer Center São Paulo",
        "Hospital Sírio-Libanês São Paulo",
        "Hospital Israelita Albert Einstein São Paulo",
        "Hospital das Clínicas FMUSP",
        "Instituto do Câncer do Estado de São Paulo",
        "Hospital Alemão Oswaldo Cruz",
        "Hospital São Paulo UNIFESP",
        "Hospital de Câncer de Barretos",
        "Hospital Erasto Gaertner Curitiba",
        "Hospital de Clínicas de Porto Alegre",
        "Santa Casa de Porto Alegre",
        "Hospital Mater Dei Belo Horizonte",
        "Hospital das Clínicas UFMG",
        "Hospital Aristides Maltez Salvador",
    ],
}

FIRST_NAMES = [
    "James", "Sarah", "Michael", "Emily", "David", "Jennifer", "Robert", "Lisa",
    "William", "Karen", "Thomas", "Jessica", "Charles", "Patricia", "Mark", "Linda",
    "Daniel", "Barbara", "Paul", "Susan", "Andrew", "Nancy", "Kevin", "Margaret",
    "Hiroshi", "Yuki", "Kenji", "Akiko", "Raj", "Priya", "Wei", "Mei",
    "Friedrich", "Ingrid", "Hans", "Brigitte", "Jean-Pierre", "Marie", "Philippe", "Claire",
    "Giovanni", "Francesca", "Carlos", "Isabel", "Elena", "Stefan",
]

LAST_NAMES = [
    "Caldwell", "Morrison", "Anderson", "Thompson", "Martinez", "Garcia", "Wilson",
    "Taylor", "Brown", "Davis", "Miller", "Jones", "Smith", "Johnson", "Williams",
    "Yamamoto", "Nakamura", "Suzuki", "Tanaka", "Watanabe",
    "Patel", "Sharma", "Singh", "Kumar", "Gupta",
    "Zhang", "Wang", "Li", "Chen", "Liu",
    "Müller", "Schmidt", "Schneider", "Fischer", "Weber",
    "Dupont", "Martin", "Bernard", "Thomas", "Laurent",
    "Rossi", "Ferrari", "Esposito", "Romano", "Ricci",
    "García", "Fernández", "López", "Martínez", "Sánchez",
    "Park", "Kim", "Lee", "Choi", "Jung",
    "Silva", "Santos", "Oliveira", "Souza", "Costa",
]

THERAPEUTIC_AREAS = [
    "oncology", "hematology", "cardiology", "neurology", "immunology",
    "infectious_disease", "endocrinology", "pulmonology", "gastroenterology",
    "rheumatology",
]


def random_pi():
    return f"Dr. {random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def random_therapeutic_areas(has_oncology_focus):
    if has_oncology_focus:
        areas = ["oncology"]
        extras = random.sample(
            [a for a in THERAPEUTIC_AREAS if a != "oncology"],
            k=random.randint(0, 2)
        )
        return areas + extras
    else:
        count = random.randint(1, 3)
        non_onc = [a for a in THERAPEUTIC_AREAS if a != "oncology"]
        areas = random.sample(non_onc, k=count)
        if random.random() < 0.15:
            areas.append("oncology")
        return areas


def performance_tier():
    r = random.random()
    if r < 0.20:
        return "top"
    elif r < 0.70:
        return "average"
    else:
        return "mediocre"


def generate_sites():
    sites = []
    site_counter = 1

    demo_countries = {"US", "DE", "FR", "UK", "JP", "BR"}
    oncology_budget = 10

    for country, cities, region, count in COUNTRY_BUCKETS:
        name_pool = HOSPITAL_NAMES_BY_COUNTRY[country]
        if count > len(name_pool):
            raise ValueError(
                f"Country {country} needs {count} sites but only has {len(name_pool)} unique names"
            )
        # Sample without replacement — guarantees no duplicate names within a country
        selected_names = random.sample(name_pool, count)

        for name in selected_names:
            site_id = f"SITE_{site_counter:03d}"
            city = random.choice(cities)
            pi = random_pi()

            in_demo_country = country in demo_countries
            has_oncology_focus = False
            if oncology_budget > 0 and in_demo_country and random.random() < 0.12:
                has_oncology_focus = True
                oncology_budget -= 1

            therapeutic_areas = random_therapeutic_areas(has_oncology_focus)
            avacare_member = random.random() < 0.60

            tier = performance_tier()
            if tier == "top":
                perf = round(random.uniform(0.85, 1.0), 2)
                screen_fail = round(random.uniform(0.10, 0.25), 2)
                past_trials = random.randint(25, 80)
                reg_complexity = round(random.uniform(0.1, 0.4), 2)
            elif tier == "average":
                perf = round(random.uniform(0.55, 0.85), 2)
                screen_fail = round(random.uniform(0.20, 0.40), 2)
                past_trials = random.randint(8, 30)
                reg_complexity = round(random.uniform(0.3, 0.6), 2)
            else:
                perf = round(random.uniform(0.20, 0.55), 2)
                screen_fail = round(random.uniform(0.35, 0.65), 2)
                past_trials = random.randint(1, 12)
                reg_complexity = round(random.uniform(0.5, 0.9), 2)

            if has_oncology_focus:
                perf = round(min(1.0, perf + random.uniform(0.08, 0.15)), 2)
                screen_fail = round(max(0.08, screen_fail - 0.05), 2)
                past_trials = max(past_trials, random.randint(30, 75))

            site = {
                "site_id": site_id,
                "name": name,
                "country": country,
                "city": city,
                "principal_investigator": pi,
                "therapeutic_areas": therapeutic_areas,
                "past_trial_count": past_trials,
                "avg_enrollment_performance": perf,
                "avg_screen_failure_rate": screen_fail,
                "regulatory_complexity_score": reg_complexity,
                "avacare_network_member": avacare_member,
            }
            sites.append(site)
            site_counter += 1

    # Shuffle for realism (same seed = same shuffle)
    random.shuffle(sites)

    # Renumber after shuffle
    for i, site in enumerate(sites, 1):
        site["site_id"] = f"SITE_{i:03d}"

    return sites


def write_seed_file(sites, path):
    all_names = [s["name"] for s in sites]
    if len(all_names) != len(set(all_names)):
        duplicates = [name for name, cnt in Counter(all_names).items() if cnt > 1]
        raise ValueError(f"Duplicate site names found after generation: {duplicates}")
    with open(path, "w") as f:
        yaml.dump(sites, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def main():
    sites = generate_sites()
    assert len(sites) == 200, f"Expected 200 sites, got {len(sites)}"

    write_seed_file(sites, OUTPUT_PATH)

    print(f"Generated {len(sites)} sites → {OUTPUT_PATH}")

    all_names = [s["name"] for s in sites]
    print(f"  Unique names: {len(set(all_names))} / {len(all_names)} ✓")

    print(f"  Site 1:   {sites[0]['site_id']} — {sites[0]['name']} ({sites[0]['country']})")
    print(f"  Site 100: {sites[99]['site_id']} — {sites[99]['name']} ({sites[99]['country']})")
    print(f"  Site 200: {sites[199]['site_id']} — {sites[199]['name']} ({sites[199]['country']})")

    oncology_sites = [s for s in sites if "oncology" in s["therapeutic_areas"]]
    deep_onc = [s for s in oncology_sites if s["avg_enrollment_performance"] >= 0.85]
    avacare_count = sum(1 for s in sites if s["avacare_network_member"])
    print(f"  Oncology sites: {len(oncology_sites)}, Top-performer oncology: {len(deep_onc)}")
    print(f"  Avacare members: {avacare_count} ({avacare_count/200*100:.0f}%)")


if __name__ == "__main__":
    main()
