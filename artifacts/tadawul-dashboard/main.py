"""
Tadawul Momentum Terminal — FastAPI Edition
محطة زخم تداول — يعمل عبر HTTP مباشرة (FastAPI + Plotly)
"""

import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

app = FastAPI(title="Tadawul Momentum Terminal")
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")),
    name="static",
)

# ─── قائمة الأسهم (من المصدر الأصلي) ────────────────────────────────────────
SAUDI_TICKERS_RAW = [
    "1120", "1150", "1180", "2222", "1155", "2010", "7010", "1060", "2310", "1182",
    "7020", "4030", "4190", "2120", "4260", "2050", "2280", "1810", "4003", "4013",
    "2290", "4070", "1301", "1211", "1010", "1080", "1020", "1030", "1201", "2020",
    "2330", "2350", "2381", "3001", "3020", "3030", "4001", "4002", "4160", "4250",
    "6001", "7030", "7040", "8010", "8110", "8120", "8210", "8310", "2080", "4040",
]
TICKERS = list(dict.fromkeys([f"{t}.SR" for t in SAUDI_TICKERS_RAW]))

COMPANY_NAMES = {
    "1120.SR": "مصرف الراجحي",
    "1150.SR": "مصرف الإنماء",
    "1180.SR": "البنك الأهلي",
    "2222.SR": "أرامكو السعودية",
    "7010.SR": "STC",
    "2010.SR": "سابك",
    "1155.SR": "البنك السعودي للاستثمار",
    "1060.SR": "بنك الجزيرة",
    "7020.SR": "موبايلي",
    "4030.SR": "البحري",
    "1211.SR": "معادن",
    "1010.SR": "بنك الرياض",
    "1182.SR": "البنك التجاري الدولي",
    "2310.SR": "صناعات كيماوية",
    "4190.SR": "جرير",
    "2120.SR": "المتقدمة",
    "4260.SR": "تركي",
    "2050.SR": "سافكو",
    "2280.SR": "بترابيا",
    "1810.SR": "المجموعة السعودية",
    "4003.SR": "ثوب",
    "4013.SR": "أمريكانا",
    "2290.SR": "يونسيكو",
    "4070.SR": "دله",
    "1301.SR": "اليمامة للحديد",
    "1080.SR": "العربي الوطني",
    "1020.SR": "بنك البلاد",
    "1030.SR": "بنك ساب",
    "1201.SR": "تكامل",
    "2020.SR": "سابك للبتروكيماويات",
    "2330.SR": "أدفانسد",
    "2350.SR": "سيمبكو",
    "2381.SR": "بترو رابغ",
    "3001.SR": "الحليج",
    "3020.SR": "سمنت أرابيا",
    "3030.SR": "سمنت يمامة",
    "4001.SR": "ثمار",
    "4002.SR": "أنابيب",
    "4160.SR": "تبوك الزراعية",
    "4250.SR": "جازان",
    "6001.SR": "بتروكيم",
    "7030.SR": "زين السعودية",
    "7040.SR": "فيفا",
    "8010.SR": "الأكاديمية",
    "8110.SR": "المجموعة المتحدة",
    "8120.SR": "ميدغلف",
    "8210.SR": "الشركة السعودية للتأمين",
    "8310.SR": "الراجحي للتكافل",
    "2080.SR": "الإتحاد",
    "4040.SR": "أسواق العثيم",
}

# ─── ألوان الثيم ──────────────────────────────────────────────────────────────
BG       = "#0B0C10"
SIDEBAR  = "#111217"
CARD     = "#13141A"
BORDER   = "#1F2026"
GOLD     = "#C5A880"
TEXT     = "#E2E8F0"
GREEN    = "#81C784"
RED      = "#E57373"
BLUE     = "#4FC3F7"
MUTED    = "#94A3B8"
VOL_BLUE = "#19455E"

# ─── كاش بسيط ────────────────────────────────────────────────────────────────
_cache: dict = {}


def get_cached(key: str, ttl: int = 3600):
    entry = _cache.get(key)
    if entry and (datetime.now() - entry["ts"]).total_seconds() < ttl:
        return entry["data"]
    return None


def set_cached(key: str, data):
    _cache[key] = {"ts": datetime.now(), "data": data}


# ─── جلب البيانات ─────────────────────────────────────────────────────────────
def fetch_data(start_date, end_date) -> pd.DataFrame:
    """
    start_date, end_date: date objects or YYYY-MM-DD strings.
    Always fetches 45 extra days before start for smooth averages (as in original).
    """
    if isinstance(start_date, str):
        start_date = pd.to_datetime(start_date).date()
    if isinstance(end_date, str):
        end_date = pd.to_datetime(end_date).date()

    key = f"raw_{start_date}_{end_date}"
    cached = get_cached(key)
    if cached is not None:
        return cached

    fetch_start = start_date - timedelta(days=45)
    fetch_end   = end_date   + timedelta(days=1)

    try:
        data = yf.download(
            TICKERS,
            start=str(fetch_start),
            end=str(fetch_end),
            group_by="ticker",
            auto_adjust=True,
            threads=True,
            progress=False,
        )
    except Exception:
        data = pd.DataFrame()

    set_cached(key, data)
    return data


def get_trading_days(raw: pd.DataFrame, start_date, end_date) -> list:
    """Return sorted trading day strings within [start_date, end_date]."""
    mask = (raw.index >= pd.to_datetime(start_date)) & (raw.index <= pd.to_datetime(end_date))
    days = raw.index[mask].strftime("%Y-%m-%d").unique().tolist()
    return sorted(days)


def get_ticker_levels(raw: pd.DataFrame):
    if raw.empty:
        return []
    if isinstance(raw.columns, pd.MultiIndex):
        return list(raw.columns.get_level_values(0).unique())
    return []


# ─── الصفحات ─────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=render_shell(page="momentum"))


@app.get("/technical", response_class=HTMLResponse)
async def technical_page():
    return HTMLResponse(content=render_shell(page="technical"))


# ─── API: رصد الزخم ──────────────────────────────────────────────────────────
@app.get("/api/momentum")
async def api_momentum(
    start: str = Query(default=None),
    end:   str = Query(default=None),
):
    today = datetime.now().date()
    start = start or str(today - timedelta(days=10))
    end   = end   or str(today)

    # التحقق من صحة التواريخ
    try:
        s = pd.to_datetime(start).date()
        e = pd.to_datetime(end).date()
    except Exception:
        return JSONResponse({"error": "تنسيق التاريخ غير صحيح"})

    if (e - s).days > 31:
        return JSONResponse({"error": "الحد الأقصى للنطاق الزمني هو شهر واحد"})
    if s >= e:
        return JSONResponse({"error": "تاريخ البدء يجب أن يكون قبل تاريخ الانتهاء"})

    raw = fetch_data(s, e)
    if raw.empty or raw.dropna(how="all").empty:
        return JSONResponse({"error": "لا توجد بيانات متاحة لهذه الفترة"})

    lvl0 = get_ticker_levels(raw)
    if not lvl0:
        return JSONResponse({"error": "فشل في قراءة هيكل البيانات"})

    target_days = get_trading_days(raw, s, e)
    if not target_days:
        return JSONResponse({"error": "لا توجد أيام تداول فعلية في النطاق المحدد"})

    # ─── حساب التكرار العالمي عبر جميع الأيام ────────────────────────────────
    global_gainer_counts: dict = {}
    global_volume_counts: dict = {}

    for day_str in target_days:
        current_day = pd.to_datetime(day_str)
        day_gainers = []
        day_vols = []
        for ticker in TICKERS:
            try:
                if ticker not in lvl0:
                    continue
                t_data = raw[ticker]
                if current_day not in t_data.index:
                    continue
                close = t_data.loc[current_day, "Close"]
                vol   = t_data.loc[current_day, "Volume"]
                if pd.isna(close) or pd.isna(vol) or vol <= 0:
                    continue
                idx = t_data.index.get_loc(current_day)
                pct = ((close - t_data.iloc[idx - 1]["Close"]) / t_data.iloc[idx - 1]["Close"]) * 100 if idx > 0 else 0.0
                ticker_clean = ticker.replace(".SR", "")
                day_gainers.append((ticker_clean, pct))
                day_vols.append((ticker_clean, float(vol)))
            except Exception:
                continue

        valid_gainers = [(t, p) for t, p in day_gainers if p > 0]
        top_gainers_clean = [t for t, _ in sorted(valid_gainers, key=lambda x: x[1], reverse=True)[:10]]
        top_vols_clean    = [t for t, _ in sorted(day_vols,     key=lambda x: x[1], reverse=True)[:10]]

        for g in top_gainers_clean:
            global_gainer_counts[g] = global_gainer_counts.get(g, 0) + 1
        for v in top_vols_clean:
            global_volume_counts[v] = global_volume_counts.get(v, 0) + 1

    # ─── بناء بيانات كل يوم ──────────────────────────────────────────────────
    days_output = []

    for day_str in sorted(target_days, reverse=True):
        current_day = pd.to_datetime(day_str)
        day_data = []

        for ticker in TICKERS:
            try:
                if ticker not in lvl0:
                    continue
                t_data = raw[ticker]
                if current_day not in t_data.index:
                    continue
                close = t_data.loc[current_day, "Close"]
                vol   = t_data.loc[current_day, "Volume"]
                if pd.isna(close) or pd.isna(vol) or vol <= 0:
                    continue
                idx = t_data.index.get_loc(current_day)
                pct = np.round(((close - t_data.iloc[idx - 1]["Close"]) / t_data.iloc[idx - 1]["Close"]) * 100, 2) if idx > 0 else 0.0
                momentum = np.round(pct * np.log1p(vol), 2) if pct > 0 else 0.0
                ticker_clean = ticker.replace(".SR", "")
                company_name = COMPANY_NAMES.get(ticker, f"شركة {ticker_clean}")
                day_data.append({
                    "ticker":  ticker_clean,
                    "company": company_name,
                    "close":   np.round(float(close), 2),
                    "pct":     pct,
                    "vol":     int(vol),
                    "momentum": momentum,
                })
            except Exception:
                continue

        if not day_data:
            days_output.append({"date": day_str, "empty": True})
            continue

        df = pd.DataFrame(day_data)
        top_gainers_df = df[df["pct"] > 0].sort_values("pct", ascending=False).head(10).copy()
        top_volume_df  = df.sort_values("vol", ascending=False).head(10).copy()
        top_momentum_df = df.sort_values("momentum", ascending=False).head(10).copy()

        overlap = set(top_gainers_df["ticker"]) & set(top_volume_df["ticker"])
        gainer_count = int((df["pct"] > 0).sum())
        total_vol_m  = round(df["vol"].sum() / 1_000_000, 2)
        hero_row     = df.sort_values("momentum", ascending=False).iloc[0] if not df.empty else None
        hero_name    = hero_row["company"] if hero_row is not None else "غير متوفر"

        days_output.append({
            "date": day_str,
            "empty": False,
            "kpi": {
                "gainer_count": gainer_count,
                "total_vol_m":  total_vol_m,
                "hero_name":    hero_name,
            },
            "gainers_table": _build_gainers_table(top_gainers_df, overlap, global_gainer_counts),
            "volume_table":  _build_volume_table(top_volume_df, overlap, global_volume_counts),
            "momentum_table": _build_momentum_table(top_momentum_df, overlap, global_gainer_counts),
        })

    return JSONResponse({"days": days_output})


def _row_color_gainer(ticker_clean: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#A38450"  # gold
    count = counts.get(ticker_clean, 0)
    if count >= 3:
        return "#0E291C"
    elif count == 2:
        return "#173B29"
    else:
        return "#1E4631"


def _row_text_gainer(ticker_clean: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#000000"
    count = counts.get(ticker_clean, 0)
    if count >= 3:
        return "#81C784"
    elif count == 2:
        return "#A5D6A7"
    else:
        return "#C8E6C9"


def _row_color_volume(ticker_clean: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#A38450"
    count = counts.get(ticker_clean, 0)
    if count >= 3:
        return "#0B2230"
    elif count == 2:
        return "#113449"
    else:
        return "#19455E"


def _row_text_volume(ticker_clean: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#000000"
    count = counts.get(ticker_clean, 0)
    if count >= 3:
        return "#4FC3F7"
    elif count == 2:
        return "#81D4FA"
    else:
        return "#B3E5FC"


def _plotly_table_json(headers, columns, bg_cols, text_cols, height=320) -> str:
    fig = go.Figure(data=[go.Table(
        header=dict(
            values=headers,
            fill_color=SIDEBAR,
            font=dict(color=GOLD, size=12, family="Inter, Tahoma, Arial"),
            align="center",
            line_color=BORDER,
            height=30,
        ),
        cells=dict(
            values=columns,
            fill_color=bg_cols,
            font=dict(color=text_cols, size=12, family="Inter, Tahoma, Arial"),
            align="center",
            line_color=BORDER,
            height=28,
        ),
    )])
    fig.update_layout(
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        margin=dict(l=0, r=0, t=0, b=0),
        height=height,
    )
    return fig.to_json()


def _build_gainers_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    bg_colors  = [[_row_color_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 4
    txt_colors = [[_row_text_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 4

    return _plotly_table_json(
        headers=["رمز السهم", "الشركة", "سعر الإغلاق", "نسبة التغير %"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:.2f}" for v in df["close"]],
            [f"{v:+.2f}%" for v in df["pct"]],
        ],
        bg_cols=bg_colors,
        text_cols=txt_colors,
        height=max(280, n * 30 + 50),
    )


def _build_volume_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    bg_colors  = [[_row_color_volume(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 4
    txt_colors = [[_row_text_volume(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 4

    return _plotly_table_json(
        headers=["رمز السهم", "الشركة", "سعر الإغلاق", "الحجم (الكمية)"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:.2f}" for v in df["close"]],
            [f"{int(v):,}" for v in df["vol"]],
        ],
        bg_cols=bg_colors,
        text_cols=txt_colors,
        height=max(280, n * 30 + 50),
    )


def _build_momentum_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    bg_colors  = [[_row_color_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 6
    txt_colors = [[_row_text_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in df.iterrows()]] * 6

    return _plotly_table_json(
        headers=["رمز السهم", "الشركة", "سعر الإغلاق", "نسبة التغير %", "الحجم", "مؤشر الزخم"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:.2f}" for v in df["close"]],
            [f"{v:+.2f}%" for v in df["pct"]],
            [f"{int(v):,}" for v in df["vol"]],
            [f"{v:.2f}" for v in df["momentum"]],
        ],
        bg_cols=bg_colors,
        text_cols=txt_colors,
        height=max(280, n * 30 + 50),
    )


# ─── API: التحليل الفني للشركات ──────────────────────────────────────────────
@app.get("/api/technical")
async def api_technical(
    ticker: str = Query(default="2222.SR"),
    period: int = Query(default=7),
    end:    str = Query(default=None),
):
    today = datetime.now().date()
    end_date = pd.to_datetime(end).date() if end else today
    start_date = end_date - timedelta(days=45)  # نطاق خلفي 45 يوم

    raw = fetch_data(start_date, end_date)
    if raw.empty:
        return JSONResponse({"error": "لا توجد بيانات متاحة"})

    lvl0 = get_ticker_levels(raw)
    if ticker not in lvl0:
        return JSONResponse({"error": f"رمز السهم {ticker} غير متوفر في قاعدة البيانات"})

    stock_df = raw[ticker].dropna(subset=["Close", "Volume"]).copy()

    # فلترة بحسب الفترة المحددة (lookback_days)
    stock_filtered = stock_df[stock_df.index <= pd.to_datetime(end_date)].tail(period).copy()

    if stock_filtered.empty:
        return JSONResponse({"error": "لا توجد بيانات كافية للفترة الزمنية المحددة"})

    company_name = COMPANY_NAMES.get(ticker, f"شركة {ticker.replace('.SR', '')}")

    # ─── حساب KPIs ────────────────────────────────────────────────────────────
    avg_price  = np.round(stock_filtered["Close"].mean(), 2)
    avg_volume = np.round(stock_filtered["Volume"].mean(), 2)

    first_price = float(stock_filtered["Close"].iloc[0])
    last_price  = float(stock_filtered["Close"].iloc[-1])
    price_change_val = np.round(last_price - first_price, 2)
    price_change_pct = np.round(((last_price - first_price) / first_price) * 100, 2) if first_price else 0

    total_volume    = int(stock_filtered["Volume"].sum())
    liquidity_est   = float(np.round((stock_filtered["Close"] * stock_filtered["Volume"]).sum(), 2))
    liquidity_m     = round(liquidity_est / 1_000_000, 2)

    change_color = GREEN if price_change_val >= 0 else RED
    change_sign  = "+" if price_change_val >= 0 else ""

    # ─── الرسم البياني ثنائي المحور ─────────────────────────────────────────
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    dates = stock_filtered.index.strftime("%Y-%m-%d").tolist()

    fig.add_trace(go.Scatter(
        x=dates, y=stock_filtered["Close"].tolist(),
        name="السعر اليومي (ريال)",
        line=dict(color=GOLD, width=3),
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=dates, y=[avg_price] * len(stock_filtered),
        name="متوسط السعر بالفترة",
        line=dict(color=TEXT, width=1.5, dash="dash"),
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=dates, y=stock_filtered["Volume"].tolist(),
        name="حجم التداول",
        marker_color=VOL_BLUE,
        opacity=0.6,
    ), secondary_y=True)

    period_labels = {1: "يوم", 2: "يومين", 3: "ثلاث أيام", 7: "أسبوع", 14: "أسبوعين", 30: "شهر"}
    period_label = period_labels.get(period, f"{period} أيام")

    fig.update_layout(
        title_text=f"حركة السعر التاريخية مقابل أحجام التداول ({period_label})",
        title_font=dict(color=TEXT, size=14, family="Inter, Tahoma, Arial"),
        template="plotly_dark",
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=TEXT, family="Inter, Tahoma, Arial"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor=SIDEBAR, bordercolor=BORDER, font=dict(size=11, color=MUTED),
        ),
        margin=dict(l=20, r=20, t=50, b=20),
        height=450,
    )
    fig.update_xaxes(
        title_text="التاريخ", showgrid=False,
        tickfont=dict(color=MUTED), title_font=dict(color=MUTED),
    )
    fig.update_yaxes(
        title_text="سعر السهم (ريال)", secondary_y=False,
        showgrid=True, gridcolor=BORDER,
        tickfont=dict(color=MUTED), title_font=dict(color=MUTED),
    )
    fig.update_yaxes(
        title_text="الحجم (الكمية)", secondary_y=True,
        showgrid=False,
        tickfont=dict(color=MUTED), title_font=dict(color=MUTED),
    )

    # ─── بيانات الورقة المالية ───────────────────────────────────────────────
    latest_row = stock_filtered.iloc[-1]
    open_price  = np.round(float(latest_row["Open"]),  2) if "Open"  in latest_row else "—"
    high_price  = np.round(float(latest_row["High"]),  2) if "High"  in latest_row else "—"
    low_price   = np.round(float(latest_row["Low"]),   2) if "Low"   in latest_row else "—"
    close_price = np.round(float(latest_row["Close"]), 2)

    prev_close = "غير متوفر"
    if len(stock_df) > len(stock_filtered):
        try:
            prev_idx = stock_df.index.get_loc(stock_filtered.index[0]) - 1
            if prev_idx >= 0:
                prev_close = str(np.round(float(stock_df["Close"].iloc[prev_idx]), 2))
        except Exception:
            pass

    specs = [
        {"label": "سعر الافتتاح اليومي",         "value": str(open_price)},
        {"label": "أعلى سعر مسجل بالفترة",       "value": str(high_price)},
        {"label": "أدنى سعر مسجل بالفترة",       "value": str(low_price)},
        {"label": "آخر سعر إغلاق",               "value": str(close_price)},
        {"label": "الإغلاق السابق للفترة",        "value": prev_close},
    ]

    return JSONResponse({
        "company": company_name,
        "ticker_clean": ticker.replace(".SR", ""),
        "kpi": {
            "price_change_val":  f"{change_sign}{price_change_val}",
            "price_change_pct":  f"{change_sign}{price_change_pct}%",
            "total_volume":      f"{total_volume:,}",
            "liquidity_m":       f"{liquidity_m:.2f}",
            "avg_price":         str(avg_price),
            "avg_volume":        f"{avg_volume:,.0f}",
            "change_color":      change_color,
        },
        "chart": fig.to_json(),
        "specs": specs,
    })


# ─── HTML Shell ───────────────────────────────────────────────────────────────
def render_shell(page: str = "momentum") -> str:
    today     = datetime.now().date()
    start_def = str(today - timedelta(days=10))
    end_def   = str(today)

    ticker_opts = "".join(
        f'<option value="{t}">{COMPANY_NAMES.get(t, t.replace(".SR",""))} ({t.replace(".SR","")})</option>'
        for t in TICKERS
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Tadawul Momentum Terminal</title>
  <script src="/static/plotly.min.js"></script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      height: 100%; font-family: 'Inter', 'Segoe UI', Tahoma, Arial, system-ui, sans-serif;
      background: {BG}; color: {TEXT}; direction: rtl;
    }}
    ::-webkit-scrollbar {{ width: 5px; height: 5px; }}
    ::-webkit-scrollbar-track {{ background: {SIDEBAR}; }}
    ::-webkit-scrollbar-thumb {{ background: {BORDER}; border-radius: 3px; }}

    /* Layout */
    .layout {{ display: flex; height: 100vh; overflow: hidden; }}
    .sidebar {{
      width: 230px; flex-shrink: 0; background: {SIDEBAR};
      border-left: 1px solid {BORDER}; display: flex; flex-direction: column;
      overflow-y: auto; padding: 0;
    }}
    .main {{ flex: 1; overflow-y: auto; padding: 1.25rem; }}

    /* Sidebar header */
    .logo {{
      padding: 1.25rem 1rem 1rem; border-bottom: 1px solid {BORDER};
    }}
    .logo-title {{
      font-size: 1rem; font-weight: 700; color: {GOLD}; letter-spacing: .03em;
      line-height: 1.2;
    }}
    .logo-sub {{ font-size: .7rem; color: {MUTED}; margin-top: .3rem; }}

    /* Nav */
    .nav-section {{ padding: .75rem 1rem .25rem; font-size: .68rem; color: {MUTED};
      letter-spacing: .08em; text-transform: uppercase; }}
    .nav-item {{
      display: block; padding: .6rem 1rem; font-size: .85rem; color: {MUTED};
      cursor: pointer; border-right: 3px solid transparent; transition: all .15s;
      user-select: none;
    }}
    .nav-item:hover {{ color: {TEXT}; background: {CARD}; }}
    .nav-item.active {{ color: {GOLD}; border-right-color: {GOLD}; background: {CARD}; }}

    .sidebar-footer {{
      margin-top: auto; padding: 1rem; border-top: 1px solid {BORDER};
      font-size: .68rem; color: {MUTED}; line-height: 1.6;
    }}

    /* Controls bar */
    .controls {{
      background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px;
      padding: .85rem 1rem; margin-bottom: 1rem;
      display: flex; gap: .75rem; flex-wrap: wrap; align-items: flex-end;
    }}
    .ctrl-group {{ display: flex; flex-direction: column; gap: .25rem; }}
    .ctrl-label {{ font-size: .72rem; color: {MUTED}; }}
    .ctrl-input {{
      background: {SIDEBAR}; border: 1px solid {BORDER}; border-radius: 5px;
      padding: .4rem .65rem; color: {TEXT}; font-size: .8rem;
      font-family: inherit; min-width: 120px; outline: none;
    }}
    .ctrl-input:focus {{ border-color: {GOLD}; }}
    .ctrl-btn {{
      background: {GOLD}; color: #000; border: none; border-radius: 5px;
      padding: .45rem 1rem; font-weight: 600; font-size: .8rem;
      cursor: pointer; font-family: inherit; transition: opacity .15s;
    }}
    .ctrl-btn:hover {{ opacity: .85; }}
    .ctrl-btn:disabled {{ opacity: .45; cursor: not-allowed; }}
    .toggle-group {{
      display: flex; gap: .4rem; align-items: center;
      margin-right: auto; flex-wrap: wrap;
    }}
    .toggle-label {{ font-size: .75rem; color: {MUTED}; }}
    .toggle-btn {{
      background: {SIDEBAR}; border: 1px solid {BORDER}; border-radius: 5px;
      padding: .35rem .7rem; font-size: .75rem; color: {MUTED};
      cursor: pointer; transition: all .15s; font-family: inherit;
    }}
    .toggle-btn.on {{ background: {GOLD}; color: #000; border-color: {GOLD}; font-weight: 600; }}

    /* Error / Info */
    .error-box {{
      background: #1a0808; border: 1px solid {RED}; border-radius: 6px;
      padding: .85rem 1rem; color: {RED}; font-size: .85rem; margin-bottom: 1rem;
    }}
    .info-box {{
      background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px;
      padding: .85rem 1rem; color: {MUTED}; font-size: .85rem; margin-bottom: 1rem;
    }}

    /* Loader */
    .loader {{
      display: flex; align-items: center; justify-content: center;
      min-height: 180px; color: {MUTED}; font-size: .85rem; gap: .6rem;
    }}
    .spinner {{
      width: 18px; height: 18px; border: 2px solid {BORDER};
      border-top-color: {GOLD}; border-radius: 50%;
      animation: spin .8s linear infinite; flex-shrink: 0;
    }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}

    /* Page visibility */
    .page {{ display: none; }}
    .page.active {{ display: block; }}

    /* Page title */
    .page-title {{
      font-size: 1.05rem; font-weight: 700; color: {GOLD}; margin-bottom: 1.1rem;
      padding-bottom: .5rem; border-bottom: 1px solid {BORDER};
    }}
    .page-subtitle {{ font-size: .8rem; color: {MUTED}; margin-top: .25rem; font-weight: 400; }}

    /* Day section */
    .day-section {{ margin-bottom: 2.5rem; }}
    .day-heading {{
      font-size: .95rem; font-weight: 600; color: {GOLD};
      border-bottom: 2px solid {BORDER}; padding-bottom: .5rem;
      margin-bottom: 1rem; margin-top: .5rem;
    }}

    /* KPI cards */
    .kpi-row {{ display: flex; gap: .75rem; margin-bottom: 1rem; flex-wrap: wrap; }}
    .kpi-card {{
      background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px;
      padding: .85rem 1rem; flex: 1; min-width: 150px; text-align: center;
    }}
    .kpi-label {{ font-size: .72rem; color: {MUTED}; letter-spacing: .04em; }}
    .kpi-val {{ font-size: 1.3rem; font-weight: 700; margin-top: .3rem; line-height: 1.1; }}
    .clr-green {{ color: {GREEN}; }}
    .clr-red   {{ color: {RED};   }}
    .clr-gold  {{ color: {GOLD};  }}
    .clr-blue  {{ color: {BLUE};  }}

    /* Table rows (side-by-side / stacked) */
    .tables-row {{ display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; }}
    .tables-row.stacked {{ flex-direction: column; }}
    .table-block {{ flex: 1; min-width: 280px; }}
    .table-block-title {{
      font-size: .8rem; font-weight: 600; margin-bottom: .4rem; padding: .3rem 0;
    }}

    /* Chart card */
    .chart-card {{
      background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px;
      padding: 1rem; margin-bottom: 1rem;
    }}
    .chart-card-title {{
      font-size: .8rem; font-weight: 600; color: {GOLD}; margin-bottom: .5rem;
    }}

    /* Specs table */
    .specs-table {{
      width: 100%; border-collapse: collapse; margin-top: .5rem;
      font-size: .85rem;
    }}
    .specs-table th, .specs-table td {{
      border: 1px solid {BORDER}; padding: .55rem .9rem; text-align: right;
    }}
    .specs-table th {{ background: {SIDEBAR}; color: {GOLD}; font-weight: 600; }}
    .specs-table td {{ background: {CARD}; color: {TEXT}; }}

    /* Period selector */
    .period-row {{
      display: flex; gap: .4rem; flex-wrap: wrap; align-items: center; margin-top: .4rem;
    }}
    .period-btn {{
      background: {SIDEBAR}; border: 1px solid {BORDER}; border-radius: 5px;
      padding: .35rem .8rem; font-size: .8rem; color: {MUTED};
      cursor: pointer; transition: all .15s; font-family: inherit;
    }}
    .period-btn:hover {{ color: {TEXT}; border-color: {MUTED}; }}
    .period-btn.active {{ background: {GOLD}; color: #000; border-color: {GOLD}; font-weight: 600; }}

    /* Technical KPI section */
    .tech-kpi-row {{ display: flex; gap: .75rem; margin-bottom: 1.25rem; flex-wrap: wrap; }}
    .tech-kpi-card {{
      background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px;
      padding: .85rem 1rem; flex: 1; min-width: 180px; text-align: center;
    }}
    .tech-kpi-label {{ font-size: .72rem; color: {MUTED}; }}
    .tech-kpi-val {{
      font-size: 1.15rem; font-weight: 700; margin-top: .35rem;
      line-height: 1.2; word-break: break-word;
    }}

    /* Responsive */
    @media (max-width: 700px) {{
      .sidebar {{ display: none; }}
      .main {{ padding: .75rem; }}
      .tables-row {{ flex-direction: column; }}
      .kpi-card, .tech-kpi-card {{ min-width: 120px; padding: .65rem .75rem; }}
      .kpi-val {{ font-size: 1.1rem; }}
    }}
  </style>
</head>
<body>
<div class="layout">

  <!-- Sidebar -->
  <div class="sidebar">
    <div class="logo">
      <div class="logo-title">Tadawul Momentum Terminal</div>
      <div class="logo-sub">محطة زخم السوق المالية السعودية</div>
    </div>
    <div class="nav-section">أقسام المنصة</div>
    <div class="nav-item {'active' if page=='momentum' else ''}" id="nav-momentum" onclick="switchPage('momentum')">
      رصد الزخم اليومي
    </div>
    <div class="nav-item {'active' if page=='technical' else ''}" id="nav-technical" onclick="switchPage('technical')">
      التحليل الفني للشركات
    </div>
    <div class="sidebar-footer">
      المصدر: Yahoo Finance<br>
      آخر تحديث: <span id="last-update">—</span>
    </div>
  </div>

  <!-- Main content -->
  <div class="main">

    <!-- ══ صفحة رصد الزخم ══ -->
    <div class="page {'active' if page=='momentum' else ''}" id="page-momentum">
      <div class="page-title">
        رصد الزخم اليومي
        <span class="page-subtitle"> — منصة رصد حركة الزخم وتدفقات السيولة اليومية في السوق المالية السعودية</span>
      </div>

      <!-- Controls -->
      <div class="controls">
        <div class="ctrl-group">
          <div class="ctrl-label">تاريخ البدء</div>
          <input type="date" class="ctrl-input" id="m-start" value="{start_def}"/>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">تاريخ الانتهاء</div>
          <input type="date" class="ctrl-input" id="m-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="m-btn" onclick="loadMomentum()">تحديث البيانات</button>

        <div class="toggle-group">
          <span class="toggle-label">العرض:</span>
          <button class="toggle-btn on" id="tog-alldays" onclick="toggleAllDays(true)">جميع الأيام</button>
          <button class="toggle-btn"    id="tog-oneday"  onclick="toggleAllDays(false)">يوم واحد</button>

          <span class="toggle-label" style="margin-right:.5rem">التخطيط:</span>
          <button class="toggle-btn on" id="tog-side" onclick="toggleLayout(true)">جنباً إلى جنب</button>
          <button class="toggle-btn"    id="tog-stack" onclick="toggleLayout(false)">مكدّس</button>
        </div>
      </div>

      <!-- Day picker (shown when single-day mode) -->
      <div id="day-picker-wrap" style="display:none;margin-bottom:1rem;">
        <div class="ctrl-group" style="display:inline-flex;flex-direction:column;gap:.25rem;">
          <div class="ctrl-label">اختر يوم التداول</div>
          <select class="ctrl-input" id="day-picker" onchange="renderDays()" style="min-width:160px;"></select>
        </div>
      </div>

      <div id="m-error"></div>
      <div id="m-content"><div class="loader"><div class="spinner"></div>جاري تحميل بيانات السوق...</div></div>
    </div>

    <!-- ══ صفحة التحليل الفني ══ -->
    <div class="page {'active' if page=='technical' else ''}" id="page-technical">
      <div class="page-title">
        التحليل الفني للشركات
        <span class="page-subtitle"> — الداشبورد المالي والتحليل التاريخي للشركات المدرجة بسوق تداول</span>
      </div>

      <!-- Ticker selector -->
      <div class="controls">
        <div class="ctrl-group" style="flex:1;min-width:200px;">
          <div class="ctrl-label">اختر السهم</div>
          <select class="ctrl-input" id="t-ticker" style="min-width:220px;">{ticker_opts}</select>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">تاريخ الانتهاء</div>
          <input type="date" class="ctrl-input" id="t-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="t-btn" onclick="loadTechnical()">تحليل</button>
      </div>

      <!-- Period selector -->
      <div class="chart-card" style="padding:.75rem 1rem .85rem;">
        <div class="ctrl-label" style="margin-bottom:.45rem;">الفترة الزمنية للتحليل التاريخي</div>
        <div class="period-row">
          <button class="period-btn" data-days="1"  onclick="selectPeriod(1)">يوم</button>
          <button class="period-btn" data-days="2"  onclick="selectPeriod(2)">يومين</button>
          <button class="period-btn" data-days="3"  onclick="selectPeriod(3)">ثلاث أيام</button>
          <button class="period-btn active" data-days="7" onclick="selectPeriod(7)">أسبوع</button>
          <button class="period-btn" data-days="14" onclick="selectPeriod(14)">أسبوعين</button>
          <button class="period-btn" data-days="30" onclick="selectPeriod(30)">شهر</button>
        </div>
      </div>

      <div id="t-error"></div>
      <div id="t-content"><div class="loader"><div class="spinner"></div>جاري التحميل...</div></div>
    </div>

  </div><!-- /main -->
</div><!-- /layout -->

<script>
// ─── State ───────────────────────────────────────────────────────────────────
let _momentumDays = [];   // array of day objects from API
let _allDays      = true; // show all days or single day
let _sideBySide   = true; // layout mode
let _techPeriod   = 7;    // selected period for technical page

// ─── Page navigation ─────────────────────────────────────────────────────────
function switchPage(name) {{
  ['momentum','technical'].forEach(p => {{
    document.getElementById('page-' + p).classList.toggle('active', p === name);
    document.getElementById('nav-' + p).classList.toggle('active', p === name);
  }});
  if (name === 'momentum' && _momentumDays.length === 0) loadMomentum();
  if (name === 'technical') loadTechnical();
  history.replaceState(null, '', name === 'technical' ? '/technical' : '/');
}}

// ─── Toggle helpers ───────────────────────────────────────────────────────────
function toggleAllDays(val) {{
  _allDays = val;
  document.getElementById('tog-alldays').classList.toggle('on',  val);
  document.getElementById('tog-oneday').classList.toggle('on',  !val);
  document.getElementById('day-picker-wrap').style.display = val ? 'none' : 'block';
  renderDays();
}}

function toggleLayout(sideBySide) {{
  _sideBySide = sideBySide;
  document.getElementById('tog-side').classList.toggle('on',  sideBySide);
  document.getElementById('tog-stack').classList.toggle('on', !sideBySide);
  // re-render to apply layout change
  renderDays();
}}

function selectPeriod(days) {{
  _techPeriod = days;
  document.querySelectorAll('.period-btn').forEach(b => {{
    b.classList.toggle('active', parseInt(b.dataset.days) === days);
  }});
  loadTechnical();
}}

// ─── Helpers ─────────────────────────────────────────────────────────────────
function setError(divId, msg) {{
  const el = document.getElementById(divId);
  if (el) el.innerHTML = '<div class="error-box">' + msg + '</div>';
}}
function clearError(divId) {{
  const el = document.getElementById(divId);
  if (el) el.innerHTML = '';
}}

function plotInDiv(divId, figJson) {{
  const fig = JSON.parse(figJson);
  Plotly.react(divId, fig.data, fig.layout, {{
    responsive: true,
    displaylogo: false,
    modeBarButtonsToRemove: ['select2d','lasso2d','autoScale2d','toImage'],
  }});
}}

function esc(s) {{
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}}

// ─── Momentum ─────────────────────────────────────────────────────────────────
async function loadMomentum() {{
  const start = document.getElementById('m-start').value;
  const end   = document.getElementById('m-end').value;
  const btn   = document.getElementById('m-btn');
  btn.disabled = true; btn.textContent = 'جاري التحميل...';
  document.getElementById('m-content').innerHTML = '<div class="loader"><div class="spinner"></div>جاري تحميل وتحليل بيانات السوق...</div>';
  clearError('m-error');
  try {{
    const resp = await fetch(`${{window.location.origin}}/api/momentum?start=${{start}}&end=${{end}}`);
    const data = await resp.json();
    if (data.error) {{ setError('m-error', data.error); document.getElementById('m-content').innerHTML = ''; return; }}
    _momentumDays = data.days || [];
    // populate day picker
    const picker = document.getElementById('day-picker');
    picker.innerHTML = _momentumDays.filter(d => !d.empty).map(d =>
      `<option value="${{d.date}}">${{d.date}}</option>`
    ).join('');
    renderDays();
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('ar');
  }} catch(e) {{
    setError('m-error', 'خطأ في التحميل: ' + e.message);
    document.getElementById('m-content').innerHTML = '';
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحديث البيانات';
  }}
}}

function renderDays() {{
  const content = document.getElementById('m-content');
  if (!_momentumDays.length) return;

  let daysToRender;
  if (_allDays) {{
    daysToRender = _momentumDays;
  }} else {{
    const picked = document.getElementById('day-picker').value;
    daysToRender = _momentumDays.filter(d => d.date === picked);
  }}

  let html = '';
  for (const day of daysToRender) {{
    html += `<div class="day-section" id="day-${{day.date}}">`;
    html += `<div class="day-heading">يوم التداول: ${{day.date}}</div>`;
    if (day.empty) {{
      html += `<div class="info-box">لا توجد تداولات مسجلة في هذا اليوم</div>`;
      html += `</div>`;
      continue;
    }}
    const k = day.kpi;
    html += `
      <div class="kpi-row">
        <div class="kpi-card"><div class="kpi-label">الشركات الصاعدة</div><div class="kpi-val clr-green">${{k.gainer_count}}</div></div>
        <div class="kpi-card"><div class="kpi-label">حجم التداولات الإجمالي للمجموعة</div><div class="kpi-val clr-blue">${{k.total_vol_m}} مليون</div></div>
        <div class="kpi-card"><div class="kpi-label">السهم الأعلى زخماً</div><div class="kpi-val clr-gold" style="font-size:1rem">${{esc(k.hero_name)}}</div></div>
      </div>
    `;
    const layout = _sideBySide ? '' : ' stacked';
    html += `<div class="tables-row${{layout}}">`;
    html += `
      <div class="table-block">
        <div class="table-block-title clr-green">أعلى 10 أسهم صعوداً</div>
        <div id="tbl-g-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
      </div>
      <div class="table-block">
        <div class="table-block-title clr-blue">الأكثر تداولاً من حيث حجم الكمية</div>
        <div id="tbl-v-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
      </div>
    `;
    html += `</div>`;
    html += `
      <div style="margin-top:.25rem">
        <div class="table-block-title clr-gold">الأسهم الأعلى في مستويات الزخم</div>
        <div id="tbl-m-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
      </div>
    `;
    html += `<hr style="border:none;border-top:1px solid ${{'{BORDER}'}};margin:1.5rem 0;">`;
    html += `</div>`;
  }}
  content.innerHTML = html;

  // Now render Plotly tables
  requestAnimationFrame(() => {{
    for (const day of daysToRender) {{
      if (day.empty) continue;
      if (day.gainers_table)  plotInDiv(`tbl-g-${{day.date}}`,  day.gainers_table);
      if (day.volume_table)   plotInDiv(`tbl-v-${{day.date}}`,  day.volume_table);
      if (day.momentum_table) plotInDiv(`tbl-m-${{day.date}}`,  day.momentum_table);
    }}
  }});
}}

// ─── Technical ───────────────────────────────────────────────────────────────
async function loadTechnical() {{
  const ticker = document.getElementById('t-ticker').value;
  const endVal = document.getElementById('t-end').value;
  const btn    = document.getElementById('t-btn');
  btn.disabled = true; btn.textContent = 'جاري التحليل...';
  document.getElementById('t-content').innerHTML = '<div class="loader"><div class="spinner"></div>جاري التحميل...</div>';
  clearError('t-error');
  try {{
    const resp = await fetch(`${{window.location.origin}}/api/technical?ticker=${{encodeURIComponent(ticker)}}&period=${{_techPeriod}}&end=${{endVal}}`);
    const data = await resp.json();
    if (data.error) {{ setError('t-error', data.error); document.getElementById('t-content').innerHTML = ''; return; }}

    const k = data.kpi;
    const priceValStyle = `color:${{k.change_color}}`;

    let specsHtml = `<table class="specs-table"><thead><tr><th>المؤشر المالي للورقة المالية</th><th>القيمة بالريال السعودي</th></tr></thead><tbody>`;
    for (const row of data.specs) {{
      specsHtml += `<tr><td>${{esc(row.label)}}</td><td>${{esc(row.value)}}</td></tr>`;
    }}
    specsHtml += `</tbody></table>`;

    const html = `
      <div style="margin-bottom:.75rem;font-size:.95rem;font-weight:600;color:${{'{GOLD}'}}">
        لوحة تحليل أداء سهم: ${{esc(data.company)}} (${{esc(data.ticker_clean)}})
      </div>

      <div class="tech-kpi-row">
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">مقدار الارتفاع / الانخفاض</div>
          <div class="tech-kpi-val" style="${{priceValStyle}}">${{esc(k.price_change_val)}} ريال (${{esc(k.price_change_pct)}})</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">التداول الإجمالي (الكمية)</div>
          <div class="tech-kpi-val clr-blue">${{esc(k.total_volume)}} سهم</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">السيولة النقدية المتداولة</div>
          <div class="tech-kpi-val clr-gold">${{esc(k.liquidity_m)}} مليون ريال</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">متوسط السعر / الكمية بالفترة</div>
          <div class="tech-kpi-val" style="font-size:.95rem;color:${{'{TEXT}'}}">
            سعر: ${{esc(k.avg_price)}} ريال<br>
            حجم: ${{esc(k.avg_volume)}}
          </div>
        </div>
      </div>

      <div class="chart-card">
        <div id="t-chart-plot" style="min-height:200px;"><div class="loader"><div class="spinner"></div></div></div>
      </div>

      <div class="chart-card">
        <div class="chart-card-title">بيانات الورقة المالية الحالية</div>
        ${{specsHtml}}
      </div>
    `;

    document.getElementById('t-content').innerHTML = html;
    requestAnimationFrame(() => {{
      plotInDiv('t-chart-plot', data.chart);
    }});
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('ar');
  }} catch(e) {{
    setError('t-error', 'خطأ في التحميل: ' + e.message);
    document.getElementById('t-content').innerHTML = '';
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحليل';
  }}
}}

// ─── Init ─────────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {{
  const path = window.location.pathname;
  if (path.includes('technical')) {{
    switchPage('technical');
  }} else {{
    loadMomentum();
  }}
}});
</script>
</body>
</html>"""


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port)
