export const API_BASE = (import.meta.env.VITE_C02_API_URL ?? '').trim().replace(/\/+$/, '');
export const CLAVE_TOKEN_LOCAL = 'C02_PUSH_TOKEN';
export const MENSAJE_RED = 'No se pudo conectar con el servidor de avisos. Revisá tu conexión e intentá de nuevo.';
export const MENSAJE_PERMISO_DENEGADO = 'Permiso de avisos denegado. Podés habilitarlo desde la configuración del navegador.';
export const MENSAJE_PERMISO_NO_CONCEDIDO = 'No se concedió el permiso de avisos.';
export const MENSAJE_USUARIO_FALTANTE = 'Ingresá un usuario para los avisos.';
export const MENSAJE_TOKEN_FALTANTE = 'Ingresá el token de avisos (C02_PUSH_TOKEN).';
export const MENSAJE_VAPID_INVALIDA = 'La clave pública VAPID no es válida. Revisá VITE_C02_VAPID_PUBLIC_KEY.';
export const MENSAJE_SUSCRIPCION_GENERICO = 'No se pudo completar la suscripción a los avisos. Revisá los permisos del navegador e intentá de nuevo.';
export const MENSAJE_SERVICIO_PUSH = 'El navegador no pudo conectar con el servicio de push. En Brave, activá "Use Google services for push messaging" en brave://settings/privacy y reiniciá el navegador. En otros navegadores, verificá la conexión al servicio de push.';

export function esErrorServicioPush(error: unknown): boolean {
  if (error === null || typeof error !== 'object') return false;
  const { name, message } = error as { name?: unknown; message?: unknown };
  const texto = typeof message === 'string' ? message.toLowerCase() : '';
  return (
    name === 'AbortError' &&
    (texto.includes('push service') || texto.includes('incognito'))
  );
}

export function mensajeErrorSuscripcion(error: unknown): string {
  return esErrorServicioPush(error) ? MENSAJE_SERVICIO_PUSH : MENSAJE_SUSCRIPCION_GENERICO;
}

export type SoportePush =
  | { estado: 'ok' }
  | { estado: 'ios-sin-instalar' }
  | { estado: 'no-configurado' }
  | { estado: 'sin-soporte'; faltan: string[] };

export function clavePublicaVapid(): string {
  return (import.meta.env.VITE_C02_VAPID_PUBLIC_KEY ?? '').trim();
}

export function esIos(agente = navigator.userAgent): boolean {
  return /iPhone|iPad|iPod/i.test(agente);
}

export function estaInstaladaEnIos(nav: Navigator = navigator): boolean {
  return (nav as Navigator & { standalone?: boolean }).standalone === true;
}

export function detectarSoporte(): SoportePush {
  const faltan: string[] = [];
  if (typeof navigator === 'undefined' || !('serviceWorker' in navigator) || !navigator.serviceWorker) {
    faltan.push('Service Worker');
  }
  if (typeof PushManager === 'undefined') faltan.push('PushManager');
  if (typeof Notification === 'undefined') faltan.push('Notification');
  if (faltan.length > 0) return { estado: 'sin-soporte', faltan };
  if (esIos() && !estaInstaladaEnIos()) return { estado: 'ios-sin-instalar' };
  if (!clavePublicaVapid()) return { estado: 'no-configurado' };
  return { estado: 'ok' };
}

export function mensajeDeSoporte(soporte: SoportePush): string | null {
  if (soporte.estado === 'sin-soporte') {
    return `Este navegador no permite avisos push (falta ${soporte.faltan.join(', ')}). Probá con Chrome en Android o Chrome/Edge en Windows.`;
  }
  if (soporte.estado === 'ios-sin-instalar') {
    return 'En iPhone, tocá Compartir → Agregar a inicio y abrí el monitor desde el ícono para activar los avisos.';
  }
  if (soporte.estado === 'no-configurado') {
    return 'Avisos no configurados: falta VITE_C02_VAPID_PUBLIC_KEY en la compilación.';
  }
  return null;
}

export async function registrarServiceWorker(): Promise<ServiceWorkerRegistration | null> {
  if (typeof navigator === 'undefined' || !('serviceWorker' in navigator) || !navigator.serviceWorker) {
    return null;
  }
  try {
    return await navigator.serviceWorker.register('/sw.js');
  } catch {
    return null;
  }
}

export function leerTokenLocal(): string {
  try {
    return window.localStorage.getItem(CLAVE_TOKEN_LOCAL) ?? '';
  } catch {
    return '';
  }
}

export function guardarTokenLocal(token: string): void {
  try {
    if (token) window.localStorage.setItem(CLAVE_TOKEN_LOCAL, token);
    else window.localStorage.removeItem(CLAVE_TOKEN_LOCAL);
  } catch {
    // Sin almacenamiento disponible: el token queda sólo en memoria.
  }
}

export function hostDeEndpoint(endpoint: string): string {
  try {
    const url = new URL(endpoint);
    return url.protocol === 'https:' && url.hostname ? url.hostname : 'Endpoint inválido';
  } catch {
    return 'Endpoint inválido';
  }
}

export function base64UrlToUint8Array(valor: string): Uint8Array<ArrayBuffer> {
  const normalizado = valor.replace(/-/g, '+').replace(/_/g, '/');
  const relleno = '='.repeat((4 - (normalizado.length % 4)) % 4);
  const binario = atob(normalizado + relleno);
  const bytes = new Uint8Array(new ArrayBuffer(binario.length));
  for (let indice = 0; indice < binario.length; indice += 1) {
    bytes[indice] = binario.charCodeAt(indice);
  }
  return bytes;
}

export function mensajeErrorServidor(status: number): string {
  if (status === 401) return 'Token rechazado (401). Revisá el token de avisos (C02_PUSH_TOKEN).';
  if (status === 503) return 'Los avisos no están configurados en el servidor (503).';
  if (status === 422) return 'El servidor rechazó los datos enviados (422).';
  return `El servidor de avisos respondió ${status}.`;
}
