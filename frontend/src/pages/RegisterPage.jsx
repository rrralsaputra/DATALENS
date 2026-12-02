import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabaseClient'
import toast, { Toaster } from 'react-hot-toast'

export default function RegisterPage() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [sessionWarning, setSessionWarning] = useState(null)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSessionWarning(null)

    if (password.length < 6) {
      toast.error('Kata sandi minimal 6 karakter')
      return
    }

    const cleanEmail = email.trim().toLowerCase()
    const cleanName = name.trim()

    setIsSubmitting(true)
    try {
      const { data, error } = await supabase.auth.signUp({
        email: cleanEmail,
        password,
        options: {
          data: {
            full_name: cleanName,
          },
        },
      })

      if (error) {
        toast.error(error.message || 'Pendaftaran gagal')
        setIsSubmitting(false)
        return
      }

      // Supabase user already registered
      if (data?.user?.identities?.length === 0) {
        toast.error('Email ini sudah terdaftar. Silakan masuk.')
        setIsSubmitting(false)
        return
      }

      // Evaluasi apakah session berhasil terbit
      if (!data?.session) {
        // Konfirmasi email masih aktif di Supabase: TIDAK ADA TOKEN / SESSION
        const warningMsg =
          'Akun berhasil dibuat, namun konfirmasi email masih aktif di pengaturan Supabase sehingga sesi belum aktif'
        setSessionWarning(warningMsg)
        toast.error(warningMsg, { duration: 8000 })
        // Jangan arahkan ke dashboard tanpa token!
        setIsSubmitting(false)
        return
      }

      // Sesi langsung aktif (Auto-confirm aktif di Supabase)
      await supabase.auth.setSession(data.session)
      toast.success('Pendaftaran berhasil! Mengalihkan ke dashboard...')
      setTimeout(() => navigate('/dashboard'), 800)
    } catch (err) {
      toast.error('Terjadi kesalahan sistem saat mendaftar. Silakan coba lagi.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <>
      <Toaster />
      <div className="min-h-screen bg-[#0F1129] text-slate-100 flex flex-col justify-center items-center px-4 py-8 sm:py-12 relative overflow-hidden selection:bg-[#7C3AED] selection:text-white">
        <div className="absolute top-1/4 -left-32 w-96 h-96 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-1/4 -right-32 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="w-full max-w-md relative z-10">
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-xs font-medium text-[#a8a8be] hover:text-white transition-colors mb-4 group"
          >
            <span className="transition-transform group-hover:-translate-x-1">←</span>
            Kembali ke Beranda
          </Link>

          <div className="card-glass bg-[#181B3E] p-7 sm:p-9 border border-indigo-400/25 shadow-2xl rounded-2xl">
            <div className="text-center mb-7">
              <Link to="/" className="inline-flex items-center gap-2.5 mb-3 group">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-amber-400 flex items-center justify-center font-bold text-lg text-white shadow-md shadow-indigo-500/20 group-hover:scale-105 transition-transform">
                  DL
                </div>
                <span className="font-['Plus_Jakarta_Sans'] text-2xl font-bold tracking-tight text-white">
                  DataLens
                </span>
              </Link>
              <h1 className="font-['Plus_Jakarta_Sans'] text-2xl sm:text-3xl font-bold tracking-tight text-white mb-1.5">
                Mulai Perjalanan Datamu
              </h1>
              <p className="text-xs sm:text-sm text-[#a8a8be]">
                Buat akun untuk memahami data bisnis dengan lebih tenang dan mudah
              </p>
            </div>

            {sessionWarning && (
              <div className="mb-5 p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs leading-relaxed space-y-2">
                <div className="flex items-center gap-2 font-semibold text-amber-300">
                  <span>⚠️</span>
                  <span>Perhatian: Verifikasi Email Diperlukan</span>
                </div>
                <p>{sessionWarning}.</p>
                <p className="text-[11px] text-amber-300/80">
                  Silakan periksa kotak masuk/spam email Anda untuk tautan konfirmasi, atau nonaktifkan pilihan
                  <code className="bg-amber-950/60 px-1 py-0.5 rounded mx-1 text-amber-100">Confirm email</code>
                  di Supabase Dashboard (Auth &gt; Providers &gt; Email) agar akun baru langsung aktif.
                </p>
                <div className="pt-2">
                  <Link
                    to="/login"
                    className="inline-block text-xs px-3 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-200 font-semibold border border-amber-500/40 transition-colors"
                  >
                    Lanjut ke Halaman Masuk →
                  </Link>
                </div>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#a8a8be] uppercase tracking-wider mb-1.5">
                  Nama Lengkap / Nama Bisnis
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Contoh: Kopi Kawan Lama"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#a8a8be] uppercase tracking-wider mb-1.5">
                  Alamat Email
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="nama@tokomu.com"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#a8a8be] uppercase tracking-wider mb-1.5">
                  Kata Sandi
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimal 6 karakter"
                  className="input-field"
                />
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="btn-primary w-full py-3 mt-1 rounded-xl shadow-lg shadow-indigo-600/25 flex items-center justify-center cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Mendaftarkan...' : 'Daftar & Buat Workspace'}
              </button>
            </form>

            <div className="mt-6 pt-5 border-t border-[#2a2a45]/70 text-center text-xs text-[#a8a8be]">
              Sudah punya akun?{' '}
              <Link
                to="/login"
                className="text-indigo-400 font-semibold hover:text-indigo-300 hover:underline transition-colors"
              >
                Masuk di sini
              </Link>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
