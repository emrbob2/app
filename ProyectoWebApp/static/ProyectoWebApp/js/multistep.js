// static/ProyectoWebApp/js/multistep.js
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("msform");
  if (!form) return;

  const fieldsets = Array.from(form.querySelectorAll("fieldset"));
  if (fieldsets.length === 0) return;

  // Paso inicial por .active o 0
  let current = fieldsets.findIndex(fs => fs.classList.contains("active"));
  if (current < 0) current = 0;

  // Snapshot de "required" originales
  fieldsets.forEach(fs => {
    fs.querySelectorAll("input, select, textarea").forEach(el => {
      if (el.required) el.dataset.required = "true";
    });
  });

  // Habilitar/deshabilitar required según el paso visible
  function toggleRequired(fs, enable) {
    fs.querySelectorAll("input, select, textarea").forEach(el => {
      if (enable) {
        if (el.dataset.required === "true") el.required = true;
      } else {
        if (el.required) el.dataset.required = "true";
        el.required = false;
      }
    });
  }

  // Mostrar un paso
  function showStep(index) {
    fieldsets.forEach((fs, i) => {
      if (i === index) {
        fs.classList.add("active");
        toggleRequired(fs, true);
      } else {
        fs.classList.remove("active");
        toggleRequired(fs, false);
      }
    });
  }

  // Navegación (delegación)
  form.addEventListener("click", (e) => {
    const nextBtn = e.target.closest(".next");
    const prevBtn = e.target.closest(".previous");

    if (nextBtn && current < fieldsets.length - 1) {
      current++;
      showStep(current);
    }
    if (prevBtn && current > 0) {
      current--;
      showStep(current);
    }
  });

  // Importante: NO interceptamos el click del botón Guardar.
  // Si el botón tiene `formnovalidate`, el navegador NO corre validación nativa.
  // Tu validador custom (agregar_contacto.js) seguirá funcionando al submit.

  showStep(current);
});
