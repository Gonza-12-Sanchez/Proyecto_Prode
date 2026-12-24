self.addEventListener('push', (event) => {
  let datos = null;
  let texto = '';
  if (event.data) {
    try {
      datos = event.data.json();
    } catch {
      try {
        texto = event.data.text();
      } catch {
        texto = '';
      }
    }
  }

  const esObjeto = datos !== null && typeof datos === 'object' && !Array.isArray(datos);
  const leerTexto = (campo) => (
    esObjeto && typeof datos[campo] === 'string' && datos[campo].trim() ? datos[campo].trim() : null
  );
  const titulo = leerTexto('titulo') || 'Aviso de PRODE';
  const cuerpo = leerTexto('cuerpo') || texto || 'Tenés un aviso nuevo.';
  const clave = leerTexto('clave');
  const tipo = leerTexto('tipo');
  const enviadoEn = leerTexto('enviado_en');

  const opciones = {
    body: cuerpo,
    icon: '/icons/icon-192.png',
    badge: '/icons/icon-192.png',
    tag: clave ? `${tipo || 'aviso'}-${clave}` : 'prode-aviso',
    data: {
      clave,
      tipo,
      enviado_en: enviadoEn,
      url: '/',
    },
  };

  event.waitUntil(self.registration.showNotification(titulo, opciones));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil((async () => {
    let ventanas = [];
    try {
      ventanas = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    } catch {
      ventanas = [];
    }
    for (const ventana of ventanas) {
      if (typeof ventana.focus === 'function') {
        try {
          await ventana.focus();
          return;
        } catch {
          // Probamos con la siguiente ventana o abrimos una nueva.
        }
      }
    }
    await self.clients.openWindow('/');
  })());
});
