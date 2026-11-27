# 🧭 RetireGuru

A Monte Carlo retirement planner built with Streamlit. It runs **10,000 simulated futures** of a household's
finances (market returns, inflation, Social Security COLA, federal and state taxes, Medicare IRMAA and RMDs)
and compares three withdrawal strategies, including bracket-filling Roth conversions.

## Features
- **Plan Results:** chance of success, range of outcomes over time, income sources, what-if levers, asset and account pies.
- **Tax-efficient Withdrawals:** conventional vs. proportional vs. tax-smart (Roth conversions) on the same market paths, plus taxes, RMDs, IRMAA and after-tax legacy.
- **Year-by-Year:** a full ledger of one simulated future (pessimistic, median or optimistic), downloadable as CSV.
- **Assumptions:** market data, correlations, 2026 tax brackets, IRMAA tiers, RMD table, Social Security rules and model limitations.
- **Plan Explained & AI Assistant:** a plain-English summary, recommendations, tax tips and a Claude-powered Q&A assistant.
- Light and dark mode, tooltips on every input, Print / Save as PDF (with an all-sections Report view).

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repository.
2. Go to https://share.streamlit.io → **Create app** → choose the repository, branch `main`, main file `app.py`.
3. (Optional, for the AI assistant) In **Advanced settings → Secrets**, add:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
   Without a key, the app still works. Visitors can paste their own key into the assistant tab.

> **Cost note:** if you add your own API key, every visitor's questions are billed to your Anthropic account.
> The app limits each browser session to 25 questions. Set a monthly spend limit at console.anthropic.com, or leave
> the secret empty so visitors use their own keys.

## Project layout
```
app.py               Streamlit page: sidebar inputs and the five tabs
core/assumptions.py  Market data and 2026 tax, IRMAA, RMD and Social Security rules
core/tax.py          Vectorised federal/state/payroll tax and IRMAA calculations
core/simulation.py   Monte Carlo engine and withdrawal strategies
ui/theme.py          Light/dark palettes, page CSS and the Plotly layout
ui/charts.py         Chart builders
ui/content.py        Tooltips, tips and the plan narrative
ui/assistant.py      AI assistant (Anthropic API, model claude-opus-5-5)
```

## Disclaimer
RetireGuru is an educational planning tool, not financial, tax or legal advice. Tax figures are 2026
approximations and are indexed with simulated inflation.
