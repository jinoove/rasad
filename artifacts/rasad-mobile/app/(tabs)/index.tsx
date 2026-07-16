import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  Platform,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useQuery } from '@tanstack/react-query';
import { Feather } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useColors } from '@/hooks/useColors';
import { StockRow } from '@/components/StockRow';
import { fetchMomentum, parsePlotlyTable } from '@/lib/api';
import type { DayData } from '@/lib/api';

// ─── Constants ─────────────────────────────────────────────────────────────────

const PERIODS = [
  { label: 'أسبوع',    days: 7  },
  { label: 'أسبوعان',  days: 14 },
  { label: 'شهر',     days: 30 },
] as const;

const SECTIONS = [
  { key: 'gainers' as const,  label: 'الصاعدة' },
  { key: 'volume'  as const,  label: 'الحجم'    },
  { key: 'momentum' as const, label: 'الزخم'    },
];

type SectionKey = 'gainers' | 'volume' | 'momentum';

// ─── Helpers ───────────────────────────────────────────────────────────────────

function getDateRange(days: number): { start: string; end: string } {
  const end   = new Date();
  const start = new Date(end.getTime() - days * 24 * 60 * 60 * 1000);
  const fmt   = (d: Date) => d.toISOString().slice(0, 10);
  return { start: fmt(start), end: fmt(end) };
}

function getTableForSection(day: DayData, section: SectionKey): string {
  if (section === 'gainers')  return day.gainers_table;
  if (section === 'volume')   return day.volume_table;
  return day.momentum_table;
}

// ─── Component ─────────────────────────────────────────────────────────────────

export default function MomentumScreen() {
  const c      = useColors();
  const insets = useSafeAreaInsets();

  const [period,  setPeriod]  = useState<7 | 14 | 30>(7);
  const [section, setSection] = useState<SectionKey>('gainers');
  const [dayIdx,  setDayIdx]  = useState(0); // 0 = most recent

  const { start, end } = getDateRange(period);

  const { data, isLoading, error, refetch, isRefetching } = useQuery({
    queryKey: ['momentum', start, end],
    queryFn:  () => fetchMomentum(start, end),
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });

  const days   = data?.days ?? [];
  // Days come oldest-first; reverse for display so index 0 = most recent
  const revDays   = [...days].reverse();
  const activeDay = revDays[dayIdx];

  // Aggregate KPIs across all days
  const totalGainers = days.reduce((s, d) => s + (d.gainer_count ?? 0), 0);
  const totalLosers  = days.reduce((s, d) => s + (d.loser_count  ?? 0), 0);
  const avgPct       = days.length
    ? days.reduce((s, d) => s + (d.avg_pct ?? 0), 0) / days.length
    : 0;
  const totalVol = days.reduce((s, d) => s + (d.total_vol_m ?? 0), 0);

  const rows = activeDay
    ? parsePlotlyTable(getTableForSection(activeDay, section))
    : [];

  const topPad = Platform.OS === 'web' ? 67 : insets.top;

  return (
    <View style={[styles.screen, { backgroundColor: c.background }]}>
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <View
        style={[
          styles.header,
          { paddingTop: topPad, borderBottomColor: c.border, backgroundColor: c.card },
        ]}
      >
        {/* Brand + period selector */}
        <View style={styles.headerTop}>
          <View>
            <Text style={[styles.brand, { color: c.primary }]}>رصد</Text>
            <Text style={[styles.brandSub, { color: c.mutedForeground }]}>الزخم اليومي</Text>
          </View>
          <View style={{ flex: 1 }} />
          <View style={styles.periodRow}>
            {PERIODS.map((p) => {
              const active = period === p.days;
              return (
                <TouchableOpacity
                  key={p.days}
                  onPress={() => {
                    Haptics.selectionAsync();
                    setPeriod(p.days as 7 | 14 | 30);
                    setDayIdx(0);
                  }}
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

        {/* KPI strip */}
        {days.length > 0 && (
          <View style={[styles.kpiStrip, { borderTopColor: c.border }]}>
            <KPICell label="صاعدة" value={String(totalGainers)} color={c.green} c={c} />
            <Divider c={c} />
            <KPICell label="هابطة" value={String(totalLosers)} color={c.destructive} c={c} />
            <Divider c={c} />
            <KPICell
              label="متوسط%"
              value={`${avgPct >= 0 ? '+' : ''}${avgPct.toFixed(2)}%`}
              color={avgPct >= 0 ? c.green : c.destructive}
              c={c}
            />
            <Divider c={c} />
            <KPICell label="حجم م.ر.س" value={totalVol.toFixed(1)} color={c.blue} c={c} />
          </View>
        )}

        {/* Section tabs + date */}
        <View style={[styles.tabRow, { borderTopColor: c.border }]}>
          {SECTIONS.map((s) => {
            const active = section === s.key;
            return (
              <TouchableOpacity
                key={s.key}
                onPress={() => { Haptics.selectionAsync(); setSection(s.key); }}
                style={[
                  styles.sectionTab,
                  { borderBottomColor: active ? c.primary : 'transparent' },
                ]}
              >
                <Text
                  style={[
                    styles.sectionText,
                    { color: active ? c.primary : c.mutedForeground },
                  ]}
                >
                  {s.label}
                </Text>
              </TouchableOpacity>
            );
          })}
          {activeDay && (
            <Text style={[styles.dateChip, { color: c.mutedForeground }]}>
              {activeDay.date}
            </Text>
          )}
        </View>
      </View>

      {/* ── Day navigator ────────────────────────────────────────────────── */}
      {revDays.length > 1 && (
        <View
          style={[
            styles.dayNav,
            { borderBottomColor: c.border, backgroundColor: c.muted },
          ]}
        >
          {revDays.slice(0, 7).map((d, i) => {
            const active = dayIdx === i;
            return (
              <TouchableOpacity
                key={d.date}
                onPress={() => { Haptics.selectionAsync(); setDayIdx(i); }}
                style={[
                  styles.dayBtn,
                  { borderBottomColor: active ? c.primary : 'transparent' },
                ]}
              >
                <Text
                  style={[
                    styles.dayText,
                    { color: active ? c.primary : c.mutedForeground },
                  ]}
                >
                  {d.date.slice(5)}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>
      )}

      {/* ── Loading ──────────────────────────────────────────────────────── */}
      {isLoading && (
        <View style={styles.center}>
          <ActivityIndicator color={c.primary} size="large" />
          <Text style={[styles.hint, { color: c.mutedForeground }]}>
            جاري تحميل بيانات السوق...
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

      {/* ── Empty ────────────────────────────────────────────────────────── */}
      {!isLoading && !error && rows.length === 0 && days.length === 0 && (
        <View style={styles.center}>
          <Feather name="inbox" size={36} color={c.mutedForeground} />
          <Text style={[styles.hint, { color: c.mutedForeground }]}>لا توجد بيانات</Text>
        </View>
      )}

      {/* ── List ─────────────────────────────────────────────────────────── */}
      {!isLoading && !error && rows.length > 0 && (
        <FlatList
          data={rows}
          keyExtractor={(_, i) => i.toString()}
          renderItem={({ item, index }) => (
            <StockRow row={item} index={index} tableType={section} />
          )}
          refreshControl={
            <RefreshControl
              refreshing={isRefetching}
              onRefresh={() => refetch()}
              tintColor={c.primary}
              colors={[c.primary]}
            />
          }
          contentContainerStyle={[
            styles.listContent,
            Platform.OS === 'web' && { paddingBottom: 34 },
          ]}
          showsVerticalScrollIndicator={false}
          scrollEnabled
        />
      )}
    </View>
  );
}

// ─── Sub-components ────────────────────────────────────────────────────────────

function KPICell({
  label,
  value,
  color,
  c,
}: {
  label: string;
  value: string;
  color: string;
  c: ReturnType<typeof useColors>;
}) {
  return (
    <View style={styles.kpiCell}>
      <Text style={[styles.kpiValue, { color }]}>{value}</Text>
      <Text style={[styles.kpiLabel, { color: c.mutedForeground }]}>{label}</Text>
    </View>
  );
}

function Divider({ c }: { c: ReturnType<typeof useColors> }) {
  return <View style={[styles.divider, { backgroundColor: c.border }]} />;
}

// ─── Styles ────────────────────────────────────────────────────────────────────

const styles = StyleSheet.create({
  screen:      { flex: 1 },
  header:      { borderBottomWidth: StyleSheet.hairlineWidth },
  headerTop: {
    flexDirection:     'row',
    alignItems:        'center',
    paddingHorizontal: 14,
    paddingTop:        10,
    paddingBottom:     8,
  },
  brand:    { fontSize: 20, fontFamily: 'Inter_700Bold' },
  brandSub: { fontSize: 11, fontFamily: 'Inter_400Regular', marginTop: 1 },
  periodRow: {
    flexDirection: 'row',
    gap:           5,
  },
  pill: {
    paddingHorizontal: 10,
    paddingVertical:    5,
    borderRadius:       3,
    borderWidth:        1,
  },
  pillText: { fontSize: 11, fontFamily: 'Inter_500Medium' },

  kpiStrip: {
    flexDirection:     'row',
    alignItems:        'center',
    borderTopWidth:    StyleSheet.hairlineWidth,
    paddingVertical:   10,
    paddingHorizontal: 8,
  },
  kpiCell: {
    flex:       1,
    alignItems: 'center',
    gap:        2,
  },
  kpiValue: { fontSize: 14, fontFamily: 'Inter_700Bold' },
  kpiLabel: { fontSize: 10, fontFamily: 'Inter_400Regular' },
  divider:  { width: StyleSheet.hairlineWidth, height: 28, marginHorizontal: 4 },

  tabRow: {
    flexDirection:  'row',
    alignItems:     'center',
    borderTopWidth: StyleSheet.hairlineWidth,
    paddingHorizontal: 4,
  },
  sectionTab: {
    paddingHorizontal: 14,
    paddingVertical:   10,
    borderBottomWidth: 2,
  },
  sectionText: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  dateChip: {
    marginLeft:  'auto' as const,
    marginRight: 10,
    fontSize:    10,
    fontFamily:  'Inter_400Regular',
  },

  dayNav: {
    flexDirection:     'row',
    paddingHorizontal: 6,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  dayBtn: {
    paddingHorizontal: 10,
    paddingVertical:    8,
    borderBottomWidth:  2,
  },
  dayText: { fontSize: 11, fontFamily: 'Inter_500Medium' },

  center:   { flex: 1, justifyContent: 'center', alignItems: 'center', gap: 14 },
  hint:     { fontSize: 14, fontFamily: 'Inter_400Regular', textAlign: 'center', paddingHorizontal: 30 },
  retryBtn: { marginTop: 4, paddingHorizontal: 24, paddingVertical: 10, borderWidth: 1, borderRadius: 3 },

  listContent: { paddingBottom: 16 },
});
