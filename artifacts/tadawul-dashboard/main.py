"""
rasad | رصد — محطة تداول السوق المالية السعودية
FastAPI + Plotly.js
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

app = FastAPI(title="rasad | رصد")
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")),
    name="static",
)

# ─── قائمة الأسهم ─────────────────────────────────────────────────────────────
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

# ─── بالة الألوان — financial terminal palette ─────────────────────────────────
BG       = "#0A0B0E"   # خلفية رئيسية
SIDEBAR  = "#0E1014"   # خلفية الشريط الجانبي
CARD     = "#121519"   # بطاقات البيانات
BORDER   = "#1B2028"   # الحدود
GOLD     = "#C9A84C"   # العلامة التجارية فقط (الشعار، العناوين)
TEXT     = "#C8D3DE"   # النص المحايد
GREEN    = "#22C55E"   # ارتفاع / موجب
RED      = "#EF4444"   # انخفاض / سالب
BLUE     = "#3B9EDE"   # بيانات الحجم
MUTED    = "#566370"   # تسميات ثانوية
VOL_BLUE = "#193859"   # أشرطة حجم التداول في الرسم البياني

# ─── كاش بسيط ─────────────────────────────────────────────────────────────────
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
    if isinstance(start_date, str):
        start_date = pd.to_datetime(start_date).date()
    if isinstance(end_date, str):
        end_date = pd.to_datetime(end_date).date()

    key = f"raw_{start_date}_{end_date}"
    cached = get_cached(key)
    if cached is not None:
        return cached

    try:
        data = yf.download(
            TICKERS,
            start=str(start_date - timedelta(days=45)),
            end=str(end_date + timedelta(days=1)),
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
    mask = (raw.index >= pd.to_datetime(start_date)) & (raw.index <= pd.to_datetime(end_date))
    return sorted(raw.index[mask].strftime("%Y-%m-%d").unique().tolist())


def get_ticker_levels(raw: pd.DataFrame):
    if raw.empty:
        return []
    if isinstance(raw.columns, pd.MultiIndex):
        return list(raw.columns.get_level_values(0).unique())
    return []


# ─── الصفحات ──────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=render_shell(page="momentum"))


@app.get("/technical", response_class=HTMLResponse)
async def technical_page():
    return HTMLResponse(content=render_shell(page="technical"))


# ─── API: رصد الزخم ───────────────────────────────────────────────────────────
@app.get("/api/momentum")
async def api_momentum(
    start: str = Query(default=None),
    end:   str = Query(default=None),
):
    today = datetime.now().date()
    start = start or str(today - timedelta(days=10))
    end   = end   or str(today)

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

    # حساب التكرار العالمي لترتيب ألوان الصفوف
    global_gainer_counts: dict = {}
    global_volume_counts: dict = {}

    for day_str in target_days:
        current_day = pd.to_datetime(day_str)
        day_gainers, day_vols = [], []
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
                tc = ticker.replace(".SR", "")
                day_gainers.append((tc, pct))
                day_vols.append((tc, float(vol)))
            except Exception:
                continue

        for g in [t for t, _ in sorted([(t, p) for t, p in day_gainers if p > 0], key=lambda x: x[1], reverse=True)[:10]]:
            global_gainer_counts[g] = global_gainer_counts.get(g, 0) + 1
        for v in [t for t, _ in sorted(day_vols, key=lambda x: x[1], reverse=True)[:10]]:
            global_volume_counts[v] = global_volume_counts.get(v, 0) + 1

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
                tc = ticker.replace(".SR", "")
                day_data.append({
                    "ticker":   tc,
                    "company":  COMPANY_NAMES.get(ticker, f"شركة {tc}"),
                    "close":    np.round(float(close), 2),
                    "pct":      pct,
                    "vol":      int(vol),
                    "momentum": momentum,
                })
            except Exception:
                continue

        if not day_data:
            days_output.append({"date": day_str, "empty": True})
            continue

        df = pd.DataFrame(day_data)
        top_gainers_df  = df[df["pct"] > 0].sort_values("pct", ascending=False).head(10).copy()
        top_losers_df   = df[df["pct"] < 0].sort_values("pct", ascending=True).head(10).copy()
        top_volume_df   = df.sort_values("vol", ascending=False).head(10).copy()
        top_momentum_df = df.sort_values("momentum", ascending=False).head(10).copy()

        overlap      = set(top_gainers_df["ticker"]) & set(top_volume_df["ticker"])
        gainer_count = int((df["pct"] > 0).sum())
        loser_count  = int((df["pct"] < 0).sum())
        total_vol_m  = round(df["vol"].sum() / 1_000_000, 2)
        hero_row     = df.sort_values("momentum", ascending=False).iloc[0] if not df.empty else None
        hero_name    = hero_row["company"] if hero_row is not None else "غير متوفر"
        avg_pct      = round(float(df["pct"].mean()), 2)

        days_output.append({
            "date": day_str,
            "empty": False,
            "kpi": {
                "gainer_count": gainer_count,
                "loser_count":  loser_count,
                "total_vol_m":  f"{total_vol_m:,.2f}",
                "hero_name":    hero_name,
                "avg_pct":      f"{avg_pct:+.2f}",
            },
            "gainers_table":  _build_gainers_table(top_gainers_df, overlap, global_gainer_counts),
            "losers_table":   _build_losers_table(top_losers_df),
            "volume_table":   _build_volume_table(top_volume_df, overlap, global_volume_counts),
            "momentum_table": _build_momentum_table(top_momentum_df, overlap, global_gainer_counts),
        })

    return JSONResponse({"days": days_output})


# ─── ألوان صفوف الجداول ───────────────────────────────────────────────────────
def _bg_gainer(tc: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#2A1F00"
    n = counts.get(tc, 0)
    return "#0B2110" if n >= 3 else "#0F2C17" if n == 2 else "#14381E"


def _tx_gainer(tc: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return GOLD
    n = counts.get(tc, 0)
    return GREEN if n >= 3 else "#4ADE80" if n == 2 else "#86EFAC"


def _bg_volume(tc: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return "#2A1F00"
    n = counts.get(tc, 0)
    return "#0A1E2E" if n >= 3 else "#0E2740" if n == 2 else "#132F4C"


def _tx_volume(tc: str, in_overlap: bool, counts: dict) -> str:
    if in_overlap:
        return GOLD
    n = counts.get(tc, 0)
    return BLUE if n >= 3 else "#60B8F0" if n == 2 else "#93CCFF"


def _plotly_table_json(headers, columns, bg_cols, text_cols, height=320) -> str:
    fig = go.Figure(data=[go.Table(
        header=dict(
            values=headers,
            fill_color=SIDEBAR,
            font=dict(color=GOLD, size=11, family="Tahoma, Arial, sans-serif"),
            align="center",
            line_color=BORDER,
            height=27,
        ),
        cells=dict(
            values=columns,
            fill_color=bg_cols,
            font=dict(color=text_cols, size=11, family="Tahoma, Arial, sans-serif"),
            align="center",
            line_color=BORDER,
            height=25,
        ),
    )])
    fig.update_layout(
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        margin=dict(l=0, r=0, t=0, b=0),
        height=height,
    )
    return fig.to_json()


def _build_losers_table(df: pd.DataFrame) -> str:
    if df.empty:
        return ""
    n = len(df)
    rows = list(df.iterrows())
    bg  = [["#2A0B0B" for _, _ in rows]] * 4
    txt = [[RED for _, _ in rows]] * 4
    return _plotly_table_json(
        headers=["الرمز", "الشركة", "الإغلاق (ر.س)", "التغير %"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:,.2f}" for v in df["close"]],
            [f"{v:+.2f}%" for v in df["pct"]],
        ],
        bg_cols=bg, text_cols=txt,
        height=max(270, n * 27 + 42),
    )


def _build_gainers_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    rows = list(df.iterrows())
    bg  = [[_bg_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 4
    txt = [[_tx_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 4
    return _plotly_table_json(
        headers=["الرمز", "الشركة", "الإغلاق (ر.س)", "التغير %"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:,.2f}" for v in df["close"]],
            [f"{v:+.2f}%" for v in df["pct"]],
        ],
        bg_cols=bg, text_cols=txt,
        height=max(270, n * 27 + 42),
    )


def _build_volume_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    rows = list(df.iterrows())
    bg  = [[_bg_volume(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 4
    txt = [[_tx_volume(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 4
    return _plotly_table_json(
        headers=["الرمز", "الشركة", "الإغلاق (ر.س)", "الحجم (سهم)"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:,.2f}" for v in df["close"]],
            [f"{int(v):,}" for v in df["vol"]],
        ],
        bg_cols=bg, text_cols=txt,
        height=max(270, n * 27 + 42),
    )


def _build_momentum_table(df: pd.DataFrame, overlap: set, counts: dict) -> str:
    if df.empty:
        return ""
    n = len(df)
    rows = list(df.iterrows())
    bg  = [[_bg_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 6
    txt = [[_tx_gainer(r["ticker"], r["ticker"] in overlap, counts) for _, r in rows]] * 6
    return _plotly_table_json(
        headers=["الرمز", "الشركة", "الإغلاق (ر.س)", "التغير %", "الحجم (سهم)", "مؤشر الزخم"],
        columns=[
            df["ticker"].tolist(),
            df["company"].tolist(),
            [f"{v:,.2f}" for v in df["close"]],
            [f"{v:+.2f}%" for v in df["pct"]],
            [f"{int(v):,}" for v in df["vol"]],
            [f"{v:,.2f}" for v in df["momentum"]],
        ],
        bg_cols=bg, text_cols=txt,
        height=max(270, n * 27 + 42),
    )


# ─── API: التحليل الفني ────────────────────────────────────────────────────────
@app.get("/api/technical")
async def api_technical(
    ticker: str = Query(default="2222.SR"),
    period: int = Query(default=7),
    end:    str = Query(default=None),
):
    today      = datetime.now().date()
    end_date   = pd.to_datetime(end).date() if end else today
    start_date = end_date - timedelta(days=45)

    raw = fetch_data(start_date, end_date)
    if raw.empty:
        return JSONResponse({"error": "لا توجد بيانات متاحة"})

    lvl0 = get_ticker_levels(raw)
    if ticker not in lvl0:
        return JSONResponse({"error": f"رمز السهم {ticker} غير متوفر في قاعدة البيانات"})

    stock_df       = raw[ticker].dropna(subset=["Close", "Volume"]).copy()
    stock_filtered = stock_df[stock_df.index <= pd.to_datetime(end_date)].tail(period).copy()

    if stock_filtered.empty:
        return JSONResponse({"error": "لا توجد بيانات كافية للفترة الزمنية المحددة"})

    company_name = COMPANY_NAMES.get(ticker, f"شركة {ticker.replace('.SR', '')}")

    # ─── KPIs ─────────────────────────────────────────────────────────────────
    avg_price  = np.round(stock_filtered["Close"].mean(), 2)
    first_price = float(stock_filtered["Close"].iloc[0])
    last_price  = float(stock_filtered["Close"].iloc[-1])
    price_change_val = np.round(last_price - first_price, 2)
    price_change_pct = np.round(((last_price - first_price) / first_price) * 100, 2) if first_price else 0

    total_volume       = int(stock_filtered["Volume"].sum())
    liquidity_est      = float(np.round((stock_filtered["Close"] * stock_filtered["Volume"]).sum(), 2))
    liquidity_m        = round(liquidity_est / 1_000_000, 2)
    trading_days_count = len(stock_filtered)
    # متوسط كمية الصفقة = إجمالي الحجم ÷ عدد أيام التداول في الفترة
    avg_deal_size      = int(total_volume / trading_days_count) if trading_days_count > 0 else 0

    change_color = GREEN if price_change_val >= 0 else RED
    change_sign  = "+" if price_change_val >= 0 else ""

    # ─── الرسم البياني ────────────────────────────────────────────────────────
    fig   = make_subplots(specs=[[{"secondary_y": True}]])
    dates = stock_filtered.index.strftime("%Y-%m-%d").tolist()

    fig.add_trace(go.Scatter(
        x=dates, y=stock_filtered["Close"].tolist(),
        name="السعر اليومي (ر.س)",
        line=dict(color=GOLD, width=2.5),
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=dates, y=[float(avg_price)] * len(stock_filtered),
        name="متوسط السعر",
        line=dict(color=MUTED, width=1.5, dash="dash"),
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=dates, y=stock_filtered["Volume"].tolist(),
        name="حجم التداول",
        marker_color=VOL_BLUE,
        opacity=0.65,
    ), secondary_y=True)

    period_labels = {1: "يوم", 2: "يومان", 3: "3 أيام", 7: "أسبوع", 14: "أسبوعان", 30: "شهر"}
    fig.update_layout(
        title_text=f"حركة السعر مقابل أحجام التداول — {period_labels.get(period, str(period) + ' أيام')}",
        title_font=dict(color=MUTED, size=12, family="Tahoma, Arial"),
        template="plotly_dark",
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=TEXT, family="Tahoma, Arial"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor="rgba(0,0,0,0)", bordercolor=BORDER,
            font=dict(size=11, color=MUTED),
        ),
        margin=dict(l=20, r=20, t=42, b=20),
        height=430,
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER,
                     tickfont=dict(color=MUTED, size=10), title_font=dict(color=MUTED))
    fig.update_yaxes(secondary_y=False, showgrid=True, gridcolor=BORDER, linecolor=BORDER,
                     tickfont=dict(color=MUTED, size=10), title_font=dict(color=MUTED))
    fig.update_yaxes(secondary_y=True, showgrid=False,
                     tickfont=dict(color=MUTED, size=10), title_font=dict(color=MUTED))

    # ─── بيانات الورقة المالية ────────────────────────────────────────────────
    latest_row = stock_filtered.iloc[-1]

    def _safe(col):
        v = latest_row.get(col)
        return np.round(float(v), 2) if v is not None and not pd.isna(v) else None

    def fmt(v):
        return f"{v:,.2f}" if v is not None else "—"

    prev_close = None
    if len(stock_df) > len(stock_filtered):
        try:
            pi = stock_df.index.get_loc(stock_filtered.index[0]) - 1
            if pi >= 0:
                prev_close = np.round(float(stock_df["Close"].iloc[pi]), 2)
        except Exception:
            pass

    specs = [
        {"label": "سعر الافتتاح",        "value": fmt(_safe("Open"))},
        {"label": "أعلى سعر بالفترة",    "value": fmt(_safe("High"))},
        {"label": "أدنى سعر بالفترة",    "value": fmt(_safe("Low"))},
        {"label": "آخر سعر إغلاق",       "value": fmt(_safe("Close"))},
        {"label": "إغلاق ما قبل الفترة", "value": fmt(prev_close)},
    ]

    return JSONResponse({
        "company":      company_name,
        "ticker_clean": ticker.replace(".SR", ""),
        "kpi": {
            "price_change_val":  f"{change_sign}{abs(price_change_val):,.2f}",
            "price_change_pct":  f"{change_sign}{price_change_pct:.2f}%",
            "total_volume":      f"{total_volume:,}",
            "avg_deal_size":     f"{avg_deal_size:,}",
            "liquidity_m":       f"{liquidity_m:,.2f}",
            "avg_price":         f"{float(avg_price):,.2f}",
            "change_color":      change_color,
            "trading_days":      trading_days_count,
        },
        "chart": fig.to_json(),
        "specs": specs,
    })


# ─── HTML Shell ────────────────────────────────────────────────────────────────
def render_shell(page: str = "momentum") -> str:
    today     = datetime.now().date()
    start_def = str(today - timedelta(days=10))
    end_def   = str(today)

    ticker_opts = "".join(
        f'<option value="{t}">{COMPANY_NAMES.get(t, t.replace(".SR",""))} ({t.replace(".SR","")})</option>'
        for t in TICKERS
    )

    # Palette aliases for JS template (avoid conflict with Python f-string braces)
    _g  = GOLD
    _mu = MUTED
    _gr = GREEN
    _rd = RED
    _bl = BLUE
    _tx = TEXT
    _bo = BORDER

    momentum_active  = "active" if page == "momentum"  else ""
    technical_active = "active" if page == "technical" else ""

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>rasad | رصد</title>
  <script src="/static/plotly.min.js"></script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      height: 100%;
      font-family: 'Segoe UI', Tahoma, Arial, system-ui, sans-serif;
      background: {BG}; color: {TEXT}; direction: rtl;
      font-size: 13px; font-variant-numeric: tabular-nums;
    }}
    ::-webkit-scrollbar {{ width: 5px; height: 5px; }}
    ::-webkit-scrollbar-track {{ background: {SIDEBAR}; }}
    ::-webkit-scrollbar-thumb {{ background: {BORDER}; border-radius: 2px; }}

    /* ─── Layout ─── */
    .layout {{ display: flex; height: 100vh; overflow: hidden; }}
    .sidebar {{
      width: 215px; flex-shrink: 0; background: {SIDEBAR};
      border-left: 1px solid {BORDER};
      display: flex; flex-direction: column; overflow-y: auto;
    }}
    .main {{ flex: 1; overflow-y: auto; padding: 1.2rem 1.5rem; }}

    /* ─── Sidebar ─── */
    .logo {{ padding: 1.1rem 1rem 1rem; border-bottom: 1px solid {BORDER}; }}
    .logo-wordmark {{
      display: flex; align-items: baseline; gap: .38rem;
      font-size: 1.1rem; font-weight: 800;
    }}
    .logo-en  {{ color: {GOLD}; font-style: italic; letter-spacing: .03em; }}
    .logo-sep {{ color: {BORDER}; font-weight: 300; }}
    .logo-ar  {{ color: {TEXT}; font-size: .95rem; font-weight: 700; }}
    .logo-sub {{ font-size: .61rem; color: {MUTED}; margin-top: .3rem; line-height: 1.5; }}

    .nav-section {{
      padding: .85rem 1rem .22rem;
      font-size: .59rem; color: {MUTED};
      letter-spacing: .12em; text-transform: uppercase; font-weight: 700;
    }}
    .nav-item {{
      display: block; padding: .52rem 1rem;
      font-size: .8rem; color: {MUTED};
      cursor: pointer; border-right: 2px solid transparent;
      transition: color .1s, background .1s; user-select: none;
    }}
    .nav-item:hover {{ color: {TEXT}; background: rgba(255,255,255,.025); }}
    .nav-item.active {{
      color: {TEXT}; font-weight: 600;
      border-right-color: {GOLD};
      background: rgba(201,168,76,.07);
    }}
    .sidebar-footer {{
      margin-top: auto; padding: .85rem 1rem;
      border-top: 1px solid {BORDER};
      font-size: .62rem; color: {MUTED}; line-height: 1.85;
    }}

    /* ─── Controls ─── */
    .controls {{
      background: {CARD}; border: 1px solid {BORDER};
      padding: .75rem 1rem; margin-bottom: .9rem;
      display: flex; gap: .6rem; flex-wrap: wrap; align-items: flex-end;
    }}
    .ctrl-group {{ display: flex; flex-direction: column; gap: .2rem; }}
    .ctrl-label {{
      font-size: .6rem; color: {MUTED};
      letter-spacing: .07em; text-transform: uppercase; font-weight: 600;
    }}
    .ctrl-input {{
      background: {SIDEBAR}; border: 1px solid {BORDER};
      padding: .37rem .58rem; color: {TEXT}; font-size: .78rem;
      font-family: inherit; min-width: 115px; outline: none;
    }}
    .ctrl-input:focus {{ border-color: {GOLD}; }}
    .ctrl-btn {{
      background: {GOLD}; color: #000; border: none;
      padding: .4rem .9rem; font-weight: 700; font-size: .77rem;
      cursor: pointer; font-family: inherit; transition: opacity .12s;
    }}
    .ctrl-btn:hover {{ opacity: .82; }}
    .ctrl-btn:disabled {{ opacity: .38; cursor: not-allowed; }}
    .toggle-group {{ display: flex; gap: .3rem; align-items: center; margin-right: auto; flex-wrap: wrap; }}
    .toggle-label {{ font-size: .66rem; color: {MUTED}; }}
    .toggle-btn {{
      background: {SIDEBAR}; border: 1px solid {BORDER};
      padding: .28rem .6rem; font-size: .7rem; color: {MUTED};
      cursor: pointer; transition: all .1s; font-family: inherit;
    }}
    .toggle-btn.on {{
      background: rgba(201,168,76,.12); color: {GOLD};
      border-color: rgba(201,168,76,.4); font-weight: 700;
    }}

    /* ─── Page title ─── */
    .page-title {{
      font-size: .88rem; font-weight: 700; color: {TEXT};
      margin-bottom: .95rem; padding-bottom: .48rem;
      border-bottom: 1px solid {BORDER};
    }}
    .page-subtitle {{ font-size: .71rem; color: {MUTED}; font-weight: 400; }}

    /* ─── Day section ─── */
    .day-section {{ margin-bottom: 2.2rem; }}
    .day-heading {{
      font-size: .7rem; font-weight: 700; color: {GOLD};
      letter-spacing: .1em; text-transform: uppercase;
      border-bottom: 1px solid {BORDER};
      padding-bottom: .4rem; margin-bottom: .85rem;
    }}

    /* ─── KPI cards (momentum) ─── */
    .kpi-row {{ display: flex; gap: .55rem; margin-bottom: .85rem; flex-wrap: wrap; }}
    .kpi-card {{
      background: {CARD}; border: 1px solid {BORDER};
      padding: .68rem .88rem; flex: 1; min-width: 115px;
    }}
    .kpi-label {{
      font-size: .59rem; color: {MUTED};
      letter-spacing: .07em; text-transform: uppercase;
      font-weight: 600; line-height: 1;
    }}
    .kpi-val {{
      font-size: 1.28rem; font-weight: 700;
      margin-top: .28rem; line-height: 1; letter-spacing: -.01em;
    }}
    .kpi-sub {{ font-size: .61rem; color: {MUTED}; margin-top: .18rem; }}

    /* ─── KPI cards (technical) ─── */
    .tech-kpi-row {{ display: flex; gap: .55rem; margin-bottom: .9rem; flex-wrap: wrap; }}
    .tech-kpi-card {{
      background: {CARD}; border: 1px solid {BORDER};
      padding: .68rem .88rem; flex: 1; min-width: 140px;
    }}
    .tech-kpi-label {{
      font-size: .59rem; color: {MUTED};
      letter-spacing: .07em; text-transform: uppercase;
      font-weight: 600; line-height: 1;
    }}
    .tech-kpi-val {{
      font-size: 1.04rem; font-weight: 700;
      margin-top: .28rem; line-height: 1.22;
    }}
    .tech-kpi-sub {{ font-size: .61rem; color: {MUTED}; margin-top: .2rem; }}

    /* ─── Color utilities ─── */
    .clr-green {{ color: {GREEN}; }}
    .clr-red   {{ color: {RED};   }}
    .clr-gold  {{ color: {GOLD};  }}
    .clr-blue  {{ color: {BLUE};  }}
    .clr-text  {{ color: {TEXT};  }}

    /* ─── Tables ─── */
    .tables-row {{ display: flex; gap: .85rem; flex-wrap: wrap; margin-bottom: .85rem; }}
    .tables-row.stacked {{ flex-direction: column; }}
    .table-block {{ flex: 1; min-width: 260px; }}
    .table-block-title {{
      font-size: .63rem; font-weight: 700;
      letter-spacing: .08em; text-transform: uppercase;
      margin-bottom: .32rem; padding-bottom: .32rem;
      border-bottom: 1px solid {BORDER};
    }}

    /* ─── Chart card ─── */
    .chart-card {{
      background: {CARD}; border: 1px solid {BORDER};
      padding: .88rem 1rem; margin-bottom: .88rem;
    }}
    .chart-card-title {{
      font-size: .62rem; font-weight: 700; color: {MUTED};
      letter-spacing: .08em; text-transform: uppercase; margin-bottom: .5rem;
    }}

    /* ─── Specs table ─── */
    .specs-table {{ width: 100%; border-collapse: collapse; font-size: .8rem; }}
    .specs-table th, .specs-table td {{
      border: 1px solid {BORDER}; padding: .48rem .82rem; text-align: right;
    }}
    .specs-table th {{
      background: {SIDEBAR}; color: {MUTED};
      font-weight: 700; font-size: .6rem;
      letter-spacing: .07em; text-transform: uppercase;
    }}
    .specs-table td {{ background: {CARD}; color: {TEXT}; }}
    .specs-table td.num {{ font-weight: 600; }}

    /* ─── Period selector ─── */
    .period-row {{ display: flex; gap: .3rem; flex-wrap: wrap; align-items: center; }}
    .period-btn {{
      background: {SIDEBAR}; border: 1px solid {BORDER};
      padding: .28rem .72rem; font-size: .71rem; color: {MUTED};
      cursor: pointer; transition: all .1s; font-family: inherit;
    }}
    .period-btn:hover {{ color: {TEXT}; border-color: #2A3340; }}
    .period-btn.active {{
      background: rgba(201,168,76,.12); color: {GOLD};
      border-color: rgba(201,168,76,.4); font-weight: 700;
    }}

    /* ─── Loader / Error / Info ─── */
    .loader {{
      display: flex; align-items: center; justify-content: center;
      min-height: 150px; color: {MUTED}; font-size: .8rem; gap: .5rem;
    }}
    .spinner {{
      width: 15px; height: 15px; border: 2px solid {BORDER};
      border-top-color: {GOLD}; border-radius: 50%;
      animation: spin .75s linear infinite; flex-shrink: 0;
    }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .error-box {{
      background: rgba(239,68,68,.08); border: 1px solid {RED};
      padding: .7rem 1rem; color: {RED}; font-size: .8rem; margin-bottom: .88rem;
    }}
    .info-box {{
      background: {CARD}; border: 1px solid {BORDER};
      padding: .7rem 1rem; color: {MUTED}; font-size: .8rem; margin-bottom: .88rem;
    }}

    /* ─── Page visibility ─── */
    .page {{ display: none; }}
    .page.active {{ display: block; }}

    /* ─── Responsive ─── */
    @media (max-width: 680px) {{
      .sidebar {{ display: none; }}
      .main {{ padding: .8rem; }}
      .tables-row {{ flex-direction: column; }}
    }}
  </style>
</head>
<body>
<div class="layout">

  <!-- Sidebar -->
  <div class="sidebar">
    <div class="logo">
      <div class="logo-wordmark">
        <span class="logo-en">rasad</span>
        <span class="logo-sep">|</span>
        <span class="logo-ar">رصد</span>
      </div>
      <div class="logo-sub">محطة رصد السوق المالية السعودية<br>Tadawul Market Intelligence</div>
    </div>

    <div class="nav-section">الأقسام</div>
    <div class="nav-item {momentum_active}" id="nav-momentum" onclick="switchPage('momentum')">رصد الزخم اليومي</div>
    <div class="nav-item {technical_active}" id="nav-technical" onclick="switchPage('technical')">التحليل الفني للشركات</div>

    <div class="sidebar-footer">
      المصدر: Yahoo Finance<br>
      آخر تحديث: <span id="last-update">—</span><br>
      rasad | رصد — MVP
    </div>
  </div>

  <!-- Main -->
  <div class="main">

    <!-- ══ رصد الزخم ══ -->
    <div class="page {momentum_active}" id="page-momentum">
      <div class="page-title">
        رصد الزخم اليومي
        <span class="page-subtitle"> — تدفقات السيولة وزخم الأسهم في السوق المالية السعودية</span>
      </div>

      <div class="controls">
        <div class="ctrl-group">
          <div class="ctrl-label">من</div>
          <input type="date" class="ctrl-input" id="m-start" value="{start_def}"/>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">إلى</div>
          <input type="date" class="ctrl-input" id="m-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="m-btn" onclick="loadMomentum()">تحديث</button>
        <div class="toggle-group">
          <span class="toggle-label">عرض:</span>
          <button class="toggle-btn on" id="tog-alldays" onclick="toggleAllDays(true)">جميع الأيام</button>
          <button class="toggle-btn"    id="tog-oneday"  onclick="toggleAllDays(false)">يوم واحد</button>
          <span class="toggle-label" style="margin-right:.4rem">تخطيط:</span>
          <button class="toggle-btn on" id="tog-side"  onclick="toggleLayout(true)">جانبي</button>
          <button class="toggle-btn"    id="tog-stack" onclick="toggleLayout(false)">مكدّس</button>
        </div>
      </div>

      <div id="day-picker-wrap" style="display:none;margin-bottom:.88rem;">
        <div class="ctrl-group" style="display:inline-flex;flex-direction:column;gap:.2rem;">
          <div class="ctrl-label">يوم التداول</div>
          <select class="ctrl-input" id="day-picker" onchange="renderDays()" style="min-width:145px;"></select>
        </div>
      </div>

      <div id="m-error"></div>
      <div id="m-content"><div class="loader"><div class="spinner"></div>جاري تحميل بيانات السوق...</div></div>
    </div>

    <!-- ══ التحليل الفني ══ -->
    <div class="page {technical_active}" id="page-technical">
      <div class="page-title">
        التحليل الفني للشركات
        <span class="page-subtitle"> — الداشبورد المالي والتحليل التاريخي للشركات المدرجة</span>
      </div>

      <div class="controls">
        <div class="ctrl-group" style="flex:1;min-width:180px;">
          <div class="ctrl-label">السهم</div>
          <select class="ctrl-input" id="t-ticker" style="min-width:205px;">{ticker_opts}</select>
        </div>
        <div class="ctrl-group">
          <div class="ctrl-label">تاريخ الانتهاء</div>
          <input type="date" class="ctrl-input" id="t-end" value="{end_def}"/>
        </div>
        <button class="ctrl-btn" id="t-btn" onclick="loadTechnical()">تحليل</button>
      </div>

      <div class="chart-card" style="padding:.65rem 1rem .75rem;margin-bottom:.88rem;">
        <div class="ctrl-label" style="margin-bottom:.35rem;">الفترة الزمنية</div>
        <div class="period-row">
          <button class="period-btn" data-days="1"  onclick="selectPeriod(1)">يوم</button>
          <button class="period-btn" data-days="2"  onclick="selectPeriod(2)">يومان</button>
          <button class="period-btn" data-days="3"  onclick="selectPeriod(3)">3 أيام</button>
          <button class="period-btn active" data-days="7"  onclick="selectPeriod(7)">أسبوع</button>
          <button class="period-btn" data-days="14" onclick="selectPeriod(14)">أسبوعان</button>
          <button class="period-btn" data-days="30" onclick="selectPeriod(30)">شهر</button>
        </div>
      </div>

      <div id="t-error"></div>
      <div id="t-content"><div class="loader"><div class="spinner"></div>جاري التحميل...</div></div>
    </div>

  </div>
</div>

<script>
// ─── palette ────────────────────────────────────────────────────────────────
const C = {{
  gold: '{_g}', muted: '{_mu}', green: '{_gr}',
  red:  '{_rd}', blue: '{_bl}', text:  '{_tx}', border: '{_bo}'
}};

// ─── state ──────────────────────────────────────────────────────────────────
let _days      = [];
let _allDays   = true;
let _side      = true;
let _period    = 7;

// ─── nav ────────────────────────────────────────────────────────────────────
function switchPage(name) {{
  ['momentum','technical'].forEach(p => {{
    document.getElementById('page-' + p).classList.toggle('active', p === name);
    document.getElementById('nav-' + p).classList.toggle('active', p === name);
  }});
  if (name === 'momentum' && _days.length === 0) loadMomentum();
  if (name === 'technical') loadTechnical();
  history.replaceState(null, '', name === 'technical' ? '/technical' : '/');
}}

// ─── toggles ────────────────────────────────────────────────────────────────
function toggleAllDays(val) {{
  _allDays = val;
  document.getElementById('tog-alldays').classList.toggle('on',  val);
  document.getElementById('tog-oneday').classList.toggle('on', !val);
  document.getElementById('day-picker-wrap').style.display = val ? 'none' : 'block';
  renderDays();
}}
function toggleLayout(s) {{
  _side = s;
  document.getElementById('tog-side').classList.toggle('on',  s);
  document.getElementById('tog-stack').classList.toggle('on', !s);
  renderDays();
}}
function selectPeriod(d) {{
  _period = d;
  document.querySelectorAll('.period-btn').forEach(b =>
    b.classList.toggle('active', parseInt(b.dataset.days) === d)
  );
  loadTechnical();
}}

// ─── helpers ────────────────────────────────────────────────────────────────
function setErr(id, m) {{ document.getElementById(id).innerHTML = '<div class="error-box">' + m + '</div>'; }}
function clrErr(id)    {{ document.getElementById(id).innerHTML = ''; }}
function esc(s) {{ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }}
function plot(id, json) {{
  const f = JSON.parse(json);
  Plotly.react(id, f.data, f.layout, {{
    responsive: true, displaylogo: false,
    modeBarButtonsToRemove: ['select2d','lasso2d','autoScale2d','toImage'],
  }});
}}

// ─── momentum ───────────────────────────────────────────────────────────────
async function loadMomentum() {{
  const s = document.getElementById('m-start').value;
  const e = document.getElementById('m-end').value;
  const btn = document.getElementById('m-btn');
  btn.disabled = true; btn.textContent = 'جاري التحميل...';
  document.getElementById('m-content').innerHTML =
    '<div class="loader"><div class="spinner"></div>جاري تحميل وتحليل بيانات السوق...</div>';
  clrErr('m-error');
  try {{
    const resp = await fetch(`${{window.location.origin}}/api/momentum?start=${{s}}&end=${{e}}`);
    const data = await resp.json();
    if (data.error) {{ setErr('m-error', data.error); document.getElementById('m-content').innerHTML = ''; return; }}
    _days = data.days || [];
    document.getElementById('day-picker').innerHTML = _days
      .filter(d => !d.empty)
      .map(d => `<option value="${{d.date}}">${{d.date}}</option>`)
      .join('');
    renderDays();
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('ar');
  }} catch(ex) {{
    setErr('m-error', 'خطأ في الاتصال: ' + ex.message);
    document.getElementById('m-content').innerHTML = '';
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحديث';
  }}
}}

function renderDays() {{
  const content = document.getElementById('m-content');
  if (!_days.length) return;
  const list = _allDays
    ? _days
    : _days.filter(d => d.date === document.getElementById('day-picker').value);

  let html = '';
  for (const day of list) {{
    html += `<div class="day-section" id="day-${{day.date}}">
      <div class="day-heading">${{day.date}}</div>`;

    if (day.empty) {{
      html += `<div class="info-box">لا توجد تداولات مسجلة في هذا اليوم</div></div>`;
      continue;
    }}

    const k = day.kpi;
    const avgClr = parseFloat(k.avg_pct) >= 0 ? 'clr-green' : 'clr-red';

    html += `<div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-label">الصاعدة</div>
        <div class="kpi-val clr-green">${{k.gainer_count}}</div>
        <div class="kpi-sub">شركة</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">الهابطة</div>
        <div class="kpi-val clr-red">${{k.loser_count}}</div>
        <div class="kpi-sub">شركة</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">متوسط التغير</div>
        <div class="kpi-val ${{avgClr}}">${{k.avg_pct}}%</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">الحجم الإجمالي</div>
        <div class="kpi-val clr-blue">${{k.total_vol_m}}</div>
        <div class="kpi-sub">مليون سهم</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">الأعلى زخماً</div>
        <div class="kpi-val clr-gold" style="font-size:.82rem;margin-top:.3rem;line-height:1.35;">${{esc(k.hero_name)}}</div>
      </div>
    </div>`;

    const lyt = _side ? '' : ' stacked';
    html += `<div class="tables-row${{lyt}}">
      <div class="table-block">
        <div class="table-block-title clr-green">أعلى 10 صعوداً</div>
        <div id="tbl-g-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
      </div>
      <div class="table-block">
        <div class="table-block-title clr-blue">الأعلى حجماً</div>
        <div id="tbl-v-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
      </div>
    </div>
    <div style="margin-bottom:.85rem;">
      <div class="table-block-title clr-gold">الأعلى زخماً</div>
      <div id="tbl-m-${{day.date}}"><div class="loader"><div class="spinner"></div></div></div>
    </div>
    <hr style="border:none;border-top:1px solid ${{C.border}};margin:0 0 1.5rem;">
    </div>`;
  }}

  content.innerHTML = html;

  requestAnimationFrame(() => {{
    for (const day of list) {{
      if (day.empty) continue;
      if (day.gainers_table)  plot(`tbl-g-${{day.date}}`, day.gainers_table);
      if (day.volume_table)   plot(`tbl-v-${{day.date}}`, day.volume_table);
      if (day.momentum_table) plot(`tbl-m-${{day.date}}`, day.momentum_table);
    }}
  }});
}}

// ─── technical ──────────────────────────────────────────────────────────────
async function loadTechnical() {{
  const ticker = document.getElementById('t-ticker').value;
  const endVal = document.getElementById('t-end').value;
  const btn    = document.getElementById('t-btn');
  btn.disabled = true; btn.textContent = 'جاري التحليل...';
  document.getElementById('t-content').innerHTML =
    '<div class="loader"><div class="spinner"></div>جاري تحليل البيانات...</div>';
  clrErr('t-error');
  try {{
    const resp = await fetch(
      `${{window.location.origin}}/api/technical?ticker=${{encodeURIComponent(ticker)}}&period=${{_period}}&end=${{endVal}}`
    );
    const data = await resp.json();
    if (data.error) {{ setErr('t-error', data.error); document.getElementById('t-content').innerHTML = ''; return; }}

    const k = data.kpi;

    let specsHtml = `<table class="specs-table">
      <thead><tr><th>المؤشر</th><th>القيمة (ر.س)</th></tr></thead><tbody>`;
    for (const row of data.specs)
      specsHtml += `<tr><td>${{esc(row.label)}}</td><td class="num">${{esc(row.value)}}</td></tr>`;
    specsHtml += `</tbody></table>`;

    document.getElementById('t-content').innerHTML = `
      <div style="margin-bottom:.72rem;display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap;">
        <span style="font-size:.88rem;font-weight:700;color:${{C.gold}};">${{esc(data.company)}}</span>
        <span style="font-size:.74rem;color:${{C.muted}};">${{esc(data.ticker_clean)}}</span>
        <span style="font-size:.66rem;color:${{C.muted}};">— ${{k.trading_days}} أيام تداول</span>
      </div>

      <div class="tech-kpi-row">
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">التغير بالفترة</div>
          <div class="tech-kpi-val" style="color:${{k.change_color}};">${{esc(k.price_change_val)}} ر.س</div>
          <div class="tech-kpi-sub">${{esc(k.price_change_pct)}}</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">متوسط السعر</div>
          <div class="tech-kpi-val" style="color:${{C.text}};">${{esc(k.avg_price)}} ر.س</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">إجمالي الحجم</div>
          <div class="tech-kpi-val" style="color:${{C.blue}};">${{esc(k.total_volume)}}</div>
          <div class="tech-kpi-sub">سهم</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">متوسط كمية الصفقة</div>
          <div class="tech-kpi-val" style="color:${{C.blue}};">${{esc(k.avg_deal_size)}}</div>
          <div class="tech-kpi-sub">سهم/يوم</div>
        </div>
        <div class="tech-kpi-card">
          <div class="tech-kpi-label">السيولة النقدية</div>
          <div class="tech-kpi-val" style="color:${{C.gold}};">${{esc(k.liquidity_m)}}</div>
          <div class="tech-kpi-sub">مليون ر.س</div>
        </div>
      </div>

      <div class="chart-card">
        <div id="t-chart-plot" style="min-height:200px;">
          <div class="loader"><div class="spinner"></div></div>
        </div>
      </div>

      <div class="chart-card">
        <div class="chart-card-title">بيانات الورقة المالية</div>
        ${{specsHtml}}
      </div>`;

    requestAnimationFrame(() => plot('t-chart-plot', data.chart));
    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('ar');
  }} catch(ex) {{
    setErr('t-error', 'خطأ في الاتصال: ' + ex.message);
    document.getElementById('t-content').innerHTML = '';
  }} finally {{
    btn.disabled = false; btn.textContent = 'تحليل';
  }}
}}

// ─── init ────────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {{
  if (window.location.pathname.includes('technical')) switchPage('technical');
  else loadMomentum();
}});
</script>
</body>
</html>"""


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port)
