"""
Data cleaning, normalization, deduplication keying, and missing-value helpers
for the Global Pandemic Intelligence System ingestion pipeline.
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Mapping, Optional, Tuple


_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"\s+")
_NULL_TOKENS = {"", "na", "n/a", "nan", "null", "none", "-", "--", "unknown", "suppressed", "ds"}

# ISO 3166-1 alpha-2 -> alpha-3 common public health mappings
ISO2_TO_ISO3: dict[str, str] = {
    "AF": "AFG", "AL": "ALB", "DZ": "DZA", "AR": "ARG", "AU": "AUS",
    "AT": "AUT", "BD": "BGD", "BE": "BEL", "BR": "BRA", "BG": "BGR",
    "CA": "CAN", "CL": "CHL", "CN": "CHN", "CO": "COL", "CD": "COD",
    "CR": "CRI", "HR": "HRV", "CU": "CUB", "CZ": "CZE", "DK": "DNK",
    "DO": "DOM", "EC": "ECU", "EG": "EGY", "ET": "ETH", "FI": "FIN",
    "FR": "FRA", "DE": "DEU", "GH": "GHA", "GR": "GRC", "GT": "GTM",
    "HT": "HTI", "HN": "HND", "HU": "HUN", "IN": "IND", "ID": "IDN",
    "IR": "IRN", "IQ": "IRQ", "IE": "IRL", "IL": "ISR", "IT": "ITA",
    "JP": "JPN", "JO": "JOR", "KE": "KEN", "KR": "KOR", "KW": "KWT",
    "LB": "LBN", "LR": "LBR", "LY": "LBY", "MG": "MDG", "MW": "MWI",
    "MY": "MYS", "ML": "MLI", "MX": "MEX", "MA": "MAR", "MZ": "MOZ",
    "MM": "MMR", "NP": "NPL", "NL": "NLD", "NZ": "NZL", "NE": "NER",
    "NG": "NGA", "NO": "NOR", "PK": "PAK", "PA": "PAN", "PE": "PER",
    "PH": "PHL", "PL": "POL", "PT": "PRT", "QA": "QAT", "RO": "ROU",
    "RU": "RUS", "RW": "RWA", "SA": "SAU", "SN": "SEN", "RS": "SRB",
    "SL": "SLE", "SG": "SGP", "SO": "SOM", "ZA": "ZAF", "SS": "SSD",
    "ES": "ESP", "LK": "LKA", "SD": "SDN", "SE": "SWE", "CH": "CHE",
    "SY": "SYR", "TW": "TWN", "TZ": "TZA", "TH": "THA", "TN": "TUN",
    "TR": "TUR", "UG": "UGA", "UA": "UKR", "AE": "ARE", "GB": "GBR",
    "UK": "GBR", "US": "USA", "UY": "URY", "VE": "VEN", "VN": "VNM",
    "YE": "YEM", "ZM": "ZMB", "ZW": "ZWE",
}

COUNTRY_ALIAS_TO_ISO3: dict[str, tuple[str, str]] = {
    "UNITED STATES": ("USA", "United States"),
    "UNITED STATES OF AMERICA": ("USA", "United States"),
    "USA": ("USA", "United States"),
    "US RESIDENTS": ("USA", "United States"),
    "INDIA": ("IND", "India"),
    "UNITED KINGDOM": ("GBR", "United Kingdom"),
    "GREAT BRITAIN": ("GBR", "United Kingdom"),
    "UK": ("GBR", "United Kingdom"),
    "ENGLAND": ("GBR", "United Kingdom"),
    "GERMANY": ("DEU", "Germany"),
    "FRANCE": ("FRA", "France"),
    "ITALY": ("ITA", "Italy"),
    "SPAIN": ("ESP", "Spain"),
    "BRAZIL": ("BRA", "Brazil"),
    "CHINA": ("CHN", "China"),
    "PEOPLE'S REPUBLIC OF CHINA": ("CHN", "China"),
    "JAPAN": ("JPN", "Japan"),
    "AUSTRALIA": ("AUS", "Australia"),
    "SOUTH AFRICA": ("ZAF", "South Africa"),
    "CANADA": ("CAN", "Canada"),
    "MEXICO": ("MEX", "Mexico"),
    "NIGERIA": ("NGA", "Nigeria"),
    "KENYA": ("KEN", "Kenya"),
    "UGANDA": ("UGA", "Uganda"),
    "MALAWI": ("MWI", "Malawi"),
    "DEMOCRATIC REPUBLIC OF THE CONGO": ("COD", "Democratic Republic of the Congo"),
    "DR CONGO": ("COD", "Democratic Republic of the Congo"),
    "REPUBLIC OF KOREA": ("KOR", "South Korea"),
    "SOUTH KOREA": ("KOR", "South Korea"),
    "RUSSIAN FEDERATION": ("RUS", "Russia"),
    "RUSSIA": ("RUS", "Russia"),
    "INDONESIA": ("IDN", "Indonesia"),
    "PAKISTAN": ("PAK", "Pakistan"),
    "BANGLADESH": ("BGD", "Bangladesh"),
    "THAILAND": ("THA", "Thailand"),
    "VIET NAM": ("VNM", "Vietnam"),
    "VIETNAM": ("VNM", "Vietnam"),
    "PHILIPPINES": ("PHL", "Philippines"),
    "EGYPT": ("EGY", "Egypt"),
    "ETHIOPIA": ("ETH", "Ethiopia"),
    "TANZANIA": ("TZA", "Tanzania"),
    "UNITED REPUBLIC OF TANZANIA": ("TZA", "Tanzania"),
    "COLOMBIA": ("COL", "Colombia"),
    "ARGENTINA": ("ARG", "Argentina"),
    "PERU": ("PER", "Peru"),
    "CHILE": ("CHL", "Chile"),
    "SAUDI ARABIA": ("SAU", "Saudi Arabia"),
    "TURKEY": ("TUR", "Turkey"),
    "TÜRKIYE": ("TUR", "Turkey"),
    "UKRAINE": ("UKR", "Ukraine"),
    "POLAND": ("POL", "Poland"),
    "NETHERLANDS": ("NLD", "Netherlands"),
    "SWEDEN": ("SWE", "Sweden"),
    "SWITZERLAND": ("CHE", "Switzerland"),
    "SINGAPORE": ("SGP", "Singapore"),
    "NEW ZEALAND": ("NZL", "New Zealand"),
}

AGGREGATE_REGION_CODES: dict[str, str] = {
    "OWID_WRL": "Global",
    "WRL": "Global",
    "GLOBAL": "Global",
    "OWID_AFR": "Africa",
    "OWID_ASI": "Asia",
    "OWID_EUR": "Europe",
    "OWID_EUN": "European Union",
    "OWID_NAM": "North America",
    "OWID_SAM": "South America",
    "OWID_OCE": "Oceania",
    "OWID_HIC": "High Income Countries",
    "OWID_LIC": "Low Income Countries",
}

DISEASE_CANONICAL_RULES: list[tuple[tuple[str, ...], str, Optional[str]]] = [
    (("covid-19", "covid 19", "covid19", "sars-cov-2", "coronavirus disease"), "COVID-19", "SARS-CoV-2"),
    (("h5n1", "avian influenza", "bird flu"), "Avian Influenza A(H5N1)", "Influenza A virus subtype H5N1"),
    (("h1n1", "swine flu", "influenza a"), "Influenza A", "Influenza A virus"),
    (("cholera", "vibrio cholerae"), "Cholera", "Vibrio cholerae"),
    (("mpox", "monkeypox"), "Mpox", "Monkeypox virus"),
    (("nipah",), "Nipah virus disease", "Nipah virus"),
    (("marburg",), "Marburg virus disease", "Marburg virus"),
    (("ebola",), "Ebola virus disease", "Ebolavirus"),
    (("yellow fever",), "Yellow Fever", "Yellow fever virus"),
    (("dengue",), "Dengue", "Dengue virus"),
    (("measles",), "Measles", "Measles morbillivirus"),
    (("malaria",), "Malaria", "Plasmodium"),
    (("polio", "poliomyelitis"), "Poliomyelitis", "Poliovirus"),
    (("mers", "mers-cov"), "MERS-CoV", "MERS Coronavirus"),
    (("lassa",), "Lassa fever", "Lassa mammarenavirus"),
    (("zika",), "Zika virus disease", "Zika virus"),
    (("chikungunya",), "Chikungunya", "Chikungunya virus"),
    (("meningococcal", "meningitis"), "Meningococcal disease", "Neisseria meningitidis"),
    (("tuberculosis",), "Tuberculosis", "Mycobacterium tuberculosis"),
    (("pertussis", "whooping cough"), "Pertussis", "Bordetella pertussis"),
    (("anthrax",), "Anthrax", "Bacillus anthracis"),
]


def clean_text(value: Any, max_len: Optional[int] = None) -> Optional[str]:
    """Strips HTML tags, unescapes entities, collapses whitespace, and maps null tokens to None."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value)
    text = html.unescape(_HTML_TAG_RE.sub(" ", text))
    text = _MULTI_SPACE_RE.sub(" ", text).strip()
    if text.lower() in _NULL_TOKENS:
        return None
    if max_len and len(text) > max_len:
        return text[:max_len].rstrip()
    return text


def clean_optional_int(value: Any, allow_negative: bool = False) -> Optional[int]:
    """
    Parses integers safely while keeping missing/null/suppressed values as None.
    Never invents zeroes for uncollected values.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if (allow_negative or value >= 0) else 0
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        parsed = int(round(value))
        return parsed if (allow_negative or parsed >= 0) else 0
    cleaned = clean_text(value)
    if cleaned is None:
        return None
    cleaned = cleaned.replace(",", "")
    try:
        parsed = int(float(cleaned))
        if not allow_negative and parsed < 0:
            return 0
        return parsed
    except (ValueError, OverflowError):
        return None


def clean_optional_float(value: Any, allow_negative: bool = False) -> Optional[float]:
    """Parses floating-point metrics cleanly, returning None for missing or invalid tokens."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        val = float(value)
        return val if (allow_negative or val >= 0.0) else 0.0
    cleaned = clean_text(value)
    if cleaned is None:
        return None
    cleaned = cleaned.replace(",", "")
    try:
        val = float(cleaned)
        if math.isnan(val) or math.isinf(val):
            return None
        if not allow_negative and val < 0.0:
            return 0.0
        return val
    except ValueError:
        return None


def normalize_country(
    raw_code: Any = None,
    raw_name: Any = None,
    registered_countries: Optional[Mapping[str, Any]] = None,
) -> Tuple[Optional[str], str]:
    """
    Normalizes country codes (ISO-2 / ISO-3 / OWID aggregate) and names.
    Returns (iso3_code_or_none, canonical_country_or_region_name).
    """
    code_clean = clean_text(raw_code)
    name_clean = clean_text(raw_name)

    code_upper = code_clean.upper() if code_clean else ""
    name_upper = name_clean.upper() if name_clean else ""

    if code_upper in AGGREGATE_REGION_CODES:
        return None, AGGREGATE_REGION_CODES[code_upper]

    # Build lookup by country name if DB countries map is provided
    db_name_lookup: dict[str, tuple[str, str]] = {}
    if registered_countries:
        for iso3, obj in registered_countries.items():
            c_name = getattr(obj, "name", None)
            if c_name:
                db_name_lookup[c_name.strip().upper()] = (iso3.upper(), c_name)

    # 1. Exact ISO-3 match
    if len(code_upper) == 3 and code_upper.isalpha():
        if registered_countries and code_upper in registered_countries:
            obj = registered_countries[code_upper]
            return code_upper, getattr(obj, "name", name_clean or code_upper)
        for alias_code, alias_name in COUNTRY_ALIAS_TO_ISO3.values():
            if alias_code == code_upper:
                return code_upper, name_clean or alias_name
        return code_upper, name_clean or code_upper

    # 2. ISO-2 -> ISO-3 match
    if len(code_upper) == 2 and code_upper in ISO2_TO_ISO3:
        iso3 = ISO2_TO_ISO3[code_upper]
        if registered_countries and iso3 in registered_countries:
            return iso3, getattr(registered_countries[iso3], "name", name_clean or iso3)
        if not name_clean:
            for alias_code, alias_name in COUNTRY_ALIAS_TO_ISO3.values():
                if alias_code == iso3:
                    return iso3, alias_name
        return iso3, name_clean or iso3

    # 3. Name match against registered countries or canonical alias table
    if name_upper in db_name_lookup:
        return db_name_lookup[name_upper]
    if name_upper in COUNTRY_ALIAS_TO_ISO3:
        iso3, canonical = COUNTRY_ALIAS_TO_ISO3[name_upper]
        if registered_countries and iso3 in registered_countries:
            return iso3, getattr(registered_countries[iso3], "name", canonical)
        return iso3, canonical

    # Substring fallback on WHO DON titles like "Influenza A(H5N1) - United States of America"
    for alias, (iso3, canonical) in COUNTRY_ALIAS_TO_ISO3.items():
        if alias in name_upper:
            return iso3, canonical

    return None, name_clean or (code_upper if code_upper else "Global")


def normalize_disease(
    raw_disease: Any = None,
    text_hint: Any = None,
) -> Tuple[str, Optional[str]]:
    """
    Normalizes disease names and maps known pathogens cleanly.
    """
    primary = clean_text(raw_disease) or ""
    hint = clean_text(text_hint) or ""
    combined = f"{primary} {hint}".strip().lower()

    for keywords, canonical, pathogen in DISEASE_CANONICAL_RULES:
        if any(kw in combined for kw in keywords):
            return canonical, pathogen

    if primary:
        return primary[:100], None
    return "Unspecified Communicable Disease", None


def normalize_date(
    raw_date: Any = None,
    year: Any = None,
    week: Any = None,
    allow_future: bool = False,
) -> Tuple[Optional[date], str]:
    """
    Parses ISO timestamps, YYYY-MM-DD, MM/DD/YYYY, annual YYYY, and MMWR/ISO year+week
    into a normalized observation date and granularity ('DAY', 'WEEK', or 'YEAR').
    """
    today_utc = datetime.now(timezone.utc).date()
    max_allowed = today_utc + timedelta(days=1)

    parsed_date: Optional[date] = None
    granularity = "DAY"

    cleaned = clean_text(raw_date)
    if cleaned:
        # Handle ISO timestamp or date string
        iso_candidate = cleaned.replace("Z", "+00:00")
        try:
            dt_obj = datetime.fromisoformat(iso_candidate)
            parsed_date = dt_obj.date()
        except ValueError:
            for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
                try:
                    parsed_date = datetime.strptime(cleaned[:19], fmt).date()
                    break
                except ValueError:
                    continue

        # Handle annual string like "2024"
        if parsed_date is None and re.fullmatch(r"\d{4}", cleaned):
            yr = int(cleaned)
            if 1900 <= yr <= 2100:
                parsed_date = date(yr, 1, 1)
                granularity = "YEAR"

    elif year is not None:
        yr_int = clean_optional_int(year)
        wk_int = clean_optional_int(week)
        if yr_int and 1900 <= yr_int <= 2100:
            if wk_int and 1 <= wk_int <= 53:
                try:
                    parsed_date = date.fromisocalendar(yr_int, min(wk_int, 52), 1)
                    granularity = "WEEK"
                except ValueError:
                    parsed_date = None
            else:
                parsed_date = date(yr_int, 1, 1)
                granularity = "YEAR"

    if parsed_date is None:
        return None, granularity

    if not allow_future and parsed_date > max_allowed:
        return None, granularity

    return parsed_date, granularity


def compute_record_keys(
    source_name: str,
    observation_date: date,
    country_or_region: str,
    disease: str,
    metrics: Mapping[str, Any],
) -> Tuple[str, str]:
    """
    Returns deterministic (record_key, content_hash) SHA-256 hex digests for deduplication
    and change detection.
    """
    key_material = (
        f"{source_name.strip().lower()}|"
        f"{observation_date.isoformat()}|"
        f"{country_or_region.strip().lower()}|"
        f"{disease.strip().lower()}"
    )
    record_key = hashlib.sha256(key_material.encode("utf-8")).hexdigest()

    normalized_metrics = json.dumps(metrics, sort_keys=True, default=str)
    content_hash = hashlib.sha256(f"{key_material}|{normalized_metrics}".encode("utf-8")).hexdigest()
    return record_key, content_hash
