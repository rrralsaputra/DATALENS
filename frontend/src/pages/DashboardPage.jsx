import { useState, useEffect, useCallback } from 'react'
import { Link, useSearchParams, useParams, useLocation, useNavigate } from 'react-router-dom'
import { useWorkspace } from '../context/WorkspaceContext.jsx'
import UploadSection from '../components/UploadSection.jsx'
import HumanInTheLoopReview from '../components/HumanInTheLoopReview.jsx'
import { fetchWithAuth } from '../lib/apiClient.js'
import { supabase } from '../lib/supabaseClient'
import EditableTable from '../components/EditableTable.jsx'
import AiStorytellerDashboard from '../components/AiStorytellerDashboard.jsx'
import HeaderLogos from '../components/HeaderLogos.jsx'

/**
 * DashboardPage — Week 4: Visual Dashboard & Frontend Integration
 * Integrates Workspace Context, accepts datasetId from URL/state,
 * displays Executive Summary, Recommendations (High/Medium/Low priority badges),
 * Key Metrics Grid, and Dynamic AI Charts.
 */
export default function DashboardPage() {
  const [searchParams] = useSearchParams()
  const params = useParams()
  const location = useLocation()
  const navigate = useNavigate()

  const {
    activeWorkspaceId,
    activeWorkspace,
    workspaces,
    setActiveWorkspaceId,
    loading: wsLoading,
  } = useWorkspace()

  // Target dataset ID dari query param (?datasetId=...), route param (:datasetId), atau location.state
  const targetDatasetId =
    searchParams.get('datasetId') ||
    params.datasetId ||
    location.state?.datasetId ||
    null

  // Current active view step: 'dashboard' | 'table' | 'check' | 'upload'
  const [currentStep, setCurrentStep] = useState(targetDatasetId ? 'dashboard' : 'upload')

  const [datasetList, setDatasetList] = useState([])
  // Mulai dengan activeDataset = null saat pertama kali masuk atau berganti akun
  const [activeDataset, setActiveDataset] = useState(null)
  const [anomalies, setAnomalies] = useState(null)
  const [analysisData, setAnalysisData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState(null)

  // 1. Fetch seluruh dataset milik user yang sedang aktif
  const fetchDatasetList = useCallback(async () => {
    try {
      const res = await fetchWithAuth('/api/v1/datasets/')
      if (!res.ok) return []
      const list = await res.json()
      setDatasetList(list || [])
      return list || []
    } catch (err) {
      console.warn('Gagal mengambil daftar dataset:', err)
      return []
    }
  }, [])

  // 2. Fetch dataset spesifik berdasarkan ID
  const loadDatasetById = useCallback(async (id) => {
    if (!id) return
    setLoading(true)
    setErrorMsg(null)
    try {
      // Ambil detail dataset
      const detRes = await fetchWithAuth(`/api/v1/datasets/${id}`)
      if (!detRes.ok) throw new Error('Dataset tidak ditemukan.')
      const detData = await detRes.json()
      setActiveDataset(detData)

      const prof = detData.profiling_json || {}
      if (prof.anomalies) {
        setAnomalies(prof.anomalies)
      }

      // Ambil analisis AI & metrik deterministik
      const anaRes = await fetchWithAuth(`/api/v1/analysis/latest/${id}`)
      if (anaRes.ok) {
        const anaData = await anaRes.json()
        setAnalysisData(anaData.analysis)
      }

      setCurrentStep('dashboard')
    } catch (err) {
      console.error('Error memuat dataset:', err)
      setErrorMsg(err.message || 'Gagal memuat data dataset.')
    } finally {
      setLoading(false)
    }
  }, [])

  // 3. Alur Inisialisasi: Auto-load dataset terbaru jika user sudah punya dataset
  useEffect(() => {
    async function init() {
      // Periksa apakah user memiliki sesi Supabase aktif
      const {
        data: { session },
      } = await supabase.auth.getSession()
      if (!session) {
        navigate('/login')
        return
      }

      const list = await fetchDatasetList()

      if (targetDatasetId) {
        // Hanya jika ada datasetId eksplisit di URL atau State, buka dataset tersebut
        loadDatasetById(targetDatasetId)
      } else if (list && list.length > 0) {
        // Otomatis muat dataset terbarunya (datasets[0]) ke dashboard
        loadDatasetById(list[0].id)
      } else {
        // Jika user belum punya dataset (datasets.length === 0): arahkan tampilan awal ke tab Unggah File
        setActiveDataset(null)
        setAnomalies(null)
        setAnalysisData(null)
        setCurrentStep('upload')
      }
    }

    init()
  }, [targetDatasetId, fetchDatasetList, loadDatasetById, navigate])

  // 4. Handler Log Out lengkap
  const handleLogout = async () => {
    try {
      await supabase.auth.signOut()
    } catch (err) {
      console.warn('Gagal sign out Supabase:', err)
    } finally {
      localStorage.clear()
      sessionStorage.clear()
      if (setActiveWorkspaceId) {
        setActiveWorkspaceId(null)
      }
      setActiveDataset(null)
      setDatasetList([])
      setAnomalies(null)
      setAnalysisData(null)
      setCurrentStep('upload')
      navigate('/login')
    }
  }

  // Handler update real-time saat baris tabel ditambah, diedit, atau dihapus
  const handleDatasetUpdated = useCallback(
    (updatedDataset, updatedKpis, updatedCharts) => {
      if (updatedDataset) {
        setActiveDataset(updatedDataset)
        if (updatedDataset.profiling_json?.anomalies) {
          setAnomalies(updatedDataset.profiling_json.anomalies)
        }
      }
      if (updatedKpis && updatedCharts) {
        setAnalysisData((prev) => ({
          ...(prev || {}),
          kpis: updatedKpis,
          charts: updatedCharts,
        }))
      }
      // Sinkronisasi data detail lengkap dan AI Storyteller narrative di background
      const targetId = updatedDataset?.id || activeDataset?.id
      if (targetId) {
        fetchWithAuth(`/api/v1/datasets/${targetId}`)
          .then((res) => (res.ok ? res.json() : null))
          .then((d) => {
            if (d) setActiveDataset(d)
          })
          .catch(() => { })
        fetchWithAuth(`/api/v1/analysis/latest/${targetId}`)
          .then((res) => (res.ok ? res.json() : null))
          .then((a) => {
            if (a?.analysis) setAnalysisData(a.analysis)
          })
          .catch(() => { })
      }
    },
    [activeDataset?.id]
  )

  // Dipanggil setelah file berhasil di-upload melalui UploadSection
  const handleUploadSuccess = (dataset, metadata) => {
    setActiveDataset(dataset)
    fetchDatasetList()
    const detectedAnomalies = metadata?.anomalies
    setAnomalies(detectedAnomalies)

    if (detectedAnomalies?.has_anomalies) {
      setCurrentStep('check')
    } else {
      loadDatasetById(dataset.id)
    }
  }

  // Dipanggil setelah user mengonfirmasi perbaikan (F3)
  const handleCorrectionsConfirmed = async () => {
    if (!activeDataset?.id) return
    try {
      setLoading(true)
      const res = await fetchWithAuth(`/api/v1/datasets/${activeDataset.id}`)
      if (res.ok) {
        const refreshed = await res.json()
        setActiveDataset(refreshed)
        setAnomalies(refreshed.profiling_json?.anomalies)
      }

      // Generate analisis AI baru untuk dashboard
      const genRes = await fetchWithAuth('/api/v1/analysis/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dataset_id: activeDataset.id }),
      })

      if (genRes.ok) {
        const genData = await genRes.json()
        setAnalysisData(genData.analysis)
      }
      setCurrentStep('dashboard')
    } catch (err) {
      console.error('Error post confirmation:', err)
      setCurrentStep('dashboard')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0F1129] text-slate-100 flex flex-col selection:bg-[#7C3AED] selection:text-white font-['Inter']">
      {/* Top Header */}
      <header className="border-b border-indigo-400/25 bg-[#0F1129]/90 backdrop-blur-xl sticky top-0 z-40 px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <HeaderLogos compact />
            <span className="text-indigo-400/40 hidden sm:inline">/</span>
            <span className="hidden sm:inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1 rounded-full bg-[#181B3E] border border-indigo-400/25 text-cyan-300">
              <span className="w-1.5 h-1.5 rounded-full bg-[#06B6D4]" />
              AI Business Analytics
            </span>
          </div>

          <div className="flex items-center flex-wrap gap-3">
            {/* Workspace Context Selector / Indicator */}
            <div className="hidden md:flex items-center gap-2 bg-[#181B3E] border border-indigo-400/25 px-3 py-1.5 rounded-xl text-xs">
              <span className="w-2 h-2 rounded-full bg-[#10B981] shadow-[0_0_8px_#10B981]"></span>
              <span className="text-slate-400">Workspace:</span>
              {wsLoading ? (
                <span className="text-indigo-300 font-medium animate-pulse">Memuat...</span>
              ) : workspaces.length > 1 ? (
                <select
                  value={activeWorkspaceId || ''}
                  onChange={(e) => setActiveWorkspaceId(e.target.value)}
                  className="bg-transparent text-white font-semibold focus-visible:ring-2 focus-visible:ring-[#7C3AED] rounded-md cursor-pointer"
                >
                  {workspaces.map((ws) => (
                    <option key={ws.id} value={ws.id} className="bg-[#181B3E] text-white">
                      {ws.name || ws.id.substring(0, 8)}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="text-white font-semibold">
                  {activeWorkspace?.name || (activeWorkspaceId ? activeWorkspaceId.substring(0, 8) + '...' : 'Default')}
                </span>
              )}
            </div>

            {/* Dataset Selector Dropdown */}
            {datasetList.length > 0 && (
              <div className="flex items-center gap-1.5 bg-[#181B3E] border border-indigo-400/25 px-3 py-1.5 rounded-xl text-xs">
                <span className="text-slate-400">Dataset:</span>
                <select
                  value={activeDataset?.id || ''}
                  onChange={(e) => {
                    const selectedId = e.target.value
                    if (selectedId) {
                      navigate(`/dashboard?datasetId=${selectedId}`)
                      loadDatasetById(selectedId)
                    } else {
                      setActiveDataset(null)
                      setAnomalies(null)
                      setAnalysisData(null)
                      setCurrentStep('upload')
                      navigate('/dashboard')
                    }
                  }}
                  className="bg-transparent text-indigo-200 font-semibold focus-visible:ring-2 focus-visible:ring-[#7C3AED] rounded-md cursor-pointer max-w-[160px] truncate"
                >
                  <option value="" className="bg-[#181B3E] text-slate-400">
                    -- Pilih Dataset --
                  </option>
                  {datasetList.map((d) => (
                    <option key={d.id} value={d.id} className="bg-[#181B3E] text-white">
                      {d.name || d.original_filename}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Upload Button */}
            <button
              onClick={() => setCurrentStep('upload')}
              className="text-xs px-4 py-2 rounded-xl bg-[#7C3AED] hover:bg-[#6D28D9] text-white font-semibold shadow-lg shadow-violet-600/30 transition-all inline-flex items-center gap-1.5 cursor-pointer"
              title="Unggah dataset CSV/XLSX baru"
            >
              <span>⬆️</span>
              <span>Upload Baru</span>
            </button>

            <Link to="/" className="text-xs font-medium text-slate-300 hover:text-white px-2.5 py-1.5 rounded-lg hover:bg-[#181B3E] transition-colors">
              Beranda
            </Link>

            {/* Tombol Log Out */}
            <button
              onClick={handleLogout}
              className="text-xs text-rose-300 hover:text-white hover:bg-rose-500/20 px-3 py-1.5 rounded-xl flex items-center gap-1.5 font-semibold transition-colors cursor-pointer border border-rose-500/35 bg-rose-500/10"
              title="Keluar dari akun dan bersihkan sesi"
            >
              <span>🚪</span>
              <span>Log Out</span>
            </button>
          </div>
        </div>
      </header>

      {/* Step Navigation Bar */}
      {activeDataset && (
        <div className="step-navigation border-b border-indigo-400/20 bg-[#131636]/95 backdrop-blur-md px-6 py-2.5">
          <div className="max-w-7xl mx-auto flex items-center justify-between overflow-x-auto gap-4">
            <div className="flex items-center gap-1.5 text-xs">
              <button
                onClick={() => setCurrentStep('dashboard')}
                className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all flex items-center gap-1.5 cursor-pointer ${currentStep === 'dashboard'
                  ? 'bg-[#7C3AED] text-white shadow-md shadow-violet-600/30'
                  : 'text-slate-300 hover:text-white hover:bg-[#181B3E]'
                  }`}
              >
                <span>📊 Dashboard & Visual</span>
                <span className="text-cyan-300">✨</span>
              </button>

              <span className="text-indigo-400/30">|</span>

              <button
                onClick={() => setCurrentStep('table')}
                className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all flex items-center gap-1.5 cursor-pointer ${currentStep === 'table'
                  ? 'bg-[#7C3AED] text-white shadow-md shadow-violet-600/30'
                  : 'text-slate-300 hover:text-white hover:bg-[#181B3E]'
                  }`}
              >
                <span>📝 Tabel Data</span>
              </button>

              <span className="text-indigo-400/30">|</span>

              <button
                onClick={() => setCurrentStep('check')}
                className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all flex items-center gap-1.5 cursor-pointer ${currentStep === 'check'
                  ? 'bg-[#7C3AED] text-white shadow-md shadow-violet-600/30'
                  : 'text-slate-300 hover:text-white hover:bg-[#181B3E]'
                  }`}
              >
                <span>🔍 Cek Anomali</span>
                {anomalies?.has_anomalies && (
                  <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse"></span>
                )}
              </button>

              <span className="text-indigo-400/30">|</span>

              <button
                onClick={() => setCurrentStep('upload')}
                className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all flex items-center gap-1.5 cursor-pointer ${currentStep === 'upload'
                  ? 'bg-[#7C3AED] text-white shadow-md shadow-violet-600/30'
                  : 'text-slate-300 hover:text-white hover:bg-[#181B3E]'
                  }`}
              >
                <span>⬆️ Unggah File</span>
              </button>
            </div>

            <div className="flex items-center gap-3 shrink-0">
              <div className="text-xs text-slate-300 hidden md:flex items-center gap-1.5">
                <span className="font-medium text-white">{activeDataset.name}</span>
                <span className="text-indigo-400/50">•</span>
                <span className="font-['JetBrains_Mono'] text-cyan-300">
                  {activeDataset.row_count?.toLocaleString('id-ID')} baris
                </span>
              </div>
              <button
                onClick={() => window.print()}
                title="Ekspor laporan ringkasan visual ke format PDF"
                className="text-xs px-3.5 py-1.5 rounded-xl bg-[#181B3E] hover:bg-indigo-500/20 text-indigo-200 border border-indigo-400/25 hover:border-cyan-400/50 transition-all inline-flex items-center gap-1.5 font-semibold cursor-pointer print:hidden"
              >
                <span>📄</span>
                <span>Ekspor PDF</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {errorMsg && (
        <div className="max-w-7xl mx-auto w-full px-6 pt-4">
          <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm flex items-start gap-3">
            <span className="text-lg">⚠️</span>
            <div className="flex-1">{errorMsg}</div>
          </div>
        </div>
      )}

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 md:p-8">
        {loading && !activeDataset ? (
          <div className="min-h-[400px] flex flex-col items-center justify-center text-center space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-indigo-500/20 text-indigo-400 flex items-center justify-center animate-spin">
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
              </svg>
            </div>
            <p className="text-sm text-indigo-300 font-medium">Memuat analisis dataset...</p>
          </div>
        ) : (
          <>
            {currentStep === 'dashboard' && activeDataset && (
              <AiStorytellerDashboard
                dataset={activeDataset}
                analysisData={analysisData}
                onRefreshAnalysis={() => loadDatasetById(activeDataset.id)}
                onViewTable={() => setCurrentStep('table')}
                loading={loading}
                setLoading={setLoading}
              />
            )}

            {currentStep === 'table' && activeDataset && (
              <EditableTable
                dataset={activeDataset}
                onProceedToDashboard={() => setCurrentStep('dashboard')}
                onDatasetUpdated={handleDatasetUpdated}
                loading={loading}
              />
            )}

            {currentStep === 'check' && activeDataset && (
              <HumanInTheLoopReview
                dataset={activeDataset}
                anomalies={anomalies}
                onConfirmed={handleCorrectionsConfirmed}
                onViewTable={() => setCurrentStep('table')}
                loading={loading}
                setLoading={setLoading}
              />
            )}

            {currentStep === 'upload' && (
              <UploadSection
                onUploadSuccess={handleUploadSuccess}
                loading={loading}
                setLoading={setLoading}
              />
            )}
          </>
        )}
      </main>
    </div>
  )
}
