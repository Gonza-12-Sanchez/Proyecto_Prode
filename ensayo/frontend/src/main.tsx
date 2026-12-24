import { StrictMode, useCallback, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AvisosPrueba } from './AvisosPrueba';
import { registrarServiceWorker } from './push';
import './style.css';

type Partido = {
  local: string;
  visitante: string;
  estado: 'programado' | 'en_juego' | 'finalizado';
  goles_local: number | null;
  goles_visitante: number | null;
  puntos_prueba: number | null;
  actualizado_en: string;
  fuente?: 'sintetica' | 'bzzoiro';
};

type Lectura = { partido: Partido; recibidoEn: number; demora: number | null };

const REFRESCO_MS = 5_000;
const API_BASE = (import.meta.env.VITE_C02_API_URL ?? '').trim().replace(/\/+$/, '');
const hora = new Intl.DateTimeFormat('es-AR', {
  timeZone: 'America/Argentina/Buenos_Aires',
  timeStyle: 'medium',
});
const duracion = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 1 });
const estados = { programado: 'Programado', en_juego: 'En juego', finalizado: 'Finalizado' };

function App() {
  const [lectura, setLectura] = useState<Lectura | null>(null);
  const [error, setError] = useState(false);
  const [actualizando, setActualizando] = useState(true);
  const enCurso = useRef<AbortController | null>(null);

  const actualizar = useCallback(async () => {
    if (enCurso.current) return;
    const controller = new AbortController();
    enCurso.current = controller;
    setActualizando(true);
    const timeout = window.setTimeout(() => controller.abort(), 4_000);

    try {
      const response = await fetch(`${API_BASE}/api/ensayo/partido`, {
        signal: controller.signal,
        cache: 'no-store',
      });
      if (!response.ok) throw new Error('Falló la lectura del partido.');
      const partido: Partido = await response.json();
      const recibidoEn = Date.now();
      if (enCurso.current !== controller) return;
      setLectura((previa) => {
        let demora = null;
        if (previa) {
          demora = previa.partido.actualizado_en === partido.actualizado_en
            ? previa.demora
            : Math.max(0, recibidoEn - Date.parse(partido.actualizado_en));
        }
        return { partido, recibidoEn, demora };
      });
      setError(false);
    } catch {
      if (enCurso.current === controller) setError(true);
    } finally {
      window.clearTimeout(timeout);
      if (enCurso.current === controller) {
        enCurso.current = null;
        setActualizando(false);
      }
    }
  }, []);

  useEffect(() => {
    void actualizar();
    const intervalo = window.setInterval(actualizar, REFRESCO_MS);
    return () => {
      window.clearInterval(intervalo);
      const controller = enCurso.current;
      enCurso.current = null;
      controller?.abort();
    };
  }, [actualizar]);

  const partido = lectura?.partido;
  const marcador = partido?.goles_local != null && partido.goles_visitante != null
    ? `${partido.goles_local} – ${partido.goles_visitante}`
    : '—';
  const puntos = partido?.puntos_prueba;
  const estado = partido ? estados[partido.estado] : error ? 'Sin datos' : 'Cargando';
  const estadoConexion = error ? 'Interrumpida' : lectura ? 'Operativa' : 'Comprobando';

  return (
    <>
      <header className="barra">
        <div className="marco barra-interior">
          <div className="identidad"><span className="simbolo" aria-hidden="true">P</span> PRODE</div>
          <span className="entorno">Ensayo local · C-02</span>
        </div>
      </header>
      <main className="marco">
        <div className="cabecera">
          <div>
            <h1>Monitor de partidos</h1>
            <p>{partido?.fuente === 'bzzoiro'
              ? 'Marcador de Bzzoiro, puntos de prueba y demora.'
              : 'Marcador, puntos de prueba y demora.'}</p>
          </div>
          <button type="button" onClick={actualizar} disabled={actualizando} aria-label="Actualizar">
            {actualizando ? 'Actualizando…' : 'Actualizar'}
          </button>
        </div>

        {error && (
          <p className="aviso" role="alert">
            {lectura ? 'Último dato recibido. La conexión con el ensayo se interrumpió.' : 'No se pudo leer el partido. Comprobá la API y volvé a actualizar.'}
          </p>
        )}

        <div className="grilla">
          <section className="partido" aria-label="Partido de prueba">
            <header className="partido-cabecera">
              <h2>Partido de prueba</h2>
              <span className={partido?.estado === 'en_juego' && !error ? 'estado activo' : 'estado'}>
                <span className="punto" aria-hidden="true" />{estado}
              </span>
            </header>
            <div className="cancha">
              <div className="equipo">
                <span className="ficha ficha-local" aria-hidden="true">L</span>
                <span>{partido?.local ?? 'Local'}</span>
              </div>
              <output className="marcador" aria-label="Marcador">{marcador}</output>
              <div className="equipo">
                <span className="ficha ficha-visitante" aria-hidden="true">V</span>
                <span>{partido?.visitante ?? 'Visitante'}</span>
              </div>
            </div>
            <div className="partido-pie">
              <div>
                <span className="detalle-etiqueta">Pronóstico sintético</span>
                <strong>2 – 1</strong>
              </div>
              <div>
                <span className="detalle-etiqueta">Puntos de prueba</span>
                <output aria-label="Puntos de prueba">
                  {puntos != null ? `${puntos} pts` : partido?.estado === 'finalizado' ? 'Pendiente' : '—'}
                </output>
              </div>
            </div>
          </section>

          <section className="conexion" aria-labelledby="conexion-titulo">
            <h2 id="conexion-titulo">Conexión</h2>
            <output className={error ? 'conexion-estado interrumpida' : 'conexion-estado'} aria-label="Conexión">
              <span className="punto" aria-hidden="true" />{estadoConexion}
            </output>
            <dl>
              <div><dt>Ruta de lectura</dt><dd>FastAPI → PostgreSQL</dd></div>
              <div>
                <dt>Última lectura correcta · ART</dt>
                <dd>{lectura ? hora.format(lectura.recibidoEn) : '—'}</dd>
              </div>
              <div>
                <dt>Última escritura · ART</dt>
                <dd>{partido ? hora.format(new Date(partido.actualizado_en)) : '—'}</dd>
              </div>
              <div>
                <dt>Demora de escritura a detección</dt>
                <dd>{lectura?.demora != null ? `${duracion.format(lectura.demora / 1_000)} s` : 'Sin cambios medidos'}</dd>
              </div>
            </dl>
            <p className="refresco">Actualización automática cada 5 s</p>
          </section>
        </div>

        <AvisosPrueba />
      </main>
    </>
  );
}

void registrarServiceWorker();
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
