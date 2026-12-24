import { useEffect, useState } from 'react';
import {
  API_BASE,
  MENSAJE_PERMISO_DENEGADO,
  MENSAJE_PERMISO_NO_CONCEDIDO,
  MENSAJE_RED,
  MENSAJE_TOKEN_FALTANTE,
  MENSAJE_USUARIO_FALTANTE,
  MENSAJE_VAPID_INVALIDA,
  base64UrlToUint8Array,
  clavePublicaVapid,
  detectarSoporte,
  guardarTokenLocal,
  hostDeEndpoint,
  leerTokenLocal,
  mensajeDeSoporte,
  mensajeErrorServidor,
  type SoportePush,
} from './push';

const etiquetasPermiso: Record<NotificationPermission, string> = {
  default: 'Sin decidir',
  granted: 'Concedido',
  denied: 'Denegado',
};

type EstadoSuscripcion = {
  activa: boolean;
  host: string | null;
};

type Mensaje = {
  tipo: 'info' | 'error';
  texto: string;
};

export function AvisosPrueba() {
  const [soporte] = useState<SoportePush>(() => detectarSoporte());
  const [usuario, setUsuario] = useState('ensayo');
  const [token, setToken] = useState<string>(() => leerTokenLocal());
  const [permiso, setPermiso] = useState<NotificationPermission>(
    () => (typeof Notification === 'undefined' ? 'default' : Notification.permission),
  );
  const [suscripcion, setSuscripcion] = useState<EstadoSuscripcion>({ activa: false, host: null });
  const [mensaje, setMensaje] = useState<Mensaje | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const soporteOk = soporte.estado === 'ok';
  const avisoSoporte = mensajeDeSoporte(soporte);

  useEffect(() => {
    if (!soporteOk) return;
    let vigente = true;
    void (async () => {
      try {
        const registro = await navigator.serviceWorker.ready;
        const existente = await registro.pushManager.getSubscription();
        if (!vigente) return;
        if (existente) {
          setSuscripcion({ activa: true, host: hostDeEndpoint(existente.endpoint) });
        }
      } catch {
        // No hay una suscripción recuperable; se podrá activar manualmente.
      }
    })();
    return () => {
      vigente = false;
    };
  }, [soporteOk]);

  const continuarActivacion = async (solicitudPermiso: Promise<NotificationPermission>) => {
    setOcupado(true);
    setMensaje(null);
    try {
      const resultadoPermiso = await solicitudPermiso;
      setPermiso(resultadoPermiso);
      if (resultadoPermiso === 'denied') {
        setMensaje({ tipo: 'error', texto: MENSAJE_PERMISO_DENEGADO });
        return;
      }
      if (resultadoPermiso !== 'granted') {
        setMensaje({ tipo: 'error', texto: MENSAJE_PERMISO_NO_CONCEDIDO });
        return;
      }

      const usuarioLimpio = usuario.trim();
      const tokenLimpio = token.trim();
      if (!usuarioLimpio) {
        setMensaje({ tipo: 'error', texto: MENSAJE_USUARIO_FALTANTE });
        return;
      }
      if (!tokenLimpio) {
        setMensaje({ tipo: 'error', texto: MENSAJE_TOKEN_FALTANTE });
        return;
      }

      let clave: Uint8Array<ArrayBuffer>;
      try {
        clave = base64UrlToUint8Array(clavePublicaVapid());
      } catch {
        setMensaje({ tipo: 'error', texto: MENSAJE_VAPID_INVALIDA });
        return;
      }

      const registro = await navigator.serviceWorker.ready;
      let suscripcionActual = await registro.pushManager.getSubscription();
      if (!suscripcionActual) {
        suscripcionActual = await registro.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: clave,
        });
      }
      const host = hostDeEndpoint(suscripcionActual.endpoint);
      setSuscripcion({ activa: true, host });

      let respuesta: Response;
      try {
        respuesta = await fetch(`${API_BASE}/api/ensayo/push/suscripcion`, {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${tokenLimpio}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            usuario: usuarioLimpio,
            suscripcion: suscripcionActual.toJSON(),
            user_agent: navigator.userAgent,
          }),
        });
      } catch {
        setMensaje({ tipo: 'error', texto: MENSAJE_RED });
        return;
      }

      if (!respuesta.ok) {
        setMensaje({ tipo: 'error', texto: mensajeErrorServidor(respuesta.status) });
        return;
      }

      setMensaje({
        tipo: 'info',
        texto: `Avisos activados para “${usuarioLimpio}”. La suscripción quedó registrada en el servidor.`,
      });
    } catch {
      setMensaje({
        tipo: 'error',
        texto: 'No se pudo completar la suscripción a los avisos. Revisá los permisos del navegador e intentá de nuevo.',
      });
    } finally {
      setOcupado(false);
    }
  };

  const activar = () => {
    if (!soporteOk || ocupado) return;
    let solicitudPermiso: Promise<NotificationPermission>;
    try {
      // En iOS el pedido de permiso debe iniciarse sincrónicamente dentro del click.
      solicitudPermiso = Promise.resolve(Notification.requestPermission());
    } catch {
      setMensaje({ tipo: 'error', texto: 'No se pudo solicitar el permiso de avisos.' });
      return;
    }
    void continuarActivacion(solicitudPermiso);
  };

  const continuarBaja = async () => {
    setOcupado(true);
    setMensaje(null);
    try {
      const tokenLimpio = token.trim();
      if (!tokenLimpio) {
        setMensaje({ tipo: 'error', texto: MENSAJE_TOKEN_FALTANTE });
        return;
      }
      const registro = await navigator.serviceWorker.ready;
      const existente = await registro.pushManager.getSubscription();
      if (!existente) {
        setSuscripcion({ activa: false, host: null });
        setMensaje({ tipo: 'info', texto: 'No había una suscripción activa en este navegador.' });
        return;
      }

      const endpoint = existente.endpoint;
      await existente.unsubscribe();
      setSuscripcion({ activa: false, host: null });

      let respuesta: Response;
      try {
        respuesta = await fetch(`${API_BASE}/api/ensayo/push/baja`, {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${tokenLimpio}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ endpoint }),
        });
      } catch {
        setMensaje({
          tipo: 'error',
          texto: 'La suscripción local se eliminó, pero no se pudo conectar con el servidor de avisos para registrar la baja.',
        });
        return;
      }

      if (!respuesta.ok) {
        setMensaje({
          tipo: 'error',
          texto: `La suscripción local se eliminó, pero el servidor no registró la baja. ${mensajeErrorServidor(respuesta.status)}`,
        });
        return;
      }

      setMensaje({ tipo: 'info', texto: 'Avisos dados de baja en este navegador y en el servidor.' });
    } catch {
      setMensaje({
        tipo: 'error',
        texto: 'No se pudo dar de baja la suscripción a los avisos. Intentá de nuevo.',
      });
    } finally {
      setOcupado(false);
    }
  };

  const darDeBaja = () => {
    if (!soporteOk || ocupado || !suscripcion.activa) return;
    void continuarBaja();
  };

  return (
    <section className="avisos" aria-labelledby="avisos-titulo">
      <h2 id="avisos-titulo">Avisos de prueba</h2>
      <p className="avisos-detalle">
        Web Push con VAPID para probar notificaciones en este dispositivo. El token se guarda sólo en este navegador.
      </p>

      {avisoSoporte && (
        <p className="aviso avisos-soporte" role="status" aria-label="Soporte de avisos">
          {avisoSoporte}
        </p>
      )}

      <div className="avisos-campos">
        <div className="avisos-campo">
          <label htmlFor="avisos-usuario">Usuario</label>
          <input
            id="avisos-usuario"
            type="text"
            value={usuario}
            onChange={(evento) => setUsuario(evento.target.value)}
            disabled={!soporteOk}
            autoComplete="username"
            maxLength={100}
          />
        </div>
        <div className="avisos-campo">
          <label htmlFor="avisos-token">Token de avisos (C02_PUSH_TOKEN)</label>
          <input
            id="avisos-token"
            type="password"
            value={token}
            onChange={(evento) => {
              setToken(evento.target.value);
              guardarTokenLocal(evento.target.value);
            }}
            disabled={!soporteOk}
            autoComplete="off"
            spellCheck={false}
          />
        </div>
      </div>

      <div className="avisos-acciones">
        <button type="button" onClick={activar} disabled={!soporteOk || ocupado} aria-busy={ocupado}>
          Activar avisos
        </button>
        <button
          type="button"
          className="boton-secundario"
          onClick={darDeBaja}
          disabled={!soporteOk || !suscripcion.activa || ocupado}
          aria-busy={ocupado}
        >
          Dar de baja
        </button>
      </div>

      <dl className="avisos-estado">
        <div>
          <dt>Permiso</dt>
          <dd>
            <output aria-label="Permiso de avisos">{etiquetasPermiso[permiso]}</output>
          </dd>
        </div>
        <div>
          <dt>Suscripción</dt>
          <dd>
            <output aria-label="Suscripción de avisos">
              {suscripcion.activa && suscripcion.host ? `Activa · ${suscripcion.host}` : 'Sin suscripción'}
            </output>
          </dd>
        </div>
      </dl>

      {mensaje && (
        <p
          className={mensaje.tipo === 'error' ? 'avisos-mensaje avisos-mensaje-error' : 'avisos-mensaje'}
          role={mensaje.tipo === 'error' ? 'alert' : 'status'}
          aria-live={mensaje.tipo === 'error' ? 'assertive' : 'polite'}
          aria-label="Resultado de avisos"
        >
          {mensaje.texto}
        </p>
      )}
    </section>
  );
}
