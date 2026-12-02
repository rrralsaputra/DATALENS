import { useState } from 'react'
import { fetchWithAuth } from '../lib/apiClient.js'

/**
 * HumanInTheLoopReview — Step 2: Human-in-the-Loop Anomaly Review & Confirmation (PRD F3)
 * Prinsip: "AI boleh menyarankan. User yang memutuskan."
 */
export default function HumanInTheLoopReview({
  dataset,
  anomalies,
  onConfirmed,
  onViewTable,
  loading,
  setLoading,
}) {
  const issues = anomalies?.issues || []
  const hasIssues = issues.length > 0

  // State resolusi default dari suggested_action tiap issue
  const [selectedResolutions, setSelectedResolutions] = useState(() => {
    const initial = {}
    issues.forEach((iss) => {
      initial[iss.id] = iss.suggested_action || 'keep'
    })
    return initial
  })

  const [confirmError, setConfirmError] = useState(null)

  const handleOptionChange = (issueId, action) => {
    setSelectedResolutions((prev) => ({
      ...prev,
      [issueId]: action,
    }))
  }

  const handleApplyCorrections = async () => {
    setConfirmError(null)
    setLoading(true)

    const payloadResolutions = issues.map((iss) => ({
      issue_id: iss.id,
      action: selectedResolutions[iss.id] || 'keep',
      canonical_value: iss.canonical_value,
      default_value: iss.default_value,
    }))

    try {
      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/confirm-corrections`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolutions: payloadResolutions }),
      })

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail || 'Gagal menerapkan rekomendasi perbaikan data.')
      }

      const data = await res.json()
      onConfirmed(data)
    } catch (err) {
      setConfirmError(err.message || 'Terjadi kesalahan saat menerapkan perbaikan.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto py-6 space-y-8">
      {/* AI Human-in-the-loop Greeting Banner */}
      <div className="card-glass p-6 sm:p-7 border-indigo-500/30 bg-gradient-to-r from-indigo-950/40 via-[#16162a] to-indigo-950/20 rounded-2xl">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-indigo-600 to-amber-400 flex items-center justify-center font-bold text-xl text-white shadow-lg shadow-indigo-500/20 shrink-0">
            🤖
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-amber-300 uppercase tracking-wider">
                Human-in-the-Loop Companion
              </span>
              <span className="text-xs text-[#7a7a95]">• Pemeriksaan Data Otomatis</span>
            </div>
            <h3 className="font-['Plus_Jakarta_Sans'] text-xl sm:text-2xl font-bold tracking-tight text-white">
              {hasIssues
                ? `Ada beberapa hal yang sebaiknya kamu cek (${issues.length} rekomendasi)`
                : 'Data kamu sudah rapi dan siap dianalisis!'}
            </h3>
            <p className="text-sm text-[#d4d4e0] leading-relaxed">
              {anomalies?.summary_friendly ||
                `Data kamu sudah masuk (${dataset.row_count} baris). Kamu memegang kendali penuh untuk menerima atau menolak setiap saran.`}
            </p>
          </div>
        </div>
      </div>

      {confirmError && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm flex items-start gap-3">
          <span className="text-lg">⚠️</span>
          <div className="flex-1">{confirmError}</div>
        </div>
      )}

      {/* Issues list */}
      {hasIssues ? (
        <div className="space-y-5">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold uppercase tracking-wider text-[#a8a8be]">
              Daftar Rekomendasi Perbaikan
            </h4>
            <span className="text-xs text-[#7a7a95]">
              AI menyarankan • Kamu yang memutuskan
            </span>
          </div>

          {issues.map((iss, index) => {
            const currentChoice = selectedResolutions[iss.id] || iss.suggested_action
            return (
              <div
                key={iss.id}
                className="card-solid p-6 rounded-2xl border border-[#2a2a45] hover:border-indigo-500/40 transition-colors space-y-4"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <span className="w-7 h-7 rounded-lg bg-indigo-500/20 text-indigo-300 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                      {index + 1}
                    </span>
                    <div>
                      <h5 className="font-['Plus_Jakarta_Sans'] text-lg font-bold tracking-tight text-white">
                        {iss.title}
                      </h5>
                      <p className="text-xs text-[#a8a8be] mt-1 leading-relaxed">
                        {iss.description}
                      </p>
                    </div>
                  </div>

                  <span className="badge badge-warning self-start shrink-0 text-xs">
                    {iss.affected_rows_count} baris terdeteksi
                  </span>
                </div>

                {/* Options selectable by user */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                  {iss.options?.map((opt) => {
                    const isSelected = currentChoice === opt.action
                    return (
                      <label
                        key={opt.action}
                        onClick={() => handleOptionChange(iss.id, opt.action)}
                        className={`p-3.5 rounded-xl border text-left cursor-pointer transition-all flex items-start gap-3 ${
                          isSelected
                            ? 'bg-indigo-600/20 border-indigo-500 text-white shadow-sm shadow-indigo-500/10'
                            : 'bg-[#16162a]/60 border-[#2a2a45] text-[#a8a8be] hover:border-[#3a3a55] hover:text-white'
                        }`}
                      >
                        <input
                          type="radio"
                          name={`issue_${iss.id}`}
                          checked={isSelected}
                          onChange={() => handleOptionChange(iss.id, opt.action)}
                          className="mt-1 text-indigo-500 focus:ring-indigo-400 focus:ring-offset-0 bg-[#0f0f1a] border-[#3a3a55]"
                        />
                        <div className="flex-1 text-xs">
                          <div className="font-semibold flex items-center gap-1.5 text-white">
                            <span>{opt.label}</span>
                            {opt.is_recommended && (
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-400/20 text-amber-300 font-bold">
                                Rekomendasi
                              </span>
                            )}
                          </div>
                          <div className="text-[11px] text-[#7a7a95] mt-0.5 leading-snug">
                            {opt.description}
                          </div>
                        </div>
                      </label>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      ) : (
        <div className="card-solid p-10 text-center rounded-2xl border-[#2a2a45] space-y-3">
          <div className="text-4xl">🎉</div>
          <h4 className="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-white">
            Tidak Ada Masalah Ditemukan
          </h4>
          <p className="text-xs text-[#a8a8be] max-w-md mx-auto">
            Semua transaksi pada dataset ini memiliki format yang lengkap, konsisten, dan siap untuk diproses ke dashboard analisis.
          </p>
        </div>
      )}

      {/* Action CTA buttons */}
      <div className="pt-4 border-t border-[#2a2a45] flex flex-col sm:flex-row items-center justify-between gap-4">
        <button
          type="button"
          onClick={onViewTable}
          className="btn-secondary text-xs px-4 py-2.5 w-full sm:w-auto inline-flex items-center justify-center gap-2"
        >
          <span>👁️ Periksa di Tabel Data Interaktif</span>
        </button>

        <div className="flex items-center gap-3 w-full sm:w-auto">
          <button
            type="button"
            disabled={loading}
            onClick={handleApplyCorrections}
            className="btn-primary text-xs px-6 py-2.5 w-full sm:w-auto inline-flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/30"
          >
            {loading ? (
              <>
                <svg className="animate-spin w-4 h-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
                </svg>
                <span>Menerapkan Keputusanmu...</span>
              </>
            ) : (
              <>
                <span>Terapkan Perbaikan & Masuk ke Dashboard</span>
                <span>→</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
