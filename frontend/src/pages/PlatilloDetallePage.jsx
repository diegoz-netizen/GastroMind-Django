import { useEffect, useState } from 'react'
import api from '../components/semana12/api'
import { Miniatura } from '../ui'

// Lab 14, Ejercicio 12: detalle de un platillo (ruta /platillos/:id). GET /api/catalogo/productos/{id}/ trae la receta
// y el costo, que Django calcula con el costo actual de cada insumo (HU-08): el navegador no calcula ni envía precios.
const soles = (valor) => (valor == null ? '—' : `S/ ${Number(valor).toFixed(2)}`)

function PlatilloDetallePage({ id, onVolver }) {
  const [platillo, setPlatillo] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let vigente = true
    api.get(`/productos/${id}/`)
      .then(({ data }) => { if (vigente) setPlatillo(data) })
      .catch((err) => { if (vigente) setError(err.response?.status === 404 ? 'Ese platillo no existe en tu restaurante.' : 'No se pudo cargar el platillo.') })
    return () => { vigente = false }
  }, [id])

  return (
    <section className="tarjeta">
      <button type="button" className="boton" onClick={onVolver}>← Volver a la carta</button>
      {!platillo && !error && <p className="vacio">Cargando platillo…</p>}
      {error && <div className="aviso error">{error}</div>}
      {platillo && (
        <div className="detalle-platillo">
          <Miniatura nombre={platillo.nombre} clase="foto-detalle" />
          <div>
            <span className="chip">{platillo.categoria_nombre}</span>
            <h2>{platillo.nombre}</h2>
            <dl className="ficha-datos">
              <div><dt>Precio de venta</dt><dd className="mono">{soles(platillo.precio)}</dd></div>
              <div><dt>Costo de la receta</dt><dd className="mono">{soles(platillo.costo)}</dd></div>
              <div><dt>Margen</dt><dd className="mono">{soles(platillo.margen)}</dd></div>
              <div><dt>Costo sobre el precio</dt><dd className="mono">{platillo.porcentaje_costo ? `${platillo.porcentaje_costo} %` : '—'}</dd></div>
              <div><dt>Estado</dt><dd>{platillo.estado === 'ACTIVO' ? 'Activo' : 'Inactivo'}</dd></div>
            </dl>
            <h3>Receta (por porción)</h3>
            {platillo.detalles_receta.length === 0 && <p className="vacio">Sin receta: se vende tal cual.</p>}
            <ul className="receta-lista">
              {platillo.detalles_receta.map((d) => (
                <li key={d.id}><span>{d.ingrediente_nombre}</span><span className="mono">{Number(d.cantidad_requerida)} {d.unidad_medida}</span></li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  )
}

export default PlatilloDetallePage
