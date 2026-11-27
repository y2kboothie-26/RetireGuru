"""RetireGuru - Monte Carlo retirement planner (Streamlit app)."""
from __future__ import annotations

import html
from dataclasses import replace

import numpy as np
import pandas as pd
import streamlit as st

from core import assumptions as A
from core.simulation import (ACCOUNTS, STRATEGIES, STRATEGY_SHORT, Plan, path_ledger,
                             percentile_path_index, run_all, simulate, draw_market,
                             social_security_real)
from ui import assistant, charts, content
from ui.content import HELP, money
from ui.theme import THEMES, page_css

st.set_page_config(page_title="RetireGuru – Retirement Planner", page_icon="🧭", layout="wide",
                   initial_sidebar_state="expanded")

# ---------------------------------------------------------------------------
# Theme + print controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧭 RetireGuru")
    c1, c2 = st.columns(2)
    dark = c1.toggle("Dark mode", key="dark_mode", help="Switch between light and dark colours.")
    report_view = c2.toggle("Report view", key="report_view",
                            help="Shows all sections on one page so Print / PDF captures everything.")
MODE = "dark" if dark else "light"
TH = THEMES[MODE]
st.markdown(page_css(MODE), unsafe_allow_html=True)

with st.sidebar:
    st.iframe(
        f"""<button onclick="window.parent.print()" title="Print this page or save it as a PDF"
        style="width:100%;padding:8px 10px;border-radius:8px;border:1px solid {TH['border']};
        background:{TH['surface']};color:{TH['text']};font:600 14px system-ui,sans-serif;cursor:pointer">
        🖨️ Print / Save as PDF</button>
        <style>body{{margin:0;background:{TH['sidebar']}}}</style>""",
        height=42,
    )
    st.caption("Tip: turn on **Report view** first to print every section. In the print dialog, choose "
               "'Save as PDF' and enable background graphics.")

# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
D = Plan()
with st.sidebar.form("inputs"):
    st.markdown("**1. About you**")
    c1, c2 = st.columns(2)
    current_year = c1.number_input("Current year", 2024, 2040, D.current_year, help=HELP["current_year"])
    age = c2.number_input("Your age", 18, 95, D.age, help=HELP["age"])
    filing = st.selectbox("Tax filing status", A.FILING_STATUSES, index=1, help=HELP["filing"])
    c1, c2 = st.columns(2)
    spouse_age = c1.number_input("Spouse's age", 18, 95, D.spouse_age, help=HELP["spouse_age"] + " Ignored unless married filing jointly.")
    retire_age = c2.number_input("Retirement age", 30, 85, D.retire_age, help=HELP["retire_age"])
    c1, c2 = st.columns(2)
    longevity_user = c1.number_input("Plan to your age", 60, 110, 90, help=HELP["longevity"])
    longevity_spouse = c2.number_input("Spouse plan to age", 60, 110, 90, help=HELP["longevity"])

    st.markdown("**2. Income & spending**")
    income = st.number_input("Annual earned income, pre-tax ($)", 0, 10_000_000, int(D.income), step=5_000, help=HELP["income"])
    c1, c2 = st.columns(2)
    pretax_contrib = c1.number_input("401(k)/IRA contributions ($/yr)", 0, 200_000, int(D.pretax_contrib), step=500, help=HELP["pretax_contrib"])
    roth_contrib = c2.number_input("Roth contributions ($/yr)", 0, 200_000, int(D.roth_contrib), step=500, help=HELP["roth_contrib"])
    expenses = st.number_input("Annual living expenses, after-tax ($)", 0, 5_000_000, int(D.expenses), step=2_500, help=HELP["expenses"])
    c1, c2 = st.columns(2)
    survivor_pct = c1.number_input("Survivor spending (%)", 40, 100, 75, step=5, help=HELP["survivor_pct"])
    state_rate = c2.number_input("State income tax (%)", 0.0, 15.0, 5.0, step=0.25, help=HELP["state_rate"])

    st.markdown("**3. Social Security**")
    claim_ages = list(range(62, 71))
    c1, c2 = st.columns(2)
    ss_user = c1.number_input("Your benefit at FRA ($/mo)", 0, 6_000, int(D.ss_user_monthly), step=50, help=HELP["ss_benefit"])
    ss_user_claim = c2.selectbox("Your claiming age", claim_ages, index=claim_ages.index(67), help=HELP["ss_claim"])
    c1, c2 = st.columns(2)
    ss_spouse = c1.number_input("Spouse benefit at FRA ($/mo)", 0, 6_000, int(D.ss_spouse_monthly), step=50, help=HELP["ss_benefit"])
    ss_spouse_claim = c2.selectbox("Spouse claiming age", claim_ages, index=claim_ages.index(67), help=HELP["ss_claim"])

    st.markdown("**4. Savings by account**")
    net_wealth = st.number_input("Investable net worth ($)", 0, 100_000_000, int(D.net_wealth), step=25_000, help=HELP["net_wealth"])
    c1, c2 = st.columns(2)
    m_cash = c1.number_input("Checking/savings %", 0, 100, 5, help=HELP["acct_mix"])
    m_tax = c2.number_input("Taxable brokerage %", 0, 100, 25, help=HELP["acct_mix"])
    c1, c2 = st.columns(2)
    m_pre = c1.number_input("Pre-tax IRA/401k %", 0, 100, 60, help=HELP["acct_mix"])
    m_roth = c2.number_input("Roth IRA %", 0, 100, 10, help=HELP["acct_mix"])
    basis = st.slider("Cost basis of taxable account (%)", 0, 100, 60, help=HELP["basis"])

    st.markdown("**5. Asset mix**")
    c1, c2 = st.columns(2)
    a_stk = c1.number_input("Stocks %", 0, 100, 60, help=HELP["alloc"])
    a_bnd = c2.number_input("Bonds %", 0, 100, 30, help=HELP["alloc"])
    c1, c2 = st.columns(2)
    a_re = c1.number_input("Real estate (REITs) %", 0, 100, 5, help=HELP["alloc"])
    a_cash = c2.number_input("Cash %", 0, 100, 5, help=HELP["alloc"])

    st.markdown("**6. Tax-smart strategy**")
    conv_rate = st.selectbox("Roth conversions fill up to", ["12% bracket", "22% bracket", "24% bracket", "32% bracket"],
                             index=1, help=HELP["conv_rate"])
    irmaa_guard = st.checkbox("Keep conversions under the first IRMAA threshold", True, help=HELP["irmaa_guard"])

    with st.expander("Market assumptions (advanced)"):
        st.caption("Nominal annual averages and volatility (standard deviation). Defaults come from US history; "
                   "see the Assumptions tab.")
        market = []
        for label in ["Stocks", "Bonds", "Real estate", "Cash", "Inflation"]:
            m, s = A.MARKET_DEFAULTS[label][:2]
            c1, c2 = st.columns(2)
            mm = c1.number_input(f"{label} mean %", -5.0, 25.0, round(m * 100, 1), step=0.1, key=f"m_{label}")
            ss_ = c2.number_input(f"{label} vol. %", 0.0, 50.0, round(s * 100, 1), step=0.1, key=f"s_{label}")
            market.append((mm / 100, ss_ / 100))
        fee = st.number_input("Investment fees (%/yr)", 0.0, 3.0, 0.20, step=0.05, help=HELP["fee"])

    st.form_submit_button("▶  Run 10,000 simulations", width="stretch")

with st.sidebar:
    strategy = st.selectbox("Strategy shown in results", list(STRATEGIES), index=2,
                            format_func=lambda k: STRATEGY_SHORT[k], help=HELP["strategy"])

# validation / normalisation
errors = []
acct_total = m_cash + m_tax + m_pre + m_roth
alloc_total = a_stk + a_bnd + a_re + a_cash
if acct_total == 0:
    errors.append("Account mix adds up to 0%. Enter at least one account share.")
if alloc_total == 0:
    errors.append("Asset mix adds up to 0%. Enter at least one asset share.")
if longevity_user <= age:
    errors.append("'Plan to your age' must be greater than your current age.")
if errors:
    for e in errors:
        st.error(e)
    st.stop()

notes = []
if acct_total != 100:
    notes.append(f"Account mix added to {acct_total}%; it was scaled to 100%.")
if alloc_total != 100:
    notes.append(f"Asset mix added to {alloc_total}%; it was scaled to 100%.")
married = filing == "Married filing jointly"
if married and longevity_spouse <= spouse_age:
    longevity_spouse = spouse_age + 1

plan = Plan(
    current_year=int(current_year), age=int(age), filing=filing, spouse_age=int(spouse_age),
    income=float(income), pretax_contrib=float(pretax_contrib), roth_contrib=float(roth_contrib),
    net_wealth=float(net_wealth),
    acct_mix=tuple(v / acct_total for v in (m_cash, m_tax, m_pre, m_roth)),
    taxable_basis_pct=basis / 100,
    alloc=tuple(v / alloc_total for v in (a_stk, a_bnd, a_re, a_cash)),
    retire_age=int(retire_age), expenses=float(expenses), survivor_expense_pct=survivor_pct / 100,
    ss_user_monthly=float(ss_user), ss_user_claim=int(ss_user_claim),
    ss_spouse_monthly=float(ss_spouse) if married else 0.0, ss_spouse_claim=int(ss_spouse_claim),
    longevity_user=int(longevity_user), longevity_spouse=int(longevity_spouse),
    state_rate=state_rate / 100, fee=fee / 100, conv_rate=int(conv_rate.split("%")[0]) / 100,
    irmaa_guard=bool(irmaa_guard), market=tuple(market),
)


# ---------------------------------------------------------------------------
# Simulation (cached)
# ---------------------------------------------------------------------------
@st.cache_resource(max_entries=6, show_spinner=False)
def run_cached(key: str, _plan: Plan):
    return run_all(_plan)


@st.cache_data(max_entries=40, show_spinner=False)
def ledger_cached(key: str, strategy: str, sim_index: int, _plan: Plan, _draws):
    return pd.DataFrame(path_ledger(_plan, strategy, _draws, sim_index))


@st.cache_data(max_entries=6, show_spinner=False)
def levers_cached(key: str, strategy: str, _plan: Plan):
    small = replace(_plan, n_sims=2_000)
    def rate(p):
        return simulate(p, strategy, draw_market(p))["success"].mean() * 100
    base = rate(small)
    stocks = small.alloc[0]
    shift = min(0.2, stocks)
    tests = {
        "Retire 2 years later": replace(small, retire_age=small.retire_age + 2),
        "Spend 10% less": replace(small, expenses=small.expenses * 0.9),
        "Claim Social Security at 70": replace(small, ss_user_claim=70, ss_spouse_claim=max(small.ss_spouse_claim, 70) if small.married else small.ss_spouse_claim),
        "Move 20% of stocks to bonds": replace(small, alloc=(stocks - shift, small.alloc[1] + shift, small.alloc[2], small.alloc[3])),
        "Retire 2 years earlier": replace(small, retire_age=max(small.age, small.retire_age - 2)),
        "Spend 10% more": replace(small, expenses=small.expenses * 1.1),
    }
    return base, {k: rate(p) - base for k, p in tests.items()}


PLAN_KEY = repr(plan)
with st.spinner("Running 10,000 simulations for each strategy…"):
    draws, RES = run_cached(PLAN_KEY, plan)
    BASE_RATE, LEVERS = levers_cached(PLAN_KEY, strategy, plan)

R = RES[strategy]
Y = plan.years
AGES = np.arange(plan.age, plan.age + Y + 1)
YEAR_AGES = AGES[:-1]
SS_U, SS_S = social_security_real(plan)
RMD_AGE = A.rmd_start_age(plan.birth_year)


def ledger_for(strat: str, pct: int) -> pd.DataFrame:
    i = percentile_path_index(RES[strat], pct)
    return ledger_cached(PLAN_KEY, strat, i, plan, draws)


# ---------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------

def tip(text: str) -> str:
    return f'<span class="rg-tip" title="{html.escape(text)}">ⓘ</span>'


def tiles(items):
    cells = []
    for label, value, sub, help_text, status in items:
        status_html = ""
        if status:
            cls, icon, word = status
            status_html = f'<div class="rg-status {cls}">{icon} {word}</div>'
        cells.append(f'<div class="rg-tile"><div class="lbl">{html.escape(label)} {tip(help_text)}</div>'
                     f'<div class="val">{value}</div>{status_html}<div class="sub">{sub}</div></div>')
    st.html('<div class="rg-tiles">' + "".join(cells) + "</div>")


def card(title: str, body_md: str):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.markdown(body_md)


def html_table(df: pd.DataFrame, money_cols=(), pct_cols=(), row_class=None) -> str:
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = []
    for i, row in enumerate(df.itertuples(index=False)):
        tds = []
        for col, v in zip(df.columns, row):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                s = ""
            elif col in money_cols:
                s = "–" if abs(v) < 0.5 else f"${v:,.0f}"
            elif col in pct_cols:
                s = f"{v:.1%}"
            elif isinstance(v, float):
                s = f"{v:,.0f}"
            else:
                s = html.escape(str(v))
            tds.append(f"<td>{s}</td>")
        cls = f' class="{row_class[i]}"' if row_class is not None and row_class[i] else ""
        body.append(f"<tr{cls}>" + "".join(tds) + "</tr>")
    return (f'<div class="rg-table-wrap"><table class="rg-table"><thead><tr>{head}</tr></thead>'
            f"<tbody>{''.join(body)}</tbody></table></div>")


def plot(fig):
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def success_status(pct):
    if pct >= 85:
        return ("rg-good", "✓", "On track")
    if pct >= 70:
        return ("rg-warn", "!", "Some risk")
    return ("rg-crit", "✕", "At risk")


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.html('<div class="rg-hero"><h1>🧭 RetireGuru</h1><span>Monte Carlo retirement planner · 10,000 simulated futures</span></div>')
for n in notes:
    st.caption("ℹ️ " + n)


# ---------------------------------------------------------------------------
# Tab 1 – Plan results
# ---------------------------------------------------------------------------

def tab_results():
    succ = R["success"].mean() * 100
    fails = R["fail_age"][~np.isinf(R["fail_age"])]
    st.markdown(f"Showing the **{STRATEGY_SHORT[strategy]}** withdrawal strategy. "
                "All dollar amounts are in today's dollars unless noted.")
    tiles([
        ("Chance of success", f"{succ:.0f}%", f"Money lasts to age {plan.longevity_user} in {int(R['success'].sum()):,} of 10,000 futures",
         "Share of simulations where savings cover every year's spending and taxes through the end of the plan. "
         "80-90% is a common target; 100% usually means you could spend more.", success_status(succ)),
        ("Median ending wealth", money(np.median(R["ending_real"])), "Typical outcome at the end of the plan",
         "Half of the simulated futures end above this amount and half below, in today's dollars.", None),
        ("Poor-market outcome", money(np.percentile(R["ending_real"], 10)), "10th percentile ending wealth",
         "Only 1 in 10 simulated futures ends below this amount. A useful stress test.", None),
        ("Lifetime taxes (median)", money(np.median(R["lifetime_tax_real"])), "Federal + state + IRMAA, today's $",
         "Total income taxes and Medicare IRMAA surcharges from now to the end of the plan, in today's dollars. "
         "Payroll taxes are not included.", None),
        ("If money runs out", f"Age {np.median(fails):.0f}" if len(fails) else "Never",
         f"Median age in the {len(fails):,} futures that fall short" if len(fails) else "No simulated future ran out",
         "In the futures where savings run out, the typical age at which that happens.", None),
    ])

    c1, c2 = st.columns([3, 2])
    with c1:
        plot(charts.fan_chart(AGES, R["total_real"], plan.retire_age, MODE))
        st.caption("The dark line is the median path. Shaded bands show the middle 50% and 80% of outcomes. "
                   "Wider bands mean more uncertainty.")
    with c2:
        surv = {STRATEGY_SHORT[strategy]: np.array([(R["fail_age"] > a).mean() for a in YEAR_AGES])}
        plot(charts.success_by_age(YEAR_AGES, surv, MODE, plan.retire_age))
        st.caption("Share of futures that still have money at each age.")

    c1, c2 = st.columns([3, 2])
    with c1:
        led = ledger_for(strategy, 50)
        ret = led[led["Age"] >= plan.retire_age]
        dfl = ret["Price index"]
        series = {
            "Social Security": ret["Social Security"] / dfl,
            "RMDs": ret["RMD"] / dfl,
            "From pre-tax": ret["From pre-tax"] / dfl,
            "From taxable": ret["From taxable"] / dfl,
            "From checking/savings": ret["From checking/savings"] / dfl,
            "From Roth": ret["From Roth"] / dfl,
        }
        plot(charts.stacked_bars(ret["Age"], series, MODE, "Where retirement income comes from (median future)"))
        st.caption("Each bar is one year of cash flow in the median simulated future: Social Security, required "
                   "distributions and withdrawals by account, which together pay for spending and taxes.")
    with c2:
        plot(charts.lever_bars(list(LEVERS), list(LEVERS.values()), BASE_RATE, MODE))
        st.caption("Each bar re-runs the plan (2,000 simulations) with one change. Green helps, red hurts.")

    c1, c2, c3 = st.columns(3)
    with c1:
        plot(charts.donut(["Stocks", "Bonds", "Real estate", "Cash"], list(plan.alloc), MODE, "Asset mix"))
    with c2:
        plot(charts.donut(ACCOUNTS, plan.balances, MODE, "Savings by account"))
    with c3:
        plot(charts.ending_distribution(R["ending_real"], MODE))


# ---------------------------------------------------------------------------
# Tab 2 – Tax-efficient withdrawals
# ---------------------------------------------------------------------------

def tab_withdrawals():
    st.markdown("All three strategies below face the **same 10,000 market paths**, so differences come only from "
                "the order in which money is withdrawn and from Roth conversions.")
    names = [STRATEGY_SHORT[s] for s in STRATEGIES]
    rows = []
    for s in STRATEGIES:
        r = RES[s]
        rows.append({
            "Strategy": STRATEGIES[s],
            "Chance of success": r["success"].mean(),
            "Lifetime taxes (median)": np.median(r["lifetime_tax_real"]),
            "IRMAA surcharges (median)": np.median(r["irmaa_real"].sum(1)),
            "Roth converted (median)": np.median(r["conv_real"].sum(1)),
            "Ending wealth (median)": np.median(r["ending_real"]),
            "After-tax legacy (median)": np.median(r["estate_real"]),
        })
    df = pd.DataFrame(rows)
    st.html(html_table(df, money_cols=df.columns[2:], pct_cols=["Chance of success"]))
    st.caption(f"After-tax legacy counts pre-tax balances at {int(100*0.76)}% (heirs pay about 24% tax on inherited IRAs) "
               "and taxable and Roth balances at full value (taxable accounts get a step-up in basis at death). Today's dollars.")

    c1, c2, c3 = st.columns(3)
    with c1:
        plot(charts.metric_bars(names, list(df["Chance of success"] * 100), MODE, "Chance of success", fmt="pct"))
    with c2:
        plot(charts.metric_bars(names, list(df["Lifetime taxes (median)"]), MODE, "Lifetime taxes (lower is better)"))
    with c3:
        plot(charts.metric_bars(names, list(df["After-tax legacy (median)"]), MODE, "After-tax legacy (higher is better)"))

    ret_mask = YEAR_AGES >= min(plan.retire_age, YEAR_AGES[-1])
    ages_r = YEAR_AGES[ret_mask]
    c1, c2 = st.columns(2)
    with c1:
        series = {STRATEGY_SHORT[s]: np.median(RES[s]["tax_real"], axis=0)[ret_mask] for s in STRATEGIES}
        plot(charts.lines(ages_r, series, MODE, "Annual income taxes in retirement (median)", retire_age=RMD_AGE))
        st.caption(f"The dotted line marks RMD age ({RMD_AGE}). Conversions pay some tax early, at lower rates, "
                   "to shrink the taxes that RMDs force later.")
    with c2:
        series = {STRATEGY_SHORT[s]: np.median(RES[s]["pretax_real"], axis=0)[:-1][ret_mask] for s in STRATEGIES}
        plot(charts.lines(ages_r, series, MODE, "Pre-tax IRA/401(k) balance (median)", retire_age=RMD_AGE))
        st.caption("A large pre-tax balance at RMD age means large forced withdrawals and higher brackets later.")

    c1, c2 = st.columns(2)
    with c1:
        b = RES["bracket"]
        series = {"Roth conversions": np.median(b["conv_real"], axis=0)[ret_mask],
                  "RMDs": np.median(b["rmd_real"], axis=0)[ret_mask]}
        plot(charts.grouped_bars(ages_r, series, MODE, "Tax-smart strategy: conversions now, smaller RMDs later"))
    with c2:
        series = {STRATEGY_SHORT[s]: RES[s]["irmaa_real"].mean(axis=0)[ret_mask] for s in STRATEGIES}
        plot(charts.lines(ages_r, series, MODE, "Medicare IRMAA surcharges (average per year)"))
        st.caption("IRMAA is an extra Medicare premium for higher-income retirees, based on income two years earlier.")

    st.markdown("##### Withdrawals by account in the median future")
    c1, c2 = st.columns(2)
    for col, s in zip((c1, c2), ("conventional", "bracket")):
        led = ledger_for(s, 50)
        ret = led[led["Age"] >= plan.retire_age]
        dfl = ret["Price index"]
        series = {
            "Checking/savings": ret["From checking/savings"] / dfl,
            "Taxable": ret["From taxable"] / dfl,
            "Pre-tax + RMD": (ret["From pre-tax"] + ret["RMD"]) / dfl,
            "Roth": ret["From Roth"] / dfl,
            "Roth conversion": ret["Roth conversion"] / dfl,
        }
        with col:
            plot(charts.stacked_bars(ret["Age"], series, MODE, STRATEGY_SHORT[s]))

    st.markdown("##### Ways to cut your lifetime tax bill")
    cols = st.columns(2)
    for i, (t, body) in enumerate(content.TAX_TIPS):
        with cols[i % 2]:
            card(t, body)


# ---------------------------------------------------------------------------
# Tab 3 – Year by year
# ---------------------------------------------------------------------------

MONEY_COLS = ["Wages", "Pre-tax 401k contrib.", "Social Security", "RMD", "Roth conversion", "From checking/savings",
              "From taxable", "From pre-tax", "From Roth", "Saved to taxable", "Living expenses", "IRMAA surcharge",
              "Federal tax", "State tax", "Payroll tax", "AGI / MAGI", "Taxable income", "Shortfall",
              "Checking/savings bal.", "Taxable bal.", "Pre-tax bal.", "Roth bal.", "Total (nominal)", "Total (today's $)"]


def tab_table():
    c1, c2, c3 = st.columns([2, 2, 2])
    strat = c1.selectbox("Strategy", list(STRATEGIES), index=list(STRATEGIES).index(strategy),
                         format_func=lambda k: STRATEGY_SHORT[k], key="tbl_strat")
    scen = c2.selectbox("Market scenario", ["Median (50th percentile)", "Pessimistic (10th percentile)",
                                            "Optimistic (90th percentile)"], key="tbl_scen",
                        help="Picks the single simulated future whose ending wealth sits at this percentile, "
                             "and shows every number in it.")
    units = c3.selectbox("Show amounts in", ["Future (nominal) dollars", "Today's dollars"], key="tbl_units",
                         help="Nominal dollars are what you would actually see in that year. Today's dollars remove inflation.")
    pct = {"Median": 50, "Pessimistic": 10, "Optimistic": 90}[scen.split(" ")[0]]
    led = ledger_for(strat, pct).copy()
    if units.startswith("Today"):
        for col in MONEY_COLS:
            if col != "Total (today's $)":
                led[col] = led[col] / led["Price index"]
    show = led.drop(columns=["Price index"] + ([] if plan.married else ["Spouse age"]))
    show["Marginal bracket"] = show["Marginal bracket"]
    row_class = ["rg-fail" if v > 1 else "" for v in led["Shortfall"]]
    st.html(html_table(show, money_cols=MONEY_COLS, pct_cols=["Marginal bracket", "Portfolio return", "Inflation"],
                       row_class=row_class))
    st.caption("One complete simulated future. Withdrawals happen at the start of each year; balances are shown at year end "
               "after market returns. Red rows mean savings could not cover that year.")
    st.download_button("⬇️ Download this table (CSV)", show.to_csv(index=False).encode(),
                       file_name=f"retireguru_{strat}_{pct}th.csv", mime="text/csv")

    st.markdown("##### Range of outcomes every 5 years (today's dollars)")
    tr = R["total_real"]
    pick = list(range(0, Y + 1, 5)) + ([Y] if Y % 5 else [])
    summ = pd.DataFrame({
        "Age": [int(AGES[t]) for t in pick],
        "Year": [plan.current_year + t for t in pick],
        "10th pct": [np.percentile(tr[:, t], 10) for t in pick],
        "25th pct": [np.percentile(tr[:, t], 25) for t in pick],
        "Median": [np.median(tr[:, t]) for t in pick],
        "75th pct": [np.percentile(tr[:, t], 75) for t in pick],
        "90th pct": [np.percentile(tr[:, t], 90) for t in pick],
        "Still funded": [(R["fail_age"] >= AGES[t]).mean() for t in pick],
    })
    st.html(html_table(summ, money_cols=["10th pct", "25th pct", "Median", "75th pct", "90th pct"], pct_cols=["Still funded"]))


# ---------------------------------------------------------------------------
# Tab 4 – Assumptions
# ---------------------------------------------------------------------------

def tab_assumptions():
    st.markdown("##### How the model works")
    st.markdown(f"""
- **10,000 simulations, one year at a time,** from {plan.current_year} until {"both of you reach" if plan.married else "you reach"} the planning age ({Y} years).
- **Returns** for stocks, bonds, real estate and cash are drawn each year from lognormal distributions with the averages and volatilities below, with realistic correlations between them. The portfolio is rebalanced to your asset mix every year.
- **Inflation** is persistent (this year's rate carries {A.INFLATION_PERSISTENCE:.0%} into next year), so the model produces long stretches of high or low inflation, as history did. Expenses, wages and tax brackets rise with simulated inflation.
- **Social Security** rises each January by a COLA equal to the prior year's inflation. Benefits are adjusted for claiming age, spousal benefits (up to 50% of the other spouse's FRA benefit) and survivor benefits (the survivor keeps the larger benefit).
- **Each year** the model collects wages, Social Security and RMDs, pays spending, federal and state income tax, payroll tax and Medicare IRMAA surcharges, then draws any shortfall from the accounts in the strategy's order. Extra income is saved to the taxable account.
- **Success** means every year's spending and taxes were paid through the end of the plan.
""")
    st.markdown("##### Capital-market assumptions (nominal, annual)")
    rows = content.assumption_rows(plan)
    st.html(html_table(pd.DataFrame(rows, columns=["Asset", "Average return", "Volatility (std. dev.)", "History", "Source / proxy"])))
    st.caption("Averages are arithmetic means of annual returns. A 60/40 portfolio built from these figures has a long-run "
               "compound return of roughly 7-8% before inflation. Change them under 'Market assumptions (advanced)' in the sidebar.")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Correlations between yearly shocks")
        corr = pd.DataFrame(A.CORRELATION, columns=A.CORR_LABELS)
        corr.insert(0, "", A.CORR_LABELS)
        st.html(html_table(corr.map(lambda v: f"{v:+.2f}" if isinstance(v, float) else v)))
    with c2:
        st.markdown("##### Other fixed assumptions")
        st.markdown(f"""
- Taxable account pays {A.TAXABLE_DIVIDEND_YIELD:.0%} a year in qualified dividends (reinvested).
- Investment fees: {plan.fee:.2%} a year on invested accounts.
- Household wages stop at your retirement age (spouse retires the same year).
- Pre-tax accounts are owned by you; your spouse inherits them.
- Heirs pay about 24% tax on inherited pre-tax money (used only for after-tax legacy).
- Medicare starts at 65; IRMAA uses MAGI from two years earlier.
""")

    fs = A.FS_KEY[plan.filing]
    st.markdown(f"##### 2026 federal tax brackets ({plan.filing})")
    tops = A.BRACKET_TOPS[fs] + [None]
    lows = [0] + A.BRACKET_TOPS[fs]
    br = pd.DataFrame({"Rate": [f"{r:.0%}" for r in A.BRACKET_RATES],
                       "Taxable income from": [f"${v:,.0f}" for v in lows],
                       "Up to": [f"${v:,.0f}" if v else "and above" for v in tops]})
    c1, c2 = st.columns(2)
    with c1:
        st.html(html_table(br))
    with c2:
        t0, t15 = A.LTCG_TOPS[fs]
        st.markdown(f"""
- **Standard deduction:** ${A.STD_DEDUCTION[fs]:,} plus ${A.ADDL_65_DEDUCTION[fs]:,} per person 65+, plus a ${A.SENIOR_BONUS:,} senior deduction per person 65+ through {A.SENIOR_BONUS_LAST_YEAR} (phases out above ${A.SENIOR_BONUS_PHASEOUT_START[fs]:,} MAGI).
- **Capital gains & qualified dividends:** 0% up to ${t0:,} of taxable income, 15% up to ${t15:,}, 20% above.
- **Net investment income tax:** 3.8% above ${A.NIIT_THRESHOLD[fs]:,} MAGI (not indexed).
- **Social Security taxation:** up to 85% taxable; thresholds ${A.SS_TAX_BASE[fs][0]:,} / ${A.SS_TAX_BASE[fs][1]:,} (not indexed).
- **Payroll tax:** 6.2% Social Security up to ${A.SS_WAGE_BASE:,} plus 1.45% Medicare (+0.9% above ${A.ADDL_MEDICARE_THRESHOLD[fs]:,}).
- **State tax:** flat {plan.state_rate:.2%} of income above the standard deduction, excluding Social Security.
""")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### 2026 Medicare IRMAA (per person, per month)")
        prev_s, prev_j = 0, 0
        irm = []
        for s_, j_, b_, d_ in A.IRMAA_TIERS:
            irm.append({"MAGI single": f"${prev_s:,.0f}+" if s_ == float('inf') else f"up to ${s_:,.0f}",
                        "MAGI joint": f"${prev_j:,.0f}+" if j_ == float('inf') else f"up to ${j_:,.0f}",
                        "Part B premium": f"${A.PART_B_STANDARD_MONTHLY + b_:,.2f}",
                        "Part D add-on": f"${d_:,.2f}"})
            prev_s, prev_j = s_, j_
        st.html(html_table(pd.DataFrame(irm)))
        st.caption("Base Part B premium is assumed to be part of your living expenses; the model adds only the surcharges.")
    with c2:
        st.markdown("##### Social Security claiming adjustments")
        fra = A.full_retirement_age(plan.birth_year)
        ssd = pd.DataFrame({"Claim at": list(range(62, 71)),
                            "% of FRA benefit": [f"{A.own_benefit_factor(a, fra):.1%}" for a in range(62, 71)]})
        st.html(html_table(ssd))
        st.caption(f"Your full retirement age: {fra:.0f}" + (" (born " + str(plan.birth_year) + ")"))

    st.markdown(f"##### Required minimum distributions")
    st.markdown(f"RMDs start at **{RMD_AGE}** for you (born {plan.birth_year}). Each year's RMD is the prior balance divided by the IRS Uniform Lifetime Table factor:")
    rmd = pd.DataFrame({"Age": list(range(73, 101, 3)), "Divisor": [A.rmd_divisor(a) for a in range(73, 101, 3)],
                        "RMD as % of balance": [f"{1 / A.rmd_divisor(a):.1%}" for a in range(73, 101, 3)]})
    st.html(html_table(rmd.astype(str)))

    st.markdown("##### Limitations")
    st.markdown("""
- Returns are random draws from historical averages, not forecasts. Future markets may be better or worse.
- Federal tax law is modelled as it stands for 2026 and indexed with inflation; Congress can change it.
- Not modelled: AMT, tax credits, itemised deductions, state-specific rules, pensions and annuities, home equity, long-term-care costs, one-off expenses, the 10% early-withdrawal penalty before 59½, and Social Security's earnings test.
- The survivor files as Single starting the year after the first death (no qualifying-surviving-spouse years).
- Health care before Medicare should be included in your living expenses.
- RetireGuru is an educational tool, not financial, tax or legal advice.
""")


# ---------------------------------------------------------------------------
# Tab 5 – Plan explained + assistant
# ---------------------------------------------------------------------------

def plan_context_text() -> str:
    lines = [
        f"Filing status: {plan.filing}. Age {plan.age}" + (f", spouse {plan.spouse_age}" if plan.married else "") + f". Start year {plan.current_year}.",
        f"Retire at {plan.retire_age}; plan to age {plan.longevity_user}" + (f" (spouse {plan.longevity_spouse})" if plan.married else "") + ".",
        f"Earned income ${plan.income:,.0f}/yr; 401k ${plan.pretax_contrib:,.0f}/yr; Roth ${plan.roth_contrib:,.0f}/yr.",
        f"Living expenses ${plan.expenses:,.0f}/yr after tax (today's $). State tax {plan.state_rate:.1%}.",
        f"Social Security at FRA: you ${plan.ss_user_monthly:,.0f}/mo claiming at {plan.ss_user_claim}"
        + (f"; spouse ${plan.ss_spouse_monthly:,.0f}/mo claiming at {plan.ss_spouse_claim}" if plan.married else "") + ".",
        f"Savings ${plan.net_wealth:,.0f}: " + ", ".join(f"{a} ${b:,.0f}" for a, b in zip(ACCOUNTS, plan.balances)) + ".",
        "Asset mix: " + ", ".join(f"{a} {w:.0%}" for a, w in zip(["stocks", "bonds", "real estate", "cash"], plan.alloc)) + ".",
        f"RMDs start at {RMD_AGE}. Roth conversion target bracket {plan.conv_rate:.0%}; IRMAA guard {'on' if plan.irmaa_guard else 'off'}.",
        "Results (today's dollars, 10,000 simulations):",
    ]
    for s in STRATEGIES:
        r = RES[s]
        lines.append(f"- {STRATEGY_SHORT[s]}: success {r['success'].mean():.1%}, median ending ${np.median(r['ending_real']):,.0f}, "
                     f"10th pct ending ${np.percentile(r['ending_real'], 10):,.0f}, median lifetime tax ${np.median(r['lifetime_tax_real']):,.0f}, "
                     f"median Roth converted ${np.median(r['conv_real'].sum(1)):,.0f}, median after-tax legacy ${np.median(r['estate_real']):,.0f}.")
    lines.append("Sensitivity (change in success, percentage points): " + "; ".join(f"{k} {v:+.1f}" for k, v in LEVERS.items()))
    return "\n".join(lines)


def tab_explain(include_chat=True):
    for heading, body in content.plan_narrative(plan, R, RES, SS_U, SS_S, LEVERS):
        st.markdown(f"##### {heading}")
        st.markdown(body)

    conv_start = plan.retire_age
    conv_end = RMD_AGE - 1
    fs = A.FS_KEY[plan.filing]
    st.markdown("##### Your tax timeline")
    st.markdown(f"""
1. **Working years (now–{plan.retire_age - 1}):** keep maxing pre-tax contributions while your bracket is high; consider Roth contributions if your bracket is 12% or lower.
2. **Conversion window ({conv_start}–{conv_end}):** income is low before RMDs. Convert pre-tax money to Roth up to the top of the {plan.conv_rate:.0%} bracket (about ${A.BRACKET_TOPS[fs][A.BRACKET_RATES.index(plan.conv_rate)]:,} of taxable income in 2026 dollars). Pay the tax from taxable or cash savings, not from the IRA.
3. **IRMAA watch (from 63):** Medicare premiums at 65 are set by income at 63. Keep MAGI under ${A.IRMAA_TIERS[0][1 if fs == 'mfj' else 0]:,} (2026) if you can, or deliberately accept a tier when the conversion saves more than the surcharge costs.
4. **RMD years ({RMD_AGE}+):** take RMDs first, then fill any remaining spending from taxable accounts; use QCDs for charitable giving to keep income down.
5. **Survivor years:** brackets and IRMAA thresholds roughly halve for a single filer, which is why converting while both spouses are alive often pays off.
""")

    st.markdown("##### Key ways to make the money last longer")
    cols = st.columns(2)
    for i, (t, body) in enumerate(content.THEMES):
        with cols[i % 2]:
            card(t, body)
    if include_chat:
        st.divider()
        assistant.render(plan_context_text())


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
SECTIONS = [
    ("📊 Plan Results", tab_results),
    ("💸 Tax-efficient Withdrawals", tab_withdrawals),
    ("📅 Year-by-Year", tab_table),
    ("📚 Assumptions", tab_assumptions),
    ("🧠 Plan Explained & AI Assistant", tab_explain),
]

if report_view:
    for title, fn in SECTIONS:
        st.markdown(f"## {title}")
        if fn is tab_explain:
            fn(include_chat=False)
        else:
            fn()
        st.divider()
else:
    tabs = st.tabs([t for t, _ in SECTIONS])
    for tab, (_, fn) in zip(tabs, SECTIONS):
        with tab:
            fn()

st.caption("RetireGuru is for education and planning only and is not financial, tax or legal advice. "
           "Tax figures are 2026 approximations.")
