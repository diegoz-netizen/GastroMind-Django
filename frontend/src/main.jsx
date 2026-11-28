import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { recurso } from './config'

// La foto del login sale de public/ y depende de dónde se publique el panel (/ o /catalogo/)
document.documentElement.style.setProperty('--foto-login', `url(${recurso('img/salon.jpg')})`)

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
