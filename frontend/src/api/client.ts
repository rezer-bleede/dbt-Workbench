import axios from 'axios'
import { loadWorkspaceId } from '../storage/workspaceStorage'
import { demoAdapter } from '../demo/adapter'
import { demoMode } from '../demo/mode'

const apiBase = demoMode
  ? ''
  : (import.meta.env?.VITE_API_BASE_URL) || 'http://localhost:8080'

export const api = axios.create({
  baseURL: apiBase,
})

if (demoMode) api.defaults.adapter = demoAdapter as any

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error)
    if (error.response) {
      console.error('Response status:', error.response.status)
      console.error('Response data:', error.response.data)
    }
    return Promise.reject(error)
  }
)

api.interceptors.request.use((config) => {
  try {
    const storedRaw = window.localStorage.getItem('dbt_workbench_auth')
    if (storedRaw) {
      try {
        const stored = JSON.parse(storedRaw)
        const token = stored?.accessToken
        if (token) {
          config.headers = {
            ...config.headers,
            Authorization: `Bearer ${token}`,
          }
        }
      } catch {
        // ignore malformed auth storage
      }
    }

    const workspaceId = loadWorkspaceId()
    if (workspaceId != null) {
      config.headers = {
        ...config.headers,
        'X-Workspace-Id': workspaceId,
      }
    }
  } catch {
    // ignore storage errors
  }
  return config
})
