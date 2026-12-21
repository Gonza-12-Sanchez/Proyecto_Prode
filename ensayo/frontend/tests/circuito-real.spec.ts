import { expect, test } from '@playwright/test';

const token = process.env.C02_SMOKE_TOKEN;

test('muestra en el navegador los cambios guardados en PostgreSQL', async ({ page, request }, testInfo) => {
  test.skip(!token, 'Requiere una API y una base sintética de ensayo.');
  const errores: string[] = [];
  page.on('pageerror', (error) => errores.push(error.message));
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/');
  await expect(page.getByRole('status', { name: 'Conexión' })).toHaveText('Operativa');

  const scenarios = [
    { estado: 'en_juego', local: 1, visitante: 0, marcador: '1 – 0', puntos: '—' },
    { estado: 'finalizado', local: null, visitante: null, marcador: '—', puntos: 'Pendiente' },
    { estado: 'finalizado', local: 2, visitante: 1, marcador: '2 – 1', puntos: '3 pts' },
  ];

  for (const scenario of scenarios) {
    const response = await request.put('/api/ensayo/partido', {
      headers: { Authorization: `Bearer ${token}` },
      data: { estado: scenario.estado, goles_local: scenario.local, goles_visitante: scenario.visitante },
    });
    expect(response.status()).toBe(200);
    await page.getByRole('button', { name: 'Actualizar' }).click();
    await expect(page.getByLabel('Marcador')).toHaveText(scenario.marcador);
    await expect(page.getByLabel('Puntos de prueba')).toHaveText(scenario.puntos);
  }

  await page.screenshot({ path: testInfo.outputPath('escritorio.png'), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByRole('heading', { name: 'Monitor de partidos' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  expect(errores).toEqual([]);
  await page.screenshot({ path: testInfo.outputPath('movil.png'), fullPage: true });
});
