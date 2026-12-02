import { useState, useEffect, useCallback } from 'react'
import { fetchWithAuth } from '../lib/apiClient.js'

/**
 * Mendeteksi tipe input form HTML berdasarkan nama kolom dataset
 */
function getColumnInputType(colName) {
  const c = String(colName).toLowerCase()
  if (c.includes('tanggal') || c.includes('tgl') || c.includes('date') || c.includes('waktu') || c.includes('time')) {
    return 'date'
  }
  if (
    c.includes('harga') ||
    c.includes('price') ||
    c.includes('total') ||
    c.includes('subtotal') ||
    c.includes('jumlah') ||
    c.includes('qty') ||
    c.includes('unit') ||
    c.includes('kuantitas') ||
    c.includes('omset') ||
    c.includes('omzet') ||
    c.includes('bayar')
  ) {
    return 'number'
  }
  return 'text'
}

/**
 * EditableTable — Step 3: Live Data Editor (PRD F4)
 * Mendukung:
 * - Tambah Baris Baru (+ Tambah Data Baru) via modal dinamis sesuai nama kolom
 * - Edit Baris Langsung dengan ikon ✏️ Edit dan tombol Simpan/Batal
 * - Hapus Baris dengan ikon 🗑️ Hapus
 * - Pagination, sorting, filter baris bermasalah, dan pencarian kata kunci
 * - Sinkronisasi otomatis ke dashboard & grafik KPI
 */
export default function EditableTable({
  dataset,
  onProceedToDashboard,
  onDatasetUpdated,
  loading: parentLoading,
}) {
  const [rows, setRows] = useState([])
  const [columns, setColumns] = useState([])
  const [totalRows, setTotalRows] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(15)
  const [totalPages, setTotalPages] = useState(1)
  const [flaggedCount, setFlaggedCount] = useState(0)

  const [search, setSearch] = useState('')
  const [flaggedOnly, setFlaggedOnly] = useState(false)
  const [sortBy, setSortBy] = useState(null)
  const [sortDir, setSortDir] = useState('asc')

  const [loading, setLoading] = useState(false)
  const [actionLoading, setActionLoading] = useState(false)
  const [saveStatus, setSaveStatus] = useState(null)

  // Mode Edit Sel Tunggal
  const [editingCell, setEditingCell] = useState(null) // { rowId, colName, value }

  // Mode Edit Baris Lengkap (Aksi)
  const [editingRowId, setEditingRowId] = useState(null)
  const [rowEditForm, setRowEditForm] = useState({})

  // Modal Tambah Baris Baru
  const [showAddModal, setShowAddModal] = useState(false)
  const [newRowForm, setNewRowForm] = useState({})

  const fetchRows = useCallback(async () => {
    if (!dataset?.id) return
    setLoading(true)
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: String(pageSize),
        flagged_only: String(flaggedOnly),
      })
      if (search.trim()) params.append('search', search.trim())
      if (sortBy) {
        params.append('sort_by', sortBy)
        params.append('sort_dir', sortDir)
      }

      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/rows?${params.toString()}`)
      if (!res.ok) throw new Error('Gagal memuat baris data.')

      const data = await res.json()
      setRows(data.rows || [])
      setColumns(data.columns || [])
      setTotalRows(data.total_rows || 0)
      setTotalPages(data.total_pages || 1)
      setFlaggedCount(data.flagged_count || 0)
    } catch (err) {
      console.error('Error fetching dataset rows:', err)
    } finally {
      setLoading(false)
    }
  }, [dataset?.id, page, pageSize, flaggedOnly, search, sortBy, sortDir])

  useEffect(() => {
    fetchRows()
  }, [fetchRows])

  const handleSort = (col) => {
    if (sortBy === col) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortBy(col)
      setSortDir('asc')
    }
    setPage(1)
  }

  // ─── 1. Single Cell Inline Edit ──────────────────────────────
  const handleStartCellEdit = (rowId, colName, currentVal) => {
    // Jika baris sedang dalam mode edit penuh, abaikan edit sel tunggal
    if (editingRowId === rowId) return
    setEditingCell({
      rowId,
      colName,
      value: currentVal !== null && currentVal !== undefined ? String(currentVal) : '',
    })
  }

  const handleSaveCellEdit = async () => {
    if (!editingCell) return
    const { rowId, colName, value } = editingCell
    const targetRow = rows.find((r) => r.id === rowId)
    if (!targetRow) return

    const updatedData = { ...targetRow.data_jsonb, [colName]: value }

    try {
      setSaveStatus('Menyimpan perubahan sel...')
      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/rows/${rowId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data_jsonb: updatedData }),
      })

      if (!res.ok) throw new Error('Gagal menyimpan perubahan sel.')

      const updatedRow = await res.json()
      setRows((prev) => prev.map((r) => (r.id === rowId ? updatedRow : r)))
      setSaveStatus('Tersimpan! ✓')
      setTimeout(() => setSaveStatus(null), 2500)

      if (onDatasetUpdated) {
        onDatasetUpdated()
      }
    } catch (err) {
      setSaveStatus('Gagal menyimpan ✗')
      setTimeout(() => setSaveStatus(null), 2500)
    } finally {
      setEditingCell(null)
    }
  }

  // ─── 2. Row Mode Edit (Ikon ✏️ di Kolom Aksi) ─────────────────
  const handleStartRowEdit = (row) => {
    setEditingCell(null)
    setEditingRowId(row.id)
    const initForm = {}
    columns.forEach((col) => {
      initForm[col] = row.data_jsonb?.[col] ?? ''
    })
    setRowEditForm(initForm)
  }

  const handleCancelRowEdit = () => {
    setEditingRowId(null)
    setRowEditForm({})
  }

  const handleSaveRowEdit = async (rowId) => {
    if (!rowEditForm) return
    try {
      setActionLoading(true)
      setSaveStatus('Menyimpan perubahan baris...')
      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/rows/${rowId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data_jsonb: rowEditForm }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Gagal menyimpan perubahan baris.')
      }

      const data = await res.json()
      if (data.row) {
        setRows((prev) => prev.map((r) => (r.id === rowId ? data.row : r)))
      }
      setEditingRowId(null)
      setRowEditForm({})
      setSaveStatus('Perubahan baris tersimpan! ✓')
      setTimeout(() => setSaveStatus(null), 2500)

      if (onDatasetUpdated) {
        onDatasetUpdated(data.dataset, data.kpis, data.charts)
      }
    } catch (err) {
      setSaveStatus(`Gagal: ${err.message}`)
      setTimeout(() => setSaveStatus(null), 3000)
    } finally {
      setActionLoading(false)
    }
  }

  // ─── 3. Delete Row (Ikon 🗑️ di Kolom Aksi) ───────────────────
  const handleDeleteRow = async (row) => {
    const isConfirmed = window.confirm(
      `Yakin ingin menghapus baris transaksi #${row.row_number}? Perubahan data dan metrik KPI akan langsung diperbarui.`
    )
    if (!isConfirmed) return

    try {
      setActionLoading(true)
      setSaveStatus('Menghapus baris transaksi...')
      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/rows/${row.id}`, {
        method: 'DELETE',
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Gagal menghapus baris data.')
      }

      const data = await res.json()
      setSaveStatus('Baris berhasil dihapus! ✓')
      setTimeout(() => setSaveStatus(null), 2500)

      await fetchRows()

      if (onDatasetUpdated) {
        onDatasetUpdated(data.dataset, data.kpis, data.charts)
      }
    } catch (err) {
      setSaveStatus(`Gagal: ${err.message}`)
      setTimeout(() => setSaveStatus(null), 3000)
    } finally {
      setActionLoading(false)
    }
  }

  // ─── 4. Tambah Baris Baru via Modal (+ Tambah Data Baru) ──────
  const handleOpenAddModal = () => {
    const initialForm = {}
    const today = new Date().toISOString().split('T')[0]
    columns.forEach((col) => {
      const type = getColumnInputType(col)
      if (type === 'date') {
        initialForm[col] = today
      } else if (type === 'number') {
        initialForm[col] = ''
      } else {
        initialForm[col] = ''
      }
    })
    setNewRowForm(initialForm)
    setShowAddModal(true)
  }

  const handleSaveNewRow = async (e) => {
    e.preventDefault()
    try {
      setActionLoading(true)
      setSaveStatus('Menambahkan baris baru...')
      const res = await fetchWithAuth(`/api/v1/datasets/${dataset.id}/rows`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data_jsonb: newRowForm }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Gagal menambahkan baris baru.')
      }

      const data = await res.json()
      setShowAddModal(false)
      setNewRowForm({})
      setSaveStatus('Baris baru berhasil ditambahkan! ✓')
      setTimeout(() => setSaveStatus(null), 3000)

      await fetchRows()

      if (onDatasetUpdated) {
        onDatasetUpdated(data.dataset, data.kpis, data.charts)
      }
    } catch (err) {
      alert(`Gagal menambah baris: ${err.message}`)
    } finally {
      setActionLoading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto py-6">
      {/* Header Info */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-indigo-500/10 text-indigo-400 text-xs font-semibold mb-2">
            <span>Live Data Editor</span>
            <span>•</span>
            <span>{totalRows.toLocaleString()} Baris Data</span>
          </div>
          <h2 className="font-['Plus_Jakarta_Sans'] text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Tinjau & Edit Data Transaksi
          </h2>
          <p className="text-xs text-slate-300 mt-1">
            Tambah, ubah, atau hapus baris transaksi langsung dari web. Semua perubahan otomatis mengkalkulasi ulang metrik KPI dan grafik.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {saveStatus && (
            <span className="text-xs px-3 py-1.5 rounded-lg bg-emerald-500/20 text-emerald-300 font-medium animate-pulse border border-emerald-500/30">
              {saveStatus}
            </span>
          )}

          {/* Tombol + Tambah Baris */}
          <button
            type="button"
            onClick={handleOpenAddModal}
            className="text-xs px-4 py-2.5 rounded-xl bg-[#7C3AED] hover:bg-[#6D28D9] text-white font-bold shadow-lg shadow-violet-600/30 transition-all inline-flex items-center gap-1.5 cursor-pointer"
          >
            <span className="text-sm">➕</span>
            <span>+ Tambah Baris</span>
          </button>

          <button
            type="button"
            onClick={onProceedToDashboard}
            className="btn-primary text-xs px-5 py-2.5 inline-flex items-center gap-2 shadow-lg shadow-violet-600/30"
          >
            <span>Masuk ke AI Storyteller</span>
            <span>→</span>
          </button>
        </div>
      </div>

      {/* Control Bar: Search, Flagged toggle, Pagination size */}
      <div className="card-solid bg-[#181B3E] p-4 rounded-2xl border border-indigo-400/25 flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="flex-1 w-full sm:w-auto relative">
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            placeholder="Cari transaksi (produk, harga, kategori)..."
            className="input-field text-xs py-2 pl-8 pr-3 w-full"
          />
          <span className="absolute left-2.5 top-2.5 text-[#7a7a95] text-xs">🔍</span>
        </div>

        <div className="flex items-center gap-3 w-full sm:w-auto justify-between sm:justify-end">
          {/* Flagged filter toggle */}
          <button
            type="button"
            onClick={() => {
              setFlaggedOnly(!flaggedOnly)
              setPage(1)
            }}
            className={`text-xs px-3 py-2 rounded-lg border font-medium flex items-center gap-1.5 transition-colors cursor-pointer ${flaggedOnly
              ? 'bg-amber-500/20 border-amber-400 text-amber-300'
              : 'bg-[#16162a] border-[#2a2a45] text-[#a8a8be] hover:border-indigo-400/40 hover:text-white'
              }`}
          >
            <span>⚠️</span>
            <span>Hanya Perlu Dicek</span>
            {flaggedCount > 0 && (
              <span className="ml-1 px-1.5 py-0.2 rounded-full bg-amber-400/30 text-amber-200 text-[10px]">
                {flaggedCount}
              </span>
            )}
          </button>

          {/* Rows per page selector */}
          <select
            value={pageSize}
            onChange={(e) => {
              setPageSize(Number(e.target.value))
              setPage(1)
            }}
            className="input-field text-xs py-2 px-3 bg-[#0F1129] border-indigo-400/25 text-slate-200 cursor-pointer"
          >
            <option value={10}>10 baris</option>
            <option value={15}>15 baris</option>
            <option value={25}>25 baris</option>
            <option value={50}>50 baris</option>
          </select>
        </div>
      </div>

      {/* Interactive Table Container */}
      <div className="card-glass bg-[#181B3E] border border-indigo-400/25 rounded-2xl overflow-hidden shadow-2xl relative">
        {(loading || actionLoading) && (
          <div className="absolute inset-0 bg-[#0F1129]/75 backdrop-blur-xs flex items-center justify-center z-20">
            <div className="flex items-center gap-2 text-cyan-300 text-xs font-medium">
              <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
              </svg>
              <span>Memproses data tabel...</span>
            </div>
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-[#121432] border-b border-indigo-400/25 text-indigo-200">
                <th className="py-3.5 px-4 font-semibold w-14 text-center">#</th>
                <th className="py-3.5 px-3 font-semibold w-24">Status</th>
                {columns.map((col) => (
                  <th
                    key={col}
                    onClick={() => handleSort(col)}
                    className="py-3.5 px-4 font-semibold cursor-pointer hover:text-white transition-colors select-none"
                  >
                    <div className="flex items-center gap-1.5">
                      <span className="capitalize">{col.replace(/_/g, ' ')}</span>
                      {sortBy === col ? (
                        <span className="text-amber-400 font-bold">
                          {sortDir === 'asc' ? '▲' : '▼'}
                        </span>
                      ) : (
                        <span className="text-[#52526e] text-[10px]">⇅</span>
                      )}
                    </div>
                  </th>
                ))}
                {/* Kolom Aksi */}
                <th className="py-3.5 px-4 font-semibold text-center w-28">Aksi</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-[#2a2a45]/60">
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={columns.length + 3} className="py-12 text-center text-[#7a7a95]">
                    {search ? 'Tidak ada transaksi yang cocok dengan kata kunci.' : 'Tidak ada data ditemukan.'}
                  </td>
                </tr>
              ) : (
                rows.map((row) => {
                  const isFlagged = Boolean(row.is_flagged || row.status === 'Perlu Dicek')
                  const dataObj = row.data_jsonb || {}
                  const isRowInEditMode = editingRowId === row.id
                  const reasonText =
                    row.reason ||
                    dataObj._reason ||
                    (isFlagged ? 'Data baris ini belum lengkap atau format nilai tidak valid.' : '')

                  return (
                    <tr
                      key={row.id}
                      className={`transition-colors ${isRowInEditMode
                        ? 'bg-indigo-950/40 ring-1 ring-indigo-500/50'
                        : isFlagged
                          ? 'bg-amber-950/20 hover:bg-[#1a1a33]/60'
                          : 'hover:bg-[#1a1a33]/60'
                        }`}
                    >
                      <td className="py-3 px-4 text-center font-mono text-[11px] text-[#7a7a95]">
                        {row.row_number}
                      </td>

                      <td className="py-3 px-3">
                        {isFlagged ? (
                          <div className="relative group/tooltip inline-block">
                            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-400/15 text-amber-300 text-[11px] font-semibold border border-amber-400/30 cursor-help hover:bg-amber-400/25 transition-all shadow-sm">
                              <span>⚠️</span>
                              <span>Perlu Dicek</span>
                            </span>
                            {/* Tooltip Alasan dari Backend */}
                            <div className="absolute left-0 bottom-full mb-2 hidden group-hover/tooltip:flex flex-col z-50 w-64 p-3 rounded-xl bg-[#1d1d36] border border-amber-400/50 shadow-2xl text-xs text-[#f1f1f6] pointer-events-none animate-fadeIn backdrop-blur-md">
                              <div className="flex items-center gap-1.5 font-bold text-amber-300 text-[11px] mb-1">
                                <span>⚠️</span>
                                <span>Alasan Perlu Dicek:</span>
                              </div>
                              <p className="text-[#e2e2ec] text-[11px] leading-relaxed">
                                {reasonText}
                              </p>
                              <div className="mt-2 pt-1.5 border-t border-[#2a2a45] text-[10px] text-[#9ca3af] flex items-center justify-between">
                                <span>Klik ✏️ Edit untuk mengoreksi</span>
                                <span className="text-indigo-400 font-mono">Baris #{row.row_number}</span>
                              </div>
                            </div>
                          </div>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-[10px] font-semibold">
                            <span>Oke ✓</span>
                          </span>
                        )}
                      </td>

                      {/* Kolom-Kolom Data */}
                      {columns.map((col) => {
                        const cellVal = dataObj[col]
                        const isSingleCellEditing =
                          editingCell &&
                          editingCell.rowId === row.id &&
                          editingCell.colName === col

                        const isCellEmpty =
                          cellVal === null ||
                          cellVal === undefined ||
                          String(cellVal).trim() === '' ||
                          String(cellVal).toLowerCase() === 'nan'

                        const colNameClean = col.toLowerCase().replace(/_/g, ' ')
                        const isCellMentioned =
                          isFlagged &&
                          reasonText &&
                          (reasonText.toLowerCase().includes(col.toLowerCase()) ||
                            reasonText.toLowerCase().includes(colNameClean))

                        const isCellProblematic = isFlagged && (isCellEmpty || isCellMentioned)

                        return (
                          <td key={col} className="py-2.5 px-4 relative">
                            {isRowInEditMode ? (
                              <input
                                type={getColumnInputType(col)}
                                value={rowEditForm[col] ?? ''}
                                onChange={(e) => {
                                  const val = e.target.value
                                  setRowEditForm((prev) => {
                                    const next = { ...prev, [col]: val }
                                    // Hitung otomatis total jika jumlah dan harga diisi
                                    if ((col === 'jumlah' || col === 'harga') && 'total' in next) {
                                      const j = parseFloat(col === 'jumlah' ? val : next['jumlah'])
                                      const h = parseFloat(col === 'harga' ? val : next['harga'])
                                      if (!isNaN(j) && !isNaN(h)) {
                                        next['total'] = j * h
                                      }
                                    }
                                    return next
                                  })
                                }}
                                className="input-field text-xs py-1 px-2 w-full bg-[#1e1e35] border-indigo-400 text-white rounded focus:ring-1 focus:ring-indigo-400"
                              />
                            ) : isSingleCellEditing ? (
                              <div className="flex items-center gap-1">
                                <input
                                  type={getColumnInputType(col)}
                                  autoFocus
                                  value={editingCell.value}
                                  onChange={(e) =>
                                    setEditingCell((prev) => ({
                                      ...prev,
                                      value: e.target.value,
                                    }))
                                  }
                                  onKeyDown={(e) => {
                                    if (e.key === 'Enter') handleSaveCellEdit()
                                    if (e.key === 'Escape') setEditingCell(null)
                                  }}
                                  className="input-field text-xs py-1 px-2 w-full bg-[#1e1e35] border-indigo-400 text-white rounded"
                                />
                                <button
                                  type="button"
                                  onClick={handleSaveCellEdit}
                                  className="p-1 rounded bg-indigo-600 text-white hover:bg-indigo-500 cursor-pointer"
                                  title="Simpan (Enter)"
                                >
                                  ✓
                                </button>
                                <button
                                  type="button"
                                  onClick={() => setEditingCell(null)}
                                  className="p-1 rounded bg-[#2a2a45] text-[#a8a8be] hover:text-white cursor-pointer"
                                  title="Batal (Esc)"
                                >
                                  ✕
                                </button>
                              </div>
                            ) : (
                              <div
                                onDoubleClick={() => handleStartCellEdit(row.id, col, cellVal)}
                                className={`cursor-pointer flex items-center justify-between min-h-[22px] py-1 rounded px-2 -mx-1 transition-all ${isCellProblematic
                                  ? 'bg-amber-500/10 border border-amber-500/30 text-amber-200'
                                  : 'hover:bg-[#2a2a45]/40'
                                  }`}
                                title={isCellProblematic ? `Penyebab: ${reasonText}` : 'Dobel klik untuk edit sel'}
                              >
                                <span
                                  className={
                                    isCellEmpty
                                      ? 'text-red-400 font-medium italic text-[11px] flex items-center gap-1'
                                      : 'text-[#d4d4e0]'
                                  }
                                >
                                  {isCellEmpty ? (
                                    <>
                                      <span>(Kosong)</span>
                                      <span className="text-[10px]">⚠️</span>
                                    </>
                                  ) : (
                                    String(cellVal)
                                  )}
                                </span>
                              </div>
                            )}
                          </td>
                        )
                      })}

                      {/* Kolom Aksi (Edit & Hapus) */}
                      <td className="py-2.5 px-3 text-center">
                        {isRowInEditMode ? (
                          <div className="flex items-center justify-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => handleSaveRowEdit(row.id)}
                              disabled={actionLoading}
                              className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-[11px] flex items-center gap-1 shadow-sm transition-colors cursor-pointer"
                              title="Simpan perubahan baris"
                            >
                              <span>✓</span>
                              <span>Simpan</span>
                            </button>
                            <button
                              type="button"
                              onClick={handleCancelRowEdit}
                              className="px-2 py-1 rounded-lg bg-[#2a2a45] hover:bg-[#3a3a55] text-[#a8a8be] hover:text-white text-[11px] transition-colors cursor-pointer"
                              title="Batal edit"
                            >
                              <span>✕</span>
                            </button>
                          </div>
                        ) : (
                          <div className="flex items-center justify-center gap-1">
                            <button
                              type="button"
                              onClick={() => handleStartRowEdit(row)}
                              className="p-1.5 rounded-lg text-indigo-400 hover:text-white hover:bg-indigo-600/30 transition-colors cursor-pointer"
                              title="Edit seluruh baris transaksi ini"
                            >
                              <span>✏️</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeleteRow(row)}
                              disabled={actionLoading}
                              className="p-1.5 rounded-lg text-rose-400 hover:text-white hover:bg-rose-500/30 transition-colors cursor-pointer"
                              title="Hapus baris transaksi ini"
                            >
                              <span>🗑️</span>
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="p-4 bg-[#121432] border-t border-indigo-400/20 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-300">
          <div>
            Menampilkan halaman <strong className="text-white font-['JetBrains_Mono']">{page}</strong> dari{' '}
            <strong className="text-white font-['JetBrains_Mono']">{totalPages}</strong> (
            <span className="font-['JetBrains_Mono'] text-cyan-300">{totalRows.toLocaleString('id-ID')}</span> total transaksi)
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="btn-secondary text-xs px-3 py-1.5 disabled:opacity-40 cursor-pointer"
            >
              ← Sebelumnya
            </button>
            <span className="px-2 font-['JetBrains_Mono'] text-[11px] text-white">
              {page} / {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="btn-secondary text-xs px-3 py-1.5 disabled:opacity-40 cursor-pointer"
            >
              Berikutnya →
            </button>
          </div>
        </div>
      </div>

      {/* ─── Modal Tambah Data Baru ──────────────────────────────── */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#0F1129]/80 backdrop-blur-sm animate-fadeIn">
          <div className="card-glass bg-[#181B3E] border border-indigo-400/30 w-full max-w-xl rounded-2xl shadow-2xl p-6 overflow-hidden">
            <div className="flex items-center justify-between border-b border-indigo-400/20 pb-3 mb-4">
              <div>
                <h3 className="font-['Plus_Jakarta_Sans'] text-lg font-bold tracking-tight text-white flex items-center gap-2">
                  <span>➕</span>
                  <span>Tambah Data Transaksi Baru</span>
                </h3>
                <p className="text-xs text-slate-300 mt-0.5">
                  Isi data sesuai kolom dataset. Metrik KPI & visualisasi akan otomatis diperbarui.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="text-[#a8a8be] hover:text-white p-1 rounded-lg hover:bg-[#2a2a45] transition-colors cursor-pointer"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveNewRow} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-[60vh] overflow-y-auto pr-1">
                {columns.map((col) => {
                  const inputType = getColumnInputType(col)
                  return (
                    <div key={col} className="space-y-1">
                      <label className="text-[11px] font-semibold text-[#a8a8be] capitalize flex items-center justify-between">
                        <span>{col.replace(/_/g, ' ')}</span>
                        <span className="text-[10px] text-[#6b7280] lowercase">({inputType})</span>
                      </label>
                      <input
                        type={inputType}
                        required={col !== 'diskon' && col !== 'catatan'}
                        value={newRowForm[col] ?? ''}
                        onChange={(e) => {
                          const val = e.target.value
                          setNewRowForm((prev) => {
                            const next = { ...prev, [col]: val }
                            // Auto kalkulasi total = jumlah * harga jika tersedia
                            if ((col === 'jumlah' || col === 'harga') && 'total' in next) {
                              const j = parseFloat(col === 'jumlah' ? val : next['jumlah'])
                              const h = parseFloat(col === 'harga' ? val : next['harga'])
                              if (!isNaN(j) && !isNaN(h)) {
                                next['total'] = j * h
                              }
                            }
                            return next
                          })
                        }}
                        placeholder={`Masukkan ${col.replace(/_/g, ' ')}`}
                        className="input-field text-xs py-2 px-3 w-full bg-[#16162a] border-[#2a2a45] text-white rounded-lg focus:border-indigo-500"
                      />
                    </div>
                  )
                })}
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-[#2a2a45]/60">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl text-xs font-medium text-[#a8a8be] hover:text-white hover:bg-[#2a2a45] transition-colors cursor-pointer"
                >
                  Batal
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="btn-primary text-xs px-5 py-2.5 rounded-xl font-semibold shadow-lg shadow-indigo-600/30 flex items-center gap-2 cursor-pointer"
                >
                  {actionLoading ? (
                    <>
                      <span className="animate-spin text-sm">⏳</span>
                      <span>Menyimpan...</span>
                    </>
                  ) : (
                    <>
                      <span>💾</span>
                      <span>Simpan Transaksi</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
