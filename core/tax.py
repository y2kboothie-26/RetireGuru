"""Vectorised US federal tax helpers (NumPy arrays over simulations).

Every function takes arrays of shape (n,) and an `idx` array (cumulative
inflation since 2026) used to index the brackets that are inflation-adjusted.
`fs` is an array of filing-status keys per simulation is avoided: within one
simulated year every path shares the same filing status, so `fs` is a string.
"""
import numpy as np

from . import assumptions as A


def _overlap(lo_a, hi_a, lo_b, hi_b):
    return np.clip(np.minimum(hi_a, hi_b) - np.maximum(lo_a, lo_b), 0, None)


def ordinary_tax(taxable_ordinary, fs, idx):
    tops = np.array(A.BRACKET_TOPS[fs])
    tax = np.zeros_like(taxable_ordinary)
    lo = np.zeros_like(taxable_ordinary)
    for i, rate in enumerate(A.BRACKET_RATES):
        hi = tops[i] * idx if i < len(tops) else np.full_like(lo, np.inf)
        tax += rate * _overlap(lo, hi, 0, taxable_ordinary)
        lo = hi
    return tax


def marginal_rate(taxable_ordinary, fs, idx):
    tops = np.array(A.BRACKET_TOPS[fs])
    rate = np.full_like(taxable_ordinary, A.BRACKET_RATES[-1])
    for i in reversed(range(len(tops))):
        rate = np.where(taxable_ordinary <= tops[i] * idx, A.BRACKET_RATES[i], rate)
    return rate


def bracket_top(rate, fs, idx):
    """Top of the ordinary bracket with the given rate, inflation-indexed."""
    i = A.BRACKET_RATES.index(rate)
    return A.BRACKET_TOPS[fs][i] * idx


def capital_gains_tax(taxable_ordinary, taxable_gains, fs, idx):
    """0/15/20% on gains + qualified dividends, stacked on top of ordinary income."""
    t0, t15 = A.LTCG_TOPS[fs]
    start = taxable_ordinary
    end = taxable_ordinary + taxable_gains
    return 0.15 * _overlap(start, end, t0 * idx, t15 * idx) + 0.20 * _overlap(start, end, t15 * idx, np.inf)


def taxable_social_security(other_income, ss, fs):
    """IRS provisional-income formula (thresholds are not indexed in law)."""
    b1, b2 = A.SS_TAX_BASE[fs]
    pi = other_income + 0.5 * ss
    tier1 = np.minimum(0.5 * (pi - b1), 0.5 * ss)
    tier2 = np.minimum(0.85 * ss, 0.85 * (pi - b2) + np.minimum(0.5 * ss, 0.5 * (b2 - b1)))
    out = np.where(pi <= b1, 0.0, np.where(pi <= b2, tier1, tier2))
    return np.clip(out, 0, None)


def standard_deduction(fs, idx, n_over_65, year, magi):
    base = (A.STD_DEDUCTION[fs] + A.ADDL_65_DEDUCTION[fs] * n_over_65) * idx
    if year <= A.SENIOR_BONUS_LAST_YEAR and n_over_65 > 0:
        bonus = A.SENIOR_BONUS * n_over_65 - A.SENIOR_BONUS_PHASEOUT_RATE * np.clip(
            magi - A.SENIOR_BONUS_PHASEOUT_START[fs], 0, None
        )
        base = base + np.clip(bonus, 0, None)
    return base


def payroll_tax(wages, fs, idx):
    ss = A.SS_PAYROLL_RATE * np.minimum(wages, A.SS_WAGE_BASE * idx)
    med = A.MEDICARE_PAYROLL_RATE * wages
    addl = A.ADDL_MEDICARE_RATE * np.clip(wages - A.ADDL_MEDICARE_THRESHOLD[fs], 0, None)
    return ss + med + addl


def irmaa_annual_surcharge(magi_lookback, fs, idx, n_on_medicare):
    """Extra Part B + Part D premiums per year (above the standard premium)."""
    col = 1 if fs == "mfj" else 0
    surcharge = np.zeros_like(magi_lookback)
    tier = np.zeros_like(magi_lookback)
    lo = np.full_like(magi_lookback, -np.inf)
    for k, t in enumerate(A.IRMAA_TIERS):
        hi = t[col] * idx
        in_tier = (magi_lookback > lo) & (magi_lookback <= hi)
        surcharge = np.where(in_tier, (t[2] + t[3]) * 12 * idx, surcharge)
        tier = np.where(in_tier, k, tier)
        lo = hi
    return surcharge * n_on_medicare, tier


def irmaa_first_threshold(fs, idx):
    col = 1 if fs == "mfj" else 0
    return A.IRMAA_TIERS[0][col] * idx


def compute_year_tax(*, fs, idx, year, n_over_65, wages_taxable, wages_gross, ordinary_other,
                     qualified_div, gains, ss, state_rate):
    """Full federal + state + payroll tax for one year.

    ordinary_other: interest + pre-tax withdrawals + RMDs + Roth conversions.
    Returns dict of arrays.
    """
    non_ss_income = wages_taxable + ordinary_other + qualified_div + gains
    taxable_ss = taxable_social_security(non_ss_income, ss, fs)
    agi = non_ss_income + taxable_ss
    deduction = standard_deduction(fs, idx, n_over_65, year, agi)
    ordinary_agi = wages_taxable + ordinary_other + taxable_ss
    taxable_ordinary = np.clip(ordinary_agi - deduction, 0, None)
    taxable_total = np.clip(agi - deduction, 0, None)
    taxable_gains = np.clip(taxable_total - taxable_ordinary, 0, None)

    fed = ordinary_tax(taxable_ordinary, fs, idx) + capital_gains_tax(taxable_ordinary, taxable_gains, fs, idx)
    nii = qualified_div + gains  # interest is small in this model and left out of NIIT
    fed +=A.NIIT_RATE * np.minimum(nii, np.clip(agi - A.NIIT_THRESHOLD[fs], 0, None))
    state = state_rate * np.clip(agi - taxable_ss - deduction, 0, None)
    fica = payroll_tax(wages_gross, fs, idx)
    return {
        "fed": fed,
        "state": state,
        "fica": fica,
        "agi": agi,
        "taxable_ss": taxable_ss,
        "taxable_ordinary": taxable_ordinary,
        "taxable_income": taxable_total,
        "deduction": deduction,
    }
