import axios from 'axios'

// Lab 15, Ejercicio 7: la API de la cafetería (practica/cafeteria, puerto 8001) con su token.
// El token se guarda en sessionStorage: se borra al cerrar la pestaña. Riesgo: cualquier script que corra en la
// página (XSS) puede leerlo; por eso React escapa todo el texto y no se usa dangerouslySetInnerHTML.
const CLAVE_TOKEN = 'cafeteria_token'

const api = axios.create({ baseURL: import.meta.env.VITE_CAFETERIA_URL ?? 'http://127.0.0.1:8001/api', timeout: 8000 })

// Cada solicitud lleva Authorization: Token <token> (si hay sesión)
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(CLAVE_TOKEN)
  if (token) config.headers.Authorization = `Token ${token}`
  return config
})

// 401 = token faltante, falso o borrado: se cierra la sesión y la pantalla vuelve al login
api.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    if (error.response?.status === 401) sesionCafe.cerrar()
    return Promise.reject(error)
  },
)

export const sesionCafe = {
  token: () => sessionStorage.getItem(CLAVE_TOKEN),
  cerrar: () => {
    sessionStorage.removeItem(CLAVE_TOKEN)
    window.dispatchEvent(new Event('cafeteria-sesion'))
  },
}

export async function iniciarSesionCafe(username, password) {
  const { data } = await api.post('/login/', { username, password })
  sessionStorage.setItem(CLAVE_TOKEN, data.token)
  window.dispatchEvent(new Event('cafeteria-sesion'))
}

export default api
