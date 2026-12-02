import { useMemo } from 'react'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts'

const CHART_COLORS = [
  '#7C3AED', // Electric Violet
  '#06B6D4', // Cyan Neon
  '#10B981', // Emerald
  '#A855F7', // Purple
  '#38BDF8', // Sky
  '#F59E0B', // Amber
  '#EC4899', // Pink
]

const AXIS_TICK_STYLE = {
  fill: '#CBD5E1',
  fontSize: 11,
  fontFamily: '"JetBrains Mono", monospace',
}

/**
 * Format angka atau rupiah untuk tampilan axis & tooltip yang rapi
 */
function formatValue(val) {
  if (typeof val !== 'number') return val
  if (Math.abs(val) >= 1_000_000_000) {
    return `Rp ${(val / 1_000_000_000).toFixed(1)}M`
  }
  if (Math.abs(val) >= 1_000_000) {
    return `Rp ${(val / 1_000_000).toFixed(1)}jt`
  }
  if (Math.abs(val) >= 1_000) {
    return `Rp ${(val / 1_000).toFixed(0)}rb`
  }
  return val.toLocaleString('id-ID')
}

/**
 * Normalisasi label kategori/produk agar selalu tampil (fallback 'Lainnya' bila kosong)
 */
function normalizeAxisLabel(rawVal) {
  if (rawVal === null || rawVal === undefined) return 'Lainnya'
  const str = String(rawVal).trim()
  if (!str || ['nan', 'none', 'null', 'undefined', '-'].includes(str.toLowerCase())) {
    return 'Lainnya'
  }
  return str
}

/**
 * Custom Tooltip dengan tampilan elevated dark glassmorphic kontras tinggi
 */
function CustomChartTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null
  const item = payload[0]
  const val = item.value
  const isPercent = item.dataKey === 'share_pct'
  const displayVal =
    typeof val === 'number'
      ? isPercent
        ? `${val}%`
        : `Rp ${val.toLocaleString('id-ID')}`
      : val

  return (
    <div className="bg-[#0F1129]/95 border border-indigo-400/40 px-4 py-3 rounded-xl shadow-[0_8px_30px_rgba(0,0,0,0.6)] backdrop-blur-xl text-xs space-y-1.5">
      <div className="font-['Plus_Jakarta_Sans'] font-bold text-white text-[13px]">
        {normalizeAxisLabel(label ?? item.name)}
      </div>
      <div className="flex items-center gap-2 text-slate-200 font-['JetBrains_Mono']">
        <span
          className="w-2.5 h-2.5 rounded-full shrink-0"
          style={{ backgroundColor: item.color || '#06B6D4' }}
        />
        <span className="text-indigo-300">{isPercent ? 'Porsi' : 'Nilai'}:</span>
        <strong className="text-white font-semibold">{displayVal}</strong>
      </div>
    </div>
  )
}

/**
 * DynamicChartsGrid — Rendisi komponen grafik (BarChart / LineChart / PieChart)
 * secara dinamis membaca array chart_suggestions dari AI.
 */
export default function DynamicChartsGrid({ chartSuggestions = [], charts = [] }) {
  // Susun daftar render items berdasarkan chart_suggestions AI
  const displayCharts = useMemo(() => {
    const buildChartItem = ({ id, title, subtitle, chartType, rawData, suggestedX, suggestedY, fallbackX, fallbackY, isAiSuggested }) => {
      const sampleRow = rawData && rawData.length > 0 ? rawData[0] : {}

      // Pastikan key sumbu X benar-benar ada di data; bila saran AI berbeda key, fallback ke key data aktual
      const xCandidates = [suggestedX, fallbackX, chartType === 'line' ? 'period' : 'name', 'name', 'category', 'product', 'period']
      const resolvedX = xCandidates.find((k) => k && Object.prototype.hasOwnProperty.call(sampleRow, k)) || fallbackX || (chartType === 'line' ? 'period' : 'name')

      const yCandidates = [suggestedY, fallbackY, 'revenue', 'share_pct', 'units', 'value']
      const resolvedY = yCandidates.find((k) => k && Object.prototype.hasOwnProperty.call(sampleRow, k)) || fallbackY || 'revenue'

      // Normalisasi setiap baris agar nilai sumbu X tidak pernah kosong
      const normalizedData = (rawData || []).map((row) => {
        const rawLabel = row?.[resolvedX] ?? row?.name ?? row?.category ?? row?.product ?? row?.period
        return {
          ...row,
          [resolvedX]: normalizeAxisLabel(rawLabel),
        }
      })

      return {
        id,
        title,
        subtitle,
        chartType,
        xAxis: resolvedX,
        yAxis: resolvedY,
        data: normalizedData,
        isAiSuggested,
      }
    }

    // 1. Jika ada suggestions dari AI, pasangkan dengan data dari charts
    if (chartSuggestions && chartSuggestions.length > 0) {
      return chartSuggestions.map((suggestion, idx) => {
        let matched = charts.find(
          (c) =>
            c.chart_type?.toLowerCase() === suggestion.chart_type?.toLowerCase()
        )

        if (!matched && charts[idx]) {
          matched = charts[idx]
        }

        const cType = (suggestion.chart_type || matched?.chart_type || 'bar').toLowerCase()
        const xFallback = matched?.x_axis || (cType === 'line' ? 'period' : 'name')
        const yFallback = matched?.y_axis || 'revenue'

        return buildChartItem({
          id: `suggestion-${idx}`,
          title: suggestion.title || matched?.title || `Grafik ${idx + 1}`,
          subtitle:
            matched?.subtitle ||
            `Visualisasi sumbu ${xFallback} vs ${yFallback} (Rekomendasi AI)`,
          chartType: cType,
          rawData: matched?.data || [],
          suggestedX: suggestion.x_axis,
          suggestedY: suggestion.y_axis,
          fallbackX: xFallback,
          fallbackY: yFallback,
          isAiSuggested: true,
        })
      })
    }

    // 2. Fallback: jika suggestions kosong, langsung rendisi seluruh array charts dari backend
    if (charts && charts.length > 0) {
      return charts.map((c, idx) => {
        const cType = (c.chart_type || 'bar').toLowerCase()
        return buildChartItem({
          id: `chart-${idx}`,
          title: c.title || `Visualisasi ${idx + 1}`,
          subtitle: c.subtitle || 'Dihitung secara deterministik oleh backend',
          chartType: cType,
          rawData: c.data || [],
          suggestedX: c.x_axis,
          suggestedY: c.y_axis,
          fallbackX: cType === 'line' ? 'period' : 'name',
          fallbackY: 'revenue',
          isAiSuggested: false,
        })
      })
    }

    return []
  }, [chartSuggestions, charts])

  if (displayCharts.length === 0) {
    return (
      <div className="card-solid bg-[#181B3E] p-8 rounded-2xl border border-indigo-400/25 text-center space-y-2">
        <div className="text-3xl">📊</div>
        <h4 className="font-['Plus_Jakarta_Sans'] text-sm font-bold text-white">
          Belum Ada Visualisasi Grafik
        </h4>
        <p className="text-xs text-slate-300">
          Unggah dataset transaksi untuk menghasilkan grafik dinamis dari rekomendasi AI.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h3 className="font-['Plus_Jakarta_Sans'] text-xl sm:text-2xl font-bold tracking-tight text-white">
            Dynamic AI Charts & Visual Analytics
          </h3>
          <p className="text-xs text-slate-300 mt-0.5">
            Grafik dirender dinamis berdasarkan rekomendasi struktur data AI (
            <code className="font-['JetBrains_Mono'] text-cyan-300">chart_suggestions</code>)
          </p>
        </div>
        <span className="font-['JetBrains_Mono'] text-[11px] font-semibold px-3 py-1 rounded-full bg-indigo-500/15 border border-indigo-400/30 text-cyan-300 hidden sm:inline-flex">
          {displayCharts.length} Visualisasi Dinamis
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {displayCharts.map((item, index) => {
          const chartData = item.data || []

          return (
            <div
              key={item.id || index}
              className="card-solid bg-[#181B3E] p-6 rounded-2xl border border-indigo-400/25 hover:border-indigo-400/50 hover:shadow-[0_0_26px_rgba(6,182,212,0.18)] transition-all flex flex-col justify-between"
            >
              {/* Header Box */}
              <div className="flex items-start justify-between gap-3 mb-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-['Plus_Jakarta_Sans'] text-lg font-bold tracking-tight text-white">
                      {item.title}
                    </h4>
                  </div>
                  <p className="text-xs text-slate-300">{item.subtitle}</p>
                </div>

                <div className="flex flex-col items-end gap-1 shrink-0">
                  <span className="text-[10px] uppercase font-['JetBrains_Mono'] font-bold px-2.5 py-1 rounded-lg bg-indigo-500/15 text-cyan-300 border border-indigo-400/30">
                    {item.chartType === 'line'
                      ? '📈 Line Chart'
                      : item.chartType === 'pie'
                      ? '🥧 Pie Chart'
                      : '📊 Bar Chart'}
                  </span>
                  {item.isAiSuggested && (
                    <span className="text-[10px] font-semibold text-emerald-300">
                      ✨ AI Suggested
                    </span>
                  )}
                </div>
              </div>

              {/* Chart Canvas */}
              <div className="h-64 sm:h-72 w-full pt-2">
                {chartData.length > 0 ? (
                  item.chartType === 'line' ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={chartData}
                        margin={{ top: 10, right: 16, left: -10, bottom: 5 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke="rgba(129, 140, 248, 0.22)"
                          vertical={false}
                        />
                        <XAxis
                          dataKey={item.xAxis}
                          stroke="#94A3B8"
                          tick={AXIS_TICK_STYLE}
                          tickLine={false}
                          axisLine={{ stroke: 'rgba(129, 140, 248, 0.25)' }}
                          tickFormatter={normalizeAxisLabel}
                        />
                        <YAxis
                          stroke="#94A3B8"
                          tick={AXIS_TICK_STYLE}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={formatValue}
                        />
                        <Tooltip content={<CustomChartTooltip />} />
                        <Line
                          type="monotone"
                          dataKey={item.yAxis}
                          stroke="#06B6D4"
                          strokeWidth={3}
                          dot={{ r: 4, fill: '#7C3AED', stroke: '#06B6D4', strokeWidth: 2 }}
                          activeDot={{ r: 7, fill: '#10B981', stroke: '#ffffff', strokeWidth: 2 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : item.chartType === 'pie' ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Tooltip content={<CustomChartTooltip />} />
                        <Pie
                          data={chartData}
                          dataKey={item.yAxis}
                          nameKey={item.xAxis}
                          cx="50%"
                          cy="50%"
                          outerRadius={85}
                          innerRadius={38}
                          paddingAngle={3}
                          label={({ name, percent }) =>
                            `${normalizeAxisLabel(name)} (${(percent * 100).toFixed(0)}%)`
                          }
                          labelLine={{ stroke: 'rgba(148, 163, 184, 0.6)' }}
                        >
                          {chartData.map((_, i) => (
                            <Cell
                              key={`cell-pie-${i}`}
                              fill={CHART_COLORS[i % CHART_COLORS.length]}
                            />
                          ))}
                        </Pie>
                      </PieChart>
                    </ResponsiveContainer>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={chartData}
                        margin={{ top: 10, right: 16, left: -10, bottom: 10 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke="rgba(129, 140, 248, 0.22)"
                          vertical={false}
                        />
                        <XAxis
                          dataKey={item.xAxis}
                          stroke="#94A3B8"
                          interval={chartData.length <= 8 ? 0 : 'preserveEnd'}
                          tick={{ ...AXIS_TICK_STYLE, fontSize: 10 }}
                          tickLine={false}
                          axisLine={{ stroke: 'rgba(129, 140, 248, 0.25)' }}
                          tickFormatter={(val) => {
                            const label = normalizeAxisLabel(val)
                            return label.length > 16 ? `${label.slice(0, 15)}…` : label
                          }}
                        />
                        <YAxis
                          stroke="#94A3B8"
                          tick={AXIS_TICK_STYLE}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={formatValue}
                        />
                        <Tooltip
                          cursor={{ fill: 'rgba(124, 58, 237, 0.12)' }}
                          content={<CustomChartTooltip />}
                        />
                        <Bar dataKey={item.yAxis} radius={[8, 8, 0, 0]} maxBarSize={54}>
                          {chartData.map((_, i) => (
                            <Cell
                              key={`cell-bar-${i}`}
                              fill={CHART_COLORS[i % CHART_COLORS.length]}
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  )
                ) : (
                  <div className="h-full flex items-center justify-center text-xs text-slate-400">
                    Data untuk grafik ini belum tersedia.
                  </div>
                )}
              </div>

              {/* Footer info: X & Y Axis */}
              <div className="mt-3 pt-3 border-t border-indigo-400/20 flex items-center justify-between text-[11px] text-slate-400">
                <span>
                  Sumbu X: <strong className="text-white font-['JetBrains_Mono']">{item.xAxis}</strong>
                </span>
                <span>
                  Metrik Y: <strong className="text-cyan-300 font-['JetBrains_Mono']">{item.yAxis}</strong>
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
