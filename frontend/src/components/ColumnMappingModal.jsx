import { useState, useEffect } from 'react'

/**
 * ColumnMappingModal — Modal Konfirmasi Kolom (Week 4 / Integration)
 * Meminta pengguna mencocokkan kolom:
 * - Pilih Kolom Produk: [Dropdown daftar kolom]
 * - Pilih Kolom Harga/Revenue: [Dropdown daftar kolom]
 * - Pilih Kolom Tanggal (opsional): [Dropdown daftar kolom]
 * 
 * Memastikan AI Gemini dan analytics engine membedakan dengan tegas
 * antara nama orang (Pelanggan/Kasir) dan nama Produk/Item dagangan.
 */
export default function ColumnMappingModal({
  isOpen,
  columns = [],
  datasetName = 'Dataset',
  loading = false,
  onConfirm,
  onCancel,
}) {
  const [productCol, setProductCol] = useState('')
  const [revenueCol, setRevenueCol] = useState('')
  const [dateCol, setDateCol] = useState('')
  const [validationError, setValidationError] = useState(null)

  // Normalisasi daftar kolom menjadi array string murni (tanpa kolom internal bermula '_')
  const cleanColumns = (columns || [])
    .map((c) => (typeof c === 'string' ? c : c?.name || ''))
    .filter((name) => name && !name.startsWith('_'))

  // Auto-detect default terbaik saat modal dibuka atau kolom berubah
  useEffect(() => {
    if (!cleanColumns.length) return

    // 1. Deteksi Kolom Produk
    const prodCandidates = ['produk', 'product', 'item', 'menu', 'nama_barang', 'nama_produk', 'barang', 'layanan']
    const foundProd = cleanColumns.find((c) =>
      prodCandidates.some((kw) => c.toLowerCase().includes(kw))
    )

    // 2. Deteksi Kolom Pendapatan / Harga / Revenue
    const revCandidates = ['total', 'subtotal', 'harga', 'price', 'omset', 'omzet', 'revenue', 'amount', 'sales', 'bayar']
    const foundRev = cleanColumns.find((c) =>
      revCandidates.some((kw) => c.toLowerCase().includes(kw))
    )

    // 3. Deteksi Kolom Tanggal (opsional)
    const dateCandidates = ['tanggal', 'tgl', 'date', 'waktu', 'time', 'created_at', 'hari', 'transaksi_date']
    const foundDate = cleanColumns.find((c) =>
      dateCandidates.some((kw) => c.toLowerCase().includes(kw))
    )

    setProductCol(foundProd || (cleanColumns[0] || ''))
    setRevenueCol(foundRev || (cleanColumns.find((c) => c !== foundProd) || cleanColumns[0] || ''))
    setDateCol(foundDate || '')
    setValidationError(null)
  }, [isOpen, columns])

  if (!isOpen) return null

  const handleSubmit = (e) => {
    e.preventDefault()
    setValidationError(null)

    if (!productCol) {
      setValidationError('Harap pilih kolom untuk Produk / Item dagangan.')
      return
    }

    if (!revenueCol) {
      setValidationError('Harap pilih kolom untuk Harga / Revenue bisnis.')
      return
    }

    onConfirm({
      produk: productCol,
      revenue: revenueCol,
      tanggal: dateCol || null,
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#0a0a14]/80 backdrop-blur-md animate-fadeIn">
      <div className="card-glass w-full max-w-lg border border-indigo-500/40 bg-[#16162a]/95 rounded-2xl shadow-2xl overflow-hidden p-6 sm:p-8 space-y-6 animate-scaleUp">
        {/* Header Modal */}
        <div className="flex items-start justify-between gap-3 border-b border-[#2a2a45] pb-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 text-[11px] font-semibold">
              <span>✨</span>
              <span>Tahap Konfirmasi Kolom (Column Mapping)</span>
            </div>
            <h3 className="font-['Plus_Jakarta_Sans'] text-xl sm:text-2xl font-bold text-white tracking-tight">
              Cocokkan Kolom Datamu
            </h3>
            <p className="text-xs text-[#a8a8be]">
              File <strong className="text-indigo-300">{datasetName}</strong> berhasil diurai oleh Pandas. Tentukan kolom utama agar analisis AI tepat sasaran.
            </p>
          </div>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              disabled={loading}
              className="text-[#7a7a95] hover:text-white text-lg p-1 transition-colors rounded-lg hover:bg-[#2a2a45]/50"
              title="Tutup"
            >
              ✕
            </button>
          )}
        </div>

        {/* Info Callout */}
        <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/25 text-amber-200 text-xs flex items-start gap-2.5 leading-relaxed">
          <span className="text-base shrink-0 mt-0.5">💡</span>
          <div>
            <strong className="font-semibold text-amber-300">Penting untuk Akurasi AI:</strong>
            <p className="text-[11px] text-[#e0e0ea] mt-0.5">
              Pemetaan ini membantu Gemini membedakan antara <strong>nama orang (Pelanggan/Kasir)</strong> dan <strong>nama Produk dagangan</strong>, serta metrik keuangan utama tokomu.
            </p>
          </div>
        </div>

        {validationError && (
          <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-300 text-xs flex items-center gap-2">
            <span>⚠️</span>
            <span>{validationError}</span>
          </div>
        )}

        {/* Form Pemetaan Kolom */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* 1. Pilih Kolom Produk */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#f1f1f6] flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <span>📦</span>
                <span>Pilih Kolom Produk <span className="text-red-400">*</span></span>
              </span>
              <span className="text-[10px] text-[#7a7a95]">Nama item/menu yang dijual</span>
            </label>
            <select
              value={productCol}
              onChange={(e) => setProductCol(e.target.value)}
              disabled={loading}
              className="input-field text-xs py-2.5 px-3 w-full bg-[#1e1e35] border-[#3a3a55] text-white focus:border-indigo-400"
            >
              <option value="" disabled>-- Pilih Kolom Produk --</option>
              {cleanColumns.map((col) => (
                <option key={`prod-${col}`} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          {/* 2. Pilih Kolom Harga / Revenue */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#f1f1f6] flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <span>💰</span>
                <span>Pilih Kolom Harga / Revenue <span className="text-red-400">*</span></span>
              </span>
              <span className="text-[10px] text-[#7a7a95]">Total transaksi atau harga produk</span>
            </label>
            <select
              value={revenueCol}
              onChange={(e) => setRevenueCol(e.target.value)}
              disabled={loading}
              className="input-field text-xs py-2.5 px-3 w-full bg-[#1e1e35] border-[#3a3a55] text-white focus:border-indigo-400"
            >
              <option value="" disabled>-- Pilih Kolom Harga / Revenue --</option>
              {cleanColumns.map((col) => (
                <option key={`rev-${col}`} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          {/* 3. Pilih Kolom Tanggal (opsional) */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#f1f1f6] flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <span>📅</span>
                <span>Pilih Kolom Tanggal <span className="text-[#7a7a95] font-normal">(opsional)</span></span>
              </span>
              <span className="text-[10px] text-[#7a7a95]">Waktu/tanggal transaksi</span>
            </label>
            <select
              value={dateCol}
              onChange={(e) => setDateCol(e.target.value)}
              disabled={loading}
              className="input-field text-xs py-2.5 px-3 w-full bg-[#1e1e35] border-[#3a3a55] text-white focus:border-indigo-400"
            >
              <option value="">(Tidak Ada / Lewati Tanggal)</option>
              {cleanColumns.map((col) => (
                <option key={`date-${col}`} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          {/* Action Buttons */}
          <div className="pt-3 border-t border-[#2a2a45] flex items-center justify-end gap-3">
            {onCancel && (
              <button
                type="button"
                onClick={onCancel}
                disabled={loading}
                className="btn-secondary text-xs px-4 py-2 text-[#a8a8be] hover:text-white"
              >
                Batal
              </button>
            )}

            <button
              type="submit"
              disabled={loading || !productCol || !revenueCol}
              className="btn-primary text-xs px-5 py-2.5 inline-flex items-center gap-2 shadow-lg shadow-indigo-600/30"
            >
              {loading ? (
                <>
                  <svg className="animate-spin w-3.5 h-3.5 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
                  </svg>
                  <span>Menganalisis dengan Gemini AI...</span>
                </>
              ) : (
                <>
                  <span>Simpan & Analisis AI</span>
                  <span>✨</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
