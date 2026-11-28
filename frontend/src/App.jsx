import { useEffect, useState } from 'react'
import { sesion } from './components/semana12/api'
import Carta from './components/semana12/Carta'
import Categorias from './components/semana12/Categorias'
import PanelInsumos from './components/semana11/PanelInsumos'
import Login from './components/semana12/Login'
import Pedidos from './components/semana12/Pedidos'
import Personal from './components/semana12/Personal'
import Recetas from './components/semana12/Recetas'
import ListaPractica from './practica/ListaPractica'
import { Icon } from './ui'

// Panel de administración de GastroMind. App elige la pantalla; cada pantalla pide sus datos a la API.
// Rediseño v2: cada sección tiene su foto y su frase en la franja de arriba
const MENU = [
  { id: 'insumos', etiqueta: 'Insumos', icono: 'box', Pantalla: PanelInsumos, foto: 'cocina', frase: 'Lo que hay en el almacén y cuánto cuesta' },
  { id: 'carta', etiqueta: 'Carta', icono: 'book', Pantalla: Carta, foto: 'lomo_saltado', frase: 'Los platillos que se venden y su precio' },
  { id: 'categorias', etiqueta: 'Categorías', icono: 'tag', Pantalla: Categorias, foto: 'papa_huancaina', frase: 'Cómo se agrupa la carta' },
  { id: 'recetas', etiqueta: 'Recetas y costos', icono: 'recipe', Pantalla: Recetas, foto: 'arroz_con_pollo', frase: 'Qué lleva cada platillo y cuánto cuesta prepararlo' },
  { id: 'pedidos', etiqueta: 'Tomar pedido', icono: 'order', Pantalla: Pedidos, foto: 'salon', frase: 'La carta como la ve el mozo' },
  { id: 'personal', etiqueta: 'Personal', icono: 'users', Pantalla: Personal, foto: 'salon', frase: 'El equipo de la sede' },
  { id: 'practica', etiqueta: 'Práctica Lab 12', icono: 'tag', Pantalla: ListaPractica, foto: 'ceviche', frase: 'Ejercicio del laboratorio 12' },
]

const iniciales = (nombre) => nombre.split(' ').map((x) => x[0]).slice(0, 2).join('').toUpperCase()
const ROL = { ADMINISTRADOR: 'Administrador', MOZO: 'Mozo', COCINERO: 'Cocinero', ALMACENERO: 'Almacenero' }

function fechaHoy() {
  const texto = new Date().toLocaleDateString('es-PE', { weekday: 'long', day: 'numeric', month: 'long' })
  return texto.charAt(0).toUpperCase() + texto.slice(1)
}

function App() {
  const [conSesion, setConSesion] = useState(Boolean(sesion.token()))
  const [pagina, setPagina] = useState('insumos')
  const [movil, setMovil] = useState(false)

  useEffect(() => {
    const alCambiar = () => setConSesion(Boolean(sesion.token()))
    window.addEventListener('sesion-cambio', alCambiar)
    return () => window.removeEventListener('sesion-cambio', alCambiar)
  }, [])

  if (!conSesion) {
    return (
      <div className="theme-root theme-catalogo">
        <Login />
      </div>
    )
  }

  const usuario = sesion.usuario() ?? { nombre: 'Usuario', rol: '' }
  const actual = MENU.find((m) => m.id === pagina)
  const Pantalla = actual.Pantalla

  return (
    <div className="app-shell theme-root theme-catalogo">
      {/* Rediseño v2: barra superior con pestañas (la web de Spring usa menú lateral; así se distinguen) */}
      <header className="barra-catalogo">
        <div className="barra-catalogo-fila">
          <div className="marca-catalogo">
            <img src="/logo.svg" alt="" />
            <div>
              <strong>GastroMind</strong>
              <span>Catálogo y costos</span>
            </div>
          </div>
          <nav aria-label="Navegación principal" className={movil ? 'pestanas-catalogo abierto' : 'pestanas-catalogo'}>
            {MENU.map((m) => (
              <button type="button" key={m.id} className={pagina === m.id ? 'activa' : ''}
                onClick={() => { setPagina(m.id); setMovil(false) }}>
                <Icon name={m.icono} size={16} />
                <span>{m.etiqueta}</span>
              </button>
            ))}
          </nav>
          <div className="usuario-catalogo">
            <span className="sede-catalogo"><Icon name="store" size={14} />Sede Central</span>
            <span className="avatar-catalogo" title={`${usuario.nombre} · ${ROL[usuario.rol] ?? usuario.rol}`}>{iniciales(usuario.nombre)}</span>
            <button type="button" className="icon-btn claro" aria-label="Cerrar sesión" onClick={sesion.cerrar}><Icon name="logout" /></button>
            <button type="button" className="icon-btn claro menu-movil" onClick={() => setMovil(!movil)} aria-label="Abrir menú"><Icon name="menu" /></button>
          </div>
        </div>
        <div className="franja-catalogo" style={{ backgroundImage: `url(/img/${actual.foto}.jpg)` }}>
          <div className="franja-texto">
            <span>{fechaHoy()} · <i /> Sistema operativo</span>
            <h2>{actual.etiqueta}</h2>
            <p>{actual.frase}</p>
          </div>
        </div>
      </header>
      <main className="main-content contenido-catalogo">
        <Pantalla key={actual.id} />
      </main>
    </div>
  )
}

export default App
