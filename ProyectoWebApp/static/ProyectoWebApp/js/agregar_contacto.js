// static/ProyectoWebApp/js/agregar_contacto.js
// - El botón "Eliminar contacto" aparece en CADA tarjeta
// - Permite dejar 0 contactos si ALLOW_ZERO_CONTACTS = true
// - Renumera ids/for de labels
// - Validación simple de email/teléfono/duplicados
document.addEventListener('DOMContentLoaded', () => {
  const container = document.getElementById('contactos-container');
  if (!container) return;

  const btnAgregar = document.getElementById('agregar-contacto');

  // ¿Se permite que queden 0 contactos?
  const ALLOW_ZERO_CONTACTS = true;

  // Guarda una plantilla del primer contacto para recrearlo si el contenedor queda vacío
  const TEMPLATE_HTML =
    (container.querySelector('.contacto-item')?.outerHTML || '').trim() || null;

  // ---- helpers ----
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const phoneDigits = s => (s || '').replace(/\D+/g, '');

  function renumerarContactos() {
    const items = container.querySelectorAll('.contacto-item');
    items.forEach((el, idx) => {
      const i = idx + 1;

      const nombre = el.querySelector('input[name="nombre[]"]');
      const cargo  = el.querySelector('input[name="cargo[]"]');
      const tel    = el.querySelector('input[name="telefono[]"]');
      const email  = el.querySelector('input[name="email_contacto[]"]');

      const lblNom = el.querySelector('label[for^="nombre_"]');
      const lblCar = el.querySelector('label[for^="cargo_"]');
      const lblTel = el.querySelector('label[for^="telefono_"]');
      const lblEml = el.querySelector('label[for^="email_"]');

      if (nombre) { nombre.id = `nombre_${i}`; if (lblNom) lblNom.htmlFor = `nombre_${i}`; }
      if (cargo)  { cargo.id  = `cargo_${i}`;  if (lblCar) lblCar.htmlFor = `cargo_${i}`; }
      if (tel)    { tel.id    = `telefono_${i}`; if (lblTel) lblTel.htmlFor = `telefono_${i}`; }
      if (email)  { email.id  = `email_${i}`;  if (lblEml) lblEml.htmlFor = `email_${i}`; }
    });
  }

  function limpiar(item) {
    item.querySelectorAll('input[type="text"], input[type="email"]').forEach(inp => {
      inp.value = '';
      inp.classList.remove('is-invalid', 'is-valid');
    });
  }

  function crearDesdeTemplate() {
    if (!TEMPLATE_HTML) return null;
    const wrap = document.createElement('div');
    wrap.innerHTML = TEMPLATE_HTML;
    const el = wrap.firstElementChild;
    // Asegurar que el botón eliminar esté visible y habilitado
    const del = el.querySelector('.eliminar-contacto');
    if (del) { del.classList.remove('d-none'); del.disabled = false; }
    limpiar(el);
    return el;
  }

  // ---- agregar ----
  btnAgregar?.addEventListener('click', () => {
    let nuevo;
    const base = container.querySelector('.contacto-item');

    if (base) {
      nuevo = base.cloneNode(true);
      limpiar(nuevo);
      const del = nuevo.querySelector('.eliminar-contacto');
      if (del) { del.classList.remove('d-none'); del.disabled = false; }
    } else {
      nuevo = crearDesdeTemplate();
      if (!nuevo) { alert('No hay plantilla de contacto disponible.'); return; }
    }

    container.appendChild(nuevo);
    renumerarContactos();

    requestAnimationFrame(() => nuevo.querySelector('input')?.focus());
  });

  // ---- eliminar (delegación) ----
  container.addEventListener('click', (e) => {
    const btn = e.target.closest('.eliminar-contacto');
    if (!btn) return;

    const items = container.querySelectorAll('.contacto-item');
    if (!ALLOW_ZERO_CONTACTS && items.length <= 1) {
      alert('Debe existir al menos un contacto.');
      return;
    }
    btn.closest('.contacto-item')?.remove();
    renumerarContactos();
  });

  // ---- validación al enviar ----
  const form = document.getElementById('msform');
  form?.addEventListener('submit', (e) => {
    const items = container.querySelectorAll('.contacto-item');
    const emails = new Set();

    for (const el of items) {
      const email = el.querySelector('input[name="email_contacto[]"]')?.value.trim() || '';
      const tel   = el.querySelector('input[name="telefono[]"]')?.value.trim() || '';

      if (email && !emailRegex.test(email)) {
        alert('Revisa el formato de los correos en Contactos.');
        e.preventDefault(); return;
      }
      const telNums = phoneDigits(tel);
      if (tel && telNums.length > 0 && telNums.length < 7) {
        alert('El teléfono del contacto debe tener al menos 7 dígitos.');
        e.preventDefault(); return;
      }
      if (email) {
        const key = email.toLowerCase();
        if (emails.has(key)) {
          alert('Hay correos duplicados en Contactos.');
          e.preventDefault(); return;
        }
        emails.add(key);
      }
    }
  });

  // ---- init ----
  renumerarContactos();
  // Muestra/habilita el botón eliminar del primer bloque inicial
  container.querySelectorAll('.eliminar-contacto').forEach(b => {
    b.classList.remove('d-none');
    b.disabled = false;
  });
});
