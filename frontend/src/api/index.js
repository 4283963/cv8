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

export default api
