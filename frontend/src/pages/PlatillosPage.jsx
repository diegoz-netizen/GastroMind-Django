import { useEffect, useState } from 'react'
import Carta from '../components/semana12/Carta'
import PlatilloDetallePage from './PlatilloDetallePage'

// Sección «Carta» del panel: el listado de platillos (Carta, HU-07) y la ficha de cada uno en la ruta /platillos/:id.
// La navegación es con estado local y la ruta se refleja en el hash (#/platillos/:id), así atrás y adelante funcionan.
const leerRuta = () => Number((window.location.hash.match(/^#\/platillos\/(\d+)$/) ?? [])[1]) || null

function PlatillosPage() {
  const [seleccionado, setSeleccionado] = useState(leerRuta)

  useEffect(() => {
    const alCambiar = () => setSeleccionado(leerRuta())
    window.addEventListener('popstate', alCambiar)
    return () => window.removeEventListener('popstate', alCambiar)
  }, [])

  const abrir = (id) => {
    window.history.pushState(null, '', id ? `#/platillos/${id}` : window.location.pathname)
    setSeleccionado(id)
  }

  if (seleccionado) return <PlatilloDetallePage id={seleccionado} onVolver={() => abrir(null)} />
  return <Carta onVer={abrir} />
}

export default PlatillosPage
