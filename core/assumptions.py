"""Market and tax assumptions used by the RetireGuru engine.

All dollar thresholds are 2026 values. The engine indexes them each year by
the simulated inflation path (except items that are fixed in law, noted below).
Figures are rounded approximations meant for planning, not tax filing.
"""

BASE_YEAR = 2026

# ---------------------------------------------------------------------------
# Capital-market assumptions (nominal, annual, arithmetic)
# ---------------------------------------------------------------------------
ASSET_CLASSES = ["Stocks", "Bonds", "Real estate", "Cash"]

MARKET_DEFAULTS = {
    # key: (mean, std dev, period, proxy / source)
    "Stocks": (0.118, 0.195, "1928-2024", "S&P 500 total return (Damodaran, NYU Stern)"),
    "Bonds": (0.046, 0.077, "1928-2024", "10-year US Treasury total return (Damodaran)"),
    "Real estate": (0.100, 0.180, "1972-2024", "US equity REITs total return (FTSE Nareit), rounded"),
    "Cash": (0.033, 0.030, "1928-2024", "3-month US Treasury bills (Damodaran)"),
    "Inflation": (0.030, 0.039, "1928-2024", "CPI-U, BLS"),
    "SS COLA": (0.037, 0.028, "1975-2025", "Social Security COLA history, SSA"),
}

# Inflation is persistent: modelled as AR(1) with this year-to-year carry-over.
INFLATION_PERSISTENCE = 0.6

# Approximate correlation matrix of annual shocks.
# Order: Stocks, Bonds, Real estate, Cash, Inflation
CORR_LABELS = ["Stocks", "Bonds", "Real estate", "Cash", "Inflation"]
CORRELATION = [
    [1.00, 0.05, 0.55, -0.02, -0.05],
    [0.05, 1.00, 0.15, 0.25, -0.25],
    [0.55, 0.15, 1.00, 0.00, 0.10],
    [-0.02, 0.25, 0.00, 1.00, 0.45],
    [-0.05, -0.25, 0.10, 0.45, 1.00],
]

TAXABLE_DIVIDEND_YIELD = 0.02  # share of taxable-account balance paid as qualified dividends

# ---------------------------------------------------------------------------
# Federal income tax, 2026 (TCJA rates made permanent in 2025)
# ---------------------------------------------------------------------------
FILING_STATUSES = ["Single", "Married filing jointly", "Head of household"]
FS_KEY = {"Single": "single", "Married filing jointly": "mfj", "Head of household": "hoh"}

BRACKET_RATES = [0.10, 0.12, 0.22, 0.24, 0.32, 0.35, 0.37]
# Upper bound of each bracket except the last (37% has no top).
BRACKET_TOPS = {
    "single": [12_400, 50_400, 105_700, 201_775, 256_225, 640_600],
    "mfj": [24_800, 100_800, 211_400, 403_550, 512_450, 768_700],
    "hoh": [17_700, 67_450, 105_700, 201_750, 256_200, 640_600],
}

STD_DEDUCTION = {"single": 16_100, "mfj": 32_200, "hoh": 24_150}
ADDL_65_DEDUCTION = {"single": 2_050, "mfj": 1_650, "hoh": 2_050}  # per person 65+

# Temporary "senior bonus" deduction, tax years 2025-2028
SENIOR_BONUS = 6_000
SENIOR_BONUS_LAST_YEAR = 2028
SENIOR_BONUS_PHASEOUT_START = {"single": 75_000, "mfj": 150_000, "hoh": 75_000}
SENIOR_BONUS_PHASEOUT_RATE = 0.06

# Long-term capital gains / qualified dividends: top of 0% and 15% zones
LTCG_TOPS = {
    "single": (49_450, 545_500),
    "mfj": (98_900, 613_700),
    "hoh": (66_200, 579_600),
}

# Net investment income tax (thresholds fixed in law, not indexed)
NIIT_RATE = 0.038
NIIT_THRESHOLD = {"single": 200_000, "mfj": 250_000, "hoh": 200_000}

# Taxation of Social Security (thresholds fixed in law, not indexed)
SS_TAX_BASE = {"single": (25_000, 34_000), "mfj": (32_000, 44_000), "hoh": (25_000, 34_000)}

# Payroll taxes on wages
SS_WAGE_BASE = 184_500
SS_PAYROLL_RATE = 0.062
MEDICARE_PAYROLL_RATE = 0.0145
ADDL_MEDICARE_RATE = 0.009
ADDL_MEDICARE_THRESHOLD = {"single": 200_000, "mfj": 250_000, "hoh": 200_000}  # not indexed

# ---------------------------------------------------------------------------
# Medicare IRMAA, 2026 (based on MAGI from two years earlier)
# ---------------------------------------------------------------------------
PART_B_STANDARD_MONTHLY = 202.90
# (MAGI ceiling single, MAGI ceiling joint, Part B surcharge / month, Part D surcharge / month)
IRMAA_TIERS = [
    (109_000, 218_000, 0.00, 0.00),
    (137_000, 274_000, 81.20, 14.50),
    (171_000, 342_000, 202.90, 37.50),
    (205_000, 410_000, 324.60, 60.40),
    (500_000, 750_000, 446.30, 83.30),
    (float("inf"), float("inf"), 487.00, 91.00),
]

# ---------------------------------------------------------------------------
# Required minimum distributions - IRS Uniform Lifetime Table (2022+)
# ---------------------------------------------------------------------------
RMD_DIVISORS = {
    72: 27.4, 73: 26.5, 74: 25.5, 75: 24.6, 76: 23.7, 77: 22.9, 78: 22.0, 79: 21.1,
    80: 20.2, 81: 19.4, 82: 18.5, 83: 17.7, 84: 16.8, 85: 16.0, 86: 15.2, 87: 14.4,
    88: 13.7, 89: 12.9, 90: 12.2, 91: 11.5, 92: 10.8, 93: 10.1, 94: 9.5, 95: 8.9,
    96: 8.4, 97: 7.8, 98: 7.3, 99: 6.8, 100: 6.4, 101: 6.0, 102: 5.6, 103: 5.2,
    104: 4.9, 105: 4.6, 106: 4.3, 107: 4.1, 108: 3.9, 109: 3.7, 110: 3.5, 111: 3.4,
    112: 3.3, 113: 3.1, 114: 3.0, 115: 2.9, 116: 2.8, 117: 2.7, 118: 2.5, 119: 2.3,
    120: 2.0,
}


def rmd_start_age(birth_year: int) -> int:
    """SECURE 2.0: 73 for those born 1951-1959, 75 for 1960 or later."""
    if birth_year >= 1960:
        return 75
    if birth_year >= 1951:
        return 73
    return 72


def rmd_divisor(age: int) -> float:
    if age < 72:
        return 27.4
    return RMD_DIVISORS.get(min(age, 120), 2.0)


# ---------------------------------------------------------------------------
# Social Security claiming rules
# ---------------------------------------------------------------------------

def full_retirement_age(birth_year: int) -> float:
    if birth_year >= 1960:
        return 67.0
    if birth_year <= 1954:
        return 66.0
    return 66.0 + (birth_year - 1954) * 2 / 12


def own_benefit_factor(claim_age: float, fra: float) -> float:
    """Share of the full-retirement-age benefit received when claiming at claim_age."""
    months = round((fra - claim_age) * 12)
    if months > 0:  # early
        return 1 - (5 / 900) * min(months, 36) - (5 / 1200) * max(months - 36, 0)
    late_months = min(-months, round((70 - fra) * 12))
    return 1 + (8 / 1200) * late_months


def spousal_benefit_factor(claim_age: float, fra: float) -> float:
    """Share of the 50% spousal benefit received when claiming at claim_age (no delay credits)."""
    months = round((fra - claim_age) * 12)
    if months <= 0:
        return 1.0
    return 1 - (25 / 3600) * min(months, 36) - (5 / 1200) * max(months - 36, 0)
