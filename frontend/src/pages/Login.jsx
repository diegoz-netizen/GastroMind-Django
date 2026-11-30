import { useState } from 'react'
import { iniciarSesionCafe } from './cafeteriaApi'

// Lab 15, Ejercicio 7: formulario de usuario y contraseña → api.post('/login/') → guarda el token.
function Login() {
  const [usuario, setUsuario] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function entrar(e) {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      await iniciarSesionCafe(usuario, clave)
    } catch (err) {
      // 400 = usuario o contraseña incorrectos (Django no dice cuál de los dos falló)
      setError(err.response?.status === 400 ? 'Usuario o contraseña incorrectos.' : 'No se pudo conectar con la API de la cafetería.')
    }
    setEnviando(false)
  }

  return (
    <section className="tarjeta">
      <h2>Iniciar sesión</h2>
      <form onSubmit={entrar}>
        <input className="buscador-lab" placeholder="Usuario" value={usuario} onChange={(e) => setUsuario(e.target.value)} autoComplete="username" aria-label="Usuario" />
        <input className="buscador-lab" type="password" placeholder="Contraseña" value={clave} onChange={(e) => setClave(e.target.value)} autoComplete="current-password" aria-label="Contraseña" />
        <button type="submit" className="boton-lab" disabled={enviando || !usuario || !clave}>{enviando ? 'Entrando…' : 'Entrar'}</button>
      </form>
      {error && <div className="aviso error" role="alert">{error}</div>}
    </section>
  )
}

export default Login
