import { useState } from 'react'
import Pedidos from '../semana12/Pedidos'
import Personal from '../semana12/Personal'
import ListaPractica from '../../practica/ListaPractica'

// Rediseño v2: lo del curso que no es del Catálogo (tomar pedido y personal son de la operación,
// que está en la web de Spring y en la app) queda aquí, para mostrarlo en los laboratorios.
const SECCIONES = [
  { id: 'pedidos', texto: 'Tomar pedido (semana 12)', Pantalla: Pedidos },
  { id: 'personal', texto: 'Personal (semana 12)', Pantalla: Personal },
  { id: 'practica', texto: 'Práctica Lab 12', Pantalla: ListaPractica },
]

function Laboratorio() {
  const [actual, setActual] = useState('pedidos')
  const { Pantalla } = SECCIONES.find((s) => s.id === actual)
  return (
    <>
      <div className="sub-pestanas">
        {SECCIONES.map((s) => (
          <button key={s.id} type="button" className={s.id === actual ? 'activa' : ''} onClick={() => setActual(s.id)}>{s.texto}</button>
        ))}
      </div>
      <Pantalla key={actual} />
    </>
  )
}

export default Laboratorio
