/**
 * DataLens — LandingPage.jsx
 * page-type: software  |  site-kind: software  |  page: AI analytics SaaS for UMKM
 * Design: Deep Midnight Navy (#141538) bg · Soft Lavender accents · white rounded cards
 * Buttons: h-12 / px-7 py-3.5 / text-base font-bold · gap-4
 */
import { useState } from 'react'
import { Link } from 'react-router-dom'
import HeaderLogos from '../components/HeaderLogos.jsx'

/* ── inline SVG icons ─────────────────────────────────────────── */
function IconSparkle({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <path d="M12 2l1.09 4.26L17.5 7.5l-4.41 1.09L12 13l-1.09-4.41L6.5 7.5l4.41-1.24L12 2z"/>
      <path opacity=".4" d="M18.5 15l.75 2.75L22 18.5l-2.75.75L18.5 22l-.75-2.75L15 18.5l2.75-.75L18.5 15zM5.5 2l.5 2L8 5l-2 .5L5.5 8l-.5-2.5L3 5l2.5-.5L5.5 2z"/>
    </svg>
  )
}

function IconChat({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"/>
    </svg>
  )
}

function IconBarChart({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <rect x="3" y="12" width="4" height="9" rx="1" opacity=".5"/>
      <rect x="10" y="7" width="4" height="14" rx="1" opacity=".75"/>
      <rect x="17" y="3" width="4" height="18" rx="1"/>
    </svg>
  )
}

function IconShield({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <path d="M12 2l8 3v6c0 5.25-3.5 10.25-8 11.5C7.5 21.25 4 16.25 4 11V5l8-3z" opacity=".2"/>
      <path d="M10.5 13.5l-2-2-1.5 1.5 3.5 3.5 6-6-1.5-1.5-4.5 4.5z"/>
    </svg>
  )
}

function IconEdit({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
    </svg>
  )
}

function IconExport({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3M3 17v3a2 2 0 002 2h14a2 2 0 002-2v-3M17 7l-5-5-5 5"/>
    </svg>
  )
}

function IconBroom({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <path d="M4 20l5-9h6l5 9H4z" opacity=".25"/>
      <path d="M9 11V5a3 3 0 016 0v6H9zm3-9a1 1 0 00-1 1v2h2V3a1 1 0 00-1-1z"/>
    </svg>
  )
}

function IconArrow({ className = 'w-5 h-5' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <path strokeLinecap="round" strokeLinejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3"/>
    </svg>
  )
}

/* ── Mini Dashboard Mock ──────────────────────────────────────── */
function DashboardMock() {
  return (
    <div className="w-full h-full flex flex-col gap-3 p-4 select-none" style={{ background: '#141538' }}>
      {/* KPI row */}
      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-2xl p-4 shadow-sm border border-indigo-400/20" style={{ background: 'rgba(28,30,78,0.9)' }}>
          <p className="text-[10px] font-semibold text-[#A78BFA] uppercase tracking-wider mb-1">Total Omzet</p>
          <p className="text-xl font-bold text-white">Rp 48,2 Jt</p>
          <p className="text-[10px] text-emerald-400 font-semibold mt-1">▲ 12% vs bulan lalu</p>
        </div>
        <div className="rounded-2xl p-4 shadow-sm border border-indigo-400/20" style={{ background: 'rgba(28,30,78,0.9)' }}>
          <p className="text-[10px] font-semibold text-[#A78BFA] uppercase tracking-wider mb-1">Produk Terlaris</p>
          <p className="text-xl font-bold text-white">Latte</p>
          <p className="text-[10px] text-[#C4B5FD] font-semibold mt-1">843 transaksi</p>
        </div>
      </div>

      {/* Bar chart mock */}
      <div className="rounded-2xl p-4 flex-1 shadow-sm border border-indigo-400/20" style={{ background: 'rgba(28,30,78,0.9)' }}>
        <p className="text-[10px] font-bold text-[#C4B5FD] mb-3">Penjualan per Hari</p>
        <div className="flex items-end gap-1.5 h-16">
          {[55, 70, 45, 85, 60, 90, 75, 50, 80, 65, 95, 70, 55, 88].map((h, i) => (
            <div
              key={i}
              className="flex-1 rounded-t-sm transition-all duration-300"
              style={{
                height: `${h}%`,
                background: i === 11 ? '#7C3AED' : i === 6 ? '#A78BFA' : '#3730a3',
              }}
            />
          ))}
        </div>
        <div className="flex justify-between mt-1.5">
          <span className="text-[9px] text-[#A78BFA]">1 Nov</span>
          <span className="text-[9px] text-[#A78BFA]">30 Nov</span>
        </div>
      </div>

      {/* Ask Your Data box */}
      <div className="bg-[#141538] rounded-2xl p-3.5">
        <div className="flex items-center gap-2 mb-2.5">
          <div className="w-5 h-5 rounded-full bg-gradient-to-tr from-violet-500 to-amber-400 flex items-center justify-center">
            <IconChat className="w-2.5 h-2.5 text-white" />
          </div>
          <span className="text-[10px] font-bold text-violet-300">Ask Your Data · Gemini AI</span>
        </div>
        <div className="bg-[#1e1b4b] rounded-xl px-3 py-2 mb-2">
          <p className="text-[10px] text-[#C4B5FD]">Menu kopi apa yang paling laris minggu ini?</p>
        </div>
        <div className="flex gap-2 items-start">
          <div className="w-4 h-4 rounded-full bg-violet-500 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-[10px] text-white font-semibold">Latte adalah produk paling laris</p>
            <p className="text-[9px] text-[#a8a8be] mt-0.5">843 cangkir terjual, omzet Rp 12,6 jt · berdasarkan 1.240 baris data</p>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ── Watermark SVG background ─────────────────────────────────── */
function WatermarkBg() {
  return (
    <svg
      aria-hidden="true"
      className="absolute inset-0 w-full h-full pointer-events-none"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
          <path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(196,181,253,0.06)" strokeWidth="0.5"/>
        </pattern>
        <pattern id="sparkles" width="120" height="120" patternUnits="userSpaceOnUse">
          <circle cx="60" cy="20" r="1" fill="rgba(196,181,253,0.12)"/>
          <circle cx="20" cy="80" r="0.75" fill="rgba(196,181,253,0.1)"/>
          <circle cx="100" cy="90" r="1.25" fill="rgba(167,139,250,0.08)"/>
          <line x1="10" y1="10" x2="20" y2="20" stroke="rgba(196,181,253,0.07)" strokeWidth="0.5"/>
          <line x1="90" y1="30" x2="110" y2="50" stroke="rgba(196,181,253,0.07)" strokeWidth="0.5"/>
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill="url(#grid)"/>
      <rect width="100%" height="100%" fill="url(#sparkles)"/>
    </svg>
  )
}

/* ── Feature Card ────────────────────────────────────────────── */
function FeatureCard({ icon: Icon, iconColor, iconBg, title, desc }) {
  return (
    <div className="rounded-2xl overflow-hidden shadow-sm hover:shadow-indigo-500/20 hover:-translate-y-0.5 transition-all duration-300 border border-indigo-400/20 group" style={{ background: 'rgba(28,30,78,0.85)', backdropFilter: 'blur(16px)' }}>
      <div className={`${iconBg} flex items-center justify-center py-7`}>
        <div className="w-12 h-12 rounded-xl flex items-center justify-center shadow-md" style={{ background: iconColor }}>
          <Icon className="w-6 h-6 text-white" />
        </div>
      </div>
      <div className="p-5">
        <h3 className="text-base font-bold text-white mb-2">{title}</h3>
        <p className="text-sm text-[#CBD5E1] leading-relaxed">{desc}</p>
      </div>
    </div>
  )
}

/* ── Main Component ──────────────────────────────────────────── */
const FILTERS = ['Semua Fitur', 'Kedai Kopi & F&B', 'Jasa Laundry', 'Retail & Logistik']

const FEATURES = [
  {
    icon: IconBroom,
    iconColor: 'linear-gradient(135deg, #7C3AED, #A78BFA)',
    iconBg: 'bg-[#EDE9FE]',
    title: 'Auto Pandas Cleaning',
    desc: 'Deteksi typo, duplikat, dan nilai kosong secara otomatis. Kamu yang setuju atau tolak rekomendasinya.',
    tags: ['Semua Fitur', 'Kedai Kopi & F&B', 'Jasa Laundry', 'Retail & Logistik'],
  },
  {
    icon: IconChat,
    iconColor: 'linear-gradient(135deg, #2563EB, #7C3AED)',
    iconBg: 'bg-[#EFF6FF]',
    title: 'Ask Your Data — Gemini AI',
    desc: 'Tanya langsung ke datamu: "Menu apa paling laris?" AI menjawab berdasarkan angka, bukan mengarang.',
    tags: ['Semua Fitur', 'Kedai Kopi & F&B'],
  },
  {
    icon: IconEdit,
    iconColor: 'linear-gradient(135deg, #059669, #34D399)',
    iconBg: 'bg-[#ECFDF5]',
    title: 'Live Data Editor',
    desc: 'Edit, tambah, atau hapus baris transaksi langsung di tabel. Grafik otomatis diperbarui seketika.',
    tags: ['Semua Fitur', 'Jasa Laundry', 'Retail & Logistik'],
  },
  {
    icon: IconBarChart,
    iconColor: 'linear-gradient(135deg, #D97706, #FCD34D)',
    iconBg: 'bg-[#FFFBEB]',
    title: 'Visualisasi Recharts',
    desc: 'Grafik batang, garis, dan pie interaktif yang langsung merespons setiap perubahan data.',
    tags: ['Semua Fitur', 'Kedai Kopi & F&B', 'Retail & Logistik'],
  },
  {
    icon: IconShield,
    iconColor: 'linear-gradient(135deg, #7C3AED, #2563EB)',
    iconBg: 'bg-[#EDE9FE]',
    title: 'Keamanan Supabase RLS',
    desc: 'Data setiap akun terisolasi penuh dengan Row Level Security. Kamu satu-satunya yang melihat datamu.',
    tags: ['Semua Fitur', 'Jasa Laundry', 'Retail & Logistik'],
  },
  {
    icon: IconExport,
    iconColor: 'linear-gradient(135deg, #DC2626, #F87171)',
    iconBg: 'bg-[#FEF2F2]',
    title: 'Ekspor Laporan PDF',
    desc: 'Unduh ringkasan analitik, narasi AI, dan grafik siap pakai langsung sebagai file PDF.',
    tags: ['Semua Fitur', 'Kedai Kopi & F&B', 'Jasa Laundry', 'Retail & Logistik'],
  },
]

export default function LandingPage() {
  const [activeFilter, setActiveFilter] = useState('Semua Fitur')

  const visibleFeatures = FEATURES.filter(f => f.tags.includes(activeFilter))

  return (
    <div
      className="min-h-screen text-[#f1f1f6] flex flex-col selection:bg-violet-600 selection:text-white"
      style={{ background: '#141538' }}
    >
      {/* ── Watermark bg (absolute, behind everything) */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <WatermarkBg />
      </div>

      {/* ════════════════════════════════════════
          NAVBAR
      ════════════════════════════════════════ */}
      <nav className="sticky top-0 z-50 border-b border-[#2a2a55]/70 backdrop-blur-xl"
        style={{ background: 'rgba(20,21,56,0.85)' }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 sm:py-4 flex flex-wrap sm:flex-nowrap items-center justify-between gap-3 sm:gap-6">

          {/* Logo */}
          <HeaderLogos />

          {/* Nav links — desktop centre */}
          <div className="hidden md:flex items-center gap-8 text-sm font-semibold text-[#C4B5FD]">
            <a href="#fitur" className="hover:text-white transition-colors">Fitur</a>
            <a href="#ask-data" className="hover:text-white transition-colors">Ask Your Data</a>
            <a href="#cara-kerja" className="hover:text-white transition-colors">Cara Kerja</a>
          </div>

          {/* CTA buttons */}
          <div className="flex items-center gap-4">
            <Link
              to="/login"
              className="hidden sm:inline-flex items-center justify-center h-12 px-7 rounded-full text-base font-bold text-[#C4B5FD] border-2 border-[#4C1D95] hover:bg-[#4C1D95]/30 hover:text-white transition-all duration-200"
            >
              Masuk
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-full text-base font-bold text-white shadow-lg hover:shadow-violet-500/40 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
              style={{ background: 'linear-gradient(135deg, #6D28D9, #7C3AED)' }}
            >
              Mulai Gratis
              <IconArrow className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </nav>

      {/* ════════════════════════════════════════
          HERO — split rounded card
      ════════════════════════════════════════ */}
      <section className="relative flex-1 flex flex-col items-center justify-center px-4 md:px-6 pt-16 pb-20">
        <div className="w-full max-w-7xl mx-auto">

          {/* Pill badge */}
          <div className="flex justify-center mb-8">
            <div className="inline-flex items-center gap-2.5 px-5 py-2.5 rounded-full border border-[#4C1D95]/60 text-sm font-semibold text-[#C4B5FD]"
              style={{ background: 'rgba(109,40,217,0.12)' }}>
              <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse flex-shrink-0" />
              <IconSparkle className="w-4 h-4 text-amber-400" />
              Didukung Gemini AI · Gratis untuk UMKM
            </div>
          </div>

          {/* Split hero card */}
          <div className="rounded-3xl overflow-hidden shadow-2xl shadow-black/40 flex flex-col lg:flex-row min-h-[540px]">

            {/* LEFT — glassmorphic dark, 45% */}
            <div className="flex flex-col justify-between p-8 md:p-12 lg:w-[45%] border-r border-indigo-400/10" style={{ background: 'rgba(28,30,78,0.92)', backdropFilter: 'blur(20px)' }}>
              <div>
                <h1 className="font-['Plus_Jakarta_Sans'] text-3xl sm:text-4xl xl:text-5xl font-bold text-white leading-[1.1] mb-6">
                  Tanya Datamu,{' '}
                  <span className="text-[#C4B5FD] italic">Lihat Grafiknya,</span>{' '}
                  Ambil Keputusan Bisnis
                </h1>
                <p className="text-[#CBD5E1] text-base md:text-lg leading-relaxed mb-8 max-w-md">
                  Unggah file penjualan tokomu — DataLens otomatis membersihkan data, menghitung KPI,
                  dan menjawab pertanyaanmu dalam Bahasa Indonesia. Tanpa rumus, tanpa statistik.
                </p>

                {/* Dashed arrow pointing right (desktop) / down (mobile) */}
                <div className="hidden lg:block mb-6">
                  <svg width="80" height="40" viewBox="0 0 80 40" fill="none">
                    <path d="M4 20 Q 40 4 72 20" stroke="#C4B5FD" strokeWidth="2" strokeDasharray="6 4" fill="none"/>
                    <path d="M66 15 L74 20 L66 25" stroke="#C4B5FD" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none"/>
                  </svg>
                </div>

                {/* CTA buttons */}
                <div className="flex flex-col sm:flex-row gap-4">
                  <Link
                    to="/login"
                    className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-full text-base font-bold text-white shadow-lg hover:shadow-violet-500/40 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                    style={{ background: 'linear-gradient(135deg, #6D28D9, #7C3AED)' }}
                  >
                    <IconSparkle className="w-4 h-4" />
                    Mulai Analisis Gratis
                  </Link>
                  <a
                    href="https://github.com/rrralsaputra"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-full text-base font-bold text-[#C4B5FD] border-2 border-[#4C1D95] hover:bg-[#4C1D95]/30 hover:text-white transition-all duration-200"
                  >
                    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="currentColor">
                      <path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/>
                    </svg>
                    Lihat GitHub
                  </a>
                </div>
              </div>

              {/* Trust badges */}
              <div className="mt-8 flex flex-wrap gap-3">
                {['✓ Gratis Selamanya', '✓ CSV & XLSX', '✓ Data Privat 100%'].map(b => (
                  <span key={b} className="inline-flex items-center text-xs font-semibold text-[#C4B5FD] bg-indigo-500/15 border border-indigo-400/30 px-3 py-1 rounded-full">
                    {b}
                  </span>
                ))}
              </div>
            </div>

            {/* RIGHT — dark navy bg, 55%, dashboard mock */}
            <div
              className="lg:w-[55%] flex items-center justify-center p-6 md:p-8 min-h-[400px] lg:min-h-0"
              style={{ background: 'rgba(20,21,56,0.98)' }}
            >
              {/* Browser chrome frame */}
              <div className="w-full max-w-lg rounded-2xl shadow-xl overflow-hidden border border-indigo-400/30" style={{ background: 'rgba(28,30,78,0.95)' }}>
                {/* Fake browser bar */}
                <div className="flex items-center gap-2 px-4 py-3 border-b border-indigo-400/20" style={{ background: 'rgba(20,21,56,0.9)' }}>
                  <div className="w-3 h-3 rounded-full bg-red-400" />
                  <div className="w-3 h-3 rounded-full bg-amber-400" />
                  <div className="w-3 h-3 rounded-full bg-green-400" />
                  <div className="flex-1 ml-3 rounded-full px-3 py-1 text-[10px] text-[#A78BFA] border border-indigo-400/30" style={{ background: 'rgba(28,30,78,0.8)' }}>
                    app.datalens.id/dashboard
                  </div>
                </div>
                {/* Dashboard content */}
                <div style={{ height: '340px' }}>
                  <DashboardMock />
                </div>
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* ════════════════════════════════════════
          ASK YOUR DATA + LIVE EDITOR SECTION
      ════════════════════════════════════════ */}
      <section id="ask-data" className="relative py-24 px-4 md:px-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-14">
            <span className="inline-flex items-center gap-2 text-sm font-bold text-[#A78BFA] uppercase tracking-widest mb-4">
              <IconSparkle className="w-4 h-4" /> Fitur Unggulan
            </span>
            <h2 className="font-['Plus_Jakarta_Sans'] text-3xl md:text-4xl xl:text-5xl font-bold text-white mb-5">
              Dua Fitur yang Mengubah Cara Kerja
            </h2>
            <p className="text-[#A78BFA] text-lg max-w-2xl mx-auto leading-relaxed">
              Tanya data dalam bahasa biasa, atau edit langsung di tabel — grafik ikut berubah seketika.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

            {/* Ask Your Data panel */}
            <div className="rounded-3xl overflow-hidden border border-[#2a2a55]" style={{ background: '#1a1b4b' }}>
              <div className="px-8 pt-8 pb-6">
                <div className="flex items-center gap-3 mb-6">
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center shadow-md"
                    style={{ background: 'linear-gradient(135deg, #7C3AED, #2563EB)' }}>
                    <IconChat className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <p className="text-base font-bold text-white">Ask Your Data</p>
                    <p className="text-xs text-[#A78BFA]">Powered by Gemini AI</p>
                  </div>
                </div>

                <div className="space-y-3">
                  {[
                    { q: 'Menu kopi apa yang paling laris minggu ini?', a: 'Latte — 843 cangkir, omzet Rp 12,6 jt. Data dari 1.240 transaksi.' },
                    { q: 'Hari apa penjualan biasanya paling sepi?', a: 'Senin — rata-rata hanya 42 transaksi, 38% di bawah rata-rata harian.' },
                  ].map(({ q, a }, i) => (
                    <div key={i}>
                      <div className="flex justify-end mb-2">
                        <div className="max-w-[75%] bg-[#4C1D95] text-white text-sm px-4 py-2.5 rounded-2xl rounded-tr-sm">
                          {q}
                        </div>
                      </div>
                      <div className="flex gap-2.5">
                        <div className="w-7 h-7 rounded-full flex-shrink-0 flex items-center justify-center mt-0.5"
                          style={{ background: 'linear-gradient(135deg, #7C3AED, #2563EB)' }}>
                          <IconSparkle className="w-3.5 h-3.5 text-white" />
                        </div>
                        <div className="max-w-[80%] text-sm text-[#E9D5FF] leading-relaxed bg-[#2a2a55] px-4 py-2.5 rounded-2xl rounded-tl-sm">
                          {a}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-6 flex gap-2">
                  <input
                    readOnly
                    value="Produk mana yang perlu restock segera?"
                    className="flex-1 bg-[#2a2a55] text-sm text-[#C4B5FD] px-4 py-3 rounded-full border border-[#4C1D95]/60 outline-none cursor-default"
                  />
                  <button className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0"
                    style={{ background: 'linear-gradient(135deg, #6D28D9, #7C3AED)' }}>
                    <IconArrow className="w-4 h-4 text-white" />
                  </button>
                </div>
              </div>
            </div>

            {/* Live Data Editor panel */}
            <div className="rounded-3xl overflow-hidden border border-indigo-400/20" style={{ background: 'rgba(28,30,78,0.88)', backdropFilter: 'blur(16px)' }}>
              <div className="px-8 pt-8 pb-6">
                <div className="flex items-center gap-3 mb-6">
                  <div className="w-10 h-10 rounded-xl flex items-center justify-center shadow-md"
                    style={{ background: 'linear-gradient(135deg, #059669, #34D399)' }}>
                    <IconEdit className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <p className="text-base font-bold text-white">Live Data Editor</p>
                    <p className="text-xs text-[#A78BFA]">Edit baris · grafik langsung berubah</p>
                  </div>
                </div>

                {/* Table mock */}
                <div className="rounded-xl border border-indigo-400/20 overflow-hidden text-sm">
                  <table className="w-full">
                    <thead>
                      <tr style={{ background: 'rgba(20,21,56,0.8)' }}>
                        {['Tanggal', 'Produk', 'Qty', 'Total', 'Aksi'].map(h => (
                          <th key={h} className="px-3 py-2.5 text-left text-xs font-bold text-[#A78BFA] first:pl-4">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {[
                        ['24 Nov', 'Latte', '12', 'Rp 180k', false],
                        ['24 Nov', 'Espresso', '8', 'Rp 96k', true],
                        ['23 Nov', 'Cappuccino', '15', 'Rp 225k', false],
                      ].map(([d, p, q, t, editing], i) => (
                        <tr key={i} className={`border-t border-indigo-400/10 ${editing ? 'bg-indigo-950/50' : 'hover:bg-indigo-500/5'}`}>
                          <td className="px-4 py-2.5 text-[#CBD5E1] text-xs">{d}</td>
                          <td className="px-3 py-2.5">
                            {editing
                              ? <span className="bg-[#1e1b4b] border-2 border-violet-400 rounded-lg px-2 py-1 text-white font-semibold text-xs">{p}</span>
                              : <span className="text-white font-semibold text-xs">{p}</span>
                            }
                          </td>
                          <td className="px-3 py-2.5 text-[#CBD5E1] text-xs">{q}</td>
                          <td className="px-3 py-2.5 font-semibold text-white text-xs">{t}</td>
                          <td className="px-3 py-2.5">
                            <div className="flex gap-1.5">
                              <button className="w-6 h-6 rounded-lg flex items-center justify-center bg-indigo-500/20 text-[#A78BFA] hover:bg-indigo-500/40 transition-colors">
                                <IconEdit className="w-3 h-3" />
                              </button>
                              <button className="w-6 h-6 rounded-lg flex items-center justify-center bg-red-500/15 text-red-400 hover:bg-red-500/30 transition-colors">
                                <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12"/>
                                </svg>
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Add row button */}
                <button className="mt-4 w-full h-10 rounded-xl border-2 border-dashed border-indigo-400/40 text-[#A78BFA] text-sm font-bold hover:bg-indigo-500/10 transition-colors flex items-center justify-center gap-2">
                  <span className="text-lg leading-none">+</span> Tambah Baris Data Baru
                </button>

                <p className="text-center text-xs text-[#A78BFA] mt-3 font-semibold">
                  ↑ Grafik & KPI diperbarui otomatis setelah setiap perubahan
                </p>
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* ════════════════════════════════════════
          FEATURES GRID with pill filters
      ════════════════════════════════════════ */}
      <section id="fitur" className="relative py-24 px-4 md:px-6">
        <div className="max-w-7xl mx-auto">

          <div className="text-center mb-10">
            <span className="inline-flex items-center gap-2 text-sm font-bold text-[#A78BFA] uppercase tracking-widest mb-4">
              <IconBarChart className="w-4 h-4" /> Semua Fitur
            </span>
            <h2 className="font-['Plus_Jakarta_Sans'] text-3xl md:text-4xl font-bold text-white mb-5">
              Satu Platform untuk Semua Kebutuhan UMKM
            </h2>
          </div>

          {/* Pill filter tabs */}
          <div className="flex flex-wrap justify-center gap-3 mb-10">
            {FILTERS.map(f => (
              <button
                key={f}
                onClick={() => setActiveFilter(f)}
                className={`h-11 px-6 rounded-full text-sm font-semibold transition-all duration-200 border-2 ${
                  activeFilter === f
                    ? 'text-white border-transparent shadow-lg'
                    : 'text-[#A78BFA] border-[#2a2a55] hover:border-[#4C1D95] hover:text-white bg-transparent'
                }`}
                style={activeFilter === f ? { background: 'linear-gradient(135deg, #6D28D9, #7C3AED)' } : {}}
              >
                {f}
              </button>
            ))}
          </div>

          {/* Feature cards grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {visibleFeatures.map(({ icon, iconColor, iconBg, title, desc }) => (
              <FeatureCard
                key={title}
                icon={icon}
                iconColor={iconColor}
                iconBg={iconBg}
                title={title}
                desc={desc}
              />
            ))}
          </div>
        </div>
      </section>

      {/* ════════════════════════════════════════
          HOW IT WORKS
      ════════════════════════════════════════ */}
      <section id="cara-kerja" className="relative py-24 px-4 md:px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-14">
            <h2 className="font-['Plus_Jakarta_Sans'] text-3xl md:text-4xl font-bold text-white mb-5">
              3 Langkah — Dari Data ke Insight
            </h2>
            <p className="text-[#A78BFA] text-lg max-w-xl mx-auto">
              Tidak perlu instalasi, tidak perlu kursus statistik.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              {
                num: '01',
                color: '#7C3AED',
                bg: '#EDE9FE',
                title: 'Unggah File',
                desc: 'Drag & drop file CSV atau XLSX penjualan tokomu — format apapun diterima.',
                icon: IconExport,
              },
              {
                num: '02',
                color: '#2563EB',
                bg: '#EFF6FF',
                title: 'AI Bersihkan & Hitung',
                desc: 'Pandas Engine merapikan data, menghitung KPI, dan membuat grafik otomatis.',
                icon: IconBroom,
              },
              {
                num: '03',
                color: '#059669',
                bg: '#ECFDF5',
                title: 'Tanya & Putuskan',
                desc: 'Tanya pertanyaan bisnis apapun — Gemini AI menjawab berdasarkan angka nyata.',
                icon: IconChat,
              },
            ].map(({ num, color, bg, title, desc, icon: Icon }) => (
              <div key={num} className="relative rounded-3xl p-8 border border-indigo-400/20 shadow-sm hover:shadow-indigo-500/20 hover:-translate-y-0.5 transition-all duration-300" style={{ background: 'rgba(28,30,78,0.85)', backdropFilter: 'blur(16px)' }}>
                <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-6 bg-indigo-500/15 border border-indigo-400/30">
                  <Icon className="w-7 h-7" style={{ color }} />
                </div>
                <div className="absolute top-6 right-6 text-5xl font-bold opacity-[0.07] select-none text-white" style={{ fontFamily: '"Plus Jakarta Sans", sans-serif' }}>
                  {num}
                </div>
                <h3 className="text-xl font-bold text-white mb-3">{title}</h3>
                <p className="text-[#CBD5E1] text-sm leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ════════════════════════════════════════
          CTA CLOSE
      ════════════════════════════════════════ */}
      <section className="relative py-24 px-4 md:px-6">
        <div className="max-w-4xl mx-auto text-center">
          <div className="rounded-3xl p-12 md:p-16 border border-[#2a2a55] overflow-hidden relative"
            style={{ background: 'linear-gradient(135deg, #1a1b4b 0%, #2d1b69 100%)' }}>
            {/* Soft glow */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <div className="w-96 h-96 rounded-full blur-3xl opacity-20"
                style={{ background: 'radial-gradient(#7C3AED, transparent)' }} />
            </div>
            <div className="relative z-10">
              <IconSparkle className="w-10 h-10 text-amber-400 mx-auto mb-6" />
              <h2 className="font-['Plus_Jakarta_Sans'] text-3xl md:text-4xl font-bold text-white mb-5 leading-tight">
                Siap lihat data tokomu{' '}
                <span className="text-[#C4B5FD] italic">berbicara sendiri?</span>
              </h2>
              <p className="text-[#A78BFA] text-lg mb-10 max-w-xl mx-auto">
                Daftar gratis, unggah file pertamamu, dan dapatkan insight bisnis dalam hitungan menit.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center gap-2.5 h-14 px-9 rounded-full text-base font-bold text-white shadow-xl hover:shadow-violet-500/50 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                  style={{ background: 'linear-gradient(135deg, #6D28D9, #7C3AED)' }}
                >
                  <IconSparkle className="w-5 h-5" />
                  Mulai Analisis Gratis
                </Link>
                <a
                  href="https://github.com/rrralsaputra"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2.5 h-14 px-9 rounded-full text-base font-bold text-[#C4B5FD] border-2 border-[#4C1D95] hover:border-[#7C3AED] hover:text-white transition-all duration-200"
                >
                  <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/>
                  </svg>
                  Lihat GitHub
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Footer ──────────────────────────────── */}
      <footer className="border-t border-[#2a2a55]/60 py-10 px-6">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div
              className="w-8 h-8 rounded-xl flex items-center justify-center"
              style={{ background: 'linear-gradient(135deg, #7C3AED 0%, #2563EB 50%, #F59E0B 100%)' }}
            >
              <IconBarChart className="w-4 h-4 text-white" />
            </div>
            <span className="font-['Plus_Jakarta_Sans'] font-bold text-white text-lg">DataLens</span>
          </div>
          <p className="text-xs text-[#52526e] text-center">
            © 2026 DataLens — AI-Powered Business Analytics untuk UMKM Indonesia.
            Dirancang dengan pendekatan Human-Centric.
          </p>
          <div className="flex gap-6 text-xs font-semibold text-[#7a7a95]">
            <Link to="/login" className="hover:text-[#C4B5FD] transition-colors">Masuk</Link>
            <a href="https://github.com/rrralsaputra" target="_blank" rel="noopener noreferrer" className="hover:text-[#C4B5FD] transition-colors">GitHub</a>
          </div>
        </div>
      </footer>

    </div>
  )
}
