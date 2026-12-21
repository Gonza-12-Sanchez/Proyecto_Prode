import { once } from 'node:events';
import { pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

export async function prepararCaptura(page, registrar) {
  await page.exposeFunction('registrarLecturaC02', registrar);
  await page.addInitScript(() => {
    let ultimaLectura;
    let cuadroPendiente = false;

    function leerPantalla() {
      cuadroPendiente = false;
      if (document.visibilityState !== 'visible') return;
      const leer = (selector) => document.querySelector(selector)?.textContent.trim();
      if (leer('output[aria-label="Conexión"]') !== 'Operativa') return;
      const lectura = {
        estado: leer('.partido .estado'),
        marcador: leer('output[aria-label="Marcador"]'),
        puntos: leer('output[aria-label="Puntos de prueba"]'),
      };
      if (!lectura.estado || !lectura.marcador || !lectura.puntos) return;
      const firma = JSON.stringify(lectura);
      if (firma === ultimaLectura) return;
      ultimaLectura = firma;
      void window.registrarLecturaC02({ visible_en: new Date().toISOString(), ...lectura });
    }

    function programarLectura() {
      if (cuadroPendiente) return;
      cuadroPendiente = true;
      requestAnimationFrame(() => requestAnimationFrame(leerPantalla));
    }

    new MutationObserver(programarLectura).observe(document, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    document.addEventListener('visibilitychange', programarLectura);
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await prepararCaptura(page, (lectura) => console.log(JSON.stringify(lectura)));
    await page.goto('http://127.0.0.1:5173/');
    await once(page, 'close');
  } finally {
    await browser.close();
  }
}
