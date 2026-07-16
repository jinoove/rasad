import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useColors } from '@/hooks/useColors';
import type { TableRow } from '@/lib/api';

interface Props {
  row:       TableRow;
  index:     number;
  tableType: 'gainers' | 'volume' | 'momentum';
}

export function StockRow({ row, index, tableType }: Props) {
  const c = useColors();

  const isPositiveChange = !String(row.col4).startsWith('-');

  const valueColor =
    tableType === 'gainers'  ? (isPositiveChange ? c.green : c.destructive) :
    tableType === 'volume'   ? c.blue :
    /* momentum */              c.primary;

  return (
    <View style={[styles.row, { borderBottomColor: c.border }]}>
      <Text style={[styles.rank, { color: c.mutedForeground }]}>{index + 1}</Text>
      <View style={styles.nameCol}>
        <Text style={[styles.company, { color: c.foreground }]} numberOfLines={1}>
          {row.company}
        </Text>
        <Text style={[styles.symbol, { color: c.mutedForeground }]}>
          {row.symbol.replace('.SR', '')}
        </Text>
      </View>
      <View style={styles.valueCol}>
        <Text style={[styles.mainValue, { color: valueColor }]}>{row.col4}</Text>
        {row.col5 && (
          <Text style={[styles.subValue, { color: c.mutedForeground }]}>{row.col5}</Text>
        )}
      </View>
      <Text style={[styles.price, { color: c.mutedForeground }]}>{row.price}</Text>
    </View>
  );
}

// ─── Separator used by FlatList ───────────────────────────────────────────────
export function RowSeparator() {
  return null; // border handled by row style
}

const styles = StyleSheet.create({
  row: {
    flexDirection:  'row',
    alignItems:     'center',
    paddingHorizontal: 14,
    paddingVertical:   12,
    borderBottomWidth: StyleSheet.hairlineWidth,
    gap: 8,
  },
  rank: {
    width:      22,
    textAlign:  'center',
    fontSize:   12,
    fontFamily: 'Inter_400Regular',
  },
  nameCol: {
    flex:    1,
    alignItems: 'flex-end',
    gap:     2,
  },
  company: {
    fontSize:   14,
    fontFamily: 'Inter_500Medium',
    textAlign:  'right',
  },
  symbol: {
    fontSize:   11,
    fontFamily: 'Inter_400Regular',
    textAlign:  'right',
  },
  valueCol: {
    width:      80,
    alignItems: 'flex-end',
  },
  mainValue: {
    fontSize:   14,
    fontFamily: 'Inter_700Bold',
    textAlign:  'right',
  },
  subValue: {
    fontSize:   11,
    fontFamily: 'Inter_400Regular',
    textAlign:  'right',
    marginTop:  2,
  },
  price: {
    width:      60,
    textAlign:  'right',
    fontSize:   12,
    fontFamily: 'Inter_400Regular',
  },
});
