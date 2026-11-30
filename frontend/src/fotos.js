import { recurso } from './config'

// Rediseño v2: fotos de los platillos de la carta de demo (mismas que la web y la app)
const FOTOS = [
  ['lomo saltado', 'lomo_saltado'],
  ['ceviche', 'ceviche'],
  ['arroz con pollo', 'arroz_con_pollo'],
  ['papa a la huanca', 'papa_huancaina'],
  ['ají de gallina', 'aji_de_gallina'],
  ['causa lime', 'causa_limena'],
  ['tallarines verdes', 'tallarines_verdes'],
  ['pollo a la plancha', 'pollo_plancha'],
  ['chaufa', 'chaufa_pollo'],
  // Seed de 5 restaurantes (fotos de Pexels, licencia libre): bebidas, postres, cevichería, pollería, chifa y parrilla
  ['arroz chaufa', 'chaufa_pollo'],
  ['agua mineral', 'agua_mineral'],
  ['chicha morada', 'chicha_morada'],
  ['inca kola', 'inca_kola'],
  ['limonada', 'limonada'],
  ['arroz con leche', 'arroz_con_leche'],
  ['mazamorra', 'mazamorra_morada'],
  ['suspiro', 'suspiro_limeno'],
  ['leche de tigre', 'leche_de_tigre'],
  ['chicharrón de pescado', 'chicharron_pescado'],
  ['sudado', 'sudado_pescado'],
  ['pollo a la brasa', 'pollo_brasa'],
  ['mollejitas', 'mollejitas'],
  ['papas fritas', 'papas_fritas'],
  ['ensalada', 'ensalada_fresca'],
  ['sopa wantán', 'sopa_wantan'],
  ['wantán frito', 'wantan_frito'],
  ['tallarín saltado', 'tallarin_saltado'],
  ['aeropuerto', 'aeropuerto'],
  ['pollo chi jau kay', 'chi_jau_kay'],
  ['kam lu', 'kam_lu_wantan'],
  ['anticucho', 'anticuchos'],
  ['rachi', 'rachi'],
  ['parrilla mixta', 'parrilla_mixta'],
  ['bife', 'bife_parrilla'],
  ['choclo con queso', 'choclo_queso'],
  ['picarones', 'picarones'],
  ['cerveza', 'cerveza'],
]

export function fotoDe(nombre) {
  const clave = (nombre ?? '').toLowerCase()
  const foto = FOTOS.find(([inicio]) => clave.startsWith(inicio))
  return foto ? recurso(`img/${foto[1]}.jpg`) : null
}
