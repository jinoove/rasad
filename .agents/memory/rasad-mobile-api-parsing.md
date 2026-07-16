---
name: rasad mobile API parsing
description: How the Expo mobile app consumes the FastAPI backend's Plotly JSON responses — column-major table parsing and chart series extraction.
---

# rasad Mobile — API Parsing Notes

## Plotly Table JSON (column-major)
The `/api/momentum` endpoint returns Plotly table JSON strings inside each day object (`gainers_table`, `volume_table`, `momentum_table`). The cell data is **column-major**:
- `data[0].cells.values[colIndex][rowIndex]`
- Columns for gainers/volume tables: [الرمز, الشركة, الإغلاق, col4]
- Columns for momentum table: [الرمز, الشركة, الإغلاق, التغير%, الحجم, مؤشر الزخم]
- Parser in `artifacts/rasad-mobile/lib/api.ts` → `parsePlotlyTable(jsonStr)`

## Plotly Chart JSON (fig.to_json())
The `/api/technical` endpoint returns `chart: fig.to_json()` with:
- `data[0]`: Scatter — price line (x: dates, y: close prices, color: GOLD)
- `data[1]`: Scatter — avg price line (dashed, color: MUTED)
- `data[2]`: Bar — volume bars (color: VOL_BLUE)
- Parser in `artifacts/rasad-mobile/lib/api.ts` → `extractChartSeries(plotlyJson)`

## API Base URL
`EXPO_PUBLIC_DOMAIN=$REPLIT_DEV_DOMAIN` is injected by the managed workflow.  
`getBaseUrl()` = `https://${process.env.EXPO_PUBLIC_DOMAIN}` → routes to FastAPI at `/`.

## Why: The FastAPI server was built for the web (Plotly.js); mobile reuses the same endpoints rather than adding mobile-specific ones. This works but Task #9 tracks replacing it with a lightweight mobile endpoint.
