// Direcciones del panel (despliegue). En local se usan las de desarrollo; al compilar para AWS se pasan por
// variables de entorno de Vite (ver Dockerfile): todo sale por el mismo dominio, detrás de nginx.
export const URL_SPRING = import.meta.env.VITE_API_URL ?? 'http://localhost:8080'
export const URL_DJANGO = import.meta.env.VITE_DJANGO_URL ?? 'http://127.0.0.1:8000'
export const OPERACION_URL = import.meta.env.VITE_OPERACION_URL ?? 'http://localhost:5173'

// Archivos de public/ (fotos y logo) respetando la carpeta donde se publica el panel (/ en local, /catalogo/ en AWS)
export const recurso = (ruta) => `${import.meta.env.BASE_URL}${ruta.replace(/^\//, '')}`
