import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import ta

# ─────────────────────────────────────────────────────────────────────────────
# 1. إعدادات الصفحة
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Tadawul Momentum Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# 2. CSS المخصص – تصميم احترافي داكن بروح المنصات المالية الفخمة
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

  /* ─── إعادة ضبط عامة ─── */
  html, body, [class*="css"] { font-family: 'Inter', system-ui, sans-serif; }

  /* ─── خلفية التطبيق ─── */
  .stApp { background-color: #0B0C10; color: #E2E8F0; }

  /* ─── الشريط الجانبي ─── */
  [data-testid="stSidebar"] {
    background-color: #0E0F14 !important;
    border-right: 1px solid #1E2028;
  }
  [data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }

  /* ─── إخفاء عناصر Streamlit الافتراضية ─── */
  #MainMenu, footer, header { visibility: hidden; }
  .stDeployButton { display: none; }

  /* ─── شريط علوي مخصص ─── */
  .terminal-header {
    background: linear-gradient(135deg, #0E0F14 0%, #111520 100%);
    border-bottom: 1px solid #C5A880;
    padding: 18px 28px;
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 24px;
    border-radius: 0 0 4px 4px;
  }
  .terminal-header .brand { font-size: 1.35rem; font-weight: 700; color: #C5A880; letter-spacing: -0.02em; }
  .terminal-header .sub   { font-size: 0.78rem; color: #64748B; letter-spacing: 0.08em; text-transform: uppercase; margin-top: 2px; }
  .terminal-header .dot   { width: 8px; height: 8px; border-radius: 50%; background: #C5A880; box-shadow: 0 0 8px #C5A88060; animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }

  /* ─── بطاقات KPI ─── */
  .kpi-card {
    background: linear-gradient(145deg, #111217, #13151C);
    border: 1px solid #1E2028;
    border-radius: 6px;
    padding: 16px 20px;
    position: relative;
    overflow: hidden;
    transition: border-color 0.25s;
  }
  .kpi-card::before {
    content: '';
    position: absolute; top: 0; left: 0;
    width: 3px; height: 100%;
    background: var(--accent, #C5A880);
    border-radius: 6px 0 0 6px;
  }
  .kpi-card:hover { border-color: #2A2D36; }
  .kpi-label { font-size: 0.7rem; color: #64748B; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 8px; }
  .kpi-val   { font-size: 1.5rem; font-weight: 700; color: #fff; font-family: 'IBM Plex Mono', monospace; line-height: 1; }
  .kpi-sub   { font-size: 0.72rem; color: #94A3B8; margin-top: 5px; }

  /* ─── خطوط القسم ─── */
  .section-title {
    font-size: 0.95rem; font-weight: 600; color: #E2E8F0;
    padding: 10px 0 8px;
    border-bottom: 1px solid #1E2028;
    margin-bottom: 14px;
    display: flex; align-items: center; gap: 8px;
  }
  .section-title .badge {
    font-size: 0.65rem; background: #1E2028; color: #64748B;
    padding: 2px 8px; border-radius: 99px; font-weight: 500;
  }

  /* ─── تنسيق جداول البيانات ─── */
  [data-testid="stDataFrame"] { border-radius: 6px; overflow: hidden; }

  /* ─── عنصر تداول يومي ─── */
  .day-header {
    font-size: 0.85rem; font-weight: 600;
    color: #C5A880; letter-spacing: 0.04em;
    padding: 10px 16px;
    background: #0E0F14;
    border: 1px solid #1E2028;
    border-radius: 4px 4px 0 0;
    margin-top: 32px; margin-bottom: 0;
    display: flex; align-items: center; gap: 10px;
  }
  .day-header span { color: #64748B; font-weight: 400; }

  /* ─── كارت المشترك ─── */
  .overlap-legend {
    background: #1A1608; border: 1px solid #A3844240;
    border-radius: 4px; padding: 8px 14px;
    font-size: 0.72rem; color: #A38450; margin-bottom: 12px;
  }

  /* ─── إشعار التحذير والمعلومات ─── */
  .stAlert { border-radius: 4px !important; }

  /* ─── نطاق التمرير والأزرار ─── */
  .stRadio > label { color: #94A3B8 !important; font-size: 0.85rem !important; }
  .stSelectbox label, .stDateInput label { color: #94A3B8 !important; font-size: 0.8rem !important; }

  /* ─── indicator badge ─── */
  .ind-green  { color: #4ADE80; }
  .ind-red    { color: #F87171; }
  .ind-gold   { color: #C5A880; }
  .ind-blue   { color: #60A5FA; }

  /* ─── تنسيق الشريط الجانبي ─── */
  .sidebar-section {
    font-size: 0.68rem; color: #475569; text-transform: uppercase;
    letter-spacing: 0.12em; font-weight: 600;
    padding: 16px 0 6px; margin-bottom: 4px;
  }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# 3. رموز وأسماء الشركات
# ─────────────────────────────────────────────────────────────────────────────
SAUDI_TICKERS_RAW = [
    '1120', '1150', '1180', '2222', '1155', '2010', '7010', '1060', '2310', '1182',
    '7020', '4030', '4190', '2120', '4260', '2050', '2280', '1810', '4003', '4013',
    '2290', '4070', '1301', '1211', '1010', '1080', '1020', '1030', '1201', '2020',
    '2330', '2350', '2381', '3001', '3020', '3030', '4001', '4002', '4160', '4250',
    '6001', '7030', '7040', '8010', '8110', '8120', '8210', '8310', '2080', '4040',
    '4100', '4110', '4220', '4230', '2170', '4140', '4150', '2090', '4040', '1214',
]
TICKERS = list(dict.fromkeys([f"{t}.SR" for t in SAUDI_TICKERS_RAW]))

COMPANY_NAMES = {
    '1120.SR': 'مصرف الراجحي',
    '1150.SR': 'مصرف الإنماء',
    '1180.SR': 'البنك الأهلي',
    '2222.SR': 'أرامكو السعودية',
    '7010.SR': 'الاتصالات السعودية (STC)',
    '2010.SR': 'سابك',
    '1155.SR': 'البنك السعودي للاستثمار',
    '1060.SR': 'بنك ساب',
    '7020.SR': 'موبايلي',
    '4030.SR': 'الشركة السعودية للبحري',
    '1211.SR': 'معادن',
    '1010.SR': 'بنك الرياض',
    '2310.SR': 'سبكيم',
    '1182.SR': 'بنك الجزيرة',
    '4190.SR': 'جرير',
    '2120.SR': 'المتقدمة',
    '4260.SR': 'الحكير',
    '2050.SR': 'سافكو',
    '2280.SR': 'الكيمائية',
    '1810.SR': 'الخليج الدولي',
    '4003.SR': 'اليرموك',
    '4013.SR': 'الوطنية',
    '2290.SR': 'بترو رابغ',
    '4070.SR': 'دله البركة',
    '1301.SR': 'الأسمنت العربي',
    '1080.SR': 'الرياض المالية',
    '1020.SR': 'بنك البلاد',
    '1030.SR': 'شركة البنك السعودي الفرنسي',
    '1201.SR': 'مكة للإنشاء',
    '2020.SR': 'سلا للكيماويات',
    '2330.SR': 'أدوية التميز',
    '2350.SR': 'الصحة الوطنية',
    '3001.SR': 'الأسمنت السعودي',
    '3020.SR': 'أسمنت اليمامة',
    '3030.SR': 'أسمنت الجنوب',
    '4001.SR': 'الرياض',
    '4002.SR': 'البنك العربي الوطني',
    '4160.SR': 'تطوير',
    '4250.SR': 'جبل عمر',
    '6001.SR': 'المزرعة',
    '7030.SR': 'زين السعودية',
    '7040.SR': 'سلة',
    '8010.SR': 'المجموعة الأولى',
    '8110.SR': 'ملاذ للتأمين',
    '8120.SR': 'التعاونية',
    '8210.SR': 'الأهلية',
    '8310.SR': 'الإعادة',
    '2080.SR': 'الأبحاث والتطوير',
    '4040.SR': 'اعمار',
    '4100.SR': 'دار الأركان',
    '4110.SR': 'عبدالعزيز العمر',
    '4220.SR': 'المدينة الاقتصادية',
    '4230.SR': 'مدينة المعرفة',
    '2170.SR': 'أبوقير للأسمدة',
    '4140.SR': 'سوق.كوم',
    '4150.SR': 'الجاهز',
    '2090.SR': 'نامي',
    '1214.SR': 'بنك الخليج',
}


# ─────────────────────────────────────────────────────────────────────────────
# 4. جلب البيانات مع Caching ذكي
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_market_data(tickers: tuple, start: str, end: str) -> pd.DataFrame:
    """جلب بيانات السوق من Yahoo Finance مع خلفية 45 يوماً للمؤشرات."""
    start_dt = pd.to_datetime(start) - timedelta(days=45)
    end_dt   = pd.to_datetime(end) + timedelta(days=1)
    try:
        data = yf.download(
            list(tickers),
            start=start_dt.strftime('%Y-%m-%d'),
            end=end_dt.strftime('%Y-%m-%d'),
            group_by='ticker',
            auto_adjust=True,
            threads=True,
            progress=False,
        )
    except Exception:
        data = pd.DataFrame()
    return data


@st.cache_data(ttl=3600, show_spinner=False)
def compute_technicals(prices: pd.Series, volumes: pd.Series) -> dict:
    """حساب المؤشرات الفنية الأساسية."""
    result = {}
    try:
        df = pd.DataFrame({'close': prices, 'volume': volumes}).dropna()
        if len(df) >= 14:
            result['rsi'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()
        if len(df) >= 26:
            macd_obj = ta.trend.MACD(df['close'])
            result['macd']        = macd_obj.macd()
            result['macd_signal'] = macd_obj.macd_signal()
            result['macd_hist']   = macd_obj.macd_diff()
        if len(df) >= 20:
            bb = ta.volatility.BollingerBands(df['close'], window=20)
            result['bb_upper'] = bb.bollinger_hband()
            result['bb_lower'] = bb.bollinger_lband()
            result['bb_mid']   = bb.bollinger_mavg()
        if len(df) >= 5:
            result['ma5']  = df['close'].rolling(5).mean()
        if len(df) >= 20:
            result['ma20'] = df['close'].rolling(20).mean()
    except Exception:
        pass
    return result


# ─────────────────────────────────────────────────────────────────────────────
# 5. الشريط الجانبي
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
      <div style="font-size:1.1rem;font-weight:700;color:#C5A880;">📊 Tadawul</div>
    </div>
    <div style="font-size:0.7rem;color:#475569;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:20px;">
      Momentum Terminal v2.0
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "الصفحة",
        ["🏠 رصد الزخم اليومي", "📈 التحليل الفني", "🔥 خريطة الحرارة"],
        label_visibility="collapsed",
    )

    st.markdown('<div class="sidebar-section">نطاق البيانات</div>', unsafe_allow_html=True)
    today      = datetime.now().date()
    start_date = st.date_input("من", today - timedelta(days=7))
    end_date   = st.date_input("إلى", today)

    if (end_date - start_date).days > 31:
        st.error("الحد الأقصى شهر واحد")
        st.stop()
    if start_date >= end_date:
        st.error("تاريخ البدء يجب أن يكون قبل تاريخ الانتهاء")
        st.stop()

    st.markdown('<div class="sidebar-section">إعدادات العرض</div>', unsafe_allow_html=True)
    show_all_days      = st.checkbox("عرض جميع الأيام", value=True)
    side_by_side       = st.checkbox("عرض الجداول جنباً", value=True)
    highlight_overlap  = st.checkbox("تمييز الأسهم المشتركة", value=True)

    st.markdown("---")
    st.markdown('<div style="font-size:0.68rem;color:#334155;text-align:center;">البيانات من Yahoo Finance · تُحدَّث كل 30 دقيقة</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# 6. جلب البيانات
# ─────────────────────────────────────────────────────────────────────────────
with st.spinner("⏳  جاري تحميل بيانات سوق تداول…"):
    raw_data = fetch_market_data(tuple(TICKERS), str(start_date), str(end_date))

if raw_data is None or (isinstance(raw_data, pd.DataFrame) and raw_data.empty):
    st.warning("⚠️  لا توجد بيانات متاحة لهذه الفترة. تأكد من اختيار أيام عمل السوق.")
    st.stop()

# استخراج أيام التداول
try:
    if isinstance(raw_data.columns, pd.MultiIndex):
        mask = (raw_data.index >= pd.to_datetime(start_date)) & (raw_data.index <= pd.to_datetime(end_date))
        target_days = raw_data.index[mask].strftime('%Y-%m-%d').unique().tolist()
    else:
        st.error("هيكل البيانات غير متوقع")
        st.stop()
except Exception as e:
    st.error(f"خطأ في معالجة البيانات: {e}")
    st.stop()

if not target_days:
    st.warning("⚠️  لا توجد أيام تداول فعلية في النطاق المحدد. جرّب تاريخاً مختلفاً.")
    st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# 7. دوال مساعدة
# ─────────────────────────────────────────────────────────────────────────────
def get_ticker_data(ticker: str) -> pd.DataFrame | None:
    """استخراج بيانات سهم واحد من الـ MultiIndex."""
    try:
        lvl0 = raw_data.columns.get_level_values(0).unique()
        if ticker in lvl0:
            df = raw_data[ticker].dropna(how='all')
            return df if not df.empty else None
    except Exception:
        pass
    return None


def build_day_records(day_str: str) -> list[dict]:
    """بناء سجلات يوم تداول واحد."""
    current_day = pd.to_datetime(day_str)
    records = []
    for ticker in TICKERS:
        t_data = get_ticker_data(ticker)
        if t_data is None or current_day not in t_data.index:
            continue
        try:
            close  = t_data.loc[current_day, 'Close']
            volume = t_data.loc[current_day, 'Volume']
            if pd.isna(close) or pd.isna(volume) or volume <= 0:
                continue
            idx = t_data.index.get_loc(current_day)
            pct = 0.0
            if idx > 0:
                prev = t_data.iloc[idx - 1]['Close']
                pct  = round(((close - prev) / prev) * 100, 2) if prev else 0.0
            momentum = round(pct * np.log1p(volume), 2) if pct > 0 else 0.0
            code     = ticker.replace('.SR', '')
            name     = COMPANY_NAMES.get(ticker, f"شركة {code}")
            records.append({
                'رمز السهم'         : code,
                'الشركة'             : name,
                'سعر الإغلاق (ريال)' : round(float(close), 2),
                'نسبة التغير %'      : pct,
                'الحجم (الكمية)'     : int(volume),
                'مؤشر الزخم'         : momentum,
                '_ticker'            : ticker,
            })
        except Exception:
            continue
    return records


def color_rows(df: pd.DataFrame, kind: str, overlap: set, g_counts: dict, v_counts: dict):
    """تلوين صفوف الجداول بحسب الزخم والتكرار."""
    styles = []
    for _, row in df.iterrows():
        code = row['رمز السهم']
        if highlight_overlap and code in overlap:
            styles.append("background-color:#2A1F08; color:#C5A880; font-weight:600;")
        elif kind == 'gainer':
            cnt = g_counts.get(code, 0)
            if cnt >= 3:
                styles.append("background-color:#0A1F12; color:#4ADE80;")
            elif cnt == 2:
                styles.append("background-color:#0D2418; color:#86EFAC;")
            else:
                styles.append("background-color:#0F2D1C; color:#BBF7D0; opacity:0.9;")
        else:
            cnt = v_counts.get(code, 0)
            if cnt >= 3:
                styles.append("background-color:#0A1525; color:#60A5FA;")
            elif cnt == 2:
                styles.append("background-color:#0C1C30; color:#93C5FD;")
            else:
                styles.append("background-color:#0F2340; color:#BFDBFE; opacity:0.9;")
    return styles


# ─────────────────────────────────────────────────────────────────────────────
# ═══════════════  صفحة: رصد الزخم اليومي  ═══════════════
# ─────────────────────────────────────────────────────────────────────────────
if page == "🏠 رصد الزخم اليومي":

    st.markdown("""
    <div class="terminal-header">
      <div class="dot"></div>
      <div>
        <div class="brand">Tadawul Momentum Terminal</div>
        <div class="sub">Saudi Stock Exchange · Daily Momentum Scanner</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # حساب تكرار الأسهم عبر الفترة
    g_counts: dict[str, int] = {}
    v_counts: dict[str, int] = {}

    for d in target_days:
        recs = build_day_records(d)
        if not recs:
            continue
        df_tmp = pd.DataFrame(recs)
        top_g  = df_tmp[df_tmp['نسبة التغير %'] > 0].nlargest(10, 'نسبة التغير %')['رمز السهم'].tolist()
        top_v  = df_tmp.nlargest(10, 'الحجم (الكمية)')['رمز السهم'].tolist()
        for c in top_g: g_counts[c] = g_counts.get(c, 0) + 1
        for c in top_v: v_counts[c] = v_counts.get(c, 0) + 1

    # تحديد الأيام للعرض
    sorted_days = sorted(target_days, reverse=True)
    if show_all_days:
        days_to_show = sorted_days
    else:
        chosen = st.selectbox("اختر يوم التداول:", sorted_days)
        days_to_show = [chosen]

    for day_str in days_to_show:
        records = build_day_records(day_str)
        if not records:
            st.info(f"لا توجد تداولات مسجلة في {day_str}")
            continue

        df_day = pd.DataFrame(records)

        top_gainers  = df_day[df_day['نسبة التغير %'] > 0].nlargest(10, 'نسبة التغير %').copy()
        top_volume   = df_day.nlargest(10, 'الحجم (الكمية)').copy()
        top_momentum = df_day.nlargest(10, 'مؤشر الزخم').copy()
        overlap      = set(top_gainers['رمز السهم']) & set(top_volume['رمز السهم'])

        gainers_cnt       = len(df_day[df_day['نسبة التغير %'] > 0])
        losers_cnt        = len(df_day[df_day['نسبة التغير %'] < 0])
        total_vol_m       = round(df_day['الحجم (الكمية)'].sum() / 1_000_000, 2)
        hero              = df_day.nlargest(1, 'مؤشر الزخم').iloc[0] if not df_day.empty else None
        hero_name         = hero['الشركة'] if hero is not None else "–"
        hero_pct          = hero['نسبة التغير %'] if hero is not None else 0

        # ── ترويسة اليوم ──
        st.markdown(
            f'<div class="day-header">📅 يوم التداول <span>{day_str}</span>'
            f' &nbsp;|&nbsp; <span style="color:#4ADE80;">{gainers_cnt} صاعد</span>'
            f' &nbsp;·&nbsp; <span style="color:#F87171;">{losers_cnt} هابط</span></div>',
            unsafe_allow_html=True,
        )

        # ── KPIs ──
        k1, k2, k3, k4 = st.columns(4)
        kpi_data = [
            (k1, "الأسهم الصاعدة", f"{gainers_cnt}", "#4ADE80", "من إجمالي السوق"),
            (k2, "حجم التداول (المجموعة)", f"{total_vol_m} M", "#60A5FA", "إجمالي الكمية بالملايين"),
            (k3, "السهم الأعلى زخماً", hero_name, "#C5A880", f"تغير {'+' if hero_pct>=0 else ''}{hero_pct}%"),
            (k4, "الأسهم الهابطة", f"{losers_cnt}", "#F87171", "ضغط بيع اليوم"),
        ]
        accents = ["#4ADE80", "#60A5FA", "#C5A880", "#F87171"]
        for col, label, val, color, sub in kpi_data:
            with col:
                st.markdown(
                    f'<div class="kpi-card" style="--accent:{color};">'
                    f'<div class="kpi-label">{label}</div>'
                    f'<div class="kpi-val" style="color:{color};">{val}</div>'
                    f'<div class="kpi-sub">{sub}</div></div>',
                    unsafe_allow_html=True,
                )

        st.markdown("<br>", unsafe_allow_html=True)

        # تلميح التمييز الذهبي
        if overlap and highlight_overlap:
            st.markdown(
                f'<div class="overlap-legend">⭐ {len(overlap)} سهم ظهر في قائمتَي الصعود والحجم معاً: '
                + ', '.join(sorted(overlap)) + '</div>',
                unsafe_allow_html=True,
            )

        # ── الجداول ──
        cols_g = ['رمز السهم', 'الشركة', 'سعر الإغلاق (ريال)', 'نسبة التغير %']
        cols_v = ['رمز السهم', 'الشركة', 'سعر الإغلاق (ريال)', 'الحجم (الكمية)']

        def render_table(df_in, kind):
            styled = df_in.style.apply(
                lambda x: color_rows(df_in, kind, overlap, g_counts, v_counts),
                axis=None, result_type='expand',
            ).format({'نسبة التغير %': '{:+.2f}%', 'الحجم (الكمية)': '{:,}'})
            st.dataframe(styled, use_container_width=True, hide_index=True)

        if side_by_side:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown('<div class="section-title"><span class="ind-green">▲</span> أعلى 10 صعوداً</div>', unsafe_allow_html=True)
                render_table(top_gainers[cols_g], 'gainer')
            with c2:
                st.markdown('<div class="section-title"><span class="ind-blue">◈</span> الأكثر تداولاً بالكمية</div>', unsafe_allow_html=True)
                render_table(top_volume[cols_v], 'volume')
        else:
            st.markdown('<div class="section-title"><span class="ind-green">▲</span> أعلى 10 صعوداً</div>', unsafe_allow_html=True)
            render_table(top_gainers[cols_g], 'gainer')
            st.markdown('<div class="section-title"><span class="ind-blue">◈</span> الأكثر تداولاً بالكمية</div>', unsafe_allow_html=True)
            render_table(top_volume[cols_v], 'volume')

        st.markdown('<div class="section-title" style="margin-top:16px;"><span class="ind-gold">⚡</span> الأعلى في مؤشر الزخم <span class="badge">الزخم = ΔP% × ln(حجم)</span></div>', unsafe_allow_html=True)
        cols_m = ['رمز السهم', 'الشركة', 'سعر الإغلاق (ريال)', 'نسبة التغير %', 'الحجم (الكمية)', 'مؤشر الزخم']
        render_table(top_momentum[cols_m], 'gainer')

        # ── مخطط توزيع التغيرات ──
        with st.expander(f"📊  توزيع التغيرات اليومية — {day_str}"):
            pct_vals = df_day['نسبة التغير %'].dropna()
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Histogram(
                x=pct_vals,
                nbinsx=30,
                marker_color=['#4ADE80' if v >= 0 else '#F87171' for v in pct_vals],
                opacity=0.8,
                name='توزيع التغير %',
            ))
            fig_hist.update_layout(
                template='plotly_dark',
                paper_bgcolor='#111217', plot_bgcolor='#111217',
                margin=dict(l=20, r=20, t=30, b=20), height=280,
                xaxis_title='نسبة التغير %', yaxis_title='عدد الأسهم',
                showlegend=False,
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        st.markdown("<hr style='border-color:#1E2028; margin-top:24px;'>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# ═══════════════  صفحة: التحليل الفني  ═══════════════
# ─────────────────────────────────────────────────────────────────────────────
elif page == "📈 التحليل الفني":

    st.markdown("""
    <div class="terminal-header">
      <div class="dot"></div>
      <div>
        <div class="brand">Technical Analysis Dashboard</div>
        <div class="sub">Saudi Listed Companies · Price & Indicator Analysis</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # اختيار الشركة
    ticker_map = {
        COMPANY_NAMES.get(t, t.replace('.SR', '')): t
        for t in TICKERS
    }
    selected_company = st.selectbox("🔍  اختر السهم للتحليل:", list(ticker_map.keys()))
    selected_ticker  = ticker_map[selected_company]

    # اختيار الفترة
    period_map = {
        "اليوم الأخير": 1,
        "3 أيام": 3,
        "أسبوع": 7,
        "أسبوعان": 14,
        "شهر": 30,
    }
    c1, c2 = st.columns([3, 1])
    with c1:
        period_label  = st.radio("الفترة الزمنية:", list(period_map.keys()), horizontal=True)
    with c2:
        chart_type = st.selectbox("نوع المخطط:", ["شمعدان", "خطي"])

    lookback = period_map[period_label]

    # ── البيانات ──
    stock_full = get_ticker_data(selected_ticker)
    if stock_full is None or stock_full.empty:
        st.error("❌  لا توجد بيانات لهذا السهم في النطاق المحدد.")
        st.stop()

    stock_filtered = stock_full[
        stock_full.index <= pd.to_datetime(end_date)
    ].tail(lookback).copy()

    if stock_filtered.empty:
        st.warning("⚠️  لا توجد بيانات كافية للفترة المحددة.")
        st.stop()

    # ── KPIs ──
    first_p = float(stock_filtered['Close'].iloc[0])
    last_p  = float(stock_filtered['Close'].iloc[-1])
    chg_val = round(last_p - first_p, 2)
    chg_pct = round((chg_val / first_p) * 100, 2) if first_p else 0
    chg_col = '#4ADE80' if chg_val >= 0 else '#F87171'
    chg_sgn = '+' if chg_val >= 0 else ''
    tot_vol  = int(stock_filtered['Volume'].sum())
    liq_m    = round((stock_filtered['Close'] * stock_filtered['Volume']).sum() / 1_000_000, 2)
    hi_p     = round(float(stock_filtered['High'].max()), 2)
    lo_p     = round(float(stock_filtered['Low'].min()), 2)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="kpi-card" style="--accent:{chg_col};">'
            f'<div class="kpi-label">التغير خلال الفترة</div>'
            f'<div class="kpi-val" style="color:{chg_col};">{chg_sgn}{chg_val} ريال</div>'
            f'<div class="kpi-sub">{chg_sgn}{chg_pct}%</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card" style="--accent:#60A5FA;">'
            f'<div class="kpi-label">إجمالي الكمية المتداولة</div>'
            f'<div class="kpi-val" style="color:#60A5FA;">{tot_vol:,}</div>'
            f'<div class="kpi-sub">سهم</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card" style="--accent:#C5A880;">'
            f'<div class="kpi-label">السيولة المتداولة</div>'
            f'<div class="kpi-val" style="color:#C5A880;">{liq_m:.2f} M</div>'
            f'<div class="kpi-sub">مليون ريال سعودي</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card" style="--accent:#A78BFA;">'
            f'<div class="kpi-label">النطاق السعري</div>'
            f'<div class="kpi-val" style="color:#A78BFA; font-size:1.1rem;">{lo_p} — {hi_p}</div>'
            f'<div class="kpi-sub">أدنى · أعلى (ريال)</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── المؤشرات الفنية ──
    technicals = compute_technicals(
        stock_full['Close'],
        stock_full['Volume'],
    )

    show_bb   = st.checkbox("بولنجر باند", value=True)
    show_ma   = st.checkbox("المتوسطات المتحركة MA5 / MA20", value=True)
    show_rsi  = st.checkbox("مؤشر القوة النسبية RSI", value=True)
    show_macd = st.checkbox("MACD", value=True)

    # ── بناء الرسم الرئيسي ──
    rows   = 1 + (1 if show_rsi else 0) + (1 if show_macd else 0)
    heights = [0.55] + ([0.22] if show_rsi else []) + ([0.23] if show_macd else [])

    fig = make_subplots(
        rows=rows, cols=1,
        shared_xaxes=True,
        row_heights=heights,
        vertical_spacing=0.03,
    )

    x_dates = stock_filtered.index.strftime('%Y-%m-%d').tolist()
    x_full  = stock_full.index.strftime('%Y-%m-%d').tolist()

    # مخطط السعر
    if chart_type == "شمعدان":
        fig.add_trace(go.Candlestick(
            x=x_dates,
            open=stock_filtered['Open'],
            high=stock_filtered['High'],
            low=stock_filtered['Low'],
            close=stock_filtered['Close'],
            name='OHLC',
            increasing_line_color='#4ADE80', decreasing_line_color='#F87171',
            increasing_fillcolor='#166534', decreasing_fillcolor='#7F1D1D',
        ), row=1, col=1)
    else:
        fig.add_trace(go.Scatter(
            x=x_dates, y=stock_filtered['Close'],
            name='سعر الإغلاق',
            line=dict(color='#C5A880', width=2.5),
            fill='tozeroy', fillcolor='rgba(197,168,128,0.06)',
        ), row=1, col=1)

    # حجم التداول كأعمدة خلفية
    vol_colors = ['#166534' if c >= o else '#7F1D1D'
                  for c, o in zip(stock_filtered['Close'], stock_filtered['Open'])]
    fig.add_trace(go.Bar(
        x=x_dates, y=stock_filtered['Volume'],
        name='الحجم',
        marker_color=vol_colors, opacity=0.25,
        yaxis='y2',
    ), row=1, col=1)

    # Bollinger Bands
    if show_bb and 'bb_upper' in technicals:
        bb_filt = technicals['bb_upper'].loc[stock_filtered.index]
        bl_filt = technicals['bb_lower'].loc[stock_filtered.index]
        bm_filt = technicals['bb_mid'].loc[stock_filtered.index]
        fig.add_trace(go.Scatter(x=x_dates, y=bb_filt, name='BB Upper', line=dict(color='#60A5FA', width=1, dash='dot')), row=1, col=1)
        fig.add_trace(go.Scatter(x=x_dates, y=bl_filt, name='BB Lower', line=dict(color='#60A5FA', width=1, dash='dot'), fill='tonexty', fillcolor='rgba(96,165,250,0.05)'), row=1, col=1)
        fig.add_trace(go.Scatter(x=x_dates, y=bm_filt, name='BB Mid',   line=dict(color='#475569', width=1, dash='dash')), row=1, col=1)

    # المتوسطات المتحركة
    if show_ma and 'ma5' in technicals:
        ma5_f = technicals['ma5'].loc[stock_filtered.index]
        fig.add_trace(go.Scatter(x=x_dates, y=ma5_f, name='MA5', line=dict(color='#FBBF24', width=1.5)), row=1, col=1)
    if show_ma and 'ma20' in technicals:
        ma20_f = technicals['ma20'].loc[stock_filtered.index]
        fig.add_trace(go.Scatter(x=x_dates, y=ma20_f, name='MA20', line=dict(color='#A78BFA', width=1.5)), row=1, col=1)

    # RSI
    current_row = 2
    if show_rsi and 'rsi' in technicals:
        rsi_f = technicals['rsi'].loc[stock_filtered.index]
        fig.add_trace(go.Scatter(x=x_dates, y=rsi_f, name='RSI', line=dict(color='#F59E0B', width=1.8)), row=current_row, col=1)
        fig.add_hline(y=70, line_dash='dot', line_color='#F87171', opacity=0.5, row=current_row, col=1)
        fig.add_hline(y=30, line_dash='dot', line_color='#4ADE80', opacity=0.5, row=current_row, col=1)
        fig.update_yaxes(title_text='RSI', range=[0, 100], row=current_row, col=1, title_font_size=11)
        current_row += 1

    # MACD
    if show_macd and 'macd' in technicals:
        macd_f   = technicals['macd'].loc[stock_filtered.index]
        sig_f    = technicals['macd_signal'].loc[stock_filtered.index]
        hist_f   = technicals['macd_hist'].loc[stock_filtered.index]
        hist_col = ['#4ADE80' if v >= 0 else '#F87171' for v in hist_f]
        fig.add_trace(go.Bar(x=x_dates, y=hist_f, name='MACD Hist', marker_color=hist_col, opacity=0.8), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=x_dates, y=macd_f,  name='MACD',   line=dict(color='#60A5FA', width=1.5)), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=x_dates, y=sig_f,   name='Signal', line=dict(color='#F59E0B', width=1.5, dash='dash')), row=current_row, col=1)
        fig.update_yaxes(title_text='MACD', row=current_row, col=1, title_font_size=11)

    # تنسيق عام
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#111217', plot_bgcolor='#111217',
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1, font_size=11),
        margin=dict(l=12, r=12, t=40, b=20),
        height=max(480, 240 * rows),
        xaxis_rangeslider_visible=False,
        hovermode='x unified',
        yaxis2=dict(overlaying='y', side='right', showgrid=False, showticklabels=False),
    )
    fig.update_xaxes(showgrid=True, gridcolor='#1E2028', tickfont_size=10)
    fig.update_yaxes(showgrid=True, gridcolor='#1E2028', tickfont_size=10, row=1, col=1)

    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True, 'responsive': True})

    # ── جدول بيانات الورقة المالية ──
    with st.expander("📋  بيانات الأوراق المالية التفصيلية"):
        latest = stock_filtered.iloc[-1]
        prev_close = stock_full['Close'].iloc[stock_full.index.get_loc(stock_filtered.index[0]) - 1] \
            if stock_full.index.get_loc(stock_filtered.index[0]) > 0 else None

        specs_data = {
            "المؤشر": [
                "سعر الافتتاح", "أعلى سعر بالفترة", "أدنى سعر بالفترة",
                "آخر إغلاق", "الإغلاق السابق", "متوسط السعر", "متوسط الحجم",
            ],
            "القيمة": [
                f"{round(float(latest['Open']),2)} ﷼",
                f"{hi_p} ﷼",
                f"{lo_p} ﷼",
                f"{round(float(latest['Close']),2)} ﷼",
                f"{round(float(prev_close),2)} ﷼" if prev_close is not None else "–",
                f"{round(float(stock_filtered['Close'].mean()),2)} ﷼",
                f"{int(stock_filtered['Volume'].mean()):,}",
            ],
        }
        st.dataframe(pd.DataFrame(specs_data), use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# ═══════════════  صفحة: خريطة الحرارة  ═══════════════
# ─────────────────────────────────────────────────────────────────────────────
elif page == "🔥 خريطة الحرارة":

    st.markdown("""
    <div class="terminal-header">
      <div class="dot"></div>
      <div>
        <div class="brand">Market Heat Map</div>
        <div class="sub">Saudi Market · Performance Overview</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    if not target_days:
        st.warning("لا توجد بيانات.")
        st.stop()

    selected_day = st.selectbox("اختر يوم التداول:", sorted(target_days, reverse=True))
    records = build_day_records(selected_day)

    if not records:
        st.warning("لا توجد بيانات لهذا اليوم.")
        st.stop()

    df_heat = pd.DataFrame(records)
    df_heat['لون'] = df_heat['نسبة التغير %']

    # Treemap
    fig_tree = go.Figure(go.Treemap(
        labels=df_heat['رمز السهم'].tolist(),
        parents=['السوق'] * len(df_heat),
        values=df_heat['الحجم (الكمية)'].tolist(),
        customdata=df_heat[['الشركة', 'سعر الإغلاق (ريال)', 'نسبة التغير %']].values,
        hovertemplate=(
            '<b>%{label}</b><br>'
            '%{customdata[0]}<br>'
            'السعر: %{customdata[1]:.2f} ﷼<br>'
            'التغير: %{customdata[2]:+.2f}%'
            '<extra></extra>'
        ),
        texttemplate='<b>%{label}</b><br>%{customdata[2]:+.2f}%',
        textfont=dict(size=13, family='IBM Plex Mono'),
        marker=dict(
            colors=df_heat['لون'].tolist(),
            colorscale=[
                [0.0,  '#7F1D1D'],
                [0.3,  '#450A0A'],
                [0.49, '#1C1F26'],
                [0.51, '#1C1F26'],
                [0.7,  '#14532D'],
                [1.0,  '#052E16'],
            ],
            cmid=0,
            showscale=True,
            colorbar=dict(
                title='%التغير',
                thickness=14,
                len=0.8,
                tickfont=dict(size=10, color='#94A3B8'),
                titlefont=dict(size=11, color='#94A3B8'),
            ),
        ),
        root_color='#0B0C10',
    ))

    fig_tree.update_layout(
        template='plotly_dark',
        paper_bgcolor='#0B0C10',
        margin=dict(l=0, r=0, t=30, b=0),
        height=560,
    )

    st.plotly_chart(fig_tree, use_container_width=True, config={'responsive': True})

    # ── Bar chart للمقارنة ──
    top20 = df_heat.sort_values('نسبة التغير %', ascending=False).head(20)
    bar_colors = ['#4ADE80' if v >= 0 else '#F87171' for v in top20['نسبة التغير %']]

    fig_bar = go.Figure(go.Bar(
        y=top20['رمز السهم'],
        x=top20['نسبة التغير %'],
        orientation='h',
        marker_color=bar_colors,
        text=[f"{v:+.2f}%" for v in top20['نسبة التغير %']],
        textposition='outside',
        textfont=dict(size=11, family='IBM Plex Mono', color='#E2E8F0'),
    ))
    fig_bar.update_layout(
        title=dict(text='أعلى 20 سهماً أداءً', font=dict(color='#E2E8F0', size=13)),
        template='plotly_dark',
        paper_bgcolor='#111217', plot_bgcolor='#111217',
        xaxis=dict(showgrid=True, gridcolor='#1E2028', ticksuffix='%'),
        yaxis=dict(autorange='reversed'),
        margin=dict(l=20, r=60, t=50, b=20),
        height=520,
    )
    st.plotly_chart(fig_bar, use_container_width=True, config={'responsive': True})
