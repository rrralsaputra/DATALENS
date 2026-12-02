import { useState, useEffect } from 'react'
import DynamicChartsGrid from './DynamicChartsGrid.jsx'
import { fetchWithAuth } from '../lib/apiClient.js'

/**
 * AiStorytellerDashboard — Step 4: AI Data Storyteller & Deterministic Analytics (PRD F5, F6, F7, F8, F9, F11)
 */
export default function AiStorytellerDashboard({
  dataset,
  analysisData,
  onRefreshAnalysis,
  onViewTable,
  loading,
  setLoading,
}) {
  const [analysis, setAnalysis] = useState(analysisData)
  const [chatQuestion, setChatQuestion] = useState('')
  const [chatMessages, setChatMessages] = useState([
    {
      role: 'assistant',
      content:
        'Halo! Aku DataLens AI Storyteller. Seluruh angka di bawah ini telah dihitung secara presisi oleh engine backend. Ada pertanyaan seputar tren atau produk terlarismu?',
    },
  ])
  const [isAsking, setIsAsking] = useState(false)

  useEffect(() => {
    if (analysisData) {
      setAnalysis(analysisData)
    } else if (dataset?.id) {
      fetchAnalysis()
    }
  }, [analysisData, dataset?.id])

  useEffect(() => {
    if (dataset?.id) {
      fetchConversations()
    }
  }, [dataset?.id])

  const fetchConversations = async () => {
    if (!dataset?.id) return
    try {
      const res = await fetchWithAuth(`/api/v1/analysis/conversations/${dataset.id}`)
      if (res.ok) {
        const msgs = await res.json()
        if (msgs && msgs.length > 0) {
          setChatMessages(msgs)
        }
      }
    } catch (err) {
      console.warn('Gagal memuat riwayat percakapan:', err)
    }
  }

  const fetchAnalysis = async () => {
    if (!dataset?.id) return
    setLoading(true)
    try {
      const res = await fetchWithAuth(`/api/v1/analysis/latest/${dataset.id}`)
      if (!res.ok) throw new Error('Gagal memuat hasil analisis.')
      const data = await res.json()
      setAnalysis(data.analysis)
    } catch (err) {
      console.error('Error fetching analysis:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleAsk = async (e) => {
    e.preventDefault()
    if (!chatQuestion.trim() || isAsking) return

    const userQ = chatQuestion.trim()
    setChatQuestion('')
    setChatMessages((prev) => [...prev, { role: 'user', content: userQ }])
    setIsAsking(true)

    try {
      const res = await fetchWithAuth('/api/v1/analysis/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dataset_id: dataset.id,
          question: userQ,
        }),
      })

      if (res.ok) {
        const data = await res.json()
        setChatMessages((prev) => [
          ...prev,
          { role: 'assistant', content: data.answer },
        ])
      } else {
        const errData = await res.json().catch(() => ({}))
        setChatMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content:
              errData.detail ||
              'Wah, sepertinya ada sedikit gangguan saat menghubungi sistem. Coba ajukan pertanyaan kembali, ya.',
          },
        ])
      }
    } catch (err) {
      setChatMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content:
            'Koneksinya lagi ngambek. Santai, data kamu aman kok. Kita coba lagi, ya.',
        },
      ])
    } finally {
      setIsAsking(false)
    }
  }

  const metricsList =
    analysis?.key_metrics && analysis.key_metrics.length > 0
      ? analysis.key_metrics
      : analysis?.kpis || []

  const getPriorityBadge = (priority) => {
    const p = (priority || 'medium').toLowerCase()
    if (p === 'high') {
      return (
        <span className="text-[11px] px-2.5 py-0.5 rounded-full font-['JetBrains_Mono'] font-bold uppercase tracking-wider bg-rose-500/20 text-rose-300 border border-rose-400/40 shrink-0">
          HIGH
        </span>
      )
    }
    if (p === 'low') {
      return (
        <span className="text-[11px] px-2.5 py-0.5 rounded-full font-['JetBrains_Mono'] font-bold uppercase tracking-wider bg-emerald-500/20 text-emerald-300 border border-emerald-400/40 shrink-0">
          LOW
        </span>
      )
    }
    return (
      <span className="text-[11px] px-2.5 py-0.5 rounded-full font-['JetBrains_Mono'] font-bold uppercase tracking-wider bg-amber-500/20 text-amber-300 border border-amber-400/40 shrink-0">
        MEDIUM
      </span>
    )
  }

  return (
    <div className="space-y-8 max-w-7xl mx-auto py-6 font-['Inter']">
      {/* Header with Dataset info & Switchers */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-300 text-xs font-semibold mb-2.5">
            <span className="w-2 h-2 rounded-full bg-[#10B981] shadow-[0_0_8px_#10B981]"></span>
            <span>Status: Analisis Selesai (Ready)</span>
          </div>
          <h1 className="font-['Plus_Jakarta_Sans'] text-3xl sm:text-4xl font-bold text-white tracking-tight">
            Dashboard & AI Data Storyteller
          </h1>
          <p className="text-xs text-slate-300 mt-1.5">
            Dataset aktif: <strong className="text-white font-semibold">{dataset?.name || 'Dataset'}</strong>{' '}
            <span className="text-indigo-400/60">•</span>{' '}
            <span className="font-['JetBrains_Mono'] text-cyan-300">
              {dataset?.row_count?.toLocaleString('id-ID')} baris tervalidasi
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => window.print()}
            title="Ekspor laporan ringkasan visual ke format PDF"
            className="text-xs px-4 py-2.5 rounded-xl bg-[#181B3E] hover:bg-indigo-500/20 text-slate-200 hover:text-white border border-indigo-400/25 hover:border-cyan-400/50 transition-all inline-flex items-center gap-1.5 font-semibold print:hidden cursor-pointer"
          >
            <span>📄</span>
            <span>Ekspor PDF</span>
          </button>
          <button
            type="button"
            onClick={onViewTable}
            className="text-xs px-4 py-2.5 rounded-xl bg-[#181B3E] hover:bg-indigo-500/20 text-slate-200 hover:text-white border border-indigo-400/25 hover:border-indigo-400/60 transition-all inline-flex items-center gap-1.5 font-semibold print:hidden cursor-pointer"
          >
            <span>📝</span>
            <span>Buka Tabel Interaktif</span>
          </button>
          <button
            type="button"
            onClick={fetchAnalysis}
            disabled={loading}
            className="text-xs px-4 py-2.5 rounded-xl bg-[#7C3AED] hover:bg-[#6D28D9] text-white font-bold shadow-lg shadow-violet-600/30 transition-all inline-flex items-center gap-1.5 print:hidden cursor-pointer disabled:opacity-50"
          >
            <span>🔄</span>
            <span>{loading ? 'Menganalisis...' : 'Kalkulasi Ulang'}</span>
          </button>
        </div>
      </div>

      {/* AI Data Storyteller Banner & Executive Summary */}
      <div className="card-glass p-6 sm:p-8 relative bg-[#181B3E] border border-indigo-400/25 hover:border-indigo-400/50 hover:shadow-[0_0_28px_rgba(124,58,237,0.22)] rounded-2xl shadow-xl transition-all">
        <div className="flex flex-col sm:flex-row items-start gap-4 sm:gap-5">
          <div className="w-12 h-12 sm:w-14 sm:h-14 rounded-2xl bg-gradient-to-tr from-[#7C3AED] via-indigo-500 to-[#06B6D4] flex items-center justify-center font-bold text-2xl text-white shadow-lg shadow-violet-600/30 shrink-0">
            ✨
          </div>
          <div className="space-y-2.5 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold text-cyan-300 uppercase tracking-wider">
                Executive Summary & AI Storyteller
              </span>
              <span className="text-xs text-slate-400">• Google Gemini 2.5 Flash</span>
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-400/30">
                Angka Terverifikasi Backend
              </span>
            </div>

            <h2 className="font-['Plus_Jakarta_Sans'] text-xl sm:text-2xl font-bold tracking-tight text-white leading-snug">
              "{analysis?.headline || 'Penjualan tokomu menunjukkan performa yang menjanjikan.'}"
            </h2>

            <p className="text-sm text-slate-200 leading-relaxed max-w-4xl">
              {analysis?.executive_summary || analysis?.narrative || 'Sedang menyiapkan ringkasan eksekutif AI...'}
            </p>

            {analysis?.key_takeaways?.length > 0 && (
              <div className="pt-3 border-t border-indigo-400/20 flex flex-wrap gap-2 text-xs">
                {analysis.key_takeaways.map((item, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-[#0F1129]/80 border border-indigo-400/25 text-indigo-200"
                  >
                    <span className="text-[#10B981]">✓</span>
                    <span>{item}</span>
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Key Metrics Grid (Kartu Statistik) */}
      <div>
        <div className="flex items-center justify-between mb-3.5">
          <h3 className="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-white">
            Key Metrics Grid
          </h3>
          <span className="text-xs font-['JetBrains_Mono'] text-cyan-300/90">
            Perhitungan deterministik Pandas
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {metricsList.map((metric, idx) => (
            <div
              key={metric.id || idx}
              className="card-solid p-6 rounded-2xl bg-[#181B3E] border border-indigo-400/25 hover:border-indigo-400/55 hover:shadow-[0_0_24px_rgba(124,58,237,0.22)] transition-all flex flex-col justify-between"
            >
              <div>
                <span className="text-xs font-semibold text-indigo-300 uppercase tracking-wider block mb-1.5">
                  {metric.label}
                </span>
                <div className="font-['JetBrains_Mono'] text-2xl sm:text-3xl font-bold text-white mb-2 truncate tabular-nums">
                  {metric.value}
                </div>
              </div>
              <div>
                {metric.badge && (
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-['JetBrains_Mono'] text-emerald-400 font-semibold">
                      {metric.badge}
                    </span>
                  </div>
                )}
                {metric.description && (
                  <div className="text-[11px] text-slate-300 line-clamp-2">
                    {metric.description}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Dynamic AI Charts Section */}
      <DynamicChartsGrid
        chartSuggestions={analysis?.chart_suggestions}
        charts={analysis?.charts}
      />

      {/* Strategic Recommendations & Ask Your Data — 50:50 Balanced Bento Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
        {/* Left Col (50%): AI Strategic Recommendations */}
        <div className="card-glass bg-[#181B3E] border border-indigo-400/25 hover:border-indigo-400/50 hover:shadow-[0_0_26px_rgba(124,58,237,0.2)] rounded-2xl p-6 min-h-[480px] h-full flex flex-col justify-between transition-all">
          <div>
            <div className="flex items-start justify-between gap-3 border-b border-indigo-400/20 pb-4 mb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#7C3AED] to-[#06B6D4] flex items-center justify-center text-lg shadow-md shadow-violet-600/25 shrink-0">
                  🎯
                </div>
                <div>
                  <h3 className="font-['Plus_Jakarta_Sans'] text-lg font-bold tracking-tight text-white">
                    Rekomendasi Aksi Strategis
                  </h3>
                  <p className="text-xs text-slate-300 mt-0.5">
                    Prioritas aksi untuk akselerasi omzet bisnis
                  </p>
                </div>
              </div>
              <span className="text-[11px] font-['JetBrains_Mono'] px-2.5 py-1 rounded-full bg-indigo-500/15 border border-indigo-400/30 text-indigo-200 shrink-0">
                {analysis?.recommendations?.length || 0} Aksi
              </span>
            </div>

            <div className="space-y-3">
              {(analysis?.recommendations && analysis.recommendations.length > 0) ? (
                analysis.recommendations.map((rec, i) => {
                  const p = (rec.priority || 'medium').toLowerCase()
                  const icon = p === 'high' ? '⚡' : p === 'low' ? '📈' : '💡'
                  return (
                    <div
                      key={i}
                      className="p-4 rounded-xl bg-[#0F1129]/80 border border-indigo-400/20 hover:border-cyan-400/45 transition-all flex items-start gap-3.5"
                    >
                      <div
                        className={`w-9 h-9 rounded-xl flex items-center justify-center text-sm shrink-0 mt-0.5 ${
                          p === 'high'
                            ? 'bg-rose-500/20 text-rose-300 border border-rose-400/35'
                            : p === 'low'
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-400/35'
                            : 'bg-cyan-500/15 text-cyan-300 border border-cyan-400/35'
                        }`}
                      >
                        {icon}
                      </div>
                      <div className="space-y-1.5 flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <h4 className="font-['Plus_Jakarta_Sans'] text-sm font-bold text-white leading-snug">
                            {rec.action}
                          </h4>
                          {getPriorityBadge(rec.priority)}
                        </div>
                        <p className="text-xs text-slate-300 leading-relaxed">
                          <span className="text-cyan-300 font-semibold">Dampak Bisnis: </span>
                          {rec.reason}
                        </p>
                      </div>
                    </div>
                  )
                })
              ) : (
                <div className="p-8 rounded-xl bg-[#0F1129]/60 border border-indigo-400/15 text-center space-y-2 my-6">
                  <div className="text-2xl">🧭</div>
                  <p className="text-sm font-semibold text-white">Belum Ada Rekomendasi Tercatat</p>
                  <p className="text-xs text-slate-400">
                    Klik tombol Kalkulasi Ulang di kanan atas untuk menyusun rekomendasi aksi strategis dari data terbaru.
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Bottom Summary Strip so card feels balanced & intentional */}
          <div className="mt-4 pt-3.5 border-t border-indigo-400/20 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2 text-slate-300">
              <span className="w-2 h-2 rounded-full bg-[#10B981]"></span>
              <span>Disusun oleh AI Companion berdasarkan metrik aktual</span>
            </div>
            <span className="font-['JetBrains_Mono'] text-[11px] text-indigo-300">
              Fokus: Profit & Retensi
            </span>
          </div>
        </div>

        {/* Right Col (50%): Ask Your Data Chat Companion */}
        <div className="card-glass bg-[#181B3E] border border-indigo-400/25 hover:border-indigo-400/50 hover:shadow-[0_0_26px_rgba(6,182,212,0.18)] rounded-2xl p-6 min-h-[480px] h-full flex flex-col transition-all">
          <div className="flex items-start justify-between gap-3 border-b border-indigo-400/20 pb-4 mb-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#06B6D4] to-[#7C3AED] flex items-center justify-center text-lg shadow-md shadow-cyan-500/25 shrink-0">
                💬
              </div>
              <div>
                <h3 className="font-['Plus_Jakarta_Sans'] text-lg font-bold tracking-tight text-white">
                  Ask Your Data
                </h3>
                <p className="text-xs text-slate-300 mt-0.5">
                  Tanya performa bisnis tanpa perlu paham rumus statistik
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-300 shrink-0">
              <span className="w-1.5 h-1.5 rounded-full bg-[#10B981] animate-pulse" />
              AI Aktif
            </span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-3 pr-1 text-xs min-h-[220px]">
            {chatMessages.map((msg, idx) => (
              <div
                key={idx}
                className={`p-3.5 rounded-xl leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-[#7C3AED]/25 text-white border border-violet-400/40 ml-6'
                    : 'bg-[#0F1129]/85 text-slate-200 border border-indigo-400/20 mr-6'
                }`}
              >
                <div className="font-['JetBrains_Mono'] font-bold text-[10px] uppercase tracking-wider mb-1 flex items-center gap-1.5">
                  <span className={msg.role === 'user' ? 'text-violet-300' : 'text-cyan-300'}>
                    {msg.role === 'user' ? 'Kamu' : 'DataLens AI'}
                  </span>
                </div>
                <div className="text-xs sm:text-[13px] leading-relaxed">{msg.content}</div>
              </div>
            ))}
            {isAsking && (
              <div className="p-3.5 rounded-xl bg-[#0F1129]/85 text-cyan-300 text-xs animate-pulse border border-cyan-400/25 mr-6">
                DataLens AI sedang menganalisis data...
              </div>
            )}
          </div>

          {/* Prompt Suggestion Chips cleanly docked above input */}
          <div className="pt-3 mt-2 border-t border-indigo-400/15">
            <div className="text-[11px] font-medium text-slate-400 mb-2">
              Saran pertanyaan cepat:
            </div>
            <div className="flex flex-wrap gap-2">
              {[
                'Produk terlaris bulan ini?',
                'Kapan penjualan paling ramai?',
                'Total omzet minggu ini?',
              ].map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => setChatQuestion(q)}
                  className="text-xs px-3 py-1.5 rounded-full font-medium text-indigo-200 bg-indigo-500/15 border border-indigo-400/30 hover:border-cyan-400/60 hover:bg-indigo-500/25 hover:text-white transition-all cursor-pointer"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleAsk} className="mt-3 pt-3 border-t border-indigo-400/20 flex items-center gap-2.5">
            <input
              type="text"
              value={chatQuestion}
              onChange={(e) => setChatQuestion(e.target.value)}
              placeholder="Contoh: Menu apa yang margin keuntungannya paling tinggi?"
              className="flex-1 bg-[#0F1129] border border-indigo-400/30 focus:border-[#7C3AED] focus:ring-2 focus:ring-[#7C3AED]/25 text-white placeholder:text-slate-400 rounded-xl text-xs sm:text-sm py-3 px-4 outline-none transition-all"
            />
            <button
              type="submit"
              disabled={isAsking}
              className="px-6 py-3 rounded-xl bg-[#7C3AED] hover:bg-[#6D28D9] text-white font-['Plus_Jakarta_Sans'] font-bold text-xs sm:text-sm shadow-lg shadow-violet-600/30 transition-all shrink-0 cursor-pointer disabled:opacity-50"
            >
              {isAsking ? 'Mengirim...' : 'Kirim'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
