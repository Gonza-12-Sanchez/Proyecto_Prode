import { expect, test } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const raiz = fileURLToPath(new URL('..', import.meta.url));
const partido = {
  local: 'Local de prueba',
  visitante: 'Visitante de prueba',
  estado: 'en_juego',
  goles_local: 2,
  goles_visitante: 1,
  puntos_prueba: null,
  actualizado_en: new Date().toISOString(),
  fuente: 'sintetica',
};

function construir(outDir: string, apiUrl?: string) {
  const env = { ...process.env };
  if (apiUrl === undefined) delete env.VITE_C02_API_URL;
  else env.VITE_C02_API_URL = apiUrl;
  execFileSync(
    process.execPath,
    [join(raiz, 'node_modules', 'vite', 'bin', 'vite.js'), 'build', '--outDir', outDir, '--emptyOutDir'],
    { cwd: raiz, env, stdio: 'pipe' },
  );
}

async function conSitioConstruido(
  apiUrl: string | undefined,
  prueba: (sitio: { origen: string; pedidos: string[] }, outDir: string) => Promise<void>,
) {
  const outDir = mkdtempSync(join(tmpdir(), 'c02-api-url-'));
  const pedidos: string[] = [];
  const mime = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
  let server: ReturnType<typeof createServer> | undefined;
  try {
    construir(outDir, apiUrl);
    server = createServer((req, res) => {
      pedidos.push(req.url ?? '');
      const ruta = req.url === '/' ? '/index.html' : req.url ?? '/index.html';
      const archivo = join(outDir, ruta.split('?')[0]);
      try {
        if (!statSync(archivo).isFile()) throw new Error('no es archivo');
        res.writeHead(200, { 'content-type': mime[extname(archivo) as keyof typeof mime] ?? 'application/octet-stream' });
        res.end(readFileSync(archivo));
      } catch {
        res.writeHead(404);
        res.end();
      }
    });
    await new Promise<void>((resolve) => server!.listen(0, '127.0.0.1', resolve));
    const direccion = server.address();
    if (direccion === null || typeof direccion === 'string') throw new Error('Sin puerto efímero.');
    await prueba({ origen: `http://127.0.0.1:${direccion.port}`, pedidos }, outDir);
  } finally {
    if (server) await new Promise<void>((resolve) => server!.close(() => resolve()));
    rmSync(outDir, { recursive: true, force: true });
  }
}

test('compila con VITE_C02_API_URL, recorta la barra final y consulta esa API', async ({ page }) => {
  await conSitioConstruido('http://127.0.0.1:4800/', async ({ origen }) => {
    const api = 'http://127.0.0.1:4800/api/ensayo/partido';
    const pedidosApi: string[] = [];
    await page.route(api, (route) => {
      pedidosApi.push(route.request().url());
      return route.fulfill({ json: partido });
    });

    await page.goto(`${origen}/`);
    await expect(page.getByLabel('Marcador')).toHaveText('2 – 1');
    await expect(page.getByLabel('Puntos de prueba')).toHaveText('—');
    await expect(page.getByRole('status', { name: 'Conexión' })).toHaveText('Operativa');
    expect(pedidosApi).toEqual([api]);
  });
});

test('sin VITE_C02_API_URL consulta el mismo origen', async ({ page }) => {
  await conSitioConstruido(undefined, async ({ origen }) => {
    const api = `${origen}/api/ensayo/partido`;
    const pedidosApi: string[] = [];
    await page.route(api, (route) => {
      pedidosApi.push(route.request().url());
      return route.fulfill({ json: partido });
    });

    await page.goto(`${origen}/`);
    await expect(page.getByLabel('Marcador')).toHaveText('2 – 1');
    await expect(page.getByRole('status', { name: 'Conexión' })).toHaveText('Operativa');
    expect(pedidosApi).toEqual([api]);
  });
});
