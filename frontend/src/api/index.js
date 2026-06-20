import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 300000
})

export const analyzeCode = (code, language) => {
  return api.post('/analyze', {
    code,
    language
  })
}

export const healthCheck = () => {
  return api.get('/health')
}

export const startScan = (path, enableLlm = true, ignoreDirs = [], ignoreFiles = []) => {
  return api.post('/scan', {
    path,
    enable_llm: enableLlm,
    ignore_dirs: ignoreDirs,
    ignore_files: ignoreFiles
  })
}

export const getScanStatus = (taskId) => {
  return api.get(`/scan/${taskId}`)
}

export const getScanFiles = (taskId) => {
  return api.get(`/scan/${taskId}/files`)
}

export const getFileDetail = (taskId, relativePath) => {
  return api.get(`/scan/${taskId}/file/${encodeURIComponent(relativePath)}`)
}

export default api
