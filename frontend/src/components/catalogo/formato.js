import api from '../semana12/api'

// Formatos del Catálogo (rediseño v2), los mismos que usaba la web de Spring: coma decimal y S/.
const soles = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const solesEnteros = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0 })
const numero = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 3 })

export const enSoles = (valor) => `S/ ${soles.format(valor ?? 0)}`
export const enSolesEnteros = (valor) => `S/ ${solesEnteros.format(valor ?? 0)}`
export const cantidadDe = (valor) => numero.format(valor ?? 0)
export const unidadDe = (u) => (u === 'l' ? 'L' : u)
export const conSigno = (valor) => `${valor > 0 ? '+' : ''}${numero.format(valor)}`
export const enPorcentaje = (valor) => (valor === null || valor === undefined ? '—' : `${numero.format(valor)} %`)
export const fechaCorta = (texto) => texto.split('-').reverse().join('/')
export const nombreMotivo = (nombre) => {
  const texto = nombre.replaceAll('_', ' ').toLowerCase()
  return texto.charAt(0).toUpperCase() + texto.slice(1)
}

const iso = (fecha) => new Date(fecha.getTime() - fecha.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
const hoyEnPeru = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Lima' })
export const periodoDelMes = () => {
  const hoy = hoyEnPeru()
  return { desde: `${hoy.slice(0, 8)}01`, hasta: hoy }
}
// Últimos N días sin contar hoy; 0 = el mes en curso
export const periodo = (dias) => {
  if (dias === 0) return periodoDelMes()
  const hasta = new Date()
  hasta.setDate(hasta.getDate() - 1)
  const desde = new Date(hasta)
  desde.setDate(desde.getDate() - (dias - 1))
  return { desde: iso(desde), hasta: iso(hasta) }
}

export const mensajeError = (err, porDefecto = 'No se pudo completar la acción.') => {
  if (!err.response) return 'No se pudo conectar con el servidor.'
  const { data } = err.response
  const campo = data?.campos && Object.values(data.campos)[0]
  return campo || data?.mensaje || porDefecto
}

// HU-24: el Excel con el token (lo pone el cliente de la API) y se entrega como descarga
export const descargarExcel = async (parametros) => {
  const r = await api.get('/reportes/exportar/', { params: parametros, responseType: 'blob' })
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(r.data)
  enlace.download = `gastromind_${parametros.tipo}_${parametros.desde ?? ''}_${parametros.hasta ?? ''}.xlsx`
  enlace.click()
  URL.revokeObjectURL(enlace.href)
}
