import request, { http } from '@/utils/request'

export function listVideoProjects() {
  return http.get('/video-projects')
}

export function openInOpenFilm(projectId, filmDir = '') {
  return http.post(`/video-projects/${encodeURIComponent(projectId)}/open-openfilm`, filmDir ? { filmDir } : {})
}

export function videoAssetUrl(path) {
  return path ? new URL(path, new URL(request.defaults.baseURL, window.location.href)).href : ''
}
