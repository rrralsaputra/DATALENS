import { useState, useRef } from 'react'
import { useWorkspace } from '../context/WorkspaceContext.jsx'
import ColumnMappingModal from './ColumnMappingModal.jsx'
import { fetchWithAuth } from '../lib/apiClient.js'

/**
 * UploadSection — Step 1: Upload Dataset / Load UMKM Sample
 * Lengkap dengan Modal Konfirmasi Pemetaan Kolom (Column Mapping)
 */
export default function UploadSection({ onUploadSuccess, loading, setLoading }) {
  const { activeWorkspaceId } = useWorkspace()
  const [dragActive, setDragActive] = useState(false)
  const [errorMsg, setErrorMsg] = useState(null)
  const inputRef = useRef(null)

  // State untuk Modal Pemetaan Kolom
  const [pendingUploadData, setPendingUploadData] = useState(null)
  const [showMappingModal, setShowMappingModal] = useState(false)
  const [mappingLoading, setMappingLoading] = useState(false)

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      uploadFile(e.dataTransfer.files[0])
    }
  }

  const handleChange = (e) => {
    e.preventDefault()
    if (e.target.files && e.target.files[0]) {
      uploadFile(e.target.files[0])
    }
  }

  const uploadFile = async (file) => {
    setErrorMsg(null)
    const validExts = ['.csv', '.xlsx']
    const fileExt = '.' + file.name.split('.').pop().toLowerCase()
    if (!validExts.includes(fileExt)) {
      setErrorMsg(`Format file '${fileExt}' belum didukung. Harap gunakan file CSV atau Excel (.xlsx).`)
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      setErrorMsg('Ukuran file melebihi batas 10 MB.')
      return
    }

    try {
      setLoading(true)
      const formData = new FormData()
      formData.append('file', file)
      formData.append('name', file.name.replace(/\.[^/.]+$/, ''))
      if (activeWorkspaceId) {
        formData.append('workspace_id', activeWorkspaceId)
      }

      const res = await fetchWithAuth('/api/v1/datasets/upload', {
        method: 'POST',
        body: formData,
      })

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail || 'Gagal mengunggah file dataset.')
      }

      const data = await res.json()
      // Tampilkan Modal Pemetaan Kolom sebelum lanjut
      setPendingUploadData(data)
      setShowMappingModal(true)
    } catch (err) {
      setErrorMsg(err.message || 'Terjadi kesalahan saat memproses data.')
    } finally {
      setLoading(false)
    }
  }

  const handleLoadSample = async () => {
    setErrorMsg(null)
    try {
      setLoading(true)
      const res = await fetchWithAuth('/api/v1/datasets/sample', {
        method: 'POST',
      })

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail || 'Gagal memuat dataset sampel.')
      }

      const data = await res.json()
      setPendingUploadData(data)
      setShowMappingModal(true)
    } catch (err) {
      setErrorMsg(err.message || 'Terjadi kesalahan saat memuat sampel data.')
    } finally {
      setLoading(false)
    }
  }

  const handleConfirmMapping = async (columnMapping) => {
    if (!pendingUploadData?.dataset?.id) return
    const datasetId = pendingUploadData.dataset.id

    try {
      setMappingLoading(true)
      // Jalankan generate analysis dengan column_mapping
      await fetchWithAuth('/api/v1/analysis/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dataset_id: datasetId,
          column_mapping: columnMapping,
        }),
      })

      setShowMappingModal(false)
      onUploadSuccess(pendingUploadData.dataset, pendingUploadData.metadata, columnMapping)
    } catch (err) {
      console.error('Error saat menyimpan pemetaan kolom:', err)
      // Tetap lanjutkan agar user tidak terblokir
      setShowMappingModal(false)
      onUploadSuccess(pendingUploadData.dataset, pendingUploadData.metadata, columnMapping)
    } finally {
      setMappingLoading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto py-8 space-y-6">
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-400 text-xs font-semibold">
          <span className="w-2 h-2 rounded-full bg-indigo-400 animate-pulse"></span>
          Langkah 1: Unggah Dataset Bisnis
        </div>
        <h2 className="font-['Plus_Jakarta_Sans'] text-3xl sm:text-4xl font-bold text-white tracking-tight">
          Unggah File Transaksi Tokomu
        </h2>
        <p className="text-sm text-[#a8a8be] max-w-lg mx-auto">
          Cukup masukkan file transaksi CSV atau Excel (maks. 5.000 baris). DataLens akan otomatis memeriksa kebersihan data dan menyiapkan analisisnya.
        </p>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm flex items-start gap-3">
          <span className="text-lg">⚠️</span>
          <div className="flex-1">{errorMsg}</div>
        </div>
      )}

      {/* Dropzone Card */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`card-glass p-10 sm:p-14 text-center border-2 border-dashed rounded-2xl cursor-pointer transition-all duration-200 ${
          dragActive
            ? 'border-indigo-400 bg-indigo-950/40 scale-[1.01]'
            : 'border-[#3a3a55] hover:border-indigo-500/60 hover:bg-[#16162a]/90'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx"
          onChange={handleChange}
          className="hidden"
        />

        <div className="w-16 h-16 rounded-2xl bg-indigo-500/10 text-indigo-400 flex items-center justify-center mx-auto mb-4 text-3xl shadow-inner">
          {loading ? (
            <svg className="animate-spin w-8 h-8 text-indigo-400" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
            </svg>
          ) : (
            '📂'
          )}
        </div>

        <h3 className="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-white mb-1">
          {loading ? 'Sedang Memproses & Memeriksa Data...' : 'Pilih atau Tarik File Spreadsheet ke Sini'}
        </h3>
        <p className="text-xs text-[#a8a8be] mb-6">
          Mendukung format file <strong className="text-indigo-300 font-medium">.CSV</strong> dan <strong className="text-indigo-300 font-medium">.XLSX</strong> hingga 10 MB
        </p>

        <button
          type="button"
          disabled={loading}
          className="btn-primary text-xs px-5 py-2.5 mx-auto inline-flex items-center gap-2"
        >
          <span>Pilih File Dari Komputer</span>
        </button>
      </div>

      {/* 1-Click Demo Sample Helper */}
      <div className="card-solid p-6 border-indigo-500/20 bg-gradient-to-r from-[#16162a] via-[#1a1a33] to-[#16162a] flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3 text-left">
          <div className="w-10 h-10 rounded-xl bg-amber-400/10 text-amber-300 flex items-center justify-center text-xl shrink-0">
            ☕
          </div>
          <div>
            <h4 className="text-sm font-semibold text-white">Belum punya data transaksi untuk dites?</h4>
            <p className="text-xs text-[#a8a8be]">
              Gunakan sampel data kedai kopi UMKM (120 transaksi lengkap dengan contoh duplikat & variasi tulisan).
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLoadSample}
          disabled={loading}
          className="btn-secondary text-xs px-4 py-2 shrink-0 border-amber-400/30 text-amber-300 hover:bg-amber-400/10"
        >
          {loading ? 'Memuat Sampel...' : 'Coba Demo 1-Click ✨'}
        </button>
      </div>

      {/* Modal Konfirmasi Pemetaan Kolom (Week 4) */}
      <ColumnMappingModal
        isOpen={showMappingModal}
        columns={pendingUploadData?.metadata?.columns || []}
        datasetName={pendingUploadData?.dataset?.name || 'Dataset'}
        loading={mappingLoading}
        onConfirm={handleConfirmMapping}
        onCancel={() => setShowMappingModal(false)}
      />
    </div>
  )
}
