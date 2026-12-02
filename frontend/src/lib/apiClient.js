import supabase from './supabaseClient';

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL || 'http://localhost:8000'
).replace(/\/+$/, '');

/**
 * fetchWithAuth - Wrapper around fetch that prepends VITE_API_URL (or http://localhost:8000)
 * and injects Supabase JWT token into Authorization header.
 * @param {string} url - Relative API path or full request URL.
 * @param {RequestInit} [options={}] - Fetch options.
 * @returns {Promise<Response>} - Fetch response.
 */
export async function fetchWithAuth(url, options = {}) {
  // Retrieve current session (may be null if not logged in)
  const { data: { session } } = await supabase.auth.getSession();
  const token = session?.access_token;
  const authHeader = token ? `Bearer ${token}` : undefined;

  const headers = {
    ...(options.headers || {}),
    ...(authHeader ? { Authorization: authHeader } : {}),
  };

  const fullUrl =
    url.startsWith('http://') || url.startsWith('https://')
      ? url
      : `${API_BASE_URL}${url.startsWith('/') ? '' : '/'}${url}`;

  return fetch(fullUrl, {
    ...options,
    headers,
  });
}
