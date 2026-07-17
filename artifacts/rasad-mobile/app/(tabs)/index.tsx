import React, { useState } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  ActivityIndicator,
  TouchableOpacity,
  RefreshControl,
  Platform,
} from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useColors } from '@/hooks/useColors';

const BASE_DOMAIN = process.env.EXPO_PUBLIC_DOMAIN ?? '';

// ── Types ─────────────────────────────────────────────────────────────────────

interface StockItem {
  ticker: string;
  company: string;
  price: string;
  change: string;
}

interface VolumeItem {
  ticker: string;
  company: string;
  price: string;
  volume: string;
}

interface MomentumKPI {
  gainer_count: number;
  loser_count: number;
  total_vol_m: string;
  hero_name: string;
  avg_pct: string;
}

interface DayData {
  date: string;
  empty: boolean;
  kpi?: MomentumKPI;
  gainers_table?: string;
  losers_table?: string;
  volume_table?: string;
}

// ── Plotly JSON parsers ────────────────────────────────────────────────────────

function parsePlotlyStocks(json: string | undefined): StockItem[] {
  if (!json) return [];
  try {
    const fig = JSON.parse(json);
    const cells: string[][] = fig.data[0].cells.values;
    const [tickers, companies, prices, changes] = cells;
    return tickers.map((t: string, i: number) => ({
      ticker: t,
      company: companies[i] ?? '',
      price: prices[i] ?? '',
      change: changes[i] ?? '',
    }));
  } catch {
    return [];
  }
}

function parsePlotlyVolume(json: string | undefined): VolumeItem[] {
  if (!json) return [];
  try {
    const fig = JSON.parse(json);
    const cells: string[][] = fig.data[0].cells.values;
    const [tickers, companies, prices, volumes] = cells;
    return tickers.map((t: string, i: number) => ({
      ticker: t,
      company: companies[i] ?? '',
      price: prices[i] ?? '',
      volume: volumes[i] ?? '',
    }));
  } catch {
    return [];
  }
}

// ── API fetcher ────────────────────────────────────────────────────────────────

async function fetchMomentum(): Promise<DayData[]> {
  const today = new Date();
  const end = today.toISOString().split('T')[0];
  const startD = new Date(today);
  startD.setDate(startD.getDate() - 5);
  const start = startD.toISOString().split('T')[0];

  const url = BASE_DOMAIN
    ? `https://${BASE_DOMAIN}/api/momentum?start=${start}&end=${end}`
    : `/api/momentum?start=${start}&end=${end}`;

  const res = await fetch(url);
  if (!res.ok) throw new Error('فشل في جلب البيانات');
  const json = await res.json();
  if (json.error) throw new Error(json.error);
  return json.days as DayData[];
}

// ── Sub-components ─────────────────────────────────────────────────────────────

function KpiCard({ label, value, color }: { label: string; value: string; color?: string }) {
  const colors = useColors();
  return (
    <View style={[kpiStyles.card, { backgroundColor: colors.card, borderColor: colors.border }]}>
      <Text style={[kpiStyles.value, { color: color ?? colors.primary }]}>{value}</Text>
      <Text style={[kpiStyles.label, { color: colors.mutedForeground }]}>{label}</Text>
    </View>
  );
}

const kpiStyles = StyleSheet.create({
  card: {
    flex: 1,
    paddingVertical: 10,
    paddingHorizontal: 8,
    borderRadius: 6,
    borderWidth: 1,
    alignItems: 'center',
    gap: 2,
  },
  value: {
    fontSize: 15,
    fontFamily: 'Inter_700Bold',
  },
  label: {
    fontSize: 9,
    fontFamily: 'Inter_500Medium',
    textAlign: 'center',
  },
});

function SectionHeader({ title, color }: { title: string; color: string }) {
  const colors = useColors();
  return (
    <View style={[secStyles.header, { borderLeftColor: color }]}>
      <Text style={[secStyles.title, { color: colors.foreground }]}>{title}</Text>
    </View>
  );
}

const secStyles = StyleSheet.create({
  header: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderLeftWidth: 2,
    marginBottom: 4,
  },
  title: {
    fontSize: 13,
    fontFamily: 'Inter_600SemiBold',
  },
});

function GainerRow({ item }: { item: StockItem }) {
  const colors = useColors();
  const isNeg = item.change.startsWith('-');
  const changeColor = isNeg ? colors.red : colors.green;
  return (
    <View style={[rowStyles.row, { borderColor: colors.border }]}>
      <View style={rowStyles.left}>
        <Text style={[rowStyles.ticker, { color: colors.primary }]}>{item.ticker}</Text>
        <Text style={[rowStyles.company, { color: colors.mutedForeground }]} numberOfLines={1}>
          {item.company}
        </Text>
      </View>
      <View style={rowStyles.right}>
        <Text style={[rowStyles.price, { color: colors.foreground }]}>{item.price}</Text>
        <Text style={[rowStyles.change, { color: changeColor }]}>{item.change}</Text>
      </View>
    </View>
  );
}

function VolumeRow({ item }: { item: VolumeItem }) {
  const colors = useColors();
  return (
    <View style={[rowStyles.row, { borderColor: colors.border }]}>
      <View style={rowStyles.left}>
        <Text style={[rowStyles.ticker, { color: colors.blue }]}>{item.ticker}</Text>
        <Text style={[rowStyles.company, { color: colors.mutedForeground }]} numberOfLines={1}>
          {item.company}
        </Text>
      </View>
      <View style={rowStyles.right}>
        <Text style={[rowStyles.price, { color: colors.foreground }]}>{item.price}</Text>
        <Text style={[rowStyles.change, { color: colors.blue }]}>{item.volume}</Text>
      </View>
    </View>
  );
}

const rowStyles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 9,
    paddingHorizontal: 12,
    borderBottomWidth: 1,
  },
  left: { flex: 1, gap: 1 },
  right: { alignItems: 'flex-end', gap: 2 },
  ticker: { fontSize: 13, fontFamily: 'Inter_700Bold' },
  company: { fontSize: 11, fontFamily: 'Inter_400Regular' },
  price: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  change: { fontSize: 11, fontFamily: 'Inter_500Medium' },
});

// ── Day selector ───────────────────────────────────────────────────────────────

function DayButton({
  date,
  active,
  onPress,
}: {
  date: string;
  active: boolean;
  onPress: () => void;
}) {
  const colors = useColors();
  const label = date.slice(5); // "MM-DD"
  return (
    <TouchableOpacity
      onPress={onPress}
      style={[
        dayStyles.btn,
        {
          backgroundColor: active ? colors.primary : colors.card,
          borderColor: active ? colors.primary : colors.border,
        },
      ]}
    >
      <Text
        style={[
          dayStyles.label,
          { color: active ? colors.primaryForeground : colors.mutedForeground },
        ]}
      >
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const dayStyles = StyleSheet.create({
  btn: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 4,
    borderWidth: 1,
  },
  label: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
});

// ── Main Screen ────────────────────────────────────────────────────────────────

export default function MomentumScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [selectedDay, setSelectedDay] = useState(0);

  const { data, isLoading, isError, refetch, isFetching } = useQuery({
    queryKey: ['momentum'],
    queryFn: fetchMomentum,
    staleTime: 5 * 60 * 1000,
  });

  const days = data?.filter((d) => !d.empty) ?? [];
  const day = days[selectedDay];
  const gainers = parsePlotlyStocks(day?.gainers_table);
  const losers = parsePlotlyStocks(day?.losers_table);
  const volume = parsePlotlyVolume(day?.volume_table);

  const topPad = Platform.OS === 'web' ? 67 : insets.top;

  // Build scroll sections
  interface Section {
    key: string;
    render: () => React.ReactElement;
  }

  const sections: Section[] = [
    // Header
    {
      key: 'header',
      render: () => (
        <View style={[styles.headerBar, { paddingTop: topPad + 8, backgroundColor: colors.background }]}>
          <View>
            <Text style={[styles.logoEn, { color: colors.primary }]}>rasad</Text>
            <Text style={[styles.logoAr, { color: colors.foreground }]}>رصد</Text>
          </View>
          <Text style={[styles.subtitle, { color: colors.mutedForeground }]}>
            محطة تداول السوق المالية السعودية
          </Text>
        </View>
      ),
    },
    // Day selector
    {
      key: 'days',
      render: () => (
        <View style={[styles.dayRow]}>
          {days.map((d, i) => (
            <DayButton
              key={d.date}
              date={d.date}
              active={i === selectedDay}
              onPress={() => setSelectedDay(i)}
            />
          ))}
        </View>
      ),
    },
    // KPIs
    ...(day && day.kpi
      ? [
          {
            key: 'kpi',
            render: () => (
              <View style={styles.kpiRow}>
                <KpiCard
                  label="رابحون"
                  value={String(day.kpi!.gainer_count)}
                  color={colors.green}
                />
                <KpiCard
                  label="خاسرون"
                  value={String(day.kpi!.loser_count)}
                  color={colors.red}
                />
                <KpiCard
                  label="حجم (م)"
                  value={day.kpi!.total_vol_m}
                  color={colors.blue}
                />
                <KpiCard
                  label="متوسط %"
                  value={day.kpi!.avg_pct}
                  color={
                    day.kpi!.avg_pct.startsWith('-') ? colors.red : colors.green
                  }
                />
              </View>
            ),
          },
        ]
      : []),
    // Gainers
    ...(gainers.length > 0
      ? [
          {
            key: 'gainers-header',
            render: () => (
              <SectionHeader title="أبرز الرابحين" color={colors.green} />
            ),
          },
          ...gainers.map((item, i) => ({
            key: `g-${i}`,
            render: () => <GainerRow item={item} />,
          })),
        ]
      : []),
    // Losers
    ...(losers.length > 0
      ? [
          {
            key: 'losers-header',
            render: () => (
              <SectionHeader title="أبرز الخاسرين" color={colors.red} />
            ),
          },
          ...losers.map((item, i) => ({
            key: `l-${i}`,
            render: () => <GainerRow item={item} />,
          })),
        ]
      : []),
    // Volume
    ...(volume.length > 0
      ? [
          {
            key: 'vol-header',
            render: () => (
              <SectionHeader title="أعلى حجم تداول" color={colors.blue} />
            ),
          },
          ...volume.map((item, i) => ({
            key: `v-${i}`,
            render: () => <VolumeRow item={item} />,
          })),
        ]
      : []),
    // Bottom spacer
    {
      key: 'spacer',
      render: () => (
        <View
          style={{
            height: Platform.OS === 'web' ? 34 : insets.bottom + 80,
          }}
        />
      ),
    },
  ];

  if (isLoading) {
    return (
      <View style={[styles.center, { backgroundColor: colors.background }]}>
        <ActivityIndicator color={colors.primary} size="large" />
        <Text style={[styles.loadingText, { color: colors.mutedForeground }]}>
          جارٍ تحميل بيانات السوق…
        </Text>
      </View>
    );
  }

  if (isError || days.length === 0) {
    return (
      <View style={[styles.center, { backgroundColor: colors.background }]}>
        <Text style={[styles.errorIcon, { color: colors.red }]}>✕</Text>
        <Text style={[styles.errorText, { color: colors.foreground }]}>
          تعذّر جلب بيانات السوق
        </Text>
        <TouchableOpacity
          onPress={() => refetch()}
          style={[styles.retryBtn, { borderColor: colors.border }]}
        >
          <Text style={[styles.retryText, { color: colors.primary }]}>إعادة المحاولة</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <FlatList
        data={sections}
        keyExtractor={(s) => s.key}
        renderItem={({ item: section }) => section.render()}
        showsVerticalScrollIndicator={false}
        scrollEnabled={!!sections.length}
        refreshControl={
          <RefreshControl
            refreshing={isFetching && !isLoading}
            onRefresh={() => refetch()}
            tintColor={colors.primary}
          />
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
  },
  headerBar: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingBottom: 12,
  },
  logoEn: {
    fontSize: 22,
    fontFamily: 'Inter_700Bold',
    fontStyle: 'italic',
    letterSpacing: 0.5,
  },
  logoAr: {
    fontSize: 14,
    fontFamily: 'Inter_600SemiBold',
    marginTop: -2,
  },
  subtitle: {
    fontSize: 10,
    fontFamily: 'Inter_400Regular',
    textAlign: 'right',
    maxWidth: 160,
  },
  dayRow: {
    flexDirection: 'row',
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 8,
    flexWrap: 'wrap',
  },
  kpiRow: {
    flexDirection: 'row',
    gap: 6,
    paddingHorizontal: 12,
    paddingBottom: 12,
  },
  loadingText: {
    fontSize: 13,
    fontFamily: 'Inter_400Regular',
    marginTop: 8,
  },
  errorIcon: { fontSize: 32, fontFamily: 'Inter_700Bold' },
  errorText: { fontSize: 15, fontFamily: 'Inter_500Medium' },
  retryBtn: {
    paddingHorizontal: 20,
    paddingVertical: 8,
    borderRadius: 6,
    borderWidth: 1,
    marginTop: 4,
  },
  retryText: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
});
