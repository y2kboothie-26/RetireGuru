"""Monte Carlo retirement engine.

Each simulation is one possible future: a path of asset returns and inflation
drawn from the capital-market assumptions. Every year the engine collects
income (wages, Social Security, RMDs), pays living expenses, taxes and
Medicare IRMAA surcharges, and draws any shortfall from the accounts in the
order set by the withdrawal strategy. All simulations run at once as NumPy
vectors, and every strategy sees the same market paths so they can be compared
fairly.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import assumptions as A
from . import tax as T

STRATEGIES = {
    "conventional": "Conventional: cash, then taxable, then pre-tax, then Roth",
    "proportional": "Proportional: a slice from every account each year",
    "bracket": "Tax-smart: conventional order plus bracket-fill Roth conversions",
}
STRATEGY_SHORT = {
    "conventional": "Conventional",
    "proportional": "Proportional",
    "bracket": "Tax-smart (Roth conversions)",
}
ACCOUNTS = ["Checking / savings", "Taxable brokerage", "Pre-tax (IRA / 401k)", "Roth IRA"]
HEIR_TAX_RATE = 0.24  # assumed tax rate heirs pay on inherited pre-tax money


@dataclass(frozen=True)
class Plan:
    current_year: int = A.BASE_YEAR
    age: int = 55
    filing: str = "Married filing jointly"
    spouse_age: int = 53
    income: float = 150_000.0
    pretax_contrib: float = 23_500.0
    roth_contrib: float = 0.0
    net_wealth: float = 1_000_000.0
    acct_mix: tuple = (0.05, 0.25, 0.60, 0.10)  # cash, taxable, pre-tax, Roth
    taxable_basis_pct: float = 0.60
    alloc: tuple = (0.60, 0.30, 0.05, 0.05)  # stocks, bonds, real estate, cash
    retire_age: int = 65
    expenses: float = 95_000.0
    survivor_expense_pct: float = 0.75
    ss_user_monthly: float = 3_000.0
    ss_user_claim: int = 67
    ss_spouse_monthly: float = 1_800.0
    ss_spouse_claim: int = 67
    longevity_user: int = 90
    longevity_spouse: int = 90
    state_rate: float = 0.05
    fee: float = 0.002
    conv_rate: float = 0.22
    irmaa_guard: bool = True
    # (mean, sd) for Stocks, Bonds, Real estate, Cash, Inflation
    market: tuple = tuple((v[0], v[1]) for k, v in A.MARKET_DEFAULTS.items() if k != "SS COLA")
    cola_spread: float = 0.0
    n_sims: int = 10_000
    seed: int = 2026

    @property
    def married(self) -> bool:
        return self.filing == "Married filing jointly"

    @property
    def birth_year(self) -> int:
        return self.current_year - self.age

    @property
    def spouse_birth_year(self) -> int:
        return self.current_year - self.spouse_age

    @property
    def years(self) -> int:
        y = self.longevity_user - self.age
        if self.married:
            y = max(y, self.longevity_spouse - self.spouse_age)
        return max(y, 1) + 1

    @property
    def balances(self):
        return [self.net_wealth * w for w in self.acct_mix]


# ---------------------------------------------------------------------------
# Market paths
# ---------------------------------------------------------------------------

def draw_market(plan: Plan):
    """Correlated annual returns (lognormal) and AR(1) inflation, shape (N, Y)."""
    n, y = plan.n_sims, plan.years
    rng = np.random.default_rng(plan.seed)
    chol = np.linalg.cholesky(np.array(A.CORRELATION))
    z = rng.standard_normal((n, y, 5)) @ chol.T

    m = np.array([p[0] for p in plan.market[:4]])
    s = np.array([p[1] for p in plan.market[:4]])
    sig = np.sqrt(np.log(1 + s**2 / (1 + m) ** 2))
    mu = np.log(1 + m) - sig**2 / 2
    rets = np.exp(mu + sig * z[..., :4]) - 1

    infl_mu, infl_sd = plan.market[4]
    phi = A.INFLATION_PERSISTENCE
    eps_sd = infl_sd * np.sqrt(1 - phi**2)
    infl = np.empty((n, y))
    prev = np.full(n, infl_mu)
    for t in range(y):
        prev = infl_mu + phi * (prev - infl_mu) + eps_sd * z[:, t, 4]
        infl[:, t] = prev
    infl = np.clip(infl, -0.10, 0.25)

    # COLA each January follows the prior year's CPI (never negative).
    cola = np.concatenate([np.full((n, 1), infl_mu), infl[:, :-1]], axis=1) + plan.cola_spread
    cola = np.clip(cola, 0, None)
    return rets, infl, cola


# ---------------------------------------------------------------------------
# Social Security (deterministic in today's dollars; COLA applied later)
# ---------------------------------------------------------------------------

def social_security_real(plan: Plan):
    y = plan.years
    ss_u = np.zeros(y)
    ss_s = np.zeros(y)
    fra_u = A.full_retirement_age(plan.birth_year)
    ben_u = plan.ss_user_monthly * 12 * A.own_benefit_factor(plan.ss_user_claim, fra_u)
    if plan.married:
        fra_s = A.full_retirement_age(plan.spouse_birth_year)
        ben_s = plan.ss_spouse_monthly * 12 * A.own_benefit_factor(plan.ss_spouse_claim, fra_s)
        spousal_u = max(0.0, 0.5 * plan.ss_spouse_monthly * 12 * A.spousal_benefit_factor(plan.ss_user_claim, fra_u) - ben_u)
        spousal_s = max(0.0, 0.5 * plan.ss_user_monthly * 12 * A.spousal_benefit_factor(plan.ss_spouse_claim, fra_s) - ben_s)
        # benefit the survivor can step up to
        dec_u = ben_u if plan.longevity_user >= plan.ss_user_claim else plan.ss_user_monthly * 12
        dec_s = ben_s if plan.longevity_spouse >= plan.ss_spouse_claim else plan.ss_spouse_monthly * 12
    for t in range(y):
        au = plan.age + t
        alive_u = au <= plan.longevity_user
        claimed_u = au >= plan.ss_user_claim
        if not plan.married:
            ss_u[t] = ben_u if (alive_u and claimed_u) else 0.0
            continue
        as_ = plan.spouse_age + t
        alive_s = as_ <= plan.longevity_spouse
        claimed_s = as_ >= plan.ss_spouse_claim
        if alive_u and alive_s:
            if claimed_u:
                ss_u[t] = ben_u + (spousal_u if claimed_s else 0.0)
            if claimed_s:
                ss_s[t] = ben_s + (spousal_s if claimed_u else 0.0)
        elif alive_u:
            ss_u[t] = max(ben_u if claimed_u else 0.0, dec_s if claimed_u or au >= 67 else 0.0)
        elif alive_s:
            ss_s[t] = max(ben_s if claimed_s else 0.0, dec_u if claimed_s or as_ >= 67 else 0.0)
    return ss_u, ss_s


# ---------------------------------------------------------------------------
# Withdrawal allocation
# ---------------------------------------------------------------------------

def _allocate(need, bals, strategy):
    """Split a positive need across [cash, taxable, pre-tax, Roth] balances."""
    need = np.clip(need, 0, None)
    out = [np.zeros_like(need) for _ in bals]
    if strategy == "proportional":
        total = sum(bals)
        share = np.where(total > 0, np.minimum(need / np.where(total > 0, total, 1), 1.0), 0.0)
        return [b * share for b in bals]
    remaining = need
    for i, b in enumerate(bals):
        take = np.minimum(remaining, b)
        out[i] = take
        remaining = remaining - take
    return out


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

def simulate(plan: Plan, strategy: str, draws, record: bool = False):
    rets, infl, cola = draws
    n, y = infl.shape
    fs_base = A.FS_KEY[plan.filing]
    alloc = np.array(plan.alloc)
    r_port = rets @ alloc - plan.fee
    r_cash = rets[..., 3]

    idx = np.ones((n, y + 1))
    idx[:, 1:] = np.cumprod(1 + infl, axis=1)
    cola_idx = np.ones((n, y))
    cola_idx[:, 1:] = np.cumprod(1 + cola[:, 1:], axis=1)

    ss_u_real, ss_s_real = social_security_real(plan)
    rmd_age_u = A.rmd_start_age(plan.birth_year)
    rmd_age_s = A.rmd_start_age(plan.spouse_birth_year) if plan.married else rmd_age_u

    b0 = plan.balances
    C = np.full(n, b0[0])
    TX = np.full(n, b0[1])
    B = TX * plan.taxable_basis_pct
    P = np.full(n, b0[2])
    R = np.full(n, b0[3])

    total_real = np.zeros((n, y + 1), dtype=np.float32)
    pretax_real = np.zeros((n, y + 1), dtype=np.float32)
    tax_real = np.zeros((n, y), dtype=np.float32)
    irmaa_real = np.zeros((n, y), dtype=np.float32)
    conv_real = np.zeros((n, y), dtype=np.float32)
    rmd_real = np.zeros((n, y), dtype=np.float32)
    total_real[:, 0] = C + TX + P + R
    pretax_real[:, 0] = P
    fail_age = np.full(n, np.inf)
    magi_hist = []
    magi_pre = np.full(n, max(plan.income - plan.pretax_contrib, 0.0))
    ledger = []

    for t in range(y):
        year = plan.current_year + t
        au = plan.age + t
        as_ = plan.spouse_age + t if plan.married else None
        alive_u = au <= plan.longevity_user
        alive_s = plan.married and as_ <= plan.longevity_spouse
        both = plan.married and alive_u and alive_s
        fs = fs_base if not plan.married else ("mfj" if both else "single")
        ix = idx[:, t]

        working = alive_u and au < plan.retire_age
        wages = plan.income * ix if working else np.zeros(n)
        pre_c = np.minimum(plan.pretax_contrib * ix, wages) if working else np.zeros(n)
        roth_c = plan.roth_contrib * ix if working else np.zeros(n)
        ss = (ss_u_real[t] + ss_s_real[t]) * cola_idx[:, t]

        owner_age = au if alive_u else as_
        owner_rmd_age = rmd_age_u if alive_u else rmd_age_s
        if owner_age >= owner_rmd_age:
            rmd = P / A.rmd_divisor(owner_age)
        else:
            rmd = np.zeros(n)
        P = P - rmd

        interest = C * np.clip(r_cash[:, t], 0, None)
        qdiv = TX * A.TAXABLE_DIVIDEND_YIELD
        n65 = int(alive_u and au >= 65) + int(bool(alive_s) and as_ >= 65)
        exp_nom = plan.expenses * ix * (plan.survivor_expense_pct if plan.married and not both else 1.0)

        lookback = magi_hist[t - 2] if t >= 2 else magi_pre * ix
        irmaa_cost, irmaa_tier = T.irmaa_annual_surcharge(lookback, fs, ix, n65)

        gain_frac = np.where(TX > 0, np.clip(1 - B / np.where(TX > 0, TX, 1), 0, 1), 0.0)
        conv_allowed = strategy == "bracket" and not working and owner_age < owner_rmd_age
        liquid = C + TX
        conv = np.zeros(n)
        w = [np.zeros(n)] * 4

        def taxes_for(w, conv):
            return T.compute_year_tax(
                fs=fs, idx=ix, year=year, n_over_65=n65,
                wages_taxable=wages - pre_c, wages_gross=wages,
                ordinary_other=interest + rmd + w[2] + conv,
                qualified_div=qdiv, gains=w[1] * gain_frac, ss=ss, state_rate=plan.state_rate,
            )

        for it in range(6):
            tx = taxes_for(w, conv)
            if conv_allowed and it < 5:
                top = T.bracket_top(plan.conv_rate, fs, ix)
                target = conv + (top - tx["taxable_ordinary"])
                if plan.irmaa_guard and owner_age >= 63:
                    cap = T.irmaa_first_threshold(fs, ix) * 0.98
                    target = np.minimum(target, conv + (cap - tx["agi"]))
                pay_cap = np.clip(liquid - 2 * exp_nom, 0, None) / 0.35
                conv = np.clip(np.minimum(target, np.minimum(pay_cap, P - w[2])), 0, None)
            need = exp_nom + irmaa_cost + tx["fed"] + tx["state"] + tx["fica"] + roth_c - (wages - pre_c + ss + rmd)
            w = _allocate(need, [C, TX, np.clip(P - conv, 0, None), R], strategy)

        tx = taxes_for(w, conv)
        need = exp_nom + irmaa_cost + tx["fed"] + tx["state"] + tx["fica"] + roth_c - (wages - pre_c + ss + rmd)
        w = _allocate(need, [C, TX, np.clip(P - conv, 0, None), R], strategy)
        surplus = np.clip(-need, 0, None)
        shortfall = np.clip(need, 0, None) - (w[0] + w[1] + w[2] + w[3])
        newly_failed = (shortfall > 1.0) & np.isinf(fail_age)
        fail_age = np.where(newly_failed, au, fail_age)

        # move money
        basis_ratio = np.where(TX > 0, B / np.where(TX > 0, TX, 1), 0)
        C = C - w[0]
        B = B - w[1] * basis_ratio
        TX = TX - w[1] + surplus
        B = B + surplus
        P = P - w[2] - conv + pre_c
        R = R - w[3] + conv + roth_c

        # growth (dividends reinvested add to basis)
        B = B + TX * A.TAXABLE_DIVIDEND_YIELD
        C = np.clip(C * (1 + r_cash[:, t]), 0, None)
        TX = np.clip(TX * (1 + r_port[:, t]), 0, None)
        B = np.clip(np.minimum(B, TX), 0, None)
        P = np.clip(P * (1 + r_port[:, t]), 0, None)
        R = np.clip(R * (1 + r_port[:, t]), 0, None)
        failed = ~np.isinf(fail_age)
        if failed.any():
            C, TX, B, P, R = (np.where(failed, 0, v) for v in (C, TX, B, P, R))

        magi_hist.append(tx["agi"])
        idx_end = idx[:, t + 1]
        total_real[:, t + 1] = (C + TX + P + R) / idx_end
        pretax_real[:, t + 1] = P / idx_end
        tax_real[:, t] = (tx["fed"] + tx["state"]) / ix
        irmaa_real[:, t] = irmaa_cost / ix
        conv_real[:, t] = conv / ix
        rmd_real[:, t] = rmd / ix

        if record:
            ledger.append({
                "Year": year,
                "Age": au,
                "Spouse age": as_ if plan.married else None,
                "Status": "Working" if working else ("Retired" if (alive_u or alive_s) else ""),
                "Wages": wages[0],
                "Pre-tax 401k contrib.": pre_c[0],
                "Social Security": ss[0],
                "RMD": rmd[0],
                "Roth conversion": conv[0],
                "From checking/savings": w[0][0],
                "From taxable": w[1][0],
                "From pre-tax": w[2][0],
                "From Roth": w[3][0],
                "Saved to taxable": surplus[0],
                "Living expenses": exp_nom[0],
                "IRMAA surcharge": irmaa_cost[0],
                "IRMAA tier": int(irmaa_tier[0]),
                "Federal tax": tx["fed"][0],
                "State tax": tx["state"][0],
                "Payroll tax": tx["fica"][0],
                "AGI / MAGI": tx["agi"][0],
                "Taxable income": tx["taxable_income"][0],
                "Marginal bracket": float(T.marginal_rate(tx["taxable_ordinary"], fs, ix)[0]),
                "Shortfall": max(shortfall[0], 0.0),
                "Portfolio return": r_port[0, t],
                "Inflation": infl[0, t],
                "Checking/savings bal.": C[0],
                "Taxable bal.": TX[0],
                "Pre-tax bal.": P[0],
                "Roth bal.": R[0],
                "Total (nominal)": C[0] + TX[0] + P[0] + R[0],
                "Total (today's $)": (C[0] + TX[0] + P[0] + R[0]) / idx_end[0],
                "Price index": ix[0],
            })

    idx_final = idx[:, -1]
    after_tax_estate = (C + TX + R + P * (1 - HEIR_TAX_RATE)) / idx_final
    disc = idx[:, :-1]
    return {
        "total_real": total_real,
        "pretax_real": pretax_real,
        "tax_real": tax_real,
        "irmaa_real": irmaa_real,
        "conv_real": conv_real,
        "rmd_real": rmd_real,
        "fail_age": fail_age,
        "success": np.isinf(fail_age),
        "ending_real": total_real[:, -1],
        "estate_real": after_tax_estate,
        "lifetime_tax_real": tax_real.sum(axis=1) + irmaa_real.sum(axis=1),
        "ledger": ledger,
        "price_index": idx.astype(np.float32),
        "_disc": disc,
    }


def run_all(plan: Plan):
    """Run every strategy on the same market paths. Returns (draws, results)."""
    draws = draw_market(plan)
    results = {s: simulate(plan, s, draws) for s in STRATEGIES}
    for r in results.values():
        r.pop("_disc", None)
        r.pop("ledger", None)
    return draws, results


def path_ledger(plan: Plan, strategy: str, draws, sim_index: int):
    """Re-run one simulated path with full year-by-year bookkeeping."""
    sub = tuple(d[sim_index:sim_index + 1] for d in draws)
    return simulate(plan, strategy, sub, record=True)["ledger"]


def percentile_path_index(result, pct: float) -> int:
    """Index of the simulation whose ending wealth sits at the given percentile."""
    order = np.argsort(result["ending_real"], kind="stable")
    k = int(np.clip(round(pct / 100 * (len(order) - 1)), 0, len(order) - 1))
    return int(order[k])
