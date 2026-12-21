import { expect, test } from '@playwright/test';

const endpoint = '**/api/ensayo/partido';
const match = {
  local: 'Local de prueba',
  visitante: 'Visitante de prueba',
  estado: 'en_juego',
  goles_local: 1,
  goles_visitante: 0,
  puntos_prueba: null,
  actualizado_en: new Date().toISOString(),
};

test('muestra el gol y distingue un final incompleto de los puntos confirmados', async ({ page }) => {
  let data = { ...match };
  await page.route(endpoint, (route) => route.fulfill({ json: data }));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Monitor de partidos' })).toBeVisible();
  await expect(page.getByLabel('Marcador')).toHaveText('1 – 0');
  await expect(page.getByRole('status', { name: 'Conexión' })).toHaveText('Operativa');

  data = { ...data, estado: 'finalizado' };
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect(page.getByLabel('Puntos de prueba')).toHaveText('Pendiente');

  await page.unroute(endpoint);
  await page.route(endpoint, (route) => route.fulfill({
    json: { ...data, goles_local: 2, goles_visitante: 1, puntos_prueba: 3 },
  }));
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect(page.getByLabel('Marcador')).toHaveText('2 – 1');
  await expect(page.getByLabel('Puntos de prueba')).toHaveText('3 pts');
});

test('conserva el último marcador ante una caída y permite recuperarlo en móvil', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  let offline = false;
  await page.route(endpoint, (route) => offline
    ? route.fulfill({ status: 503 })
    : route.fulfill({ json: match }));
  await page.goto('/');
  await expect(page.getByLabel('Marcador')).toHaveText('1 – 0');

  offline = true;
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect(page.getByRole('alert')).toContainText('Último dato recibido');
  await expect(page.getByLabel('Marcador')).toHaveText('1 – 0');

  offline = false;
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.getByRole('status', { name: 'Conexión' })).toHaveText('Operativa');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});
