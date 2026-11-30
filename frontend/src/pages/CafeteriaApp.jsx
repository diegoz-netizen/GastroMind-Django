import { useEffect, useState } from 'react'
import { sesionCafe } from './cafeteriaApi'
import Login from './Login'
import MisPedidos from './MisPedidos'
import ProductosPage from './ProductosPage'

// Cafetería (práctica del curso, fuera del panel de GastroMind): catálogo público (Lab 14) y,
// con sesión, Mis pedidos (Lab 15). Cerrar sesión borra el token y vuelve al login.
function CafeteriaApp() {
  const [conSesion, setConSesion] = useState(Boolean(sesionCafe.token()))

  useEffect(() => {
    const alCambiar = () => setConSesion(Boolean(sesionCafe.token()))
    window.addEventListener('cafeteria-sesion', alCambiar)
    return () => window.removeEventListener('cafeteria-sesion', alCambiar)
  }, [])

  return (
    <>
      <ProductosPage />
      <main className="pagina-cafeteria sesion-cafeteria">
        {conSesion ? (
          <>
            <MisPedidos />
            <button type="button" className="boton-lab" onClick={sesionCafe.cerrar}>Cerrar sesión</button>
          </>
        ) : (
          <Login />
        )}
      </main>
    </>
  )
}

export default CafeteriaApp
