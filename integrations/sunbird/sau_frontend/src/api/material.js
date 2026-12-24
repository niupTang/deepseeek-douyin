import { http } from '@/utils/request'

// 素材管理 API（媒体文件）
export const materialApi = {
  // 获取所有素材
  getAllMaterials: () => {
    return http.get('/getFiles')
  },

  // 上传素材
  uploadMaterial: (formData) => {
    return http.upload('/uploadSave', formData)
  },

  // 删除素材
  deleteMaterial: (id) => {
    return http.get(`/deleteFile?id=${id}`)
  },

  // 下载素材
  downloadMaterial: (filePath) => {
    return `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:5409'}/download/${filePath}`
  },

  // 获取素材预览 URL
  getMaterialPreviewUrl: (filename) => {
    return `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:5409'}/getFile?filename=${filename}`
  }
}

// Vibe-Motion 参数化动画素材库 API
export const motionApi = {
  listTemplates: () => {
    return http.get('/materials/motion/templates')
  },

  listAssets: (params = {}) => {
    return http.get('/materials/motion/assets', { with_preview: 1, ...params })
  },

  createAsset: (payload) => {
    return http.post('/materials/motion/assets', payload)
  },

  updateAsset: (assetId, payload) => {
    return http.put(`/materials/motion/assets/${encodeURIComponent(assetId)}`, payload)
  },

  deleteAsset: (assetId) => {
    return http.delete(`/materials/motion/assets/${encodeURIComponent(assetId)}`)
  },

  renderPreview: (payload) => {
    return http.post('/materials/motion/preview', { preview_autoplay: true, ...payload })
  },

  getAssetHtmlJson: (assetId, preview = false) => {
    return http.get(`/materials/motion/assets/${encodeURIComponent(assetId)}/html`, {
      format: 'json',
      preview: preview ? 1 : 0
    })
  },

  exportToOpenFilm: (assetId, payload) => {
    return http.post(`/materials/motion/assets/${encodeURIComponent(assetId)}/export-openfilm`, payload)
  },

  listRecentOpenFilmProjects: (limit = 20) => {
    return http.get('/materials/motion/openfilm-projects', { limit })
  }
}
