import { expect, test } from '@playwright/test';
import { prepararCaptura } from '../captura-latencia.mjs';

test('registra cambios visibles y omite lecturas repetidas', async ({ page }) => {
  let partido = {
    local: 'Local',
    visitante: 'Visitante',
    estado: 'en_juego',
    goles_local: 0,
    goles_visitante: 0,
    puntos_prueba: null,
    actualizado_en: new Date().toISOString(),
  };
  const lecturas = [];
  await prepararCaptura(page, (lectura) => lecturas.push(lectura));
  await page.route('**/api/ensayo/partido', (route) => route.fulfill({ json: partido }));
  await page.goto('/');

  await expect.poll(() => lecturas.length).toBe(1);
  partido = { ...partido, goles_local: 1 };
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect.poll(() => lecturas.length).toBe(2);

  const repetida = page.waitForResponse('**/api/ensayo/partido');
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await repetida;
  await expect(page.getByRole('button', { name: 'Actualizar' })).toBeEnabled();
  partido = { ...partido, estado: 'finalizado', goles_local: null, goles_visitante: null };
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect.poll(() => lecturas.length).toBe(3);

  partido = { ...partido, goles_local: 2, goles_visitante: 1, puntos_prueba: 3 };
  await page.getByRole('button', { name: 'Actualizar' }).click();
  await expect.poll(() => lecturas.length).toBe(4);
  expect(lecturas.map(({ estado, marcador, puntos }) => [estado, marcador, puntos])).toEqual([
    ['En juego', '0 – 0', '—'],
    ['En juego', '1 – 0', '—'],
    ['Finalizado', '—', 'Pendiente'],
    ['Finalizado', '2 – 1', '3 pts'],
  ]);
  expect(lecturas.map(({ visible_en }) => new Date(visible_en).toISOString()))
    .toEqual(lecturas.map(({ visible_en }) => visible_en));
});
