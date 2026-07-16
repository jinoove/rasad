"""
Tadawul Momentum Terminal — FastAPI Edition
محطة زخم تداول — بدون WebSocket، يعمل عبر HTTP مباشرة
"""

import os, json, hashlib
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Optional

import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands
from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

app = FastAPI(title="Tadawul Momentum Terminal")

# ─── قائمة الأسهم ───────────────────────────────────────────────────────────
SAUDI_TICKERS_RAW = [
    "2222", "1120", "1180", "1150", "7010", "2010", "1211", "1010",
    "1060", "7020", "4030", "4190", "1020", "1030",
    "2310", "1182", "2050", "2280", "4070", "4260", "2290",
    "3020", "3030", "7030", "8010", "8120", "4001", "4250", "6001",
]
TICKERS = list(dict.fromkeys([f"{t}.SR" for t in SAUDI_TICKERS_RAW]))

TICKER_NAMES = {
    "2222.SR": "أرامكو", "1120.SR": "الراجحي", "1180.SR": "الأهلي",
    "1150.SR": "الرياض", "7010.SR": "STC", "2010.SR": "سابك",
    "1211.SR": "معادن", "1010.SR": "الفرانسي", "1060.SR": "بنك الجزيرة",
    "7020.SR": "موبايلي", "4030.SR": "بصمة", "4190.SR": "جرير",
    "1020.SR": "بنك البلاد", "1030.SR": "بنك ساب",
    "2310.SR": "صناعات كيماوية", "1182.SR": "أبوظبي التجاري",
    "2050.SR": "سافكو", "2280.SR": "بترابيا", "4070.SR": "دله",
    "4260.SR": "تركي", "2290.SR": "يونسيكو", "3020.SR": "سمنت أرابيا",
    "3030.SR": "سمنت يمامة", "7030.SR": "زين السعودية",
    "8010.SR": "الأكاديمية", "8120.SR": "ميدغلف", "4001.SR": "ثمار",
    "4250.SR": "جازان", "6001.SR": "بتروكيم",
}

# ─── ألوان الثيم ─────────────────────────────────────────────────────────────
THEME = dict(
    bg="#0B0C10", sidebar="#0E0F14", card="#111217",
    border="#1E2028", gold="#C5A880", text="#E2E8F0",
    green="#4ADE80", red="#F87171", blue="#60A5FA",
    muted="#94A3B8",
)

# ─── Cache بسيط ──────────────────────────────────────────────────────────────
_cache: dict = {}


def get_cached(key: str, ttl: int = 1800):
    entry = _cache.get(key)
    if entry and (datetime.now() - entry["ts"]).seconds < ttl:
        return entry["data"]
    return None


def set_cached(key: str, data):
    _cache[key] = {"ts": datetime.now(), "data": data}


# ─── جلب البيانات ─────────────────────────────────────────────────────────────
def fetch_data(start: str, end: str) -> pd.DataFrame:
    key = f"raw_{start}_{end}"
    cached = get_cached(key)
    if cached is not None:
        return cached
    fetch_start = (pd.to_datetime(start) - timedelta(days=60)).strftime("%Y-%m-%d")
    fetch_end   = (pd.to_datetime(end)   + timedelta(days=1)).strftime("%Y-%m-%d")
    try:
        data = yf.download(
            TICKERS, start=fetch_start, end=fetch_end,
            group_by="ticker", auto_adjust=True, threads=True, progress=False,
        )
    except Exception:
        data = pd.DataFrame()
    set_cached(key, data)
    return data


def build_records(raw: pd.DataFrame, days: list[str]) -> list[dict]:
    if raw.empty or not days:
        return []
    lvl0 = raw.columns.get_level_values(0).unique() if isinstance(raw.columns, pd.MultiIndex) else []
    records = []
    for day_str in days:
        today = pd.to_datetime(day_str)
        prev_days = sorted([d for d in raw.index if d < today])[-3:]
        for ticker in TICKERS:
            try:
                if ticker not in lvl0:
                    continue
                t = raw[ticker].dropna(how="all")
                if today not in t.index:
                    continue
                close = float(t.loc[today, "Close"])
                vol   = float(t.loc[today, "Volume"])
                if pd.isna(close) or pd.isna(vol) or vol <= 0:
                    continue
                # التغيّر اليومي
                prev = t.loc[prev_days[-1], "Close"] if prev_days else close
                pct  = (close - prev) / prev * 100 if prev else 0
                # RSI
                closes = t["Close"].dropna()
                rsi = None
                if len(closes) >= 15:
                    rsi = RSIIndicator(closes, window=14).rsi().iloc[-1]
                    rsi = None if pd.isna(rsi) else round(float(rsi), 1)
                # MA50
                ma50 = float(closes.iloc[-50:].mean()) if len(closes) >= 10 else None
                records.append({
                    "ticker": ticker,
                    "name": TICKER_NAMES.get(ticker, ticker.replace(".SR", "")),
                    "date": day_str,
                    "close": round(close, 2),
                    "pct": round(pct, 2),
                    "vol": int(vol),
                    "rsi": rsi,
                    "ma50": round(ma50, 2) if ma50 else None,
                    "above_ma": close > ma50 if ma50 else False,
                })
            except Exception:
                pass
    return records


# ─── الصفحة الرئيسية ─────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=render_page())


@app.get("/technical", response_class=HTMLResponse)
async def technical_page():
    return HTMLResponse(content=render_page(page="technical"))


@app.get("/heatmap", response_class=HTMLResponse)
async def heatmap_page():
    return HTMLResponse(content=render_page(page="heatmap"))


# ─── API Endpoints ────────────────────────────────────────────────────────────
@app.get("/api/momentum")
async def api_momentum(
    start: str = Query(default=None),
    end:   str = Query(default=None),
):
    today = datetime.now().date()
    start = start or str(today - timedelta(days=7))
    end   = end   or str(today)
    raw   = fetch_data(start, end)
    if raw.empty:
        return JSONResponse({"error": "لا توجد بيانات", "charts": {}})

    mask = (raw.index >= pd.to_datetime(start)) & (raw.index <= pd.to_datetime(end))
    days = sorted(raw.index[mask].strftime("%Y-%m-%d").unique().tolist())
    if not days:
        return JSONResponse({"error": "لا توجد أيام تداول", "charts": {}})

    records = build_records(raw, days)
    if not records:
        return JSONResponse({"error": "لا توجد بيانات للعرض", "charts": {}})

    latest_day = days[-1]
    df = pd.DataFrame([r for r in records if r["date"] == latest_day])

    # ─── جدول الأداء ───
    perf_fig = go.Figure(data=[go.Table(
        header=dict(
            values=["السهم", "السعر", "التغيّر %", "الحجم", "RSI", "فوق MA50"],
            fill_color=THEME["card"],
            font=dict(color=THEME["gold"], size=13, family="Inter"),
            align="center", line_color=THEME["border"],
        ),
        cells=dict(
            values=[
                df["name"],
                df["close"].apply(lambda x: f"{x:.2f}"),
                df["pct"].apply(lambda x: f"+{x:.2f}%" if x >= 0 else f"{x:.2f}%"),
                df["vol"].apply(lambda x: f"{x:,.0f}"),
                df["rsi"].apply(lambda x: f"{x:.1f}" if x is not None else "—"),
                df["above_ma"].apply(lambda x: "✅" if x else "❌"),
            ],
            fill_color=[
                [THEME["card"]] * len(df),
                [THEME["card"]] * len(df),
                ["rgba(74,222,128,0.15)" if v >= 0 else "rgba(248,113,113,0.15)" for v in df["pct"]],
                [THEME["card"]] * len(df),
                [THEME["card"]] * len(df),
                [THEME["card"]] * len(df),
            ],
            font=dict(color=THEME["text"], size=12, family="Inter"),
            align="center", line_color=THEME["border"],
            height=28,
        ),
    )])
    perf_fig.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        margin=dict(l=0, r=0, t=0, b=0), height=max(400, len(df) * 32 + 60),
    )

    # ─── أعلى 10 ارتفاعاً ───
    top10 = df.nlargest(10, "pct")
    bar_fig = go.Figure(go.Bar(
        x=top10["name"], y=top10["pct"],
        marker_color=[THEME["green"] if v >= 0 else THEME["red"] for v in top10["pct"]],
        text=[f"+{v:.1f}%" if v >= 0 else f"{v:.1f}%" for v in top10["pct"]],
        textposition="outside", textfont=dict(color=THEME["text"], size=11),
    ))
    bar_fig.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        font=dict(color=THEME["text"], family="Inter"),
        xaxis=dict(tickfont=dict(color=THEME["muted"]), gridcolor=THEME["border"]),
        yaxis=dict(tickfont=dict(color=THEME["muted"]), gridcolor=THEME["border"]),
        margin=dict(l=10, r=10, t=30, b=10), height=320,
        title=dict(text="أعلى 10 ارتفاعاً", font=dict(color=THEME["gold"]), x=0.5),
    )

    # ─── توزيع RSI ───
    df_rsi = df[df["rsi"].notna()].copy()
    rsi_fig = go.Figure()
    if not df_rsi.empty:
        rsi_fig.add_trace(go.Bar(
            x=df_rsi["name"], y=df_rsi["rsi"],
            marker_color=[
                THEME["red"] if v > 70 else THEME["green"] if v < 30 else THEME["blue"]
                for v in df_rsi["rsi"]
            ],
            text=[f"{v:.0f}" for v in df_rsi["rsi"]],
            textposition="outside",
        ))
        rsi_fig.add_hline(y=70, line_dash="dash", line_color=THEME["red"], opacity=0.5)
        rsi_fig.add_hline(y=30, line_dash="dash", line_color=THEME["green"], opacity=0.5)
    rsi_fig.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        font=dict(color=THEME["text"], family="Inter"),
        xaxis=dict(tickfont=dict(color=THEME["muted"]), gridcolor=THEME["border"]),
        yaxis=dict(range=[0, 100], tickfont=dict(color=THEME["muted"]), gridcolor=THEME["border"]),
        margin=dict(l=10, r=10, t=30, b=10), height=300,
        title=dict(text="مؤشر RSI للأسهم", font=dict(color=THEME["gold"]), x=0.5),
    )

    stats = {
        "gainers": int((df["pct"] > 0).sum()),
        "losers":  int((df["pct"] < 0).sum()),
        "unchanged": int((df["pct"] == 0).sum()),
        "total":   len(df),
        "latest_day": latest_day,
        "avg_pct": round(float(df["pct"].mean()), 2),
    }

    return JSONResponse({
        "stats": stats,
        "table": perf_fig.to_json(),
        "bar":   bar_fig.to_json(),
        "rsi":   rsi_fig.to_json(),
    })


@app.get("/api/technical")
async def api_technical(
    ticker: str = Query(default="2222.SR"),
    start:  str = Query(default=None),
    end:    str = Query(default=None),
):
    today = datetime.now().date()
    start = start or str(today - timedelta(days=30))
    end   = end   or str(today)
    raw   = fetch_data(start, end)

    if raw.empty:
        return JSONResponse({"error": "لا توجد بيانات"})

    lvl0 = raw.columns.get_level_values(0).unique() if isinstance(raw.columns, pd.MultiIndex) else []
    if ticker not in lvl0:
        return JSONResponse({"error": f"لا توجد بيانات للسهم {ticker}"})

    t = raw[ticker].dropna(how="all")
    if len(t) < 10:
        return JSONResponse({"error": "بيانات غير كافية"})

    closes = t["Close"].dropna()
    name   = TICKER_NAMES.get(ticker, ticker.replace(".SR", ""))

    # ─── شمعدان OHLC ───
    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True,
        row_heights=[0.55, 0.25, 0.20],
        vertical_spacing=0.05,
        subplot_titles=["", "RSI", "MACD"],
    )

    # شمعدان
    fig.add_trace(go.Candlestick(
        x=t.index, open=t["Open"], high=t["High"], low=t["Low"], close=t["Close"],
        increasing_line_color=THEME["green"], decreasing_line_color=THEME["red"],
        name="OHLC",
    ), row=1, col=1)

    # Bollinger Bands
    if len(closes) >= 20:
        bb = BollingerBands(closes, window=20, window_dev=2)
        fig.add_trace(go.Scatter(x=t.index, y=bb.bollinger_hband(), name="BB+",
            line=dict(color=THEME["muted"], width=1, dash="dot"), showlegend=False), row=1, col=1)
        fig.add_trace(go.Scatter(x=t.index, y=bb.bollinger_lband(), name="BB-",
            line=dict(color=THEME["muted"], width=1, dash="dot"), fill="tonexty",
            fillcolor="rgba(148,163,184,0.05)", showlegend=False), row=1, col=1)

    # MA20, MA50
    if len(closes) >= 20:
        fig.add_trace(go.Scatter(x=t.index, y=closes.rolling(20).mean(), name="MA20",
            line=dict(color=THEME["blue"], width=1.5)), row=1, col=1)
    if len(closes) >= 50:
        fig.add_trace(go.Scatter(x=t.index, y=closes.rolling(50).mean(), name="MA50",
            line=dict(color=THEME["gold"], width=1.5)), row=1, col=1)

    # Volume
    vol_colors = [THEME["green"] if c >= o else THEME["red"]
                  for c, o in zip(t["Close"], t["Open"])]
    fig.add_trace(go.Bar(x=t.index, y=t["Volume"], name="Volume",
        marker_color=vol_colors, opacity=0.5, showlegend=False), row=1, col=1)

    # RSI
    if len(closes) >= 15:
        rsi = RSIIndicator(closes, window=14).rsi()
        fig.add_trace(go.Scatter(x=t.index, y=rsi, name="RSI",
            line=dict(color=THEME["blue"], width=2)), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color=THEME["red"], opacity=0.5, row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color=THEME["green"], opacity=0.5, row=2, col=1)
        fig.add_hrect(y0=70, y1=100, fillcolor=THEME["red"], opacity=0.05, row=2, col=1)
        fig.add_hrect(y0=0, y1=30, fillcolor=THEME["green"], opacity=0.05, row=2, col=1)

    # MACD
    if len(closes) >= 26:
        macd_ind = MACD(closes)
        macd_line = macd_ind.macd()
        signal    = macd_ind.macd_signal()
        hist      = macd_ind.macd_diff()
        fig.add_trace(go.Bar(x=t.index, y=hist, name="Hist",
            marker_color=[THEME["green"] if v >= 0 else THEME["red"] for v in hist],
            showlegend=False), row=3, col=1)
        fig.add_trace(go.Scatter(x=t.index, y=macd_line, name="MACD",
            line=dict(color=THEME["blue"], width=1.5)), row=3, col=1)
        fig.add_trace(go.Scatter(x=t.index, y=signal, name="Signal",
            line=dict(color=THEME["gold"], width=1.5, dash="dot")), row=3, col=1)

    fig.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        font=dict(color=THEME["text"], family="Inter"),
        xaxis_rangeslider_visible=False,
        legend=dict(bgcolor=THEME["card"], bordercolor=THEME["border"],
                    font=dict(color=THEME["muted"], size=11)),
        margin=dict(l=10, r=10, t=40, b=10), height=700,
        title=dict(text=f"{name} ({ticker}) — التحليل الفني",
                   font=dict(color=THEME["gold"]), x=0.5),
    )
    for row in [1, 2, 3]:
        fig.update_xaxes(gridcolor=THEME["border"], zeroline=False, row=row, col=1)
        fig.update_yaxes(gridcolor=THEME["border"], zeroline=False, row=row, col=1)

    return JSONResponse({"chart": fig.to_json()})


@app.get("/api/heatmap")
async def api_heatmap(
    start: str = Query(default=None),
    end:   str = Query(default=None),
):
    today = datetime.now().date()
    start = start or str(today - timedelta(days=7))
    end   = end   or str(today)
    raw   = fetch_data(start, end)
    if raw.empty:
        return JSONResponse({"error": "لا توجد بيانات"})

    mask = (raw.index >= pd.to_datetime(start)) & (raw.index <= pd.to_datetime(end))
    days = sorted(raw.index[mask].strftime("%Y-%m-%d").unique().tolist())
    if not days:
        return JSONResponse({"error": "لا توجد أيام تداول"})

    records = build_records(raw, days)
    if not records:
        return JSONResponse({"error": "لا توجد بيانات للعرض"})

    df  = pd.DataFrame(records)
    lat = df[df["date"] == days[-1]].copy()

    # ─── Treemap ───
    tree = px.treemap(
        lat, path=["name"], values="vol", color="pct",
        color_continuous_scale=[[0, THEME["red"]], [0.5, "#1E2028"], [1, THEME["green"]]],
        color_continuous_midpoint=0,
        custom_data=["ticker", "close", "pct", "vol"],
    )
    tree.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[2]:+.2f}%",
        hovertemplate="<b>%{label}</b><br>السعر: %{customdata[1]:.2f}<br>"
                      "التغيّر: %{customdata[2]:+.2f}%<br>الحجم: %{customdata[3]:,.0f}<extra></extra>",
    )
    tree.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        font=dict(color=THEME["text"], family="Inter"),
        margin=dict(l=0, r=0, t=40, b=0), height=480,
        title=dict(text="خريطة السوق (حجم × تغيّر)", font=dict(color=THEME["gold"]), x=0.5),
        coloraxis_showscale=True,
        coloraxis_colorbar=dict(
            tickfont=dict(color=THEME["muted"]),
            title=dict(text="%", font=dict(color=THEME["muted"])),
        ),
    )

    # ─── Scatter حجم × تغيّر ───
    scatter = go.Figure(go.Scatter(
        x=lat["vol"], y=lat["pct"], mode="markers+text",
        text=lat["name"], textposition="top center",
        marker=dict(
            size=14,
            color=lat["pct"],
            colorscale=[[0, THEME["red"]], [0.5, THEME["blue"]], [1, THEME["green"]]],
            showscale=False,
            line=dict(color=THEME["border"], width=1),
        ),
        hovertemplate="<b>%{text}</b><br>حجم: %{x:,.0f}<br>تغيّر: %{y:+.2f}%<extra></extra>",
    ))
    scatter.update_layout(
        paper_bgcolor=THEME["bg"], plot_bgcolor=THEME["bg"],
        font=dict(color=THEME["text"], family="Inter"),
        xaxis=dict(title="حجم التداول", gridcolor=THEME["border"], tickfont=dict(color=THEME["muted"])),
        yaxis=dict(title="التغيّر %", gridcolor=THEME["border"], tickfont=dict(color=THEME["muted"])),
        margin=dict(l=10, r=10, t=40, b=10), height=380,
        title=dict(text="العلاقة: حجم التداول × التغيّر اليومي",
                   font=dict(color=THEME["gold"]), x=0.5),
    )
    scatter.add_hline(y=0, line_dash="dash", line_color=THEME["muted"], opacity=0.4)

    return JSONResponse({"treemap": tree.to_json(), "scatter": scatter.to_json()})


# ─── HTML Template ────────────────────────────────────────────────────────────
def render_page(page: str = "momentum") -> str:
    today = datetime.now().date()
    start_def = str(today - timedelta(days=7))
    end_def   = str(today)
    tickers_opts = "".join(
        f'<option value="{t}">{TICKER_NAMES.get(t, t.replace(".SR",""))} ({t.replace(".SR","")})</option>'
        for t in TICKERS
    )
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Tadawul Momentum Terminal</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    html,body{{height:100%;font-family:'IBM Plex Sans Arabic',system-ui,sans-serif;
      background:{THEME["bg"]};color:{THEME["text"]};direction:rtl}}
    ::-webkit-scrollbar{{width:6px;height:6px}}
    ::-webkit-scrollbar-track{{background:{THEME["sidebar"]}}}
    ::-webkit-scrollbar-thumb{{background:{THEME["border"]};border-radius:3px}}

    /* ─── Layout ─── */
    .layout{{display:flex;height:100vh;overflow:hidden}}
    .sidebar{{width:220px;flex-shrink:0;background:{THEME["sidebar"]};
      border-left:1px solid {THEME["border"]};display:flex;flex-direction:column;
      overflow-y:auto;padding:1rem 0}}
    .main{{flex:1;overflow-y:auto;padding:1.25rem}}

    /* ─── Logo ─── */
    .logo{{padding:0 1rem 1rem;border-bottom:1px solid {THEME["border"]};margin-bottom:1rem}}
    .logo-title{{font-size:.95rem;font-weight:700;color:{THEME["gold"]};letter-spacing:.5px}}
    .logo-sub{{font-size:.7rem;color:{THEME["muted"]};margin-top:.25rem}}

    /* ─── Nav ─── */
    .nav-item{{display:flex;align-items:center;gap:.5rem;padding:.6rem 1rem;
      font-size:.875rem;color:{THEME["muted"]};cursor:pointer;
      border-right:3px solid transparent;transition:all .15s}}
    .nav-item:hover{{color:{THEME["text"]};background:{THEME["card"]}}}
    .nav-item.active{{color:{THEME["gold"]};border-right-color:{THEME["gold"]};
      background:{THEME["card"]}}}

    /* ─── Controls ─── */
    .controls{{background:{THEME["card"]};border:1px solid {THEME["border"]};
      border-radius:8px;padding:1rem;margin-bottom:1rem;
      display:flex;gap:.75rem;flex-wrap:wrap;align-items:flex-end}}
    .ctrl-group{{display:flex;flex-direction:column;gap:.3rem}}
    .ctrl-label{{font-size:.75rem;color:{THEME["muted"]}}}
    .ctrl-input{{background:{THEME["sidebar"]};border:1px solid {THEME["border"]};
      border-radius:6px;padding:.4rem .6rem;color:{THEME["text"]};font-size:.8rem;
      font-family:inherit;min-width:110px}}
    .ctrl-input:focus{{outline:none;border-color:{THEME["gold"]}}}
    .ctrl-btn{{background:{THEME["gold"]};color:#000;border:none;
      border-radius:6px;padding:.45rem .9rem;font-weight:600;
      font-size:.8rem;cursor:pointer;font-family:inherit;transition:opacity .15s}}
    .ctrl-btn:hover{{opacity:.85}}
    .ctrl-btn:disabled{{opacity:.5;cursor:not-allowed}}

    /* ─── Stats ─── */
    .stats-row{{display:flex;gap:.75rem;margin-bottom:1rem;flex-wrap:wrap}}
    .stat-card{{background:{THEME["card"]};border:1px solid {THEME["border"]};
      border-radius:8px;padding:.75rem 1rem;flex:1;min-width:120px}}
    .stat-val{{font-size:1.4rem;font-weight:700;line-height:1}}
    .stat-lbl{{font-size:.75rem;color:{THEME["muted"]};margin-top:.25rem}}
    .clr-green{{color:{THEME["green"]}}}
    .clr-red{{color:{THEME["red"]}}}
    .clr-gold{{color:{THEME["gold"]}}}
    .clr-blue{{color:{THEME["blue"]}}}

    /* ─── Chart cards ─── */
    .chart-card{{background:{THEME["card"]};border:1px solid {THEME["border"]};
      border-radius:8px;padding:1rem;margin-bottom:1rem}}
    .chart-title{{font-size:.85rem;font-weight:600;color:{THEME["gold"]};
      margin-bottom:.5rem}}

    /* ─── Loading ─── */
    .loader{{display:flex;align-items:center;justify-content:center;
      min-height:200px;color:{THEME["muted"]};font-size:.9rem;gap:.5rem}}
    .spinner{{width:20px;height:20px;border:2px solid {THEME["border"]};
      border-top-color:{THEME["gold"]};border-radius:50%;
      animation:spin .8s linear infinite}}
    @keyframes spin{{to{{transform:rotate(360deg)}}}}

    /* ─── Error ─── */
    .error-box{{background:#1a0a0a;border:1px solid {THEME["red"]};border-radius:8px;
      padding:1rem;color:{THEME["red"]};font-size:.875rem}}

    /* ─── Day badge ─── */
    .day-badge{{display:inline-block;background:{THEME["card"]};
      border:1px solid {THEME["gold"]};border-radius:4px;
      padding:.15rem .5rem;font-size:.75rem;color:{THEME["gold"]};
      margin-right:.5rem}}

    /* ─── Page sections ─── */
    .page{{display:none}}.page.active{{display:block}}
    .page-title{{font-size:1.1rem;font-weight:700;color:{THEME["gold"]};
      margin-bottom:1rem;display:flex;align-items:center;gap:.5rem}}
  </style>
</head>
<body>
<div class="layout">

  <!-- ─── Sidebar ─── -->
  <div class="sidebar">
    <div class="logo">
      <div class="logo-title">📈 Tadawul Terminal</div>
      <div class="logo-sub">محطة زخم السوق السعودي</div>
    </div>

    <div class="nav-item {'active' if page=='momentum' else ''}" onclick="showPage('momentum')">
      🏠 رصد الزخم اليومي
    </div>
    <div class="nav-item {'active' if page=='technical' else ''}" onclick="showPage('technical')">
      📈 التحليل الفني
    </div>
    <div class="nav-item {'active' if page=='heatmap' else ''}" onclick="showPage('heatmap')">
      🔥 خريطة الحرارة
    </div>

    <div style="margin-top:auto;padding:1rem;border-top:1px solid {THEME['border']};
      font-size:.7rem;color:{THEME['muted']}">
      البيانات: Yahoo Finance<br>
      آخر تحديث: <span id="last-update">—</span>
    </div>
  </div>

  <!-- ─── Main ─── -->
  <div class="main">

    <!-- ══ صفحة رصد الزخم ══ -->
    <div class="page {'active' if page=='momentum' else ''}" id="page-momentum">
      <div class="page-title">🏠 رصد الزخم اليومي</div>

      <div class="controls">
        <div class="ctrl-group">
          <div class="ctrl-label">من</div>
          <input type="date" class="ctrl-input" id="m-start" value="{start_def}"/>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">إلى</div>
          <input type="date" class="ctrl-input" id="m-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="m-btn" onclick="loadMomentum()">تحديث البيانات</button>
      </div>

      <div id="m-stats" class="stats-row"></div>
      <div id="m-error"></div>

      <div class="chart-card">
        <div class="chart-title">أداء الأسهم</div>
        <div id="m-table"><div class="loader"><div class="spinner"></div>جاري التحميل...</div></div>
      </div>
      <div class="chart-card">
        <div id="m-bar"><div class="loader"><div class="spinner"></div></div></div>
      </div>
      <div class="chart-card">
        <div id="m-rsi"><div class="loader"><div class="spinner"></div></div></div>
      </div>
    </div>

    <!-- ══ صفحة التحليل الفني ══ -->
    <div class="page {'active' if page=='technical' else ''}" id="page-technical">
      <div class="page-title">📈 التحليل الفني</div>

      <div class="controls">
        <div class="ctrl-group">
          <div class="ctrl-label">السهم</div>
          <select class="ctrl-input" id="t-ticker" style="min-width:160px">
            {tickers_opts}
          </select>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">من</div>
          <input type="date" class="ctrl-input" id="t-start" value="{str(today - timedelta(days=60))}"/>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">إلى</div>
          <input type="date" class="ctrl-input" id="t-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="t-btn" onclick="loadTechnical()">تحليل</button>
      </div>

      <div id="t-error"></div>
      <div class="chart-card">
        <div id="t-chart"><div class="loader"><div class="spinner"></div>جاري التحميل...</div></div>
      </div>
    </div>

    <!-- ══ صفحة خريطة الحرارة ══ -->
    <div class="page {'active' if page=='heatmap' else ''}" id="page-heatmap">
      <div class="page-title">🔥 خريطة الحرارة</div>

      <div class="controls">
        <div class="ctrl-group">
          <div class="ctrl-label">من</div>
          <input type="date" class="ctrl-input" id="h-start" value="{start_def}"/>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">إلى</div>
          <input type="date" class="ctrl-input" id="h-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="h-btn" onclick="loadHeatmap()">تحديث</button>
      </div>

      <div id="h-error"></div>
      <div class="chart-card">
        <div id="h-treemap"><div class="loader"><div class="spinner"></div>جاري التحميل...</div></div>
      </div>
      <div class="chart-card">
        <div id="h-scatter"><div class="loader"><div class="spinner"></div></div></div>
      </div>
    </div>

  </div><!-- /main -->
</div><!-- /layout -->

<script>
const BASE = window.location.origin + (window.location.pathname.replace(/\\/+$/, '') || '');

// ─── Page navigation ──────────────────────────────────────────────────────
function showPage(name) {{
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('page-' + name).classList.add('active');
  document.querySelectorAll('.nav-item').forEach(n => {{
    if (n.textContent.includes(name === 'momentum' ? '🏠' : name === 'technical' ? '📈' : '🔥'))
      n.classList.add('active');
  }});
  if (name === 'momentum') loadMomentum();
  else if (name === 'technical') loadTechnical();
  else loadHeatmap();
}}

// ─── Fetch helper ─────────────────────────────────────────────────────────
async function apiFetch(url) {{
  const r = await fetch(url);
  return r.json();
}}

function plotChart(divId, figJson) {{
  const fig = JSON.parse(figJson);
  Plotly.react(divId, fig.data, fig.layout, {{responsive:true, displaylogo:false,
    modeBarButtonsToRemove:['select2d','lasso2d','autoScale2d']}});
}}

function setLoading(ids) {{
  ids.forEach(id => {{
    const el = document.getElementById(id);
    if (el) el.innerHTML = '<div class="loader"><div class="spinner"></div>جاري التحميل...</div>';
  }});
}}

function showError(divId, msg) {{
  const el = document.getElementById(divId);
  if (el) el.innerHTML = '<div class="error-box">⚠️ ' + msg + '</div>';
}}

// ─── Momentum ─────────────────────────────────────────────────────────────
async function loadMomentum() {{
  const start = document.getElementById('m-start').value;
  const end   = document.getElementById('m-end').value;
  const btn   = document.getElementById('m-btn');
  btn.disabled = true; btn.textContent = 'جاري التحميل...';
  setLoading(['m-table','m-bar','m-rsi']);
  document.getElementById('m-stats').innerHTML = '';
  document.getElementById('m-error').innerHTML = '';
  try {{
    const d = await apiFetch(`${{BASE}}/api/momentum?start=${{start}}&end=${{end}}`);
    if (d.error) {{ showError('m-error', d.error); return; }}
    const s = d.stats;
    document.getElementById('m-stats').innerHTML = `
      <div class="stat-card"><div class="stat-val clr-green">${{s.gainers}}</div><div class="stat-lbl">صاعد</div></div>
      <div class="stat-card"><div class="stat-val clr-red">${{s.losers}}</div><div class="stat-lbl">هابط</div></div>
      <div class="stat-card"><div class="stat-val clr-gold">${{s.total}}</div><div class="stat-lbl">إجمالي الأسهم</div></div>
      <div class="stat-card"><div class="stat-val ${{s.avg_pct>=0?'clr-green':'clr-red'}}">${{s.avg_pct>=0?'+':''}}${{s.avg_pct}}%</div><div class="stat-lbl">متوسط التغيّر</div></div>
      <div class="stat-card"><div class="stat-val clr-blue" style="font-size:.9rem">${{s.latest_day}}</div><div class="stat-lbl">آخر يوم تداول</div></div>
    `;
    plotChart('m-table', d.table);
    plotChart('m-bar',   d.bar);
    plotChart('m-rsi',   d.rsi);
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('ar');
  }} catch(e) {{
    showError('m-error', 'خطأ في التحميل: ' + e.message);
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحديث البيانات';
  }}
}}

// ─── Technical ────────────────────────────────────────────────────────────
async function loadTechnical() {{
  const ticker = document.getElementById('t-ticker').value;
  const start  = document.getElementById('t-start').value;
  const end    = document.getElementById('t-end').value;
  const btn    = document.getElementById('t-btn');
  btn.disabled = true; btn.textContent = 'جاري التحليل...';
  setLoading(['t-chart']);
  document.getElementById('t-error').innerHTML = '';
  try {{
    const d = await apiFetch(`${{BASE}}/api/technical?ticker=${{ticker}}&start=${{start}}&end=${{end}}`);
    if (d.error) {{ showError('t-error', d.error); return; }}
    plotChart('t-chart', d.chart);
  }} catch(e) {{
    showError('t-error', 'خطأ في التحميل: ' + e.message);
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحليل';
  }}
}}

// ─── Heatmap ──────────────────────────────────────────────────────────────
async function loadHeatmap() {{
  const start = document.getElementById('h-start').value;
  const end   = document.getElementById('h-end').value;
  const btn   = document.getElementById('h-btn');
  btn.disabled = true; btn.textContent = 'جاري التحميل...';
  setLoading(['h-treemap','h-scatter']);
  document.getElementById('h-error').innerHTML = '';
  try {{
    const d = await apiFetch(`${{BASE}}/api/heatmap?start=${{start}}&end=${{end}}`);
    if (d.error) {{ showError('h-error', d.error); return; }}
    plotChart('h-treemap', d.treemap);
    plotChart('h-scatter', d.scatter);
  }} catch(e) {{
    showError('h-error', 'خطأ في التحميل: ' + e.message);
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحديث';
  }}
}}

// ─── Auto-load on start ───────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {{
  const page = window.location.pathname.includes('technical') ? 'technical'
             : window.location.pathname.includes('heatmap')   ? 'heatmap'
             : 'momentum';
  loadMomentum();
  if (page === 'technical') setTimeout(loadTechnical, 100);
  if (page === 'heatmap')   setTimeout(loadHeatmap,   100);
}});
</script>
</body>
</html>"""


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port)
