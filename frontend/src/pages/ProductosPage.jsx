import { useEffect, useState } from 'react'
import axios from 'axios'

// Vista de React de la cafetería (practica/cafeteria, otro proyecto Django en el puerto 8001). No es parte de
// GastroMind: se abre aparte en #/cafeteria (ver main.jsx), sin el menú del panel.
// Recorrido: useEffect → api.get → ruta /api/productos/ → ProductoViewSet → ProductoSerializer → SQLite → JSON → setState
const api = axios.create({ baseURL: import.meta.env.VITE_CAFETERIA_URL ?? 'http://127.0.0.1:8001/api', timeout: 8000 })

const soles = (valor) => `S/ ${Number(valor).toFixed(2)}`

function ProductosPage() {
  const [productos, setProductos] = useState([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')
  const [busqueda, setBusqueda] = useState('')

  // Se pide al montar la pantalla y cada vez que cambia la búsqueda (?search= lo resuelve el SearchFilter de Django)
  useEffect(() => {
    let vigente = true
    async function cargar() {
      setCargando(true)
      try {
        const { data } = await api.get('/productos/', { params: busqueda ? { search: busqueda } : {} })
        if (vigente) { setProductos(data); setError('') }
      } catch {
        if (vigente) setError('No se pudo conectar con la API de la cafetería (¿está corriendo en el puerto 8001?).')
      }
      if (vigente) setCargando(false)
    }
    cargar()
    return () => { vigente = false }   // si la búsqueda cambia antes de que llegue la respuesta, se ignora la vieja
  }, [busqueda])

  return (
    <main className="pagina-cafeteria">
    <section className="tarjeta">
      <div className="titulo-tarjeta">
        <h2>Cafetería · catálogo</h2>
        <input type="search" className="buscador-lab" placeholder="Buscar producto o categoría" value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)} aria-label="Buscar producto" />
      </div>
      {cargando && <p className="vacio">Cargando productos…</p>}
      {error && <div className="aviso error">{error}</div>}
      {!cargando && !error && productos.length === 0 && <p className="vacio">No hay productos con esa búsqueda.</p>}
      <ul className="lista-cafeteria">
        {productos.map((p) => (
          <li key={p.id} className={p.stock === 0 ? 'agotado' : ''}>
            <div>
              <b>{p.nombre}</b>
              <small>{p.categoria_nombre}</small>
            </div>
            <span className="mono">{soles(p.precio)}</span>
            <span className={p.stock === 0 ? 'chip rojo' : 'chip'}>{p.stock === 0 ? 'Agotado' : `${p.stock} en stock`}</span>
          </li>
        ))}
      </ul>
    </section>
    </main>
  )
}

export default ProductosPage
