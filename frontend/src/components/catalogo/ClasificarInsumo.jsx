import { useState } from 'react'
import api from '../semana12/api'

// HU-25 (rediseño v2: pasó de la web de Spring al Catálogo): RECETA se descuenta al servir;
// LIBRE se controla por dotación y conteo. Avisa al padre con onCambio para que recargue la lista.
function ClasificarInsumo({ insumo, onCambio }) {
  const [abierto, setAbierto] = useState(false)
  const [form, setForm] = useState({ tipo: 'RECETA', cantidad: '', periodo: 'SEMANAL' })
  const [error, setError] = useState('')

  const abrir = () => {
    setForm({ tipo: insumo.tipo_control, cantidad: insumo.dotacion_cantidad ?? '', periodo: insumo.dotacion_periodo ?? 'SEMANAL' })
    setError('')
    setAbierto(true)
  }

  const guardar = async (e) => {
    e.preventDefault()
    const libre = form.tipo === 'LIBRE'
    try {
      const datos = libre
        ? { tipo_control: form.tipo, dotacion_cantidad: form.cantidad, dotacion_periodo: form.periodo }
        : { tipo_control: form.tipo }
      await api.patch(`/insumos/${insumo.id}/clasificacion/`, datos)
      setAbierto(false)
      onCambio?.()
    } catch (err) {
      setError(err.response?.data?.mensaje ?? 'No se pudo guardar la clasificación.')
    }
  }

  return (
    <>
      <button type="button" className="enlace-clasificar" onClick={abrir}>
        {insumo.tipo_control === 'LIBRE' ? 'LIBRE' : 'RECETA'} · Cambiar
      </button>
      {abierto && (
        <div className="modal-catalogo-fondo">
          <button type="button" className="cerrar-fondo" aria-label="Cerrar" onClick={() => setAbierto(false)} />
          <form className="modal-catalogo" onSubmit={guardar}>
            <h2>Clasificar {insumo.nombre}</h2>
            <label>Control
              <select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
                <option value="RECETA">RECETA: se descuenta al servir</option>
                <option value="LIBRE">LIBRE: por dotación y conteo</option>
              </select>
            </label>
            {form.tipo === 'LIBRE' && (
              <>
                <label>Cantidad de dotación ({insumo.unidad_medida})
                  <input type="number" step="0.001" min="0.001" required value={form.cantidad} onChange={(e) => setForm({ ...form, cantidad: e.target.value })} />
                </label>
                <label>Periodo
                  <select value={form.periodo} onChange={(e) => setForm({ ...form, periodo: e.target.value })}>
                    <option value="SEMANAL">Semanal</option>
                    <option value="MENSUAL">Mensual</option>
                  </select>
                </label>
              </>
            )}
            {error && <p className="error-catalogo">{error}</p>}
            <div className="acciones-catalogo">
              <button type="button" className="btn btn-secondary" onClick={() => setAbierto(false)}>Cancelar</button>
              <button type="submit" className="btn btn-primary">Guardar</button>
            </div>
          </form>
        </div>
      )}
    </>
  )
}

export default ClasificarInsumo
