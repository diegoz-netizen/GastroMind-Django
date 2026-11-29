import { useEffect, useState } from 'react'
import { sesion } from './components/semana12/api'
import Carta from './components/semana12/Carta'
import Categorias from './components/semana12/Categorias'
import PanelInsumos from './components/semana11/PanelInsumos'
import Login from './components/semana12/Login'
import Recetas from './components/semana12/Recetas'
import IngenieriaMenu from './components/catalogo/IngenieriaMenu'
import Laboratorio from './components/catalogo/Laboratorio'
import ProveedoresCompras from './components/catalogo/ProveedoresCompras'
import Reportes from './components/catalogo/Reportes'
import { Icon } from './ui'
import { OPERACION_URL, recurso } from './config'

// Panel de administración de GastroMind. App elige la pantalla; cada pantalla pide sus datos a la API.
// Rediseño v2: cada sección tiene su foto y su frase en la franja de arriba
const MENU = [
  { id: 'insumos', etiqueta: 'Insumos', icono: 'box', Pantalla: PanelInsumos, foto: 'cocina', frase: 'Alta de insumos, su costo, su mínimo y cómo se controlan' },
  { id: 'carta', etiqueta: 'Carta', icono: 'book', Pantalla: Carta, foto: 'lomo_saltado', frase: 'Los platillos que se venden y su precio' },
  { id: 'categorias', etiqueta: 'Categorías', icono: 'tag', Pantalla: Categorias, foto: 'papa_huancaina', frase: 'Cómo se agrupa la carta' },
  { id: 'recetas', etiqueta: 'Recetas y costos', icono: 'recipe', Pantalla: Recetas, foto: 'arroz_con_pollo', frase: 'Qué lleva cada platillo y cuánto cuesta prepararlo' },
  { id: 'compras', etiqueta: 'Proveedores y compras', corta: 'Proveedores', icono: 'truck', Pantalla: ProveedoresCompras, foto: 'pollo_plancha', frase: 'Qué comprar esta semana, a quién y a qué precio' },
  { id: 'reportes', etiqueta: 'Reportes', icono: 'chart', Pantalla: Reportes, foto: 'tallarines_verdes', frase: 'Ventas, costos, mermas y teórico contra real' },
  { id: 'menu', etiqueta: 'Ingeniería de menú', corta: 'Menú', icono: 'star', Pantalla: IngenieriaMenu, foto: 'ceviche', frase: 'Qué platillos convienen: popularidad × margen de cada uno' },
  { id: 'laboratorio', etiqueta: 'Laboratorio', icono: 'users', Pantalla: Laboratorio, foto: 'salon', frase: 'Pantallas de los laboratorios del curso: tomar pedido, personal y práctica' },
]

// La web de Operación (Spring): mesas, pedidos de hoy, compras recibidas, mermas y personal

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
            <img src={recurso('logo.svg')} alt="" />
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
                <span title={m.etiqueta}>{m.corta ?? m.etiqueta}</span>
              </button>
            ))}
          </nav>
          <div className="usuario-catalogo">
            <a className="ir-operacion" href={OPERACION_URL} target="_blank" rel="noreferrer"><Icon name="arrow" size={14} />Ir a Operación</a>
            <span className="sede-catalogo"><Icon name="store" size={14} />{(usuario.restaurante ?? 'Mi restaurante').replace(/^GastroMind Demo - /, '')}</span>
            <span className="avatar-catalogo" title={`${usuario.nombre} · ${ROL[usuario.rol] ?? usuario.rol}`}>{iniciales(usuario.nombre)}</span>
            <button type="button" className="icon-btn claro" aria-label="Cerrar sesión" onClick={sesion.cerrar}><Icon name="logout" /></button>
            <button type="button" className="icon-btn claro menu-movil" onClick={() => setMovil(!movil)} aria-label="Abrir menú"><Icon name="menu" /></button>
          </div>
        </div>
        <div className="franja-catalogo" style={{ backgroundImage: `url(${recurso(`img/${actual.foto}.jpg`)})` }}>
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
