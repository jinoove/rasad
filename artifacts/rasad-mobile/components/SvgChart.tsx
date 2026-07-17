import React, { useState } from 'react';
import { View, StyleSheet } from 'react-native';
import Svg, {
  Line,
  Rect,
  Polyline,
  Text as SvgText,
  G,
  Circle,
} from 'react-native-svg';
import { useColors } from '@/hooks/useColors';

export interface ChartDataPoint {
  date: string;   // "YYYY-MM-DD"
  price: number;
  volume: number;
}

interface Props {
  data: ChartDataPoint[];
  avgPrice?: number;
  height?: number;
}

const PAD = { top: 20, right: 56, bottom: 36, left: 8 };

export default function SvgChart({ data, avgPrice, height = 220 }: Props) {
  const colors = useColors();
  const [chartWidth, setChartWidth] = useState(320);

  if (!data || data.length < 2) return null;

  const innerW = chartWidth - PAD.left - PAD.right;
  const innerH = height - PAD.top - PAD.bottom;

  // Price scale (primary Y — top)
  const prices = data.map((d) => d.price);
  const minP = Math.min(...prices);
  const maxP = Math.max(...prices);
  const priceRange = maxP - minP || 1;
  const px = (i: number) => PAD.left + (i / (data.length - 1)) * innerW;
  const py = (p: number) =>
    PAD.top + ((maxP - p) / priceRange) * innerH;

  // Volume scale — bars fill bottom 38% of inner area
  const volumes = data.map((d) => d.volume);
  const maxV = Math.max(...volumes) || 1;
  const volAreaH = innerH * 0.38;
  const barW = Math.max(2, innerW / data.length - 2);
  const vy = (v: number) => height - PAD.bottom - (v / maxV) * volAreaH;
  const vbarH = (v: number) => (v / maxV) * volAreaH;

  // Price line points
  const pricePoints = data
    .map((d, i) => `${px(i).toFixed(1)},${py(d.price).toFixed(1)}`)
    .join(' ');

  // Avg line Y
  const avgY = avgPrice != null ? py(avgPrice) : null;

  // X-axis label frequency
  const labelEvery = Math.max(1, Math.ceil(data.length / 5));

  // Format date label
  const fmtDate = (s: string) => {
    const parts = s.split('-');
    return parts.length === 3 ? `${parts[2]}/${parts[1]}` : s;
  };

  // Y-axis price labels (4 ticks)
  const yTicks = [0, 0.33, 0.66, 1].map((t) => ({
    value: minP + t * priceRange,
    y: PAD.top + (1 - t) * innerH,
  }));

  return (
    <View
      style={[styles.container, { height }]}
      onLayout={(e) => setChartWidth(e.nativeEvent.layout.width)}
    >
      <Svg width={chartWidth} height={height}>
        {/* Background grid lines */}
        {yTicks.map((tick, i) => (
          <Line
            key={`grid-${i}`}
            x1={PAD.left}
            y1={tick.y}
            x2={chartWidth - PAD.right}
            y2={tick.y}
            stroke={colors.border}
            strokeWidth={0.5}
            opacity={0.6}
          />
        ))}

        {/* Volume bars */}
        <G>
          {data.map((d, i) => (
            <Rect
              key={`vol-${i}`}
              x={px(i) - barW / 2}
              y={vy(d.volume)}
              width={barW}
              height={vbarH(d.volume)}
              fill={colors.volBlue}
              opacity={0.75}
            />
          ))}
        </G>

        {/* Avg price dashed line */}
        {avgY != null && (
          <Line
            x1={PAD.left}
            y1={avgY}
            x2={chartWidth - PAD.right}
            y2={avgY}
            stroke={colors.mutedForeground}
            strokeWidth={1}
            strokeDasharray="4,4"
          />
        )}

        {/* Price line */}
        <Polyline
          points={pricePoints}
          fill="none"
          stroke={colors.gold}
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {/* Last price dot */}
        <Circle
          cx={px(data.length - 1)}
          cy={py(data[data.length - 1].price)}
          r={3}
          fill={colors.gold}
        />

        {/* X-axis date labels */}
        {data.map((d, i) => {
          if (i % labelEvery !== 0 && i !== data.length - 1) return null;
          return (
            <SvgText
              key={`xlabel-${i}`}
              x={px(i)}
              y={height - 4}
              textAnchor="middle"
              fontSize={9}
              fill={colors.mutedForeground}
            >
              {fmtDate(d.date)}
            </SvgText>
          );
        })}

        {/* Y-axis price labels (right side) */}
        {yTicks.map((tick, i) => (
          <SvgText
            key={`ylabel-${i}`}
            x={chartWidth - PAD.right + 4}
            y={tick.y + 4}
            fontSize={9}
            fill={colors.mutedForeground}
          >
            {tick.value.toFixed(1)}
          </SvgText>
        ))}
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    width: '100%',
  },
});
