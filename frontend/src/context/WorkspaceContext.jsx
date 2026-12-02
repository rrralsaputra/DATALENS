import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { supabase } from '../lib/supabaseClient'

export const WorkspaceContext = createContext(null)

export function WorkspaceProvider({ children }) {
  const [workspaces, setWorkspaces] = useState([])
  const [activeWorkspaceId, setActiveWorkspaceIdState] = useState(() => {
    return localStorage.getItem('datalens_active_workspace_id') || null
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const setActiveWorkspaceId = useCallback((id) => {
    setActiveWorkspaceIdState(id)
    if (id) {
      localStorage.setItem('datalens_active_workspace_id', id)
    } else {
      localStorage.removeItem('datalens_active_workspace_id')
    }
  }, [])

  const fetchWorkspaces = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      // 1. Cek sesi user yang sedang aktif
      const {
        data: { user },
      } = await supabase.auth.getUser()

      let fetchedList = []

      // 2. Ambil workspace milik user jika ada sesi login
      if (user?.id) {
        const { data: userWorkspaces, error: userWsError } = await supabase
          .from('workspaces')
          .select('*')
          .eq('owner_id', user.id)
          .order('created_at', { ascending: true })

        if (!userWsError && userWorkspaces && userWorkspaces.length > 0) {
          fetchedList = userWorkspaces
        } else {
          // Buat workspace otomatis untuk user baru jika belum punya
          try {
            const { data: newWs, error: newWsErr } = await supabase
              .from('workspaces')
              .insert({
                owner_id: user.id,
                name: 'Workspace Utama',
              })
              .select()

            if (!newWsErr && newWs && newWs.length > 0) {
              fetchedList = newWs
            }
          } catch (createErr) {
            console.warn('Gagal membuat default workspace:', createErr)
          }
        }
      } else {
        // Belum login: jangan ambil workspace milik user lain
        fetchedList = []
      }

      setWorkspaces(fetchedList)

      // 4. Set activeWorkspaceId ke workspace pertama milik user
      if (fetchedList.length > 0) {
        const savedId = localStorage.getItem('datalens_active_workspace_id')
        const matched = fetchedList.find((w) => w.id === savedId)

        if (matched) {
          setActiveWorkspaceId(matched.id)
        } else {
          // Ambil workspace pertama
          setActiveWorkspaceId(fetchedList[0].id)
        }
      } else {
        // Fallback jika database Supabase belum memiliki baris workspace sama sekali
        console.warn('Tidak ada workspace ditemukan di Supabase.')
      }
    } catch (err) {
      console.error('Gagal mengambil workspace dari Supabase:', err)
      setError(err.message || 'Gagal memuat workspace.')
    } finally {
      setLoading(false)
    }
  }, [setActiveWorkspaceId])

  useEffect(() => {
    fetchWorkspaces()

    // Listen to Supabase auth state changes
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(() => {
      fetchWorkspaces()
    })

    return () => {
      subscription?.unsubscribe()
    }
  }, [fetchWorkspaces])

  const activeWorkspace =
    workspaces.find((w) => w.id === activeWorkspaceId) || workspaces[0] || null

  const value = {
    workspaces,
    activeWorkspaceId,
    activeWorkspace,
    setActiveWorkspaceId,
    refreshWorkspaces: fetchWorkspaces,
    loading,
    error,
  }

  return (
    <WorkspaceContext.Provider value={value}>
      {children}
    </WorkspaceContext.Provider>
  )
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext)
  if (!context) {
    throw new Error('useWorkspace must be used within a WorkspaceProvider')
  }
  return context
}

export default WorkspaceContext
