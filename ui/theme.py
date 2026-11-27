"""Light / dark themes: palette tokens, page CSS and the Plotly layout."""

FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'

THEMES = {
    "light": {
        "surface": "#ffffff",
        "page": "#f6f7f9",
        "sidebar": "#eef1f5",
        "text": "#191919",
        "text2": "#5f6368",
        "grid": "#e7e7e7",
        "axis": "#c2c2c2",
        "border": "rgba(11,11,11,0.12)",
        "input": "#ffffff",
        "accent": "#1b64be",
        "series": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
        "blue": "#257de0",
        "band_outer": "rgba(37,125,224,0.16)",
        "band_inner": "rgba(37,125,224,0.34)",
        "median": "#1757ac",
        "good": "#006c10",
        "warning": "#a86b00",
        "critical": "#c62f30",
    },
    "dark": {
        "surface": "#191919",
        "page": "#0f1012",
        "sidebar": "#16181b",
        "text": "#efefef",
        "text2": "#9c9c9c",
        "grid": "#303030",
        "axis": "#474747",
        "border": "rgba(255,255,255,0.12)",
        "input": "#222428",
        "accent": "#6aabf1",
        "series": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
        "blue": "#338ced",
        "band_outer": "rgba(51,140,237,0.18)",
        "band_inner": "rgba(51,140,237,0.38)",
        "median": "#84b9f3",
        "good": "#53c556",
        "warning": "#fbb315",
        "critical": "#eb6263",
    },
}


def page_css(mode: str) -> str:
    c = THEMES[mode]
    return f"""
<style>
:root {{
  --rg-surface: {c['surface']}; --rg-page: {c['page']}; --rg-text: {c['text']};
  --rg-text2: {c['text2']}; --rg-border: {c['border']}; --rg-accent: {c['accent']};
  --rg-input: {c['input']}; --rg-sidebar: {c['sidebar']}; --rg-grid: {c['grid']};
}}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
  background: var(--rg-page) !important; color: var(--rg-text) !important; font-family: {FONT};
}}
[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {{ background: var(--rg-sidebar) !important; }}
.stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp h5, .stApp summary, .stApp small, .stApp td, .stApp th, .stApp div[data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] {{ color: var(--rg-text) !important; }}
[data-testid="stCaptionContainer"], .stApp small {{ color: var(--rg-text2) !important; }}
/* inputs */
.stApp input, .stApp textarea, [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="select"] > div, [data-baseweb="textarea"] {{
  background: var(--rg-input) !important; color: var(--rg-text) !important; border-color: var(--rg-border) !important;
}}
[data-testid="stNumberInput"] button {{ background: var(--rg-input) !important; color: var(--rg-text) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] {{
  background: var(--rg-input) !important; color: var(--rg-text) !important;
}}
[data-baseweb="tooltip"] div, [data-testid="stTooltipContent"] {{ background: var(--rg-surface) !important; color: var(--rg-text) !important; }}
[data-testid="stExpander"] details, [data-testid="stForm"] {{
  background: var(--rg-surface) !important; border: 1px solid var(--rg-border) !important; border-radius: 10px;
}}
[data-testid="stChatMessage"] {{ background: var(--rg-surface) !important; border: 1px solid var(--rg-border); }}
[data-testid="stBottomBlockContainer"], [data-testid="stChatInput"] {{ background: var(--rg-page) !important; }}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{
  background: var(--rg-surface) !important; color: var(--rg-text) !important; border: 1px solid var(--rg-border) !important;
}}
[data-testid="stFormSubmitButton"] button {{ background: var(--rg-accent) !important; color: #fff !important; border: 0 !important; }}
[data-testid="stFormSubmitButton"] button p {{ color: #fff !important; }}
button[data-baseweb="tab"] p {{ font-size: 1.0rem; font-weight: 600; }}
[data-baseweb="tab-highlight"] {{ background: var(--rg-accent) !important; }}
[data-baseweb="tab-border"] {{ background: var(--rg-grid) !important; }}
[data-testid="stAlert"] {{ border: 1px solid var(--rg-border); }}

/* RetireGuru components */
.rg-hero {{ display:flex; align-items:baseline; gap:.6rem; margin:.2rem 0 .4rem; }}
.rg-hero h1 {{ margin:0; font-size:2.1rem; letter-spacing:-.02em; }}
.rg-hero span {{ color: var(--rg-text2) !important; }}
.rg-tiles {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap:12px; margin:.4rem 0 1rem; }}
.rg-tile {{ background: var(--rg-surface); border:1px solid var(--rg-border); border-radius:12px; padding:14px 16px; }}
.rg-tile .lbl {{ font-size:.82rem; color: var(--rg-text2) !important; display:flex; gap:6px; align-items:center; }}
.rg-tile .val {{ font-size:1.75rem; font-weight:650; margin-top:4px; line-height:1.15; }}
.rg-tile .sub {{ font-size:.8rem; color: var(--rg-text2) !important; margin-top:2px; }}
.rg-tip {{ border-bottom:1px dotted var(--rg-text2); cursor:help; }}
.rg-status {{ display:inline-flex; align-items:center; gap:6px; font-weight:600; font-size:.85rem; margin-top:4px; }}
.rg-good {{ color:{c['good']} !important; }} .rg-warn {{ color:{c['warning']} !important; }} .rg-crit {{ color:{c['critical']} !important; }}
.rg-card {{ background: var(--rg-surface); border:1px solid var(--rg-border); border-radius:12px; padding:14px 18px; margin-bottom:12px; }}
.rg-card h4 {{ margin:.1rem 0 .4rem; }}
.rg-table-wrap {{ max-height: 620px; overflow:auto; border:1px solid var(--rg-border); border-radius:10px; background:var(--rg-surface); }}
table.rg-table {{ border-collapse: collapse; width:100%; font-size:.82rem; font-variant-numeric: tabular-nums; }}
table.rg-table th {{ position: sticky; top:0; background: var(--rg-surface); text-align:right; padding:6px 8px;
  border-bottom:1px solid var(--rg-axis, {c['axis']}); white-space:nowrap; font-weight:600; z-index:1; }}
table.rg-table td {{ text-align:right; padding:4px 8px; border-bottom:1px solid var(--rg-grid); white-space:nowrap; }}
table.rg-table th:first-child, table.rg-table td:first-child {{ text-align:left; position:sticky; left:0; background:var(--rg-surface); }}
table.rg-table tr.rg-ret td {{ }}
table.rg-table tr.rg-fail td {{ color:{c['critical']} !important; }}
.rg-note {{ color: var(--rg-text2) !important; font-size:.85rem; }}

@media print {{
  [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], .rg-noprint,
  [data-testid="stChatInput"], [data-testid="stBottomBlockContainer"], iframe, .stDownloadButton {{ display:none !important; }}
  [data-testid="stMain"] {{ margin-left:0 !important; }}
  .rg-table-wrap {{ max-height:none; overflow:visible; }}
  .js-plotly-plot, .rg-card, .rg-tile {{ break-inside: avoid; }}
}}
</style>
"""


def plotly_layout(mode: str, **overrides) -> dict:
    c = THEMES[mode]
    layout = dict(
        paper_bgcolor=c["surface"],
        plot_bgcolor=c["surface"],
        font=dict(family=FONT, size=13, color=c["text"]),
        colorway=c["series"],
        margin=dict(l=12, r=16, t=48, b=12),
        hoverlabel=dict(bgcolor=c["surface"], bordercolor=c["axis"], font=dict(color=c["text"], family=FONT)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    font=dict(color=c["text2"], size=12), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=c["grid"], linecolor=c["axis"], zerolinecolor=c["axis"],
                   tickfont=dict(color=c["text2"]), title_font=dict(color=c["text2"], size=12), showgrid=False),
        yaxis=dict(gridcolor=c["grid"], linecolor=c["axis"], zerolinecolor=c["axis"],
                   tickfont=dict(color=c["text2"]), title_font=dict(color=c["text2"], size=12)),
        title=dict(font=dict(size=15, color=c["text"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        bargap=0.25,
    )
    layout.update(overrides)
    return layout
