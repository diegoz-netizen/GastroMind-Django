import { useEffect, useState } from 'react'
import api from '../semana12/api'
import { enSoles, mensajeError, unidadDe } from './formato'

// HU-06 (rediseño v2: el editor pasó de la web de Spring al Catálogo). La API reemplaza la receta
// completa con estas líneas y recalcula el costo del platillo (HU-08).
function EditorReceta({ platillo, onCerrar, onGuardado }) {
  const [insumos, setInsumos] = useState([])
  const [lineas, setLineas] = useState(() => platillo.detalles_receta.map((d) => ({ ingrediente: String(d.ingrediente_id), cantidad_requerida: d.cantidad_requerida })))
  const [error, setError] = useState('')
  const [guardando, setGuardando] = useState(false)

  useEffect(() => {
    api.get('/insumos/').then((r) => setInsumos(r.data.filter((i) => i.tipo_control === 'RECETA'))).catch(() => setError('No se pudieron cargar los insumos.'))
  }, [])

  const insumoDe = (id) => insumos.find((i) => String(i.id) === String(id))
  const costo = lineas.reduce((s, l) => s + Number(l.cantidad_requerida || 0) * Number(insumoDe(l.ingrediente)?.costo_unitario ?? 0), 0)
  const cambiar = (i, campo, valor) => setLineas((ls) => ls.map((l, j) => (j === i ? { ...l, [campo]: valor } : l)))

  const guardar = async (e) => {
    e.preventDefault()
    if (lineas.length === 0 || lineas.some((l) => !l.ingrediente || !(Number(l.cantidad_requerida) > 0))) {
      setError('Cada línea necesita un insumo y una cantidad mayor a cero.')
      return
    }
    setGuardando(true)
    try {
      await api.post(`/productos/${platillo.id}/receta/`, {
        detalles: lineas.map((l) => ({ ingrediente: Number(l.ingrediente), cantidad_requerida: l.cantidad_requerida })),
      })
      onGuardado()
    } catch (err) {
      setError(err.response?.data?.campos?.detalles ?? mensajeError(err, 'No se pudo guardar la receta.'))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <div className="modal-catalogo-fondo">
      <button type="button" className="cerrar-fondo" aria-label="Cerrar" onClick={onCerrar} />
      <form className="modal-catalogo ancho" onSubmit={guardar}>
        <h2>Receta de {platillo.nombre}</h2>
        <p className="ayuda-catalogo">Cantidad por porción, en la unidad del insumo. Precio de venta {enSoles(platillo.precio)}.</p>
        <div className="lineas-receta">
          {lineas.map((l, i) => {
            const ins = insumoDe(l.ingrediente)
            return (
              <div key={i} className="linea-receta">
                <select value={l.ingrediente} onChange={(e) => cambiar(i, 'ingrediente', e.target.value)} aria-label="Insumo">
                  <option value="">Elige un insumo</option>
                  {insumos.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}
                </select>
                <input type="number" step="0.001" min="0.001" value={l.cantidad_requerida} onChange={(e) => cambiar(i, 'cantidad_requerida', e.target.value)} aria-label="Cantidad" />
                <span className="unidad">{ins ? unidadDe(ins.unidad_medida) : ''}</span>
                <span className="costo-linea">{ins ? enSoles(Number(l.cantidad_requerida || 0) * Number(ins.costo_unitario)) : '—'}</span>
                <button type="button" className="quitar" onClick={() => setLineas((ls) => ls.filter((_, j) => j !== i))} aria-label="Quitar insumo">✕</button>
              </div>
            )
          })}
        </div>
        <button type="button" className="btn btn-secondary" onClick={() => setLineas((ls) => [...ls, { ingrediente: '', cantidad_requerida: '' }])}>+ Agregar insumo</button>
        <div className="resumen-receta">
          <span>Costo por porción <b>{enSoles(costo)}</b></span>
          <span>Costo sobre el precio <b className={costo / Number(platillo.precio) > 0.35 ? 'alto' : ''}>{Number(platillo.precio) ? Math.round((costo / Number(platillo.precio)) * 100) : 0} %</b></span>
        </div>
        {error && <p className="error-catalogo">{error}</p>}
        <div className="acciones-catalogo">
          <button type="button" className="btn btn-secondary" onClick={onCerrar}>Cancelar</button>
          <button type="submit" className="btn btn-primary" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar receta'}</button>
        </div>
      </form>
    </div>
  )
}

export default EditorReceta
