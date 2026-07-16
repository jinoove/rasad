import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Platform,
  ActivityIndicator,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useQuery } from '@tanstack/react-query';
import { Feather } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useColors } from '@/hooks/useColors';
import { fetchTechnical, TICKERS } from '@/lib/api';
import { MiniChart } from '@/components/MiniChart';
import { TickerModal } from '@/components/TickerModal';

// ─── Constants ─────────────────────────────────────────────────────────────────

const PERIODS = [
  { label: 'يوم',       value: 1  },
  { label: 'أسبوع',    value: 7  },
  { label: 'أسبوعان',  value: 14 },
  { label: 'شهر',      value: 30 },
] as const;

// ─── Component ─────────────────────────────────────────────────────────────────

export default function TechnicalScreen() {
  const c      = useColors();
  const insets = useSafeAreaInsets();

  const [ticker,     setTicker]     = useState('2222.SR');
  const [period,     setPeriod]     = useState<number>(7);
  const [showPicker, setShowPicker] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['technical', ticker, period],
    queryFn:  () => fetchTechnical(ticker, period),
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });

  const tickerName  = TICKERS.find((t) => t.symbol === ticker)?.name ?? ticker;
  const topPad      = Platform.OS === 'web' ? 67 : insets.top;
  const changeColor = data?.kpi.change_color ?? c.foreground;

  const kpiCards = data
    ? [
        {
          label: 'تغيير السعر (ر.س)',
          value: data.kpi.price_change_val,
          sub:   data.kpi.price_change_pct,
          color: changeColor,
        },
        {
          label: 'متوسط السعر (ر.س)',
          value: data.kpi.avg_price,
          color: c.primary,
        },
        {
          label: 'إجمالي الحجم (سهم)',
          value: data.kpi.total_volume,
          color: c.blue,
        },
        {
          label: 'السيولة (م.ر.س)',
          value: data.kpi.liquidity_m,
          color: c.mutedForeground,
        },
        {
          label: 'متوسط الصفقة (سهم)',
          value: data.kpi.avg_deal_size,
          color: c.blue,
        },
        {
          label: 'أيام التداول',
          value: String(data.kpi.trading_days),
          color: c.mutedForeground,
        },
      ]
    : [];

  return (
    <View style={[styles.screen, { backgroundColor: c.background }]}>
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <View
        style={[
          styles.header,
          { paddingTop: topPad, borderBottomColor: c.border, backgroundColor: c.card },
        ]}
      >
        <View style={styles.headerRow}>
          {/* Ticker selector */}
          <TouchableOpacity
            onPress={() => { Haptics.selectionAsync(); setShowPicker(true); }}
            style={[styles.tickerBtn, { borderColor: c.border, backgroundColor: c.muted }]}
            activeOpacity={0.7}
          >
            <Text style={[styles.tickerCode, { color: c.primary }]}>
              {ticker.replace('.SR', '')}
            </Text>
            <Text style={[styles.tickerName, { color: c.foreground }]} numberOfLines={1}>
              {tickerName}
            </Text>
            <Feather name="chevron-down" size={13} color={c.mutedForeground} />
          </TouchableOpacity>

          <View style={{ flex: 1 }} />

          {/* Period pills */}
          <View style={styles.periodRow}>
            {PERIODS.map((p) => {
              const active = period === p.value;
              return (
                <TouchableOpacity
                  key={p.value}
                  onPress={() => { Haptics.selectionAsync(); setPeriod(p.value); }}
                  style={[
                    styles.pill,
                    { borderColor: active ? c.primary : c.border },
                    active && { backgroundColor: `${c.primary}18` },
                  ]}
                >
                  <Text
                    style={[
                      styles.pillText,
                      { color: active ? c.primary : c.mutedForeground },
                    ]}
                  >
                    {p.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </View>
      </View>

      {/* ── Loading ──────────────────────────────────────────────────────── */}
      {isLoading && (
        <View style={styles.center}>
          <ActivityIndicator color={c.primary} size="large" />
          <Text style={[styles.hint, { color: c.mutedForeground }]}>
            جاري تحليل البيانات...
          </Text>
        </View>
      )}

      {/* ── Error ────────────────────────────────────────────────────────── */}
      {!!error && !isLoading && (
        <View style={styles.center}>
          <Feather name="wifi-off" size={36} color={c.mutedForeground} />
          <Text style={[styles.hint, { color: c.mutedForeground }]}>
            {(error as Error).message || 'حدث خطأ في الاتصال'}
          </Text>
          <TouchableOpacity
            onPress={() => refetch()}
            style={[styles.retryBtn, { borderColor: c.border }]}
          >
            <Text style={{ color: c.primary, fontSize: 14, fontFamily: 'Inter_500Medium' }}>
              إعادة المحاولة
            </Text>
          </TouchableOpacity>
        </View>
      )}

      {/* ── Content ──────────────────────────────────────────────────────── */}
      {!isLoading && !error && data && (
        <ScrollView
          showsVerticalScrollIndicator={false}
          contentContainerStyle={[
            styles.scroll,
            Platform.OS === 'web' && { paddingBottom: 34 },
          ]}
        >
          {/* Company name */}
          <Text
            style={[
              styles.companyName,
              { color: c.foreground, borderBottomColor: c.border },
            ]}
          >
            {data.company}
          </Text>

          {/* KPI grid */}
          <View style={styles.grid}>
            {kpiCards.map((card, i) => (
              <View
                key={i}
                style={[styles.kpiCard, { backgroundColor: c.card, borderColor: c.border }]}
              >
                <Text style={[styles.kpiValue, { color: card.color }]}>{card.value}</Text>
                {card.sub != null && (
                  <Text style={[styles.kpiSub, { color: card.color }]}>{card.sub}</Text>
                )}
                <Text style={[styles.kpiLabel, { color: c.mutedForeground }]}>
                  {card.label}
                </Text>
              </View>
            ))}
          </View>

          {/* Chart */}
          {data.chart != null && (
            <View
              style={[
                styles.chartBox,
                { backgroundColor: c.card, borderColor: c.border },
              ]}
            >
              <MiniChart plotlyJson={data.chart} />
            </View>
          )}

          {/* Specs table */}
          <View
            style={[
              styles.specsBox,
              { backgroundColor: c.card, borderColor: c.border },
            ]}
          >
            {data.specs.map((spec, i) => (
              <View
                key={i}
                style={[
                  styles.specRow,
                  i < data.specs.length - 1 && {
                    borderBottomColor: c.border,
                    borderBottomWidth: StyleSheet.hairlineWidth,
                  },
                ]}
              >
                <Text style={[styles.specLabel, { color: c.mutedForeground }]}>
                  {spec.label}
                </Text>
                <Text style={[styles.specValue, { color: c.foreground }]}>
                  {spec.value}
                </Text>
              </View>
            ))}
          </View>
        </ScrollView>
      )}

      {/* Ticker picker */}
      <TickerModal
        visible={showPicker}
        current={ticker}
        onSelect={(sym) => { setTicker(sym); setShowPicker(false); }}
        onClose={() => setShowPicker(false)}
      />
    </View>
  );
}

// ─── Styles ────────────────────────────────────────────────────────────────────

const styles = StyleSheet.create({
  screen:  { flex: 1 },
  header:  { borderBottomWidth: StyleSheet.hairlineWidth },
  headerRow: {
    flexDirection:     'row',
    alignItems:        'center',
    paddingHorizontal: 12,
    paddingTop:        10,
    paddingBottom:     12,
    gap:               8,
  },
  tickerBtn: {
    flexDirection:   'row',
    alignItems:      'center',
    paddingHorizontal: 10,
    paddingVertical:    7,
    borderWidth:        StyleSheet.hairlineWidth,
    borderRadius:       3,
    gap:                6,
    maxWidth:           200,
  },
  tickerCode: { fontSize: 14, fontFamily: 'Inter_700Bold' },
  tickerName: { fontSize: 12, fontFamily: 'Inter_400Regular', flex: 1 },
  periodRow:  { flexDirection: 'row', gap: 4 },
  pill: {
    paddingHorizontal: 9,
    paddingVertical:   5,
    borderRadius:      3,
    borderWidth:       1,
  },
  pillText: { fontSize: 11, fontFamily: 'Inter_500Medium' },

  center:   { flex: 1, justifyContent: 'center', alignItems: 'center', gap: 14 },
  hint:     { fontSize: 14, fontFamily: 'Inter_400Regular', textAlign: 'center', paddingHorizontal: 30 },
  retryBtn: { marginTop: 4, paddingHorizontal: 24, paddingVertical: 10, borderWidth: 1, borderRadius: 3 },

  scroll:       { paddingBottom: 32 },
  companyName: {
    fontSize:          16,
    fontFamily:        'Inter_600SemiBold',
    paddingHorizontal: 16,
    paddingVertical:   14,
    textAlign:         'right',
    borderBottomWidth: StyleSheet.hairlineWidth,
  },

  grid: {
    flexDirection:  'row',
    flexWrap:       'wrap',
    padding:        8,
    gap:            8,
  },
  kpiCard: {
    width:       '47%',
    flex:        1,
    minWidth:    140,
    padding:     14,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: 2,
  },
  kpiValue: { fontSize: 18, fontFamily: 'Inter_700Bold', textAlign: 'right' },
  kpiSub:   { fontSize: 13, fontFamily: 'Inter_500Medium', textAlign: 'right', marginTop: 3 },
  kpiLabel: { fontSize: 11, fontFamily: 'Inter_400Regular', textAlign: 'right', marginTop: 7 },

  chartBox: {
    margin:       8,
    marginTop:    4,
    borderWidth:  StyleSheet.hairlineWidth,
    borderRadius: 2,
    padding:      12,
    overflow:     'hidden',
  },

  specsBox: {
    margin:       8,
    marginTop:    4,
    borderWidth:  StyleSheet.hairlineWidth,
    borderRadius: 2,
    overflow:     'hidden',
  },
  specRow: {
    flexDirection:     'row',
    justifyContent:    'space-between',
    paddingHorizontal: 14,
    paddingVertical:   12,
  },
  specLabel: { fontSize: 13, fontFamily: 'Inter_400Regular' },
  specValue: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
});
