import React, { useState } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  ScrollView,
  Platform,
  Modal,
  TextInput,
} from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Feather } from '@expo/vector-icons';
import { useColors } from '@/hooks/useColors';
import SvgChart, { ChartDataPoint } from '@/components/SvgChart';
import { TICKERS, COMPANY_NAMES } from '@/constants/tickers';

const BASE_DOMAIN = process.env.EXPO_PUBLIC_DOMAIN ?? '';

// ── Types ─────────────────────────────────────────────────────────────────────

interface TechnicalKPI {
  price_change_val: string;
  price_change_pct: string;
  total_volume: string;
  avg_deal_size: string;
  liquidity_m: string;
  avg_price: string;
  change_color: string;
  trading_days: number;
}

interface TechnicalResponse {
  company: string;
  ticker_clean: string;
  kpi: TechnicalKPI;
  chart: string; // Plotly JSON
  specs: { label: string; value: string }[];
}

// ── Plotly chart parser ────────────────────────────────────────────────────────

function parsePlotlyChart(chartJson: string): { data: ChartDataPoint[]; avgPrice: number } {
  try {
    const fig = JSON.parse(chartJson);
    const priceTrace = fig.data[0]; // Scatter: daily price
    const avgTrace = fig.data[1];   // Scatter: avg line (constant y)
    const volumeTrace = fig.data[2]; // Bar: volume

    const dates: string[] = priceTrace.x ?? [];
    const prices: number[] = priceTrace.y ?? [];
    const volumes: number[] = volumeTrace.y ?? [];
    const avgY: number[] = avgTrace.y ?? [];

    const data: ChartDataPoint[] = dates.map((d, i) => ({
      date: d,
      price: prices[i] ?? 0,
      volume: volumes[i] ?? 0,
    }));

    const avgPrice = avgY[0] ?? 0;
    return { data, avgPrice };
  } catch {
    return { data: [], avgPrice: 0 };
  }
}

// ── API ───────────────────────────────────────────────────────────────────────

async function fetchTechnical(ticker: string, period: number): Promise<TechnicalResponse> {
  const url = BASE_DOMAIN
    ? `https://${BASE_DOMAIN}/api/technical?ticker=${ticker}.SR&period=${period}`
    : `/api/technical?ticker=${ticker}.SR&period=${period}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('فشل في جلب البيانات');
  const json = await res.json();
  if (json.error) throw new Error(json.error);
  return json as TechnicalResponse;
}

// ── Period presets ────────────────────────────────────────────────────────────

const PERIODS = [
  { label: '١ي', value: 1 },
  { label: '٢ي', value: 2 },
  { label: '٣ي', value: 3 },
  { label: 'أسبوع', value: 7 },
  { label: 'أسبوعان', value: 14 },
  { label: 'شهر', value: 30 },
];

// ── Sub-components ─────────────────────────────────────────────────────────────

function PeriodButton({
  label,
  active,
  onPress,
}: {
  label: string;
  active: boolean;
  onPress: () => void;
}) {
  const colors = useColors();
  return (
    <TouchableOpacity
      onPress={onPress}
      style={[
        periodStyles.btn,
        {
          backgroundColor: active ? colors.primary : colors.card,
          borderColor: active ? colors.primary : colors.border,
        },
      ]}
    >
      <Text
        style={[
          periodStyles.label,
          { color: active ? colors.primaryForeground : colors.mutedForeground },
        ]}
      >
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const periodStyles = StyleSheet.create({
  btn: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 4,
    borderWidth: 1,
    minWidth: 44,
    alignItems: 'center',
  },
  label: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
});

function KpiCard({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  const colors = useColors();
  return (
    <View style={[kpiStyles.card, { backgroundColor: colors.card, borderColor: colors.border }]}>
      <Text style={[kpiStyles.value, { color: valueColor ?? colors.primary }]}>{value}</Text>
      <Text style={[kpiStyles.label, { color: colors.mutedForeground }]}>{label}</Text>
    </View>
  );
}

const kpiStyles = StyleSheet.create({
  card: {
    flex: 1,
    paddingVertical: 10,
    paddingHorizontal: 6,
    borderRadius: 6,
    borderWidth: 1,
    alignItems: 'center',
    gap: 3,
    minWidth: 72,
  },
  value: { fontSize: 13, fontFamily: 'Inter_700Bold', textAlign: 'center' },
  label: { fontSize: 9, fontFamily: 'Inter_400Regular', textAlign: 'center' },
});

function SpecRow({ label, value }: { label: string; value: string }) {
  const colors = useColors();
  return (
    <View style={[specStyles.row, { borderColor: colors.border }]}>
      <Text style={[specStyles.label, { color: colors.mutedForeground }]}>{label}</Text>
      <Text style={[specStyles.value, { color: colors.foreground }]}>{value}</Text>
    </View>
  );
}

const specStyles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderBottomWidth: 1,
  },
  label: { fontSize: 12, fontFamily: 'Inter_400Regular' },
  value: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
});

// ── Ticker picker modal ───────────────────────────────────────────────────────

function TickerModal({
  visible,
  current,
  onSelect,
  onClose,
}: {
  visible: boolean;
  current: string;
  onSelect: (t: string) => void;
  onClose: () => void;
}) {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [search, setSearch] = useState('');

  const filtered = TICKERS.filter(
    (t) =>
      t.includes(search) ||
      (COMPANY_NAMES[t] ?? '').includes(search)
  );

  return (
    <Modal visible={visible} animationType="slide" onRequestClose={onClose}>
      <View style={[modalStyles.container, { backgroundColor: colors.background, paddingTop: insets.top + 8 }]}>
        {/* Header */}
        <View style={[modalStyles.header, { borderColor: colors.border }]}>
          <Text style={[modalStyles.title, { color: colors.foreground }]}>اختر سهمًا</Text>
          <TouchableOpacity onPress={onClose} hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}>
            <Feather name="x" size={20} color={colors.mutedForeground} />
          </TouchableOpacity>
        </View>
        {/* Search */}
        <View style={[modalStyles.searchWrap, { backgroundColor: colors.card, borderColor: colors.border }]}>
          <Feather name="search" size={14} color={colors.mutedForeground} />
          <TextInput
            style={[modalStyles.searchInput, { color: colors.foreground }]}
            placeholder="ابحث بالرمز أو اسم الشركة…"
            placeholderTextColor={colors.mutedForeground}
            value={search}
            onChangeText={setSearch}
            autoCapitalize="none"
          />
          {search.length > 0 && (
            <TouchableOpacity onPress={() => setSearch('')}>
              <Feather name="x-circle" size={14} color={colors.mutedForeground} />
            </TouchableOpacity>
          )}
        </View>
        {/* List */}
        <FlatList
          data={filtered}
          keyExtractor={(t) => t}
          renderItem={({ item: t }) => {
            const isActive = t === current;
            return (
              <TouchableOpacity
                onPress={() => { onSelect(t); onClose(); }}
                style={[
                  modalStyles.row,
                  { borderColor: colors.border, backgroundColor: isActive ? colors.accent : 'transparent' },
                ]}
              >
                <Text style={[modalStyles.ticker, { color: isActive ? colors.primary : colors.foreground }]}>
                  {t}
                </Text>
                <Text style={[modalStyles.company, { color: colors.mutedForeground }]} numberOfLines={1}>
                  {COMPANY_NAMES[t] ?? ''}
                </Text>
              </TouchableOpacity>
            );
          }}
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={{ paddingBottom: insets.bottom + 16 }}
        />
      </View>
    </Modal>
  );
}

const modalStyles = StyleSheet.create({
  container: { flex: 1 },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
  },
  title: { fontSize: 16, fontFamily: 'Inter_600SemiBold' },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    margin: 12,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 6,
    borderWidth: 1,
    gap: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 13,
    fontFamily: 'Inter_400Regular',
    padding: 0,
    textAlign: 'right',
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderBottomWidth: 1,
    gap: 8,
  },
  ticker: { fontSize: 14, fontFamily: 'Inter_700Bold', minWidth: 44 },
  company: { flex: 1, fontSize: 12, fontFamily: 'Inter_400Regular', textAlign: 'right' },
});

// ── Main Screen ────────────────────────────────────────────────────────────────

export default function TechnicalScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [ticker, setTicker] = useState('2222');
  const [period, setPeriod] = useState(7);
  const [pickerVisible, setPickerVisible] = useState(false);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['technical', ticker, period],
    queryFn: () => fetchTechnical(ticker, period),
    staleTime: 5 * 60 * 1000,
  });

  const topPad = Platform.OS === 'web' ? 67 : insets.top;
  const bottomPad = Platform.OS === 'web' ? 34 : insets.bottom + 80;

  const chartPayload = data?.chart ? parsePlotlyChart(data.chart) : null;
  const isNegChange = data?.kpi.price_change_val?.startsWith('-') ?? false;
  const changeColor = isNegChange ? colors.red : colors.green;

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      {/* Fixed top bar */}
      <View
        style={[
          styles.topBar,
          { paddingTop: topPad + 8, backgroundColor: colors.background, borderColor: colors.border },
        ]}
      >
        {/* Ticker selector button */}
        <TouchableOpacity
          onPress={() => setPickerVisible(true)}
          style={[styles.tickerBtn, { backgroundColor: colors.card, borderColor: colors.border }]}
        >
          <Text style={[styles.tickerCode, { color: colors.primary }]}>{ticker}</Text>
          <Text style={[styles.tickerName, { color: colors.mutedForeground }]} numberOfLines={1}>
            {COMPANY_NAMES[ticker] ?? ''}
          </Text>
          <Feather name="chevron-down" size={14} color={colors.mutedForeground} />
        </TouchableOpacity>

        {/* Period presets */}
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.periodScroll}>
          <View style={styles.periodRow}>
            {PERIODS.map((p) => (
              <PeriodButton
                key={p.value}
                label={p.label}
                active={period === p.value}
                onPress={() => setPeriod(p.value)}
              />
            ))}
          </View>
        </ScrollView>
      </View>

      {/* Main content */}
      {isLoading ? (
        <View style={styles.center}>
          <ActivityIndicator color={colors.primary} size="large" />
          <Text style={[styles.loadingText, { color: colors.mutedForeground }]}>
            جارٍ تحميل بيانات {ticker}…
          </Text>
        </View>
      ) : isError ? (
        <View style={styles.center}>
          <Text style={[styles.errorIcon, { color: colors.red }]}>✕</Text>
          <Text style={[styles.errorText, { color: colors.foreground }]}>
            تعذّر جلب بيانات السهم
          </Text>
          <TouchableOpacity
            onPress={() => refetch()}
            style={[styles.retryBtn, { borderColor: colors.border }]}
          >
            <Text style={[styles.retryText, { color: colors.primary }]}>إعادة المحاولة</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <ScrollView
          showsVerticalScrollIndicator={false}
          contentContainerStyle={{ paddingBottom: bottomPad }}
        >
          {/* Company header */}
          {data && (
            <View style={[styles.companyHeader, { borderColor: colors.border }]}>
              <View>
                <Text style={[styles.companyName, { color: colors.foreground }]}>
                  {data.company}
                </Text>
                <Text style={[styles.companyTicker, { color: colors.mutedForeground }]}>
                  {data.ticker_clean}.SR — تداول
                </Text>
              </View>
              <View style={styles.changeBlock}>
                <Text style={[styles.changeVal, { color: changeColor }]}>
                  {data.kpi.price_change_val} ر.س
                </Text>
                <Text style={[styles.changePct, { color: changeColor }]}>
                  {data.kpi.price_change_pct}
                </Text>
              </View>
            </View>
          )}

          {/* Chart */}
          {chartPayload && chartPayload.data.length >= 2 && (
            <View style={[styles.chartWrap, { backgroundColor: colors.card, borderColor: colors.border }]}>
              <SvgChart data={chartPayload.data} avgPrice={chartPayload.avgPrice} height={220} />
              <View style={styles.chartLegend}>
                <View style={styles.legendItem}>
                  <View style={[styles.legendDot, { backgroundColor: colors.gold }]} />
                  <Text style={[styles.legendText, { color: colors.mutedForeground }]}>السعر</Text>
                </View>
                <View style={styles.legendItem}>
                  <View style={[styles.legendDash, { backgroundColor: colors.mutedForeground }]} />
                  <Text style={[styles.legendText, { color: colors.mutedForeground }]}>المتوسط</Text>
                </View>
                <View style={styles.legendItem}>
                  <View style={[styles.legendBar, { backgroundColor: colors.volBlue }]} />
                  <Text style={[styles.legendText, { color: colors.mutedForeground }]}>الحجم</Text>
                </View>
              </View>
            </View>
          )}

          {/* KPIs */}
          {data && (
            <>
              <View style={styles.kpiGrid}>
                <KpiCard
                  label="متوسط السعر"
                  value={`${data.kpi.avg_price} ر.س`}
                  valueColor={colors.primary}
                />
                <KpiCard
                  label="إجمالي الحجم"
                  value={data.kpi.total_volume}
                  valueColor={colors.blue}
                />
              </View>
              <View style={styles.kpiGrid}>
                <KpiCard
                  label="السيولة (م)"
                  value={`${data.kpi.liquidity_m} م`}
                  valueColor={colors.blue}
                />
                <KpiCard
                  label="متوسط الصفقة"
                  value={data.kpi.avg_deal_size}
                  valueColor={colors.mutedForeground}
                />
              </View>

              {/* Specs table */}
              <Text style={[styles.specsTitle, { color: colors.mutedForeground }]}>
                بيانات الورقة المالية
              </Text>
              {data.specs.map((s, i) => (
                <SpecRow key={i} label={s.label} value={s.value} />
              ))}
            </>
          )}
        </ScrollView>
      )}

      {/* Ticker picker modal */}
      <TickerModal
        visible={pickerVisible}
        current={ticker}
        onSelect={setTicker}
        onClose={() => setPickerVisible(false)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  topBar: {
    paddingHorizontal: 12,
    paddingBottom: 10,
    borderBottomWidth: 1,
    gap: 10,
  },
  tickerBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 6,
    borderWidth: 1,
  },
  tickerCode: { fontSize: 16, fontFamily: 'Inter_700Bold' },
  tickerName: { flex: 1, fontSize: 12, fontFamily: 'Inter_400Regular' },
  periodScroll: { flexGrow: 0 },
  periodRow: { flexDirection: 'row', gap: 6 },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
    padding: 24,
  },
  loadingText: { fontSize: 13, fontFamily: 'Inter_400Regular' },
  errorIcon: { fontSize: 28, fontFamily: 'Inter_700Bold' },
  errorText: { fontSize: 15, fontFamily: 'Inter_500Medium', textAlign: 'center' },
  retryBtn: {
    paddingHorizontal: 20,
    paddingVertical: 8,
    borderRadius: 6,
    borderWidth: 1,
    marginTop: 4,
  },
  retryText: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  companyHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    padding: 16,
    borderBottomWidth: 1,
  },
  companyName: { fontSize: 16, fontFamily: 'Inter_600SemiBold' },
  companyTicker: { fontSize: 11, fontFamily: 'Inter_400Regular', marginTop: 2 },
  changeBlock: { alignItems: 'flex-end', gap: 2 },
  changeVal: { fontSize: 15, fontFamily: 'Inter_700Bold' },
  changePct: { fontSize: 12, fontFamily: 'Inter_500Medium' },
  chartWrap: {
    marginHorizontal: 12,
    marginTop: 12,
    borderRadius: 8,
    borderWidth: 1,
    overflow: 'hidden',
    paddingTop: 12,
  },
  chartLegend: {
    flexDirection: 'row',
    gap: 16,
    paddingHorizontal: 12,
    paddingBottom: 10,
    paddingTop: 4,
  },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  legendDot: { width: 8, height: 8, borderRadius: 4 },
  legendDash: { width: 14, height: 2 },
  legendBar: { width: 8, height: 8, borderRadius: 1 },
  legendText: { fontSize: 10, fontFamily: 'Inter_400Regular' },
  kpiGrid: { flexDirection: 'row', gap: 8, marginHorizontal: 12, marginTop: 8 },
  specsTitle: {
    fontSize: 10,
    fontFamily: 'Inter_600SemiBold',
    letterSpacing: 0.8,
    textTransform: 'uppercase',
    marginHorizontal: 16,
    marginTop: 16,
    marginBottom: 6,
  },
});
