"""Explanatory text: tooltips, tips and the plan narrative."""
from __future__ import annotations

import numpy as np

from core import assumptions as A

HELP = {
    "current_year": "The year the plan starts. Tax figures are 2026 values, raised with inflation each year after.",
    "age": "Your age today, in whole years.",
    "filing": "Your federal tax filing status. Married filing jointly turns on the spouse inputs. "
              "If one spouse dies, the plan switches the survivor to Single filing (the 'widow's penalty').",
    "spouse_age": "Your spouse's age today. Used for their Social Security, Medicare and longevity.",
    "retire_age": "The age when earned income stops for the household. "
                  "The model assumes your spouse stops working the same year.",
    "longevity": "How long the plan must last. 90 is a common planning age; a healthy 65-year-old "
                 "couple has roughly a 1-in-2 chance that one of them reaches 90.",
    "income": "Total household earned income before taxes (wages, salary, self-employment). "
              "It rises with inflation until retirement.",
    "pretax_contrib": "What you put into 401(k)/403(b)/traditional IRA each year while working. "
                      "It lowers today's taxable income and grows the pre-tax account.",
    "roth_contrib": "Yearly contributions to Roth IRA or Roth 401(k) while working (from after-tax pay).",
    "expenses": "What you spend in a year after taxes, in today's dollars: housing, food, travel, "
                "insurance, standard Medicare premiums and so on. Taxes are added on top by the model.",
    "survivor_pct": "Share of household spending that continues after the first spouse dies. "
                    "75% is a common rule of thumb.",
    "state_rate": "Your effective state income-tax rate. The model applies it to income above the "
                  "standard deduction and exempts Social Security (as most states do).",
    "ss_benefit": "Your monthly benefit at full retirement age (FRA), in today's dollars. Find it at "
                  "ssa.gov/myaccount. The model adjusts it for the age you claim.",
    "ss_claim": "The age you start Social Security. Claiming at 62 cuts the benefit by up to 30%; "
                "each year you wait past FRA adds 8%, up to age 70.",
    "net_wealth": "Total investable savings across all accounts. Leave out your home and other "
                  "property you will not sell to fund retirement.",
    "acct_mix": "How your savings are split across account types. This drives taxes: pre-tax money is "
                "taxed when withdrawn, Roth money is tax-free, and taxable brokerage pays tax only on gains.",
    "basis": "The share of your taxable brokerage account that is your original cost (not growth). "
             "Only the gain above cost is taxed when you sell.",
    "alloc": "How your investments are spread across asset classes. Stocks grow faster but swing more; "
             "bonds and cash steady the portfolio. Rebalanced every year.",
    "conv_rate": "The tax-smart strategy converts pre-tax money to Roth each year between retirement and "
                 "RMD age, filling taxable income up to the top of this bracket.",
    "irmaa_guard": "Limits Roth conversions from age 63 onward so income stays below the first Medicare "
                   "IRMAA threshold (Medicare looks back two years).",
    "fee": "Yearly investment cost (fund expense ratios plus any advisory fee).",
    "strategy": "Which withdrawal strategy the Plan Results and Year-by-year tabs show. "
                "All three are compared side by side in the Tax-efficient withdrawals tab.",
}


def money(x: float) -> str:
    if abs(x) >= 1e6:
        return f"${x/1e6:,.2f}M"
    if abs(x) >= 1e3:
        return f"${x/1e3:,.0f}k"
    return f"${x:,.0f}"


TAX_TIPS = [
    ("Fill the low brackets on purpose",
     "In the years between retirement and Social Security/RMDs, your taxable income can be unusually low. "
     "Converting pre-tax money to Roth up to the top of the 12% or 22% bracket uses that cheap space "
     "and shrinks later RMDs."),
    ("Harvest gains at 0%",
     "If taxable income stays below the 0% capital-gains ceiling ($98,900 joint / $49,450 single in 2026), "
     "you can sell appreciated investments and rebuy them, resetting cost basis with no federal tax."),
    ("Watch the IRMAA cliffs",
     "Medicare surcharges are cliffs, not slopes: $1 over a threshold costs the full tier for the year. "
     "Medicare looks back two years, so income at 63 sets premiums at 65. Leave a cushion below each threshold."),
    ("Mind the Social Security tax torpedo",
     "Each extra dollar of IRA income can make up to 85 cents of Social Security taxable, pushing the real "
     "marginal rate to 40%+ for some middle-income retirees. Converting before claiming avoids this zone."),
    ("Give from your IRA after 70½",
     "Qualified charitable distributions (QCDs) send IRA money straight to charity, count toward RMDs and "
     "never show up in income, which also helps with IRMAA."),
    ("Put assets in the right accounts",
     "Hold bonds and REITs (taxed as ordinary income) in pre-tax accounts, the highest-growth assets in Roth, "
     "and broad stock index funds in taxable accounts, where qualified dividends and gains get lower rates."),
    ("Plan for the survivor",
     "When one spouse dies, the survivor files as Single with nearly the same income, so brackets and IRMAA "
     "thresholds roughly halve. Roth conversions while both are alive soften this 'widow's penalty'."),
    ("Leave Roth for last (and for heirs)",
     "Roth money grows tax-free, has no RMDs for the owner and passes to heirs tax-free. Taxable accounts get a "
     "step-up in basis at death, while inherited pre-tax IRAs must be emptied within 10 years at the heirs' rates."),
]

THEMES = [
    ("Delay Social Security for the higher earner",
     "Every year from FRA to 70 adds 8% to a lifetime, inflation-protected annuity that also becomes the "
     "survivor's benefit. Bridge the gap years with portfolio withdrawals."),
    ("Keep 1-2 years of spending in cash or short bonds",
     "A cash buffer lets you avoid selling stocks after a crash in early retirement, which is when "
     "sequence-of-returns risk does the most damage."),
    ("Be flexible with spending",
     "Trimming spending 5-10% after a bad market year sharply raises the odds the money lasts. "
     "Guardrail rules (cut when the portfolio falls, raise when it grows) formalise this."),
    ("Working a little longer is powerful",
     "Each extra working year adds savings, shortens the drawdown period and can delay Social Security, "
     "all at once."),
    ("Keep costs low",
     "A 1% yearly fee compounds into a large share of lifetime wealth. Low-cost index funds keep more for you."),
]


def plan_narrative(plan, res_main, res_all, ss_u, ss_s, levers, end_vals=None,
                   unit="today's dollars") -> list[tuple[str, str]]:
    """Return (heading, markdown) sections describing the plan in plain English."""
    succ = res_main["success"].mean() * 100
    retire_years = plan.longevity_user - plan.retire_age
    end_vals = res_main["ending_real"] if end_vals is None else end_vals
    p50_end = np.median(end_vals)
    p10_end = np.percentile(end_vals, 10)
    fails = res_main["fail_age"][~np.isinf(res_main["fail_age"])]
    rmd_age = A.rmd_start_age(plan.birth_year)
    bal = plan.balances
    pretax_share = bal[2] / max(plan.net_wealth, 1)
    conv = res_all["bracket"]
    base = res_all["conventional"]
    tax_saving = np.median(base["lifetime_tax_real"]) - np.median(conv["lifetime_tax_real"])
    estate_gain = np.median(conv["estate_real"]) - np.median(base["estate_real"])

    out = []
    if succ >= 85:
        verdict = f"**Your plan looks strong.** In {succ:.0f}% of 10,000 simulated futures the money lasts to age {plan.longevity_user}."
    elif succ >= 70:
        verdict = (f"**Your plan is workable but has some risk.** The money lasts in {succ:.0f}% of simulated futures. "
                   "Planners usually aim for 80-90%.")
    else:
        verdict = (f"**Your plan needs changes.** The money lasts in only {succ:.0f}% of simulated futures. "
                   "The levers below show what helps most.")
    out.append(("The big picture", verdict + f"\n\nYou plan to retire at {plan.retire_age} and fund about "
                f"{retire_years} years of retirement, spending {money(plan.expenses)} a year in today's dollars. "
                f"In a typical (median) future you would end with {money(p50_end)} in {unit}; in a poor "
                f"market (10th percentile) you would end with {money(p10_end)}."
                + (f" In the futures that fall short, the money typically runs out around age {np.median(fails):.0f}."
                   if len(fails) else "")))

    ss_start = plan.ss_user_claim
    gap = max(0, ss_start - plan.retire_age)
    ss_text = (f"Your Social Security starts at {plan.ss_user_claim}"
               + (f" and your spouse's at their age {plan.ss_spouse_claim}" if plan.married else "")
               + f". Combined benefits reach about {money((ss_u.max() + ss_s.max()))} a year in today's dollars, rising with COLA. ")
    if gap > 0:
        ss_text += (f"From {plan.retire_age} to {ss_start} ({gap} years) your savings carry the full load. "
                    "These low-income 'gap years' are the best window for Roth conversions.")
    out.append(("Income in retirement", ss_text))

    tax_text = (f"About {pretax_share:.0%} of your savings is pre-tax, so every withdrawal from it is taxed as income. "
                f"RMDs begin at {rmd_age}. ")
    if tax_saving > 1000:
        tax_text += (f"The tax-smart strategy (Roth conversions up to the {plan.conv_rate:.0%} bracket) cuts median lifetime "
                     f"taxes by about {money(tax_saving)} versus the conventional order")
        tax_text += (f" and raises the after-tax amount left to heirs by about {money(estate_gain)}." if estate_gain > 0 else ".")
    else:
        tax_text += ("Roth conversions add little in your case, usually because pre-tax savings are small or "
                     "income is already high in the conversion years.")
    out.append(("Taxes and withdrawals", tax_text))

    if levers:
        best = max(levers.items(), key=lambda kv: kv[1])
        out.append(("Most effective change", f"Of the changes tested, **{best[0].lower()}** moves your chance of success "
                    f"the most ({best[1]:+.1f} percentage points)."))
    return out


FAQ = [
    ("Medicare basics: what are Parts A, B, D and Medigap?",
     "- **Part A** (hospital) is free for most people with 10+ years of work.\n"
     "- **Part B** (doctors, outpatient) costs a monthly premium ($202.90 standard in 2026), more with IRMAA.\n"
     "- **Part D** covers prescriptions through private plans; the 2026 out-of-pocket drug cap is about $2,100.\n"
     "- **Medigap** fills Original Medicare's gaps; **Medicare Advantage (Part C)** replaces A/B/D with one private plan.\n"
     "- Enrol in the 7-month window around your 65th birthday to avoid lifetime late penalties, unless you have "
     "qualifying employer coverage."),
    ("What is IRMAA and how do I avoid it?",
     "IRMAA (Income-Related Monthly Adjustment Amount) is an extra charge on Parts B and D for higher incomes. "
     "It uses your MAGI from **two years earlier**, so income at 63 sets premiums at 65. The first tier starts above "
     "$109,000 (single) / $218,000 (joint) in 2026, and crossing a threshold by $1 costs the whole tier. "
     "Ways to manage it: spread Roth conversions over several years, keep a cushion below thresholds, use QCDs for "
     "giving, harvest gains carefully, and file form SSA-44 after a life-changing event such as retirement."),
    ("How do federal tax brackets work?",
     "Brackets are marginal: each rate applies only to income inside that band. In 2026, a married couple pays 10% on "
     "the first $24,800 of taxable income, 12% up to $100,800, 22% up to $211,400 and 24% up to $403,550. Taxable "
     "income is income after the standard deduction ($32,200 joint, plus extra for those 65+). Long-term gains and "
     "qualified dividends sit on top of ordinary income and are taxed at 0%, 15% or 20%."),
    ("When should I claim Social Security?",
     "You can claim from 62 to 70. Claiming at 62 cuts your benefit by about 30% for life; waiting from full "
     "retirement age (67 for anyone born 1960 or later) to 70 adds 8% a year. Delaying usually pays if you expect to "
     "live past the early 80s, and it matters most for the higher earner in a couple because the survivor keeps the "
     "larger benefit. Claiming earlier can make sense with poor health or no other savings to bridge the gap."),
    ("How is Social Security taxed?",
     "Up to 85% of benefits can be taxable. The share depends on 'provisional income': your other income plus half "
     "of your benefits. Above $32,000 (joint) / $25,000 (single), part becomes taxable, and above $44,000 / $34,000 "
     "up to 85% does. These thresholds have never been raised for inflation."),
    ("Should I do Roth conversions?",
     "A Roth conversion moves money from a pre-tax IRA to a Roth IRA; you pay income tax now, and the money then grows "
     "and comes out tax-free with no RMDs. It tends to pay off when your tax rate now is lower than it will be later: "
     "typically in the years between retirement and Social Security/RMDs, or when a large pre-tax balance will force "
     "big RMDs. Pay the tax from taxable savings, stay below the next bracket and IRMAA cliffs, and remember "
     "each conversion has its own 5-year clock for penalty-free withdrawal of converted amounts before 59½."),
    ("What are RMDs?",
     "Required minimum distributions force withdrawals from pre-tax IRAs and 401(k)s each year starting at 73 "
     "(born 1951-1959) or 75 (born 1960+). The amount is the prior year-end balance divided by an IRS life-expectancy "
     "factor (26.5 at 73, so about 3.8%, rising each year). Missing one costs a 25% penalty (10% if fixed quickly). "
     "Roth IRAs have no RMDs for the original owner."),
    ("What is a qualified charitable distribution (QCD)?",
     "From age 70½ you can send up to about $108,000 a year (2025 limit, indexed) directly from an IRA to charity. "
     "It counts toward your RMD but is left out of income, which lowers your tax, the taxable share of Social "
     "Security and IRMAA. It beats donating cash if you take the standard deduction."),
    ("What is sequence-of-returns risk?",
     "Two retirees with the same average return can end very differently if one hits a crash early, because "
     "withdrawals during a downturn lock in losses. Defences: a cash or bond buffer of 1-2 years of spending, "
     "flexible spending after bad years, and working or delaying Social Security a little longer."),
    ("What happens to taxes when a spouse dies?",
     "From the year after death, the survivor usually files as Single: brackets and IRMAA thresholds roughly halve, "
     "while income often falls by only one Social Security check. This 'widow's penalty' is a strong reason to do "
     "Roth conversions while both spouses are alive."),
]


def assumption_rows(plan):
    labels = ["Stocks", "Bonds", "Real estate", "Cash", "Inflation"]
    rows = []
    for label, (m, s) in zip(labels, plan.market):
        d = A.MARKET_DEFAULTS[label]
        rows.append((label, f"{m:.1%}", f"{s:.1%}", d[2], d[3]))
    d = A.MARKET_DEFAULTS["SS COLA"]
    rows.append(("Social Security COLA", "Follows prior-year CPI", "(same as inflation)", d[2],
                 f"{d[3]}; historical average {d[0]:.1%}"))
    return rows
