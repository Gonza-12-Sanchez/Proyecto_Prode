import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const raiz = fileURLToPath(new URL('..', import.meta.url));
const clavePublicaPrueba = 'BDV9VlW0wVRJFnsZe2-GUmtCxY4GgXS2xrx5aa8X-xqTy91cXGkAjnJ6OaqdHVuxp0K0YOHxCX77cOFlaTBugMA';
const partido = {
  local: 'Local de prueba',
  visitante: 'Visitante de prueba',
  estado: 'en_juego',
  goles_local: 1,
  goles_visitante: 0,
  puntos_prueba: null,
  actualizado_en: new Date().toISOString(),
  fuente: 'sintetica',
};

type OpcionesStub = {
  permiso?: NotificationPermission;
  permisoResultado?: NotificationPermission;
  suscripcionExistente?: boolean;
  sinServiceWorker?: boolean;
  sinPushManager?: boolean;
  sinNotification?: boolean;
  ios?: boolean;
  standalone?: boolean;
  errorSubscribe?: { nombre: string; mensaje: string };
};

async function instalarStubs(page: Page, opciones: OpcionesStub = {}) {
  await page.route('**/api/ensayo/partido', (route) => route.fulfill({ json: partido }));
  await page.addInitScript((opts) => {
    const win = window as any;
    win.__push = {
      llamadas: [] as string[],
      orden: [] as string[],
      permisoSincrono: null as boolean | null,
      opcionesSuscripcion: null as any,
      registroUrl: null as string | null,
    };

    let existe = opts.suscripcionExistente === true;
    let permiso: NotificationPermission = opts.permiso ?? 'default';
    const suscripcion = {
      endpoint: 'https://fcm.googleapis.com/fcm/send/token-secreto-123',
      toJSON() {
        return { endpoint: this.endpoint, keys: { p256dh: 'p256dh-de-prueba', auth: 'auth-de-prueba' } };
      },
      async unsubscribe() {
        win.__push.llamadas.push('unsubscribe');
        existe = false;
        return true;
      },
    };

    if (!opts.sinNotification) {
      function FakeNotification() {}
      Object.defineProperty(FakeNotification, 'permission', { get: () => permiso, configurable: true });
      (FakeNotification as any).requestPermission = () => {
        win.__push.llamadas.push('requestPermission');
        win.__push.permisoSincrono = win.__push.orden.length === 0;
        win.__push.orden.push('permiso');
        permiso = opts.permisoResultado ?? 'granted';
        return Promise.resolve(permiso);
      };
      Object.defineProperty(window, 'Notification', { value: FakeNotification, configurable: true, writable: true });
    } else {
      Object.defineProperty(window, 'Notification', { value: undefined, configurable: true, writable: true });
    }

    if (opts.sinPushManager) {
      Object.defineProperty(window, 'PushManager', { value: undefined, configurable: true, writable: true });
    }

    if (opts.sinServiceWorker) {
      Object.defineProperty(navigator, 'serviceWorker', { value: undefined, configurable: true });
    } else {
      const pushManager = {
        async getSubscription() {
          win.__push.llamadas.push('getSubscription');
          win.__push.orden.push('getSubscription');
          return existe ? suscripcion : null;
        },
        async subscribe(options: PushSubscriptionOptionsInit) {
          win.__push.llamadas.push('subscribe');
          win.__push.orden.push('subscribe');
          if (opts.errorSubscribe) {
            throw new DOMException(opts.errorSubscribe.mensaje, opts.errorSubscribe.nombre);
          }
          const clave = options.applicationServerKey as Uint8Array | undefined;
          win.__push.opcionesSuscripcion = {
            userVisibleOnly: options.userVisibleOnly,
            esUint8Array: clave instanceof Uint8Array,
            clave: clave ? Array.from(clave) : null,
          };
          existe = true;
          return suscripcion;
        },
      };
      const registro = { pushManager };
      const readyPromise = Promise.resolve(registro);
      const serviceWorkerStub = {
        async register(url: string) {
          win.__push.llamadas.push(`register:${url}`);
          win.__push.registroUrl = url;
          return registro;
        },
        get ready() {
          win.__push.llamadas.push('ready');
          win.__push.orden.push('ready');
          return readyPromise;
        },
      };
      Object.defineProperty(navigator, 'serviceWorker', { value: serviceWorkerStub, configurable: true });
    }

    if (opts.ios) {
      Object.defineProperty(navigator, 'userAgent', {
        value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        configurable: true,
      });
      Object.defineProperty(navigator, 'standalone', { value: opts.standalone === true, configurable: true });
    }
  }, opciones);
}

function dimensionesPng(ruta: string) {
  const bytes = readFileSync(ruta);
  expect(bytes.subarray(0, 8).toString('hex')).toBe('89504e470d0a1a0a');
  expect(bytes.subarray(12, 16).toString('ascii')).toBe('IHDR');
  return { ancho: bytes.readUInt32BE(16), alto: bytes.readUInt32BE(20) };
}

function construirSinVapid(outDir: string) {
  const env = { ...process.env };
  delete env.VITE_C02_VAPID_PUBLIC_KEY;
  delete env.VITE_C02_API_URL;
  execFileSync(
    process.execPath,
    [join(raiz, 'node_modules', 'vite', 'bin', 'vite.js'), 'build', '--outDir', outDir, '--emptyOutDir'],
    { cwd: raiz, env, stdio: 'pipe' },
  );
}

function cargarServiceWorker(clients: {
  matchAll: () => Promise<Array<{ focus?: () => Promise<void> }>>;
  openWindow: (url: string) => Promise<void>;
}) {
  const codigo = readFileSync(join(raiz, 'public', 'sw.js'), 'utf8');
  const listeners = new Map<string, (event: any) => void>();
  const notificaciones: Array<{ titulo: string; opciones: any }> = [];
  const self = {
    addEventListener(tipo: string, fn: (event: any) => void) {
      listeners.set(tipo, fn);
    },
    registration: {
      async showNotification(titulo: string, opciones: any) {
        notificaciones.push({ titulo, opciones });
      },
    },
    clients,
  };
  runInNewContext(codigo, { self, console, Date });
  return { listeners, notificaciones };
}

test('publica manifest, service worker, íconos PNG y metadatos PWA', () => {
  const manifest = JSON.parse(readFileSync(join(raiz, 'public', 'manifest.webmanifest'), 'utf8'));
  expect(manifest.name).toContain('PRODE');
  expect(manifest.short_name).toBe('PRODE Ensayo');
  expect(manifest.id).toBe('/');
  expect(manifest.start_url).toBe('/');
  expect(manifest.scope).toBe('/');
  expect(manifest.display).toBe('standalone');
  expect(manifest.background_color).toBe('#0d1616');
  expect(manifest.theme_color).toBe('#0d1616');
  const iconos = new Map<string, string>(manifest.icons.map((icono: any) => [icono.sizes, icono.src]));
  expect(iconos.get('192x192')).toBe('/icons/icon-192.png');
  expect(iconos.get('512x512')).toBe('/icons/icon-512.png');
  expect(dimensionesPng(join(raiz, 'public', 'icons', 'icon-192.png'))).toEqual({ ancho: 192, alto: 192 });
  expect(dimensionesPng(join(raiz, 'public', 'icons', 'icon-512.png'))).toEqual({ ancho: 512, alto: 512 });
  expect(dimensionesPng(join(raiz, 'public', 'icons', 'apple-touch-icon.png'))).toEqual({ ancho: 180, alto: 180 });

  const headers = readFileSync(join(raiz, 'public', '_headers'), 'utf8');
  expect(headers).toMatch(/\/sw\.js\r?\n\s+Cache-Control:\s*no-cache/);

  const html = readFileSync(join(raiz, 'index.html'), 'utf8');
  expect(html).toContain('<link rel="manifest" href="/manifest.webmanifest" />');
  expect(html).toContain('<link rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png" />');
  expect(html).toMatch(/<meta name="apple-mobile-web-app-capable" content="yes" \/>/);
  expect(html).toMatch(/<meta name="apple-mobile-web-app-status-bar-style" content="[^"]+" \/>/);
  expect(html).toMatch(/<meta name="apple-mobile-web-app-title" content="PRODE Ensayo" \/>/);
});

test('el service worker muestra siempre una notificación y enfoca o abre la app', async () => {
  const payload = {
    titulo: 'Aviso de prueba',
    cuerpo: 'Prueba enviada 2026-12-24 15:00:00 UTC',
    enviado_en: '2026-12-24T15:00:00+00:00',
    clave: 'clave-123',
    tipo: 'prueba',
  };
  const dataJson = (valor: unknown) => ({ json: () => valor, text: () => JSON.stringify(valor) });
  const dataTexto = (texto: string) => ({
    json: () => {
      throw new SyntaxError('No es JSON');
    },
    text: () => texto,
  });

  let enfocados = 0;
  const abiertas: string[] = [];
  const conVentana = cargarServiceWorker({
    matchAll: async () => [{ focus: async () => { enfocados += 1; } }],
    openWindow: async (url) => { abiertas.push(url); },
  });
  const esperas: Promise<unknown>[] = [];
  const push = conVentana.listeners.get('push');
  expect(typeof push).toBe('function');
  push!({
    data: dataJson(payload),
    waitUntil: (promesa: Promise<unknown>) => { esperas.push(promesa); },
  });
  expect(esperas).toHaveLength(1);
  await Promise.all(esperas);
  expect(conVentana.notificaciones).toHaveLength(1);
  expect(conVentana.notificaciones[0].titulo).toBe('Aviso de prueba');
  expect(conVentana.notificaciones[0].opciones.body).toBe(payload.cuerpo);
  expect(conVentana.notificaciones[0].opciones.tag).toContain('clave-123');
  expect(conVentana.notificaciones[0].opciones.data).toMatchObject({
    clave: 'clave-123',
    tipo: 'prueba',
    enviado_en: payload.enviado_en,
  });

  esperas.length = 0;
  push!({
    data: dataTexto('Texto plano de respaldo'),
    waitUntil: (promesa: Promise<unknown>) => { esperas.push(promesa); },
  });
  expect(esperas).toHaveLength(1);
  await Promise.all(esperas);
  expect(conVentana.notificaciones).toHaveLength(2);
  expect(conVentana.notificaciones[1].titulo).toContain('PRODE');
  expect(conVentana.notificaciones[1].opciones.body).toBe('Texto plano de respaldo');

  let cerrada = 0;
  const click = conVentana.listeners.get('notificationclick');
  expect(typeof click).toBe('function');
  const esperasClick: Promise<unknown>[] = [];
  click!({
    notification: { close: () => { cerrada += 1; }, data: { url: '/' } },
    waitUntil: (promesa: Promise<unknown>) => { esperasClick.push(promesa); },
  });
  await Promise.all(esperasClick);
  expect(cerrada).toBe(1);
  expect(enfocados).toBe(1);
  expect(abiertas).toEqual([]);

  const sinVentana = cargarServiceWorker({
    matchAll: async () => [],
    openWindow: async (url) => { abiertas.push(url); },
  });
  let cerradaSinVentana = 0;
  const esperasSinVentana: Promise<unknown>[] = [];
  sinVentana.listeners.get('notificationclick')!({
    notification: { close: () => { cerradaSinVentana += 1; }, data: { url: '/' } },
    waitUntil: (promesa: Promise<unknown>) => { esperasSinVentana.push(promesa); },
  });
  await Promise.all(esperasSinVentana);
  expect(cerradaSinVentana).toBe(1);
  expect(abiertas).toEqual(['/']);
});

test('muestra la sección Avisos de prueba con usuario por defecto y token persistido', async ({ page }) => {
  await instalarStubs(page);
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Avisos de prueba' })).toBeVisible();
  await expect(page.getByLabel('Usuario')).toHaveValue('ensayo');
  const token = page.getByLabel(/Token de avisos/);
  await expect(token).toHaveAttribute('type', 'password');
  await expect(token).toHaveValue('');
  await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeEnabled();
  await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeDisabled();
  await expect(page.getByLabel('Permiso de avisos')).toHaveText('Sin decidir');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
  expect(await page.evaluate(() => (window as any).__push.registroUrl)).toBe('/sw.js');

  const tokenSecreto = 'token-persistente-de-prueba';
  await token.fill(tokenSecreto);
  expect(await page.evaluate(() => localStorage.getItem('C02_PUSH_TOKEN'))).toBe(tokenSecreto);
  await page.reload();
  await expect(page.getByLabel(/Token de avisos/)).toHaveValue(tokenSecreto);
});

for (const caso of [
  { nombre: 'Notification', opciones: { sinNotification: true }, falta: 'Notification' },
  { nombre: 'PushManager', opciones: { sinPushManager: true }, falta: 'PushManager' },
  { nombre: 'Service Worker', opciones: { sinServiceWorker: true }, falta: 'Service Worker' },
]) {
  test(`explica cuando falta ${caso.nombre} y no intenta suscribir`, async ({ page }) => {
    await instalarStubs(page, caso.opciones);
    await page.goto('/');
    const soporte = page.getByRole('status', { name: 'Soporte de avisos' });
    await expect(soporte).toContainText('Este navegador no permite avisos push');
    await expect(soporte).toContainText(caso.falta);
    await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeDisabled();
    const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
    expect(llamadas).not.toContain('requestPermission');
    expect(llamadas).not.toContain('subscribe');
    expect(llamadas).not.toContain('getSubscription');
  });
}

test('en iPhone sin instalar explica que hay que agregar a inicio y abrir desde el ícono', async ({ page }) => {
  await instalarStubs(page, { ios: true, standalone: false });
  await page.goto('/');
  const soporte = page.getByRole('status', { name: 'Soporte de avisos' });
  await expect(soporte).toContainText('Agregar a inicio');
  await expect(soporte).toContainText('ícono');
  await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeDisabled();
});

test('sin VITE_C02_VAPID_PUBLIC_KEY avisa que no está configurado, no suscribe y el build copia public', async ({ page }) => {
  const outDir = mkdtempSync(join(tmpdir(), 'c02-avisos-sin-vapid-'));
  let server: ReturnType<typeof createServer> | undefined;
  try {
    construirSinVapid(outDir);
    for (const archivo of [
      'manifest.webmanifest',
      'sw.js',
      '_headers',
      'icons/icon-192.png',
      'icons/icon-512.png',
      'icons/apple-touch-icon.png',
    ]) {
      expect(existsSync(join(outDir, archivo)), `falta ${archivo} en el build`).toBe(true);
    }

    const mime: Record<string, string> = {
      '.html': 'text/html; charset=utf-8',
      '.js': 'text/javascript; charset=utf-8',
      '.css': 'text/css; charset=utf-8',
      '.webmanifest': 'application/manifest+json',
      '.png': 'image/png',
    };
    server = createServer((req, res) => {
      const ruta = req.url === '/' ? '/index.html' : (req.url ?? '/index.html').split('?')[0];
      const archivo = join(outDir, ruta);
      try {
        const contenido = readFileSync(archivo);
        res.writeHead(200, { 'content-type': mime[extname(archivo)] ?? 'application/octet-stream' });
        res.end(contenido);
      } catch {
        res.writeHead(404);
        res.end();
      }
    });
    await new Promise<void>((resolve) => server!.listen(0, '127.0.0.1', resolve));
    const direccion = server.address();
    if (direccion === null || typeof direccion === 'string') throw new Error('Sin puerto efímero.');
    const origen = `http://127.0.0.1:${direccion.port}`;

    await page.route('**/api/ensayo/partido', (route) => route.fulfill({ json: partido }));
    await instalarStubs(page, { permisoResultado: 'granted' });
    const pedidosPush: string[] = [];
    page.on('request', (req) => {
      if (req.url().includes('/api/ensayo/push/')) pedidosPush.push(req.url());
    });

    await page.goto(`${origen}/`);
    await expect(page.getByRole('heading', { name: 'Monitor de partidos' })).toBeVisible();
    const soporte = page.getByRole('status', { name: 'Soporte de avisos' });
    await expect(soporte).toContainText('Avisos no configurados');
    await expect(soporte).toContainText('VITE_C02_VAPID_PUBLIC_KEY');
    await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeDisabled();
    const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
    expect(llamadas).toContain('register:/sw.js');
    expect(llamadas).not.toContain('requestPermission');
    expect(llamadas).not.toContain('subscribe');
    expect(pedidosPush).toEqual([]);
  } finally {
    if (server) await new Promise<void>((resolve) => server!.close(() => resolve()));
    rmSync(outDir, { recursive: true, force: true });
  }
});

test('activa avisos con permiso sincrónico, registra la suscripción y no expone endpoint ni token en logs', async ({ page }) => {
  await instalarStubs(page);
  const errores: string[] = [];
  const consola: string[] = [];
  page.on('pageerror', (error) => errores.push(error.message));
  page.on('console', (mensaje) => consola.push(mensaje.text()));
  const pedidos: Array<{
    url: string;
    method: string;
    authorization: string | undefined;
    contentType: string | undefined;
    body: any;
  }> = [];
  await page.route('**/api/ensayo/push/suscripcion', async (route) => {
    const request = route.request();
    pedidos.push({
      url: request.url(),
      method: request.method(),
      authorization: request.headers()['authorization'],
      contentType: request.headers()['content-type'],
      body: request.postDataJSON(),
    });
    await route.fulfill({
      json: { suscripcion_id: 7, usuario: 'ensayo', host: 'fcm.googleapis.com', activa: true },
    });
  });
  await page.goto('/');
  const tokenSecreto = 'token-push-ultra-secreto-123';
  await page.getByLabel(/Token de avisos/).fill(tokenSecreto);
  await expect(page.getByLabel('Usuario')).toHaveValue('ensayo');
  await page.evaluate(() => {
    const push = (window as any).__push;
    push.orden = [];
    push.permisoSincrono = null;
  });
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('status', { name: 'Resultado de avisos' })).toContainText('Avisos activados');
  await expect(page.getByLabel('Permiso de avisos')).toHaveText('Concedido');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeEnabled();

  const estado = await page.evaluate(() => {
    const push = (window as any).__push;
    return {
      orden: push.orden,
      permisoSincrono: push.permisoSincrono,
      opciones: push.opcionesSuscripcion,
      llamadas: push.llamadas,
    };
  });
  expect(estado.permisoSincrono).toBe(true);
  expect(estado.orden[0]).toBe('permiso');
  expect(estado.orden.indexOf('permiso')).toBeLessThan(estado.orden.indexOf('ready'));
  expect(estado.orden.indexOf('ready')).toBeLessThan(estado.orden.indexOf('getSubscription'));
  expect(estado.orden.indexOf('getSubscription')).toBeLessThan(estado.orden.indexOf('subscribe'));
  expect(estado.opciones.userVisibleOnly).toBe(true);
  expect(estado.opciones.esUint8Array).toBe(true);
  expect(estado.opciones.clave).toEqual([...Buffer.from(clavePublicaPrueba, 'base64url')]);

  expect(pedidos).toHaveLength(1);
  expect(pedidos[0].url).toContain('/api/ensayo/push/suscripcion');
  expect(pedidos[0].method).toBe('POST');
  expect(pedidos[0].authorization).toBe(`Bearer ${tokenSecreto}`);
  expect(pedidos[0].contentType).toContain('application/json');
  expect(pedidos[0].body).toMatchObject({
    usuario: 'ensayo',
    suscripcion: {
      endpoint: 'https://fcm.googleapis.com/fcm/send/token-secreto-123',
      keys: { p256dh: 'p256dh-de-prueba', auth: 'auth-de-prueba' },
    },
  });
  expect(typeof pedidos[0].body.user_agent).toBe('string');
  expect(pedidos[0].body.user_agent.length).toBeGreaterThan(0);

  const contenido = await page.locator('body').innerText();
  expect(contenido).toContain('fcm.googleapis.com');
  expect(contenido).not.toContain('token-secreto-123');
  expect(contenido).not.toContain(tokenSecreto);
  expect(consola.filter((texto) => texto.includes(tokenSecreto))).toEqual([]);
  expect(errores).toEqual([]);
});

test('reutiliza una suscripción existente al activar sin volver a suscribir', async ({ page }) => {
  await instalarStubs(page, { suscripcionExistente: true });
  let cuerpo: any = null;
  await page.route('**/api/ensayo/push/suscripcion', (route) => {
    cuerpo = route.request().postDataJSON();
    return route.fulfill({
      json: { suscripcion_id: 8, usuario: 'ensayo', host: 'fcm.googleapis.com', activa: true },
    });
  });
  await page.goto('/');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  await page.getByLabel(/Token de avisos/).fill('token-reuso');
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('status', { name: 'Resultado de avisos' })).toContainText('Avisos activados');
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('getSubscription');
  expect(llamadas).not.toContain('subscribe');
  expect(cuerpo.suscripcion.endpoint).toBe('https://fcm.googleapis.com/fcm/send/token-secreto-123');
});

test('si se deniega el permiso muestra el estado y no intenta suscribir ni enviar POST', async ({ page }) => {
  await instalarStubs(page, { permisoResultado: 'denied' });
  const pedidosPush: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/ensayo/push/')) pedidosPush.push(request.url());
  });
  await page.goto('/');
  await page.getByLabel(/Token de avisos/).fill('token-denegado');
  await page.evaluate(() => {
    const push = (window as any).__push;
    push.llamadas = [];
    push.orden = [];
    push.permisoSincrono = null;
  });
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('alert', { name: 'Resultado de avisos' })).toContainText('Permiso de avisos denegado');
  await expect(page.getByLabel('Permiso de avisos')).toHaveText('Denegado');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
  const estado = await page.evaluate(() => {
    const push = (window as any).__push;
    return { llamadas: push.llamadas, permisoSincrono: push.permisoSincrono };
  });
  expect(estado.permisoSincrono).toBe(true);
  expect(estado.llamadas).toContain('requestPermission');
  expect(estado.llamadas).not.toContain('ready');
  expect(estado.llamadas).not.toContain('subscribe');
  expect(pedidosPush).toEqual([]);
});

test('si el permiso queda sin decidir no suscribe ni envía POST', async ({ page }) => {
  await instalarStubs(page, { permisoResultado: 'default' });
  const pedidosPush: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/ensayo/push/')) pedidosPush.push(request.url());
  });
  await page.goto('/');
  await page.getByLabel(/Token de avisos/).fill('token-sin-decidir');
  await page.evaluate(() => {
    (window as any).__push.llamadas = [];
  });
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('alert', { name: 'Resultado de avisos' })).toContainText('No se concedió el permiso');
  await expect(page.getByLabel('Permiso de avisos')).toHaveText('Sin decidir');
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('requestPermission');
  expect(llamadas).not.toContain('ready');
  expect(llamadas).not.toContain('subscribe');
  expect(pedidosPush).toEqual([]);
});

test('sin token no registra la suscripción aunque el permiso esté concedido', async ({ page }) => {
  await instalarStubs(page);
  const pedidosPush: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/ensayo/push/')) pedidosPush.push(request.url());
  });
  await page.goto('/');
  await page.evaluate(() => {
    (window as any).__push.llamadas = [];
  });
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('alert', { name: 'Resultado de avisos' })).toContainText('Ingresá el token de avisos');
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('requestPermission');
  expect(llamadas).not.toContain('ready');
  expect(llamadas).not.toContain('subscribe');
  expect(pedidosPush).toEqual([]);
});

for (const caso of [
  { status: 401, texto: 'Token rechazado (401)' },
  { status: 503, texto: 'no están configurados en el servidor (503)' },
  { status: 422, texto: 'rechazó los datos enviados (422)' },
]) {
  test(`informa error legible cuando la API responde ${caso.status}`, async ({ page }) => {
    await instalarStubs(page);
    await page.route('**/api/ensayo/push/suscripcion', (route) =>
      route.fulfill({ status: caso.status, json: { detail: 'Error de prueba' } }));
    await page.goto('/');
    await page.getByLabel(/Token de avisos/).fill('token-error');
    await page.getByRole('button', { name: 'Activar avisos' }).click();
    await expect(page.getByRole('alert', { name: 'Resultado de avisos' })).toContainText(caso.texto);
    await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  });
}

test('informa error legible cuando falla la red al registrar la suscripción', async ({ page }) => {
  await instalarStubs(page);
  await page.route('**/api/ensayo/push/suscripcion', (route) => route.abort('failed'));
  await page.goto('/');
  await page.getByLabel(/Token de avisos/).fill('token-red');
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  await expect(page.getByRole('alert', { name: 'Resultado de avisos' })).toContainText('No se pudo conectar con el servidor de avisos');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
});

test('muestra un mensaje específico si el navegador no conecta con el servicio de push', async ({ page }) => {
  await instalarStubs(page, {
    errorSubscribe: { nombre: 'AbortError', mensaje: 'Registration failed - push service error' },
  });
  const pedidosPush: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/ensayo/push/')) pedidosPush.push(request.url());
  });
  await page.goto('/');
  const tokenSecreto = 'token-push-sin-servicio-secreto';
  await page.getByLabel(/Token de avisos/).fill(tokenSecreto);
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  const alerta = page.getByRole('alert', { name: 'Resultado de avisos' });
  await expect(alerta).toContainText('servicio de push');
  await expect(alerta).toContainText('brave://settings/privacy');
  await expect(alerta).toContainText('Use Google services for push messaging');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('subscribe');
  expect(pedidosPush).toEqual([]);
  const contenido = await page.locator('body').innerText();
  expect(contenido).not.toContain(tokenSecreto);
  expect(contenido).not.toContain('token-secreto-123');
  expect(contenido).not.toContain('fcm.googleapis.com');
});

test('mantiene el mensaje genérico ante otros errores al suscribir', async ({ page }) => {
  await instalarStubs(page, {
    errorSubscribe: { nombre: 'NotAllowedError', mensaje: 'Permission denied' },
  });
  const pedidosPush: string[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/ensayo/push/')) pedidosPush.push(request.url());
  });
  await page.goto('/');
  await page.getByLabel(/Token de avisos/).fill('token-push-error-generico');
  await page.getByRole('button', { name: 'Activar avisos' }).click();
  const alerta = page.getByRole('alert', { name: 'Resultado de avisos' });
  await expect(alerta).toContainText('No se pudo completar la suscripción a los avisos');
  await expect(alerta).not.toContainText('brave://settings/privacy');
  expect(pedidosPush).toEqual([]);
});

test('da de baja la suscripción activa en el navegador y en el servidor', async ({ page }) => {
  await instalarStubs(page, { permiso: 'granted', suscripcionExistente: true });
  const pedidos: Array<{
    method: string;
    authorization: string | undefined;
    contentType: string | undefined;
    body: any;
  }> = [];
  await page.route('**/api/ensayo/push/baja', (route) => {
    const request = route.request();
    pedidos.push({
      method: request.method(),
      authorization: request.headers()['authorization'],
      contentType: request.headers()['content-type'],
      body: request.postDataJSON(),
    });
    return route.fulfill({ json: { dada_de_baja: true } });
  });
  await page.goto('/');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeEnabled();
  const tokenSecreto = 'token-baja-secreto';
  await page.getByLabel(/Token de avisos/).fill(tokenSecreto);
  await page.getByRole('button', { name: 'Dar de baja' }).click();
  await expect(page.getByRole('status', { name: 'Resultado de avisos' })).toContainText('dados de baja');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
  await expect(page.getByRole('button', { name: 'Dar de baja' })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeEnabled();
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('unsubscribe');
  expect(pedidos).toHaveLength(1);
  expect(pedidos[0].method).toBe('POST');
  expect(pedidos[0].authorization).toBe(`Bearer ${tokenSecreto}`);
  expect(pedidos[0].contentType).toContain('application/json');
  expect(pedidos[0].body).toEqual({ endpoint: 'https://fcm.googleapis.com/fcm/send/token-secreto-123' });
  const contenido = await page.locator('body').innerText();
  expect(contenido).not.toContain('token-secreto-123');
});

test('si falla la baja en el servidor igual limpia la suscripción local e informa el error', async ({ page }) => {
  await instalarStubs(page, { permiso: 'granted', suscripcionExistente: true });
  await page.route('**/api/ensayo/push/baja', (route) =>
    route.fulfill({ status: 503, json: { detail: 'Web Push no está configurado.' } }));
  await page.goto('/');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  await page.getByLabel(/Token de avisos/).fill('token-baja-error');
  const pedido = page.waitForRequest('**/api/ensayo/push/baja');
  await page.getByRole('button', { name: 'Dar de baja' }).click();
  await pedido;
  const alerta = page.getByRole('alert', { name: 'Resultado de avisos' });
  await expect(alerta).toContainText('suscripción local se eliminó');
  await expect(alerta).toContainText('503');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
  const llamadas = await page.evaluate(() => (window as any).__push.llamadas);
  expect(llamadas).toContain('unsubscribe');
});

test('si falla la red en la baja igual limpia la suscripción local e informa el error', async ({ page }) => {
  await instalarStubs(page, { permiso: 'granted', suscripcionExistente: true });
  await page.route('**/api/ensayo/push/baja', (route) => route.abort('failed'));
  await page.goto('/');
  await expect(page.getByLabel('Suscripción de avisos')).toContainText('fcm.googleapis.com');
  await page.getByLabel(/Token de avisos/).fill('token-baja-red');
  await page.getByRole('button', { name: 'Dar de baja' }).click();
  const alerta = page.getByRole('alert', { name: 'Resultado de avisos' });
  await expect(alerta).toContainText('suscripción local se eliminó');
  await expect(alerta).toContainText('conectar');
  await expect(page.getByLabel('Suscripción de avisos')).toHaveText('Sin suscripción');
});

test('en iPhone instalado como PWA no muestra el aviso de agregar a inicio', async ({ page }) => {
  await instalarStubs(page, { ios: true, standalone: true });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Avisos de prueba' })).toBeVisible();
  await expect(page.getByRole('status', { name: 'Soporte de avisos' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Activar avisos' })).toBeEnabled();
  await expect(page.getByLabel('Usuario')).toBeEnabled();
});
