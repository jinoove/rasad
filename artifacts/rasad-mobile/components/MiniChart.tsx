import React, { useMemo } from 'react';
import { View, Text, StyleSheet, useWindowDimensions } from 'react-native';
import Svg, { Path, Rect } from 'react-native-svg';
import { useColors } from '@/hooks/useColors';
import { extractChartSeries } from '@/lib/api';

interface Props {
  plotlyJson: unknown;
}

export function MiniChart({ plotlyJson }: Props) {
  const c                   = useColors();
  const { width: winWidth } = useWindowDimensions();

  const { dates, prices, avgPrices, volumes } = useMemo(
    () => extractChartSeries(plotlyJson),
    [plotlyJson],
  );

  if (!prices.length) return null;

  // Dimensions
  const PADDING_H  = 16 + 12;     // screen margin + card padding (each side)
  const chartW     = winWidth - PADDING_H * 2;
  const PRICE_H    = 150;
  const VOL_H      = 36;
  const GAP        = 6;
  const TOTAL_H    = PRICE_H + GAP + VOL_H;

  const pL = 4, pR = 4, pT = 6, pB = 4;
  const plotW = chartW - pL - pR;
  const plotH = PRICE_H - pT - pB;

  const n    = prices.length;
  const minP = Math.min(...prices);
  const maxP = Math.max(...prices);
  const rngP = maxP - minP || 1;
  const maxV = Math.max(...volumes) || 1;

  const toX = (i: number): number =>
    n <= 1 ? pL + plotW / 2 : pL + (i / (n - 1)) * plotW;
  const toY = (p: number): number =>
    pT + (1 - (p - minP) / rngP) * plotH;

  const makePath = (vals: number[]): string =>
    vals.map((v, i) => `${i === 0 ? 'M' : 'L'} ${toX(i).toFixed(1)} ${toY(v).toFixed(1)}`).join(' ');

  const pricePath = makePath(prices);
  const avgPath   = avgPrices.length === n ? makePath(avgPrices) : '';

  const isUp      = prices[prices.length - 1] >= prices[0];
  const lineColor = isUp ? c.green : c.destructive;

  const barW  = n > 0 ? Math.max((plotW / n) - 1, 1) : 0;
  const volY0 = PRICE_H + GAP;

  // Label indices: up to 5 evenly spaced
  const labelCount   = Math.min(n, 5);
  const labelIndices =
    labelCount <= 1
      ? [0]
      : Array.from({ length: labelCount }, (_, i) =>
          Math.round((i / (labelCount - 1)) * (n - 1)),
        );

  return (
    <View>
      <Text style={[styles.title, { color: c.mutedForeground }]}>السعر والحجم</Text>

      <Svg width={chartW} height={TOTAL_H}>
        {/* Volume bars */}
        {volumes.map((v, i) => {
          const bh = (v / maxV) * VOL_H;
          const bx = pL + i * (plotW / n);
          return (
            <Rect
              key={`v${i}`}
              x={bx}
              y={volY0 + (VOL_H - bh)}
              width={barW}
              height={bh}
              fill={c.volBlue}
              opacity={0.85}
            />
          );
        })}

        {/* Average price — dashed muted line */}
        {avgPath ? (
          <Path
            d={avgPath}
            fill="none"
            stroke={c.mutedForeground}
            strokeWidth={1}
            strokeDasharray="3 3"
            opacity={0.6}
          />
        ) : null}

        {/* Price line */}
        <Path
          d={pricePath}
          fill="none"
          stroke={lineColor}
          strokeWidth={1.8}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </Svg>

      {/* Date labels */}
      <View style={[styles.labelsRow, { width: chartW }]}>
        {labelIndices.map((idx) => (
          <Text key={idx} style={[styles.dateLabel, { color: c.mutedForeground }]}>
            {dates[idx]?.slice(5) ?? ''}
          </Text>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  title: {
    fontSize:    11,
    fontFamily:  'Inter_400Regular',
    textAlign:   'right',
    marginBottom: 6,
  },
  labelsRow: {
    flexDirection:    'row',
    justifyContent:   'space-between',
    marginTop:        4,
  },
  dateLabel: {
    fontSize:   9,
    fontFamily: 'Inter_400Regular',
  },
});
