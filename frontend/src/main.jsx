import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import ProductosPage from './pages/ProductosPage'
import { recurso } from './config'

// La foto del login sale de public/ y depende de dónde se publique el panel (/ o /catalogo/)
document.documentElement.style.setProperty('--foto-login', `url(${recurso('img/salon.jpg')})`)

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {/* La práctica de la cafetería (otro proyecto Django, puerto 8001) se abre aparte en #/cafeteria, fuera del panel */}
    {window.location.hash === '#/cafeteria' ? <ProductosPage /> : <App />}
  </StrictMode>,
)
