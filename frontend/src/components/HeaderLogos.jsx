import { Link } from 'react-router-dom'
import logoSurabaya from '../assets/logos/logo-surabaya.png'
import logoBps from '../assets/logos/logo-bps.jpg'
import logoProjectDataLens from '../assets/logos/logo-project-datalens.png'

/**
 * HeaderLogos — Menampilkan tiga logo resmi kolaborasi (Pemkot Surabaya, BPS, Project DataLens)
 * di header navbar dengan kontainer putih rapi agar tetap kontras di latar gelap.
 */
export default function HeaderLogos({ compact = false }) {
  const imgHeight = compact ? 'h-5 sm:h-7' : 'h-6 sm:h-8'

  return (
    <Link
      to="/"
      className="inline-flex items-center gap-2 sm:gap-2.5 bg-white/95 hover:bg-white px-2 sm:px-3 py-1.5 rounded-xl shadow-md border border-indigo-200/40 transition-all shrink-0 max-w-full group"
      title="Project DataLens — Kota Surabaya & BPS"
    >
      <img
        src={logoSurabaya}
        alt="Logo Kota Surabaya"
        className={`${imgHeight} w-auto object-contain shrink-0`}
      />
      <span className="h-5 w-px bg-slate-200 shrink-0" aria-hidden="true" />
      <img
        src={logoBps}
        alt="Logo Badan Pusat Statistik"
        className={`${imgHeight} w-auto object-contain rounded-sm shrink-0`}
      />
      <span className="h-5 w-px bg-slate-200 shrink-0" aria-hidden="true" />
      <img
        src={logoProjectDataLens}
        alt="Logo Project DataLens"
        className={`${imgHeight} w-auto object-contain shrink-0`}
      />
    </Link>
  )
}
