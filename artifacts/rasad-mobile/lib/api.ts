/**
 * API client for rasad | رصد mobile app.
 * Calls the FastAPI backend (artifacts/tadawul-dashboard/main.py).
 */

const getBaseUrl = (): string => {
  const domain = process.env.EXPO_PUBLIC_DOMAIN;
  return domain ? `https://${domain}` : '';
};

// ─── Types ────────────────────────────────────────────────────────────────────

export interface TableRow {
  symbol:  string;
  company: string;
  price:   string;
  col4:    string;   // التغير% for gainers/momentum, الحجم for volume
  col5?:   string;   // الحجم for momentum
  col6?:   string;   // مؤشر الزخم
}

export interface DayData {
  date:          string;
  gainer_count:  number;
  loser_count:   number;
  total_vol_m:   number;
  hero_name:     string;
  avg_pct:       number;
  gainers_table:  string;   // Plotly table JSON string
  volume_table:   string;
  momentum_table: string;
}

export interface MomentumData {
  days:   DayData[];
  error?: string;
}

export interface KPIData {
  price_change_val: string;
  price_change_pct: string;
  total_volume:     string;
  avg_deal_size:    string;
  liquidity_m:      string;
  avg_price:        string;
  change_color:     string;
  trading_days:     number;
}

export interface SpecItem {
  label: string;
  value: string;
}

export interface TechnicalData {
  company:      string;
  ticker_clean: string;
  kpi:          KPIData;
  specs:        SpecItem[];
  chart:        unknown;
  error?:       string;
}

// ─── Fetch helpers ─────────────────────────────────────────────────────────────

export async function fetchMomentum(
  start: string,
  end:   string,
): Promise<MomentumData> {
  const res  = await fetch(`${getBaseUrl()}/api/momentum?start=${start}&end=${end}`);
  if (!res.ok) throw new Error(`خطأ في الاتصال (${res.status})`);
  const json = await res.json() as MomentumData;
  if (json.error) throw new Error(json.error);
  return json;
}

export async function fetchTechnical(
  ticker: string,
  period: number,
): Promise<TechnicalData> {
  const res  = await fetch(`${getBaseUrl()}/api/technical?ticker=${ticker}&period=${period}`);
  if (!res.ok) throw new Error(`خطأ في الاتصال (${res.status})`);
  const json = await res.json() as TechnicalData;
  if (json.error) throw new Error(json.error);
  return json;
}

// ─── Plotly parsers ────────────────────────────────────────────────────────────

/**
 * Parse a Plotly table JSON string into an array of rows.
 * Plotly cells.values is column-major: values[colIndex][rowIndex]
 */
export function parsePlotlyTable(jsonStr: string): TableRow[] {
  try {
    const json  = JSON.parse(jsonStr) as { data?: Array<{ cells?: { values?: unknown[][] } }> };
    const trace = json?.data?.[0];
    if (!trace) return [];
    const cols = (trace.cells?.values ?? []) as unknown[][];
    if (!cols.length) return [];
    const numRows = (cols[0]?.length as number) ?? 0;
    const rows: TableRow[] = [];
    for (let r = 0; r < numRows; r++) {
      rows.push({
        symbol:  String(cols[0]?.[r] ?? ''),
        company: String(cols[1]?.[r] ?? ''),
        price:   String(cols[2]?.[r] ?? ''),
        col4:    String(cols[3]?.[r] ?? ''),
        col5:    cols[4] != null ? String(cols[4]?.[r] ?? '') : undefined,
        col6:    cols[5] != null ? String(cols[5]?.[r] ?? '') : undefined,
      });
    }
    return rows;
  } catch {
    return [];
  }
}

/**
 * Extract x/y series from a Plotly figure JSON (fig.to_json()).
 * Chart layout: data[0] = price scatter, data[1] = avg scatter, data[2] = volume bar.
 */
export function extractChartSeries(plotlyJson: unknown): {
  dates:     string[];
  prices:    number[];
  avgPrices: number[];
  volumes:   number[];
} {
  try {
    const fig  = plotlyJson as { data?: Array<{ x?: unknown[]; y?: unknown[]; type?: string; mode?: string }> };
    const data = fig?.data ?? [];
    const scatter  = data[0];
    const avgLine  = data[1];
    const bar      = data[2];
    return {
      dates:     ((scatter?.x ?? []) as unknown[]).map(String),
      prices:    ((scatter?.y ?? []) as unknown[]).map(Number),
      avgPrices: ((avgLine?.y  ?? []) as unknown[]).map(Number),
      volumes:   ((bar?.y      ?? []) as unknown[]).map(Number),
    };
  } catch {
    return { dates: [], prices: [], avgPrices: [], volumes: [] };
  }
}

// ─── Ticker list ───────────────────────────────────────────────────────────────

export const TICKERS: { symbol: string; name: string }[] = [
  { symbol: '2222.SR', name: 'أرامكو السعودية'            },
  { symbol: '1120.SR', name: 'مصرف الراجحي'               },
  { symbol: '7010.SR', name: 'STC'                         },
  { symbol: '1150.SR', name: 'مصرف الإنماء'               },
  { symbol: '1180.SR', name: 'البنك الأهلي'               },
  { symbol: '2010.SR', name: 'سابك'                        },
  { symbol: '1211.SR', name: 'معادن'                       },
  { symbol: '1010.SR', name: 'بنك الرياض'                 },
  { symbol: '4190.SR', name: 'جرير'                        },
  { symbol: '7020.SR', name: 'موبايلي'                     },
  { symbol: '1155.SR', name: 'البنك السعودي للاستثمار'    },
  { symbol: '1060.SR', name: 'بنك الجزيرة'                },
  { symbol: '4030.SR', name: 'البحري'                      },
  { symbol: '1182.SR', name: 'البنك التجاري الدولي'       },
  { symbol: '2310.SR', name: 'صناعات كيماوية'             },
  { symbol: '2120.SR', name: 'المتقدمة'                   },
  { symbol: '2050.SR', name: 'سافكو'                       },
  { symbol: '2280.SR', name: 'بترابيا'                    },
  { symbol: '1810.SR', name: 'المجموعة السعودية'          },
  { symbol: '4003.SR', name: 'ثوب'                         },
  { symbol: '4013.SR', name: 'أمريكانا'                   },
  { symbol: '2290.SR', name: 'يونسيكو'                    },
  { symbol: '4070.SR', name: 'دله'                         },
  { symbol: '1301.SR', name: 'اليمامة للحديد'             },
  { symbol: '1080.SR', name: 'العربي الوطني'              },
  { symbol: '1020.SR', name: 'بنك البلاد'                 },
  { symbol: '1030.SR', name: 'بنك ساب'                    },
  { symbol: '1201.SR', name: 'تكامل'                       },
  { symbol: '2020.SR', name: 'سابك للبتروكيماويات'        },
  { symbol: '2330.SR', name: 'أدفانسد'                    },
  { symbol: '2350.SR', name: 'سيمبكو'                     },
  { symbol: '2381.SR', name: 'بترو رابغ'                  },
  { symbol: '3001.SR', name: 'الحليج'                      },
  { symbol: '3020.SR', name: 'سمنت أرابيا'               },
  { symbol: '3030.SR', name: 'سمنت يمامة'                },
  { symbol: '4001.SR', name: 'ثمار'                        },
  { symbol: '4002.SR', name: 'أنابيب'                     },
  { symbol: '4160.SR', name: 'تبوك الزراعية'             },
  { symbol: '4250.SR', name: 'جازان'                       },
  { symbol: '6001.SR', name: 'بتروكيم'                    },
  { symbol: '7030.SR', name: 'زين السعودية'               },
  { symbol: '7040.SR', name: 'فيفا'                        },
  { symbol: '8010.SR', name: 'الأكاديمية'                 },
  { symbol: '8110.SR', name: 'المجموعة المتحدة'           },
  { symbol: '8120.SR', name: 'ميدغلف'                     },
  { symbol: '8210.SR', name: 'الشركة السعودية للتأمين'   },
  { symbol: '8310.SR', name: 'الراجحي للتكافل'            },
  { symbol: '2080.SR', name: 'الإتحاد'                    },
  { symbol: '4040.SR', name: 'أسواق العثيم'              },
  { symbol: '4260.SR', name: 'تركي'                        },
];
