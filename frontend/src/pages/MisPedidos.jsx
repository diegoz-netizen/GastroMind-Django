import { useEffect, useState } from 'react'
import api from './cafeteriaApi'

const soles = (valor) => `S/ ${Number(valor).toFixed(2)}`

// Lab 15, Ejercicio 7: lista con GET los pedidos del usuario. El filtro lo hace Django (cliente__usuario=request.user):
// React no manda ningún id de cliente, así que no hay forma de pedir los pedidos de otro.
function MisPedidos() {
  const [pedidos, setPedidos] = useState([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let vigente = true
    api.get('/pedidos/')
      .then(({ data }) => { if (vigente) setPedidos(data) })
      .catch((err) => { if (vigente && err.response?.status !== 401) setError('No se pudieron cargar tus pedidos.') })
      .finally(() => { if (vigente) setCargando(false) })
    return () => { vigente = false }
  }, [])

  return (
    <section className="tarjeta">
      <h2>Mis pedidos</h2>
      {cargando && <p className="vacio">Cargando pedidos…</p>}
      {error && <div className="aviso error">{error}</div>}
      {!cargando && !error && pedidos.length === 0 && <p className="vacio">Aún no tienes pedidos.</p>}
      <ul className="lista-cafeteria">
        {pedidos.map((p) => (
          <li key={p.id}>
            <div>
              <b>Pedido {p.id}</b>
              <small>{p.estado} · {p.detalles.map((d) => `${d.cantidad} × ${d.producto}`).join(', ') || 'sin productos'}</small>
            </div>
            <span className="mono">{soles(p.total)}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default MisPedidos
