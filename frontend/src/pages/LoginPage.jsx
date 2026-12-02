import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabaseClient'
import toast, { Toaster } from 'react-hot-toast'
import { Eye, EyeOff } from 'lucide-react'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState(null)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setIsSubmitting(true)
    setErrorMessage(null)

    const cleanEmail = email.trim().toLowerCase()

    try {
      const { data, error } = await supabase.auth.signInWithPassword({
        email: cleanEmail,
        password: password,
      })

      if (error) {
        let msg = error.message || 'Login gagal'
        if (msg.toLowerCase().includes('email not confirmed')) {
          msg = 'Email belum dikonfirmasi. Silakan periksa inbox email Anda atau nonaktifkan fitur konfirmasi email di Supabase Dashboard.'
        } else if (msg.toLowerCase().includes('invalid login credentials')) {
          msg = 'Email atau kata sandi salah. Jika baru mendaftar, pastikan email sudah dikonfirmasi di Supabase.'
        }
        setErrorMessage(msg)
        toast.error(msg, { duration: 6000 })
      } else {
        if (data?.session) {
          await supabase.auth.setSession(data.session)
        }
        toast.success('Login berhasil! Mengalihkan...')
        navigate('/dashboard')
      }
    } catch (err) {
      const fallbackMsg = 'Terjadi kesalahan sistem saat mencoba masuk.'
      setErrorMessage(fallbackMsg)
      toast.error(fallbackMsg)
    } finally {
      setIsSubmitting(false)
    }
  }

  const togglePasswordVisibility = () => {
    setShowPassword((prev) => !prev)
  }

  return (
    <>
      <Toaster />
      <div className="min-h-screen text-[#f1f1f6] flex flex-col justify-center items-center px-4 py-8 sm:py-12 relative overflow-hidden selection:bg-indigo-600 selection:text-white" style={{ background: '#141538' }}>
        <div className="absolute top-1/4 -left-32 w-96 h-96 bg-indigo-500/8 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-1/4 -right-32 w-96 h-96 bg-violet-500/8 rounded-full blur-3xl pointer-events-none" />
        <div className="w-full max-w-md relative z-10">
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-xs font-medium text-[#A78BFA] hover:text-white transition-colors mb-4 group"
          >
            <span className="transition-transform group-hover:-translate-x-1">←</span>
            Kembali ke Beranda
          </Link>
          <div className="p-7 sm:p-9 shadow-2xl rounded-2xl border border-indigo-400/20" style={{ background: 'rgba(28,30,78,0.9)', backdropFilter: 'blur(20px)' }}>
            <div className="text-center mb-7">
              <Link to="/" className="inline-flex items-center gap-2.5 mb-3 group">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-violet-500 to-amber-400 flex items-center justify-center font-bold text-lg text-white shadow-md shadow-indigo-500/20 group-hover:scale-105 transition-transform">
                  DL
                </div>
                <span className="font-['Plus_Jakarta_Sans'] text-2xl font-bold tracking-tight text-white">
                  DataLens
                </span>
              </Link>
              <h1 className="font-['Plus_Jakarta_Sans'] text-2xl sm:text-3xl font-bold text-white mb-1.5">
                Selamat Datang Kembali
              </h1>
              <p className="text-xs sm:text-sm text-[#A78BFA]">
                Masuk untuk melanjutkan analisis performa tokomu
              </p>
            </div>

            {errorMessage && (
              <div className="mb-5 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs leading-relaxed flex items-start gap-2.5">
                <span className="text-base leading-none">⚠️</span>
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#A78BFA] uppercase tracking-wider mb-1.5">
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
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-semibold text-[#A78BFA] uppercase tracking-wider">
                    Kata Sandi
                  </label>
                  <a href="#lupa" className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors">
                    Lupa sandi?
                  </a>
                </div>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="input-field pr-10"
                  />
                  <button
                    type="button"
                    onClick={togglePasswordVisibility}
                    className="absolute inset-y-0 right-0 flex items-center px-2 text-[#A78BFA] hover:text-white focus-visible:ring-2 focus-visible:ring-[#7C3AED] rounded-md cursor-pointer"
                  >
                    {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                  </button>
                </div>
              </div>
              <button
                type="submit"
                disabled={isSubmitting}
                className="btn-primary w-full py-3.5 mt-1 rounded-xl shadow-lg shadow-indigo-600/25 flex items-center justify-center cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Memproses...' : 'Masuk ke Akun'}
              </button>
            </form>
            <div className="mt-6 pt-5 border-t border-indigo-400/20 text-center text-xs text-[#A78BFA]">
              Belum punya akun?{' '}
              <Link
                to="/register"
                className="text-indigo-400 font-semibold hover:text-indigo-300 hover:underline transition-colors"
              >
                Daftar sekarang
              </Link>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
