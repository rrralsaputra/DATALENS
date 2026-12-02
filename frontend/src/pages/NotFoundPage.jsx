import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <div className="min-h-screen bg-[#0F1129] text-slate-100 flex flex-col justify-center items-center px-4 py-12 text-center selection:bg-[#7C3AED] selection:text-white">
      <div className="card-glass p-10 max-w-md w-full">
        <div className="text-4xl mb-4">🧭</div>
        <h1 className="font-['Plus_Jakarta_Sans'] text-3xl font-bold tracking-tight mb-3 text-white">
          Halaman Tidak Ditemukan
        </h1>
        <p className="text-sm text-[#a8a8be] mb-6 leading-relaxed">
          Wah, sepertinya halaman yang kamu tuju belum ada atau telah dipindahkan.
          Santai, data dan transaksimu tetap aman kok!
        </p>
        <Link to="/" className="btn-primary inline-flex text-sm">
          Kembali ke Beranda
        </Link>
      </div>
    </div>
  )
}
