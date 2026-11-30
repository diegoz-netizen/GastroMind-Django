import { useEffect, useState } from 'react'
import api from '../components/semana12/api'
import { Miniatura } from '../ui'
import PlatilloDetallePage from './PlatilloDetallePage'

// Lab 14, Ejercicio 12 (proyecto integrador): listado de la entidad principal, los platillos de la carta.
// GET /api/catalogo/productos/?search= → ProductoViewSet (SearchFilter) → ProductoRecetaSerializer → PostgreSQL.
// La navegación al detalle es con estado local, como indica el docente, y la ruta se refleja en el hash: #/platillos/:id
const leerRuta = () => Number((window.location.hash.match(/^#\/platillos\/(\d+)$/) ?? [])[1]) || null

function PlatillosPage() {
  const [platillos, setPlatillos] = useState([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')
  const [busqueda, setBusqueda] = useState('')
  const [seleccionado, setSeleccionado] = useState(leerRuta)

  useEffect(() => {
    let vigente = true
    async function cargar() {
      setCargando(true)
      try {
        const { data } = await api.get('/productos/', { params: busqueda ? { search: busqueda } : {} })
        if (vigente) { setPlatillos(data); setError('') }
      } catch {
        if (vigente) setError('No se pudieron cargar los platillos.')
      }
      if (vigente) setCargando(false)
    }
    cargar()
    return () => { vigente = false }
  }, [busqueda])

  // Atrás y adelante del navegador mueven entre el listado y el detalle
  useEffect(() => {
    const alCambiar = () => setSeleccionado(leerRuta())
    window.addEventListener('popstate', alCambiar)
    return () => window.removeEventListener('popstate', alCambiar)
  }, [])

  // Estado local + la ruta en la barra de direcciones (sin recargar la página)
  const abrir = (id) => {
    window.history.pushState(null, '', id ? `#/platillos/${id}` : window.location.pathname)
    setSeleccionado(id)
  }

  if (seleccionado) return <PlatilloDetallePage id={seleccionado} onVolver={() => abrir(null)} />

  return (
    <section className="tarjeta">
      <div className="titulo-tarjeta">
        <h2>Platillos de la carta (Lab 14)</h2>
        <input type="search" className="buscador-lab" placeholder="Buscar platillo o categoría" value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)} aria-label="Buscar platillo" />
      </div>
      {cargando && <p className="vacio">Cargando platillos…</p>}
      {error && <div className="aviso error">{error}</div>}
      {!cargando && !error && platillos.length === 0 && <p className="vacio">No hay platillos con esa búsqueda.</p>}
      <ul className="lista-cafeteria">
        {platillos.map((p) => (
          <li key={p.id}>
            <button type="button" className="fila-enlace" onClick={() => abrir(p.id)}>
              <Miniatura nombre={p.nombre} clase="mini-foto" />
              <div><b>{p.nombre}</b><small>{p.categoria_nombre}</small></div>
              <span className="mono">S/ {Number(p.precio).toFixed(2)}</span>
              <span className={p.estado === 'ACTIVO' ? 'chip' : 'chip rojo'}>{p.estado === 'ACTIVO' ? 'Activo' : 'Inactivo'}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default PlatillosPage
