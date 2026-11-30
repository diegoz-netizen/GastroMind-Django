import { useEffect, useState } from 'react'
import api from '../components/semana12/api'
import { Badge, Button, Cargando, Miniatura, PageTitle } from '../ui'

// Ficha de un platillo (ruta /platillos/:id). GET /api/catalogo/productos/{id}/ trae la receta y el costo, que Django
// calcula con el costo actual de cada insumo (HU-08): el navegador no calcula ni envía precios.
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

  const volver = <Button variant="secondary" icon="arrow" className="btn-volver" onClick={onVolver}>Volver a la carta</Button>
  if (error) {
    return (
      <>
        <PageTitle eyebrow="Carta" title="Ficha del platillo" action={volver} />
        <p className="form-errors">{error}</p>
      </>
    )
  }
  if (!platillo) return <Cargando texto="Cargando el platillo…" />

  const activo = platillo.estado === 'ACTIVO'
  return (
    <>
      <PageTitle eyebrow={`Carta · ${platillo.categoria_nombre}`} title={platillo.nombre}
        subtitle="Precio, costo de la receta y margen, calculados en el servidor." action={volver} />
      <section className="content-card detalle-platillo">
        <Miniatura nombre={platillo.nombre} clase="foto-detalle" />
        <div>
          <small className="field-help">{platillo.categoria_nombre}</small>
          <h2>{platillo.nombre}</h2>
          <Badge tone={activo ? 'success' : 'neutral'}>{activo ? 'Activo' : 'Inactivo'}</Badge>
          <dl className="ficha-datos">
            <div><dt>Precio de venta</dt><dd className="numeric">{soles(platillo.precio)}</dd></div>
            <div><dt>Costo de la receta</dt><dd className="numeric">{soles(platillo.costo)}</dd></div>
            <div><dt>Margen</dt><dd className="numeric">{soles(platillo.margen)}</dd></div>
            <div><dt>Costo sobre el precio</dt><dd className="numeric">{platillo.porcentaje_costo ? `${platillo.porcentaje_costo} %` : '—'}</dd></div>
          </dl>
          <h3>Receta (por porción)</h3>
          {platillo.detalles_receta.length === 0 && <p className="field-help">Sin receta: se vende tal cual.</p>}
          <ul className="receta-lista">
            {platillo.detalles_receta.map((d) => (
              <li key={d.id}><span>{d.ingrediente_nombre}</span><span className="numeric">{Number(d.cantidad_requerida)} {d.unidad_medida}</span></li>
            ))}
          </ul>
        </div>
      </section>
    </>
  )
}

export default PlatilloDetallePage
