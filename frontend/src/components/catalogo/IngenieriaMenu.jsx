import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import api from '../semana12/api';
import { enPorcentaje, enSoles, fechaCorta, mensajeError, periodo, periodoDelMes } from './formato';
import { fotoDe } from '../../ui';
import { Inicial, Resumen } from './Visual';

// Ingeniería de menú (rediseño v2): popularidad × margen de cada platillo, con el método de Kasavana y Smith.
// Spring anota cuántos platillos se sirvieron; aquí se cruza con el costo de su receta para decidir qué hacer con cada uno.
const PERIODOS = [[0, 'Este mes'], [7, 'Últimos 7 días'], [30, 'Últimos 30 días']];

export const CLASES = {
  ESTRELLA: { nombre: 'Estrella', emoji: '⭐', tono: 'verde', resumen: 'Populares y rentables' },
  CABALLO: { nombre: 'Caballo', emoji: '🐴', tono: 'ambar', resumen: 'Populares, poco margen' },
  ROMPECABEZAS: { nombre: 'Rompecabezas', emoji: '🧩', tono: 'azul', resumen: 'Buen margen, se piden poco' },
  PERRO: { nombre: 'Perro', emoji: '🐶', tono: 'rojo', resumen: 'Ni populares ni rentables' },
};

function Foto({ nombre, tamano }) {
  const foto = fotoDe(nombre);
  if (foto) return <img src={foto} alt="" style={{ width: tamano, height: tamano }} />;
  return <Inicial texto={nombre} tamano={tamano} />;
}

// Separa las fotos que caen casi en el mismo lugar (platillos que venden parecido) sin alejarlas mucho de su punto
function separar(puntos, ancho, alto, distancia = 46) {
  const p = puntos.map((q) => ({ ...q }));
  for (let vuelta = 0; vuelta < 60; vuelta += 1) {
    let movio = false;
    for (let i = 0; i < p.length; i += 1) {
      for (let j = i + 1; j < p.length; j += 1) {
        const dx = p[j].x - p[i].x;
        const dy = p[j].y - p[i].y;
        const d = Math.hypot(dx, dy);
        if (d < distancia) {
          const angulo = d === 0 ? (j * 2.4) : Math.atan2(dy, dx);
          const empuje = (distancia - d) / 2;
          p[i].x -= Math.cos(angulo) * empuje; p[i].y -= Math.sin(angulo) * empuje;
          p[j].x += Math.cos(angulo) * empuje; p[j].y += Math.sin(angulo) * empuje;
          movio = true;
        }
      }
    }
    p.forEach((q) => { q.x = Math.min(ancho - 24, Math.max(24, q.x)); q.y = Math.min(alto - 24, Math.max(24, q.y)); });
    if (!movio) break;
  }
  return p;
}

// Cuadrantes: x = porciones vendidas, y = margen por porción; las líneas punteadas son los umbrales
function Matriz({ datos, elegido, onElegir }) {
  const area = useRef(null);
  const [ancho, setAncho] = useState(640);
  const ALTO = 420;
  useLayoutEffect(() => {
    const medir = () => area.current && setAncho(area.current.clientWidth);
    medir();
    const obs = new ResizeObserver(medir);
    obs.observe(area.current);
    return () => obs.disconnect();
  }, []);

  const { platillos } = datos;
  const umbralX = Number(datos.umbral_popularidad);
  const umbralY = Number(datos.umbral_margen);
  const maxX = Math.max(...platillos.map((p) => p.vendidos), umbralX * 2, 1) * 1.1;
  const margenes = platillos.map((p) => Number(p.margen));
  const minY = Math.min(...margenes, umbralY) - 2;
  const maxY = Math.max(...margenes, umbralY) + 2;
  const x = (v) => 24 + (v / maxX) * (ancho - 48);
  const y = (v) => ALTO - 24 - ((v - minY) / (maxY - minY || 1)) * (ALTO - 48);
  const ux = x(umbralX);
  const uy = y(umbralY);
  const puntos = separar(platillos.map((p) => ({ ...p, x: x(p.vendidos), y: y(Number(p.margen)) })), ancho, ALTO);

  return (
    <div className="matriz-menu">
      <span className="eje-y">Margen por porción →</span>
      <div className="matriz-area" ref={area} style={{ height: ALTO }}>
        <div className="cuadrante rompecabezas" style={{ left: 0, top: 0, width: ux, height: uy }}><b>🧩 Rompecabezas</b></div>
        <div className="cuadrante estrella" style={{ left: ux, top: 0, right: 0, height: uy }}><b>⭐ Estrella</b></div>
        <div className="cuadrante perro" style={{ left: 0, top: uy, width: ux, bottom: 0 }}><b>🐶 Perro</b></div>
        <div className="cuadrante caballo" style={{ left: ux, top: uy, right: 0, bottom: 0 }}><b>🐴 Caballo</b></div>
        <i className="umbral vertical" style={{ left: ux }} />
        <i className="umbral horizontal" style={{ top: uy }} />
        <span className="etiqueta-umbral vertical" style={{ left: ux }}>{umbralX} porciones</span>
        <span className="etiqueta-umbral horizontal" style={{ top: uy }}>{enSoles(umbralY)}</span>
        {puntos.map((p) => (
          <button
            key={p.id}
            type="button"
            className={`punto-menu ${p.clase.toLowerCase()}${elegido === p.id ? ' elegido' : ''}`}
            style={{ left: p.x, top: p.y }}
            onClick={() => onElegir(p.id)}
            onMouseEnter={() => onElegir(p.id)}
            aria-label={`${p.nombre}: ${p.vendidos} porciones, margen ${enSoles(p.margen)}`}
          >
            <Foto nombre={p.nombre} tamano={40} />
            <span className="nombre-punto">{p.nombre}<small>{p.vendidos} · {enSoles(p.margen)}</small></span>
          </button>
        ))}
      </div>
      <span className="eje-x">Porciones vendidas (popularidad) →</span>
    </div>
  );
}

function IngenieriaMenu() {
  const [filtros, setFiltros] = useState(periodoDelMes);
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState('');
  const [elegido, setElegido] = useState(null);

  useEffect(() => {
    api.get('/reportes/menu/', { params: filtros })
      .then((r) => { setDatos(r.data); setError(''); })
      .catch((err) => setError(mensajeError(err, 'No se pudo cargar la ingeniería de menú.')));
  }, [filtros]);

  const cambiar = (e) => setFiltros((f) => ({ ...f, [e.target.name]: e.target.value }));
  const platillos = datos?.platillos ?? [];
  const cuantos = (clase) => platillos.filter((p) => p.clase === clase).length;
  const detalle = platillos.find((p) => p.id === elegido) ?? platillos[0];

  return (
    <div className="pagina catalogo-v2">
      <header className="cabecera">
        <div>
          <h1>Ingeniería de menú</h1>
          <p>Del {fechaCorta(filtros.desde)} al {fechaCorta(filtros.hasta)}: qué platillos convienen, cruzando lo que se vendió (Spring) con el costo de su receta (Catálogo)</p>
        </div>
      </header>

      <div className="barra-herramientas">
        <div className="chips-filtro">
          {PERIODOS.map(([d, texto]) => {
            const p = periodo(d);
            const activo = p.desde === filtros.desde && p.hasta === filtros.hasta;
            return <button key={d} type="button" className={activo ? 'chip-filtro activo' : 'chip-filtro'} onClick={() => setFiltros(p)}>{texto}</button>;
          })}
        </div>
        <label className="campo en-linea">Desde<input type="date" name="desde" value={filtros.desde} max={filtros.hasta} onChange={cambiar} /></label>
        <label className="campo en-linea">Hasta<input type="date" name="hasta" value={filtros.hasta} min={filtros.desde} onChange={cambiar} /></label>
      </div>

      {error && <div className="aviso error">{error}</div>}
      {!datos && !error && <p className="vacio">Cargando…</p>}

      {datos && (
        <>
          <section className="resumenes">
            {Object.entries(CLASES).map(([clave, c]) => (
              <Resumen key={clave} etiqueta={`${c.emoji} ${c.nombre}`} valor={cuantos(clave)} detalle={c.resumen} tono={c.tono} />
            ))}
          </section>

          {platillos.length === 0 ? (
            <section className="tarjeta"><p className="vacio">Ningún platillo activo tiene receta todavía: arma sus recetas en «Recetas y costos» para calcular su margen.</p></section>
          ) : (
            <div className="menu-dos">
              <section className="tarjeta">
                <div className="titulo-tarjeta">
                  <h2>Matriz popularidad × margen</h2>
                  <span className="ayuda">{datos.total_vendidos} porciones servidas</span>
                </div>
                <Matriz datos={datos} elegido={detalle?.id} onElegir={setElegido} />
                <p className="ayuda">
                  Es popular si vendió al menos {datos.umbral_popularidad} porciones (70 % de lo que le tocaría si todos vendieran igual).
                  Es rentable si deja {enSoles(datos.umbral_margen)} o más por porción (el margen promedio de lo vendido).
                </p>
              </section>

              {detalle && (
                <aside className={`tarjeta ficha-menu ${detalle.clase.toLowerCase()}`}>
                  <div className="ficha-foto"><Foto nombre={detalle.nombre} tamano={88} /></div>
                  <span className={`chip clase-${detalle.clase.toLowerCase()}`}>{CLASES[detalle.clase].emoji} {CLASES[detalle.clase].nombre}</span>
                  <h2>{detalle.nombre}</h2>
                  <small className="ayuda">{detalle.categoria}</small>
                  <dl className="ficha-datos">
                    <div><dt>Precio</dt><dd className="mono">{enSoles(detalle.precio)}</dd></div>
                    <div><dt>Costo de receta</dt><dd className="mono">{enSoles(detalle.costo)}</dd></div>
                    <div><dt>Margen por porción</dt><dd className="mono">{enSoles(detalle.margen)}</dd></div>
                    <div><dt>Vendidos</dt><dd className="mono">{detalle.vendidos} ({enPorcentaje(Number(detalle.participacion))})</dd></div>
                    <div><dt>Margen total</dt><dd className="mono">{enSoles(detalle.margen_total)}</dd></div>
                  </dl>
                  <p className="recomendacion">{detalle.recomendacion}</p>
                </aside>
              )}
            </div>
          )}

          <section className="grupos-menu">
            {Object.entries(CLASES).map(([clave, c]) => {
              const grupo = platillos.filter((p) => p.clase === clave);
              return (
                <div key={clave} className={`tarjeta grupo-menu ${clave.toLowerCase()}`}>
                  <h2>{c.emoji} {c.nombre} <small>{grupo.length}</small></h2>
                  {grupo.length === 0 && <p className="vacio">Ninguno.</p>}
                  <ul>
                    {grupo.map((p) => (
                      <li key={p.id}>
                        <button type="button" onClick={() => setElegido(p.id)}>
                          <Foto nombre={p.nombre} tamano={36} />
                          <span><b>{p.nombre}</b><small>{p.vendidos} vendidos · deja {enSoles(p.margen)}</small></span>
                        </button>
                      </li>
                    ))}
                  </ul>
                  {grupo[0] && <p className="ayuda">{grupo[0].recomendacion}</p>}
                </div>
              );
            })}
          </section>

          {datos.sin_costo.length > 0 && (
            <section className="tarjeta">
              <h2>Sin receta, no entran en la matriz</h2>
              <p className="ayuda">Se venden tal cual (bebidas embotelladas, por ejemplo): no tienen costo de receta para calcular su margen.</p>
              <div className="sin-costo">
                {datos.sin_costo.map((p) => <span key={p.id} className="chip">{p.nombre} · {p.vendidos} vendidos</span>)}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}

export default IngenieriaMenu;
