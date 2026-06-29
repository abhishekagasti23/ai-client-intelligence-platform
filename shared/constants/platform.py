"""
Platform-wide constants for the AI Client Intelligence Platform.

These constants are shared across all modules and must never be duplicated.
Import from this module, never redefine locally.
"""
from __future__ import annotations

# ── Indian Geography ──────────────────────────────────────────────────────────

INDIAN_STATES: list[str] = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
]

TIER_1_CITIES: list[str] = [
    "Mumbai",
    "Delhi",
    "Bangalore",
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Kolkata",
    "Pune",
    "Ahmedabad",
    "Jaipur",
    "Surat",
    "Lucknow",
    "Kanpur",
    "Nagpur",
    "Indore",
    "Thane",
    "Bhopal",
    "Visakhapatnam",
    "Pimpri-Chinchwad",
    "Patna",
    "Vadodara",
    "Ghaziabad",
    "Ludhiana",
    "Agra",
    "Nashik",
    "Faridabad",
    "Meerut",
    "Rajkot",
    "Kalyan-Dombivali",
    "Vasai-Virar",
    "Varanasi",
    "Srinagar",
    "Dhanbad",
    "Jodhpur",
    "Amritsar",
    "Raipur",
    "Allahabad",
    "Prayagraj",
    "Coimbatore",
    "Jabalpur",
]

TIER_2_CITIES: list[str] = [
    "Kochi",
    "Thiruvananthapuram",
    "Kozhikode",
    "Mysuru",
    "Mangaluru",
    "Hubli-Dharwad",
    "Belagavi",
    "Vijayawada",
    "Warangal",
    "Tiruppur",
    "Salem",
    "Madurai",
    "Tiruchirappalli",
    "Guwahati",
    "Bhubaneswar",
    "Cuttack",
    "Rourkela",
    "Jamshedpur",
    "Ranchi",
    "Dehradun",
    "Chandigarh",
    "Jalandhar",
    "Gwalior",
    "Bikaner",
    "Udaipur",
    "Ajmer",
    "Kota",
    "Siliguri",
    "Asansol",
    "Durgapur",
]

# ── Business Categories (niches the platform targets) ─────────────────────────

TARGET_BUSINESS_NICHES: list[str] = [
    "dental_clinic",
    "gym_fitness",
    "restaurant",
    "hotel",
    "real_estate_agent",
    "interior_designer",
    "coaching_institute",
    "hospital_clinic",
    "law_firm",
    "ca_firm",
    "manufacturing",
    "retail_store",
    "salon_spa",
    "travel_agency",
    "event_management",
    "photography",
    "architect",
    "construction",
    "auto_dealer",
    "pharmacy",
]

# ── Discovery Sources ─────────────────────────────────────────────────────────

DISCOVERY_SOURCES: list[str] = [
    "google_maps",
    "justdial",
    "indiamart",
    "tradeindia",
    "google_search",
    "facebook",
    "instagram",
    "linkedin",
    "government_directory",
    "msme_directory",
]

# ── Supported Phone Country Codes ─────────────────────────────────────────────

SUPPORTED_COUNTRY_CODES: list[str] = ["IN", "US", "GB", "AE", "SG"]
DEFAULT_COUNTRY_CODE: str = "IN"

# ── Data Quality Thresholds ───────────────────────────────────────────────────

MIN_BUSINESS_NAME_LENGTH: int = 3
MAX_BUSINESS_NAME_LENGTH: int = 200
MIN_PHONE_DIGITS: int = 10
MAX_PHONE_DIGITS: int = 15

# ── Deduplication ─────────────────────────────────────────────────────────────

FINGERPRINT_COMPONENTS: list[str] = [
    "name_normalized",
    "phone_normalized",
    "city_normalized",
]

# ── Job Timeouts (seconds) ────────────────────────────────────────────────────

JOB_DEFAULT_TIMEOUT: int = 3600      # 1 hour
JOB_SCRAPING_TIMEOUT: int = 7200     # 2 hours
JOB_ENRICHMENT_TIMEOUT: int = 1800   # 30 minutes
JOB_AUDIT_TIMEOUT: int = 300         # 5 minutes
JOB_SCORING_TIMEOUT: int = 600       # 10 minutes

# ── Pagination ────────────────────────────────────────────────────────────────

DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100

# ── Cache TTLs (seconds) ──────────────────────────────────────────────────────

CACHE_TTL_SCRAPE_RESULT: int = 86400      # 24 hours
CACHE_TTL_BUSINESS_PROFILE: int = 3600    # 1 hour
CACHE_TTL_WEBSITE_ANALYSIS: int = 43200   # 12 hours
CACHE_TTL_COMPETITOR_ANALYSIS: int = 7200 # 2 hours
CACHE_TTL_LEAD_SCORE: int = 3600          # 1 hour
CACHE_TTL_USER_SESSION: int = 1800        # 30 minutes
