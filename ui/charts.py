"""Plotly chart builders. Every function takes the theme mode and returns a figure."""
import numpy as np
import plotly.graph_objects as go

from .theme import THEMES, plotly_layout

MONEY_TICK = dict(tickprefix="$", tickformat="~s")


def _money_axis(fig, title="Today's dollars"):
    fig.update_yaxes(title_text=title, **MONEY_TICK)


def _layout(fig, mode, title, legend=True, height=380, legend_cfg=None, **kw):
    fig.update_layout(**plotly_layout(mode, title_text=title, height=height,
                                      margin=dict(l=12, r=16, t=84 if legend else 48, b=12),
                                      showlegend=legend, **kw))
    if legend_cfg:
        fig.update_layout(legend=legend_cfg, margin=dict(t=48))
    elif legend:
        fig.update_layout(legend=dict(y=1.02, yanchor="bottom"), title=dict(y=0.97))
    return fig


def _retire_marker(fig, mode, retire_age):
    c = THEMES[mode]
    fig.add_vline(x=retire_age, line=dict(color=c["axis"], width=1, dash="dot"))
    fig.add_annotation(x=retire_age, y=1, yref="paper", text="Retire", showarrow=False,
                       font=dict(color=c["text2"], size=11), xanchor="left", yanchor="top", xshift=4)


def fan_chart(ages, total_real, retire_age, mode, unit="today's dollars"):
    c = THEMES[mode]
    p = np.percentile(total_real, [10, 25, 50, 75, 90], axis=0)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ages, y=p[4], line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=ages, y=p[0], fill="tonexty", fillcolor=c["band_outer"], line=dict(width=0),
                             name="10th–90th percentile", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=ages, y=p[3], line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=ages, y=p[1], fill="tonexty", fillcolor=c["band_inner"], line=dict(width=0),
                             name="25th–75th percentile", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=ages, y=p[2], line=dict(color=c["median"], width=2.5), name="Median"))
    hover = [f"<b>Age {a}</b><br>Optimistic (90th): ${p[4][i]:,.0f}<br>Upper (75th): ${p[3][i]:,.0f}"
             f"<br><b>Median: ${p[2][i]:,.0f}</b><br>Lower (25th): ${p[1][i]:,.0f}<br>Pessimistic (10th): ${p[0][i]:,.0f}"
             for i, a in enumerate(ages)]
    fig.data[-1].update(hovertext=hover, hoverinfo="text")
    _retire_marker(fig, mode, retire_age)
    _money_axis(fig, unit.capitalize())
    fig.update_xaxes(title_text="Age")
    return _layout(fig, mode, f"Portfolio value across 10,000 simulated futures ({unit})", hovermode="x")


def success_by_age(ages, curves: dict, mode, retire_age):
    c = THEMES[mode]
    fig = go.Figure()
    for i, (name, y) in enumerate(curves.items()):
        fig.add_trace(go.Scatter(x=ages, y=y * 100, name=name, line=dict(width=2, color=c["series"][i]),
                                 hovertemplate="%{y:.1f}% of futures still funded<extra>" + name + "</extra>"))
    _retire_marker(fig, mode, retire_age)
    fig.update_yaxes(title_text="% of simulations with money left", ticksuffix="%", range=[0, 102])
    fig.update_xaxes(title_text="Age")
    return _layout(fig, mode, "Chance the money is still there, by age", legend=len(curves) > 1,
                   hovermode="x unified")


def ending_distribution(ending_real, mode, unit="today's dollars"):
    c = THEMES[mode]
    edges = [0, 1, 250e3, 500e3, 1e6, 2e6, 4e6, 8e6, np.inf]
    labels = ["Ran out", "$0–250k", "$250k–500k", "$500k–1M", "$1M–2M", "$2M–4M", "$4M–8M", "$8M+"]
    counts = np.histogram(ending_real, bins=edges)[0] / len(ending_real) * 100
    colors = [c["critical"]] + [c["blue"]] * (len(labels) - 1)
    fig = go.Figure(go.Bar(x=labels, y=counts, marker=dict(color=colors, cornerradius=4, line=dict(color=c["surface"], width=1)),
                           hovertemplate="%{x}: %{y:.1f}% of simulations<extra></extra>",
                           text=[f"{v:.0f}%" if v >= 1 else "" for v in counts], textposition="outside",
                           textfont=dict(color=c["text2"], size=11)))
    fig.update_yaxes(title_text="% of simulations", ticksuffix="%", rangemode="tozero")
    return _layout(fig, mode, f"What's left at the end of the plan ({unit})", legend=False)


def donut(labels, values, mode, title):
    c = THEMES[mode]
    vals = [v for v in values]
    fig = go.Figure(go.Pie(labels=labels, values=vals, hole=0.58, sort=False, direction="clockwise",
                           marker=dict(colors=c["series"][:len(labels)], line=dict(color=c["surface"], width=2)),
                           textinfo="percent", textfont=dict(color="#ffffff", size=12),
                           hovertemplate="%{label}: %{percent} (%{customdata})<extra></extra>",
                           customdata=[f"${v:,.0f}" if max(values) > 1.5 else f"{v:.0%}" for v in values]))
    return _layout(fig, mode, title, legend=True, height=330,
                   legend_cfg=dict(orientation="v", x=1.0, xanchor="left", y=0.5, yanchor="middle"))


def stacked_bars(ages, series: dict, mode, title, retire_age=None, ytitle="Today's dollars"):
    c = THEMES[mode]
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        if np.allclose(y, 0):
            continue
        fig.add_trace(go.Bar(x=ages, y=y, name=name, marker=dict(color=c["series"][i], line=dict(color=c["surface"], width=1)),
                             hovertemplate="$%{y:,.0f}<extra>" + name + "</extra>"))
    fig.update_layout(barmode="stack")
    if retire_age is not None:
        _retire_marker(fig, mode, retire_age - 0.5)
    _money_axis(fig, ytitle)
    fig.update_xaxes(title_text="Age")
    return _layout(fig, mode, title, hovermode="x unified", bargap=0.15)


def lines(ages, series: dict, mode, title, ytitle="Today's dollars", retire_age=None, money=True):
    c = THEMES[mode]
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        fig.add_trace(go.Scatter(x=ages, y=y, name=name, line=dict(width=2, color=c["series"][i]),
                                 hovertemplate=("$%{y:,.0f}" if money else "%{y:.1f}") + "<extra>" + name + "</extra>"))
    if retire_age is not None:
        _retire_marker(fig, mode, retire_age)
    if money:
        _money_axis(fig, ytitle)
    else:
        fig.update_yaxes(title_text=ytitle)
    fig.update_xaxes(title_text="Age")
    return _layout(fig, mode, title, legend=len(series) > 1, hovermode="x unified")


def grouped_bars(ages, series: dict, mode, title, ytitle="Today's dollars", color_offset=0):
    c = THEMES[mode]
    fig = go.Figure()
    for i, (name, y) in enumerate(series.items()):
        fig.add_trace(go.Bar(x=ages, y=y, name=name,
                             marker=dict(color=c["series"][i + color_offset], cornerradius=3, line=dict(color=c["surface"], width=1)),
                             hovertemplate="$%{y:,.0f}<extra>" + name + "</extra>"))
    fig.update_layout(barmode="group")
    _money_axis(fig, ytitle)
    fig.update_xaxes(title_text="Age")
    return _layout(fig, mode, title, hovermode="x unified", bargap=0.2, bargroupgap=0.05)


def metric_bars(names, values, mode, title, fmt="money", highlight_best="max"):
    """One measure across strategies, one bar each (colour follows the strategy)."""
    c = THEMES[mode]
    text = [f"{v:.1f}%" if fmt == "pct" else f"${v/1e6:,.2f}M" if abs(v) >= 1e6 else f"${v/1e3:,.0f}k" for v in values]
    fig = go.Figure(go.Bar(x=names, y=values, text=text, textposition="outside", cliponaxis=False,
                           textfont=dict(color=c["text"], size=12),
                           marker=dict(color=c["series"][:len(names)], cornerradius=4),
                           hovertemplate="%{x}: %{text}<extra></extra>"))
    if fmt == "pct":
        lo = max(0, min(values) - 10)
        fig.update_yaxes(ticksuffix="%", range=[lo, 100 + 4])
    else:
        fig.update_yaxes(**MONEY_TICK, rangemode="tozero")
    fig.update_xaxes(tickfont=dict(size=11))
    return _layout(fig, mode, title, legend=False, height=320)


def return_heatmap(stock_cuts, bond_cuts, z, mode):
    """Chance of success (%) when long-run stock/bond returns are lower than history."""
    c = THEMES[mode]
    if mode == "light":
        scale = [[0, "#eaf3fe"], [0.5, "#6aabf1"], [1, "#0e3d7e"]]
    else:
        scale = [[0, "#14233a"], [0.5, "#1b64be"], [1, "#9dc8f7"]]
    x = [f"Bonds −{b} pt" if b else "Bonds: history" for b in bond_cuts]
    y = [f"Stocks −{s} pts" if s > 1 else (f"Stocks −{s} pt" if s else "Stocks: history") for s in stock_cuts]
    zmin, zmax = float(np.min(z)), float(np.max(z))
    fig = go.Figure(go.Heatmap(z=z, x=x, y=y, colorscale=scale, zmin=zmin, zmax=max(zmax, zmin + 1),
                               xgap=2, ygap=2, showscale=False,
                               hovertemplate="%{y}, %{x}: %{z:.1f}% chance of success<extra></extra>"))
    mid = (zmin + zmax) / 2
    for i, yl in enumerate(y):
        for j, xl in enumerate(x):
            v = z[i][j]
            strong = v > mid
            color = ("#ffffff" if strong else c["text"]) if mode == "light" else ("#0b0b0b" if strong else c["text"])
            fig.add_annotation(x=xl, y=yl, text=f"<b>{v:.0f}%</b>", showarrow=False, font=dict(color=color, size=14))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top", showgrid=False)
    fig = _layout(fig, mode, "Chance of success if long-run returns are lower", legend=False, height=330)
    fig.update_layout(margin=dict(t=84))
    return fig


def lever_bars(labels, deltas, base, mode):
    """Horizontal bars: change in success probability (percentage points) for each lever."""
    c = THEMES[mode]
    colors = [c["good"] if d >= 0 else c["critical"] for d in deltas]
    fig = go.Figure(go.Bar(y=labels, x=deltas, orientation="h", marker=dict(color=colors, cornerradius=4),
                           text=[f"{d:+.1f} pts" for d in deltas], textposition="outside", cliponaxis=False,
                           textfont=dict(color=c["text"]),
                           hovertemplate="%{y}: %{x:+.1f} percentage points<extra></extra>"))
    fig.update_xaxes(title_text=f"Change in chance of success (from {base:.1f}%)", ticksuffix=" pts",
                     zeroline=True, zerolinecolor=c["axis"], showgrid=True)
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, mode, "What moves the needle", legend=False, height=330)
