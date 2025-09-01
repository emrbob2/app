// static/ProyectoWebApp/js/agregar_equipo.js
(function () {
  const contenedor = document.getElementById("equipos-container");
  if (!contenedor) return;

  const btnAgregar = document.getElementById("agregar-equipo");
  const tpl = document.getElementById("equipo-template");
  const TEMPLATE_HTML = tpl ? tpl.innerHTML : null;

  // === 1) Claves (no cambian: el backend las usa) ===
  const VARIABLES = [
    "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos",
    "alcalinidad_hidroxidos","dureza_total","hierro","oxigeno_disuelto",
    "sulfito","fosfato","posca_residual","solidos_suspendidos",
    "solidos_totales","conductividad","cloruros","ph",
    "ciclos_concentracion","purga","silice","indice_langellier",
    "nitritos","turbidez","transporte_dureza","transporte_silice"
  ];

  // === 1b) Etiquetas visibles (como pediste) ===
  const LABELS = {
    alcalinidad_p: "Alcalinidad P, FENOFTALEINA (ppm de CaCO3)",
    alcalinidad_m: "Alcalinidad M, TOTAL (ppm de CaCO3)",
    alcalinidad_carbonatos: "Alcalinidad por CARBONATOS (ppm de CaCO3)",
    alcalinidad_bicarbonatos: "Alcalinidad por BICARBONATOS (ppm de CaCO3)",
    alcalinidad_hidroxidos: "Alcalinidad por HIDROXIDOS (ppm de CaCO3)",
    dureza_total: "DUREZA TOTAL (ppm CaC03)",
    hierro: "HIERRO (ppm Fe)",
    oxigeno_disuelto: "OXIGENO DISUELTO (ppm CO2)",
    sulfito: "SULFITO (ppm S03)",
    fosfato: "FOSFATO (ppm PO4)",
    posca_residual: "POSCA RESIDUAL (ppm)",
    solidos_suspendidos: "SOLIDOS SUSPENDIDOS (ppm)",
    solidos_totales: "SOLIDOS TOTALES DISUELTOS (ppm)",
    conductividad: "CONDUCTIVIDAD (microomhs)",
    cloruros: "CLORUROS (ppm Cl)",
    ph: "pH",
    ciclos_concentracion: "CICLOS DE CONCENTRACION",
    purga: "% PURGA",
    silice: "SILICE ppm S02",
    indice_langellier: "INDICE DE LANGELLIER",
    nitritos: "NITRITOS",
    turbidez: "TURBIDEZ",
    transporte_dureza: "% TRANSPORTE DE DUREZA",
    transporte_silice: "% TRANSPORTE DE SILICE",
  };

  // === 2) Helpers ===
  function getEquipoCount() {
    return contenedor.querySelectorAll(".equipo-item").length;
  }

  // resetValues = true SOLO cuando agregamos un equipo nuevo desde plantilla
  function reindexEquipoItem(item, index, resetValues = false) {
    // IDs con sufijo _N
    item.querySelectorAll("[id]").forEach(el => {
      el.id = el.id.replace(/_\d+$/, "_" + index);
    });

    // Names con sufijo _N (incluye min_/max_ y los file inputs si llevan sufijo)
    item.querySelectorAll("[name]").forEach(el => {
      el.name = el.name.replace(/_\d+$/, "_" + index);
    });

    // Limpiar inputs SOLO si es un equipo recién creado
    if (resetValues) {
      item.querySelectorAll("input[type='text'], input[type='number']").forEach(el => {
        el.value = "";
      });
      // Deja selects en su opción por defecto
      item.querySelectorAll("select").forEach(s => (s.selectedIndex = 0));
    }

    // Reatacha preview de imagen
    const file = item.querySelector("input[type='file']");
    const img = item.querySelector("img[id^='preview_equipo_']");
    const trigger = item.querySelector("aside a[href='#']");
    if (trigger && file) {
      trigger.onclick = (e) => {
        e.preventDefault();
        file.click();
      };
    }
    if (file && img) {
      if (resetValues) {
        file.value = "";
        const def = img.getAttribute("data-default");
        if (def) img.src = def;
      }
      file.onchange = () => {
        const f = file.files && file.files[0];
        if (f) {
          const reader = new FileReader();
          reader.onload = (e) => (img.src = e.target.result);
          reader.readAsDataURL(f);
        }
      };
    }
  }

  function ensureTablaAnalisis(item, index) {
    const tbody = item.querySelector("table tbody");
    if (!tbody) return;

    // Si ya tiene filas (clonado), solo actualizar sufijo _N
    if (tbody.querySelector("tr")) {
      tbody.querySelectorAll("input[name]").forEach(input => {
        input.name = input.name.replace(/_\d+$/, "_" + index);
      });
      return;
    }
    // Crear filas desde VARIABLES con las etiquetas nuevas
    VARIABLES.forEach(varName => {
      const label = LABELS[varName] || varName.replace(/_/g, ' ').toUpperCase();
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${label}</td>
        <td><input type="text" name="min_${varName}_${index}" class="form-control"></td>
        <td><input type="text" name="max_${varName}_${index}" class="form-control"></td>
      `;
      tbody.appendChild(tr);
    });
  }

  function reindexAll() {
    const items = contenedor.querySelectorAll(".equipo-item");
    items.forEach((item, i) => {
      // IMPORTANTE: NO resetear valores al reindexar después de eliminar
      reindexEquipoItem(item, i + 1, false);
      ensureTablaAnalisis(item, i + 1);
      wireEliminar(item);
    });
  }

  function wireEliminar(item) {
    const btn = item.querySelector(".eliminar-equipo");
    if (!btn) return;
    btn.onclick = () => {
      item.remove();
      reindexAll(); // reindexa sin borrar valores de las demás tarjetas
    };
  }

  // === 3) Inicialización (robusta) ===
  function initOnce() {
    if (getEquipoCount() === 0 && TEMPLATE_HTML) {
      const wrapper = document.createElement("div");
      wrapper.innerHTML = TEMPLATE_HTML.trim();
      const nuevo = wrapper.firstElementChild;
      contenedor.appendChild(nuevo);

      reindexEquipoItem(nuevo, 1, true); // es nuevo -> limpia valores
      ensureTablaAnalisis(nuevo, 1);
      wireEliminar(nuevo);
    }
  }

  // Ejecuta init ahora y también al DOMContentLoaded (por si el script carga antes/después)
  initOnce();
  window.addEventListener("DOMContentLoaded", initOnce);

  // === 4) Agregar equipo desde la plantilla ===
  if (btnAgregar) {
    btnAgregar.addEventListener("click", () => {
      if (!TEMPLATE_HTML) {
        alert("No hay plantilla de equipo disponible.");
        return;
      }
      const wrapper = document.createElement("div");
      wrapper.innerHTML = TEMPLATE_HTML.trim();
      const nuevo = wrapper.firstElementChild;
      contenedor.appendChild(nuevo);

      const idx = getEquipoCount();
      reindexEquipoItem(nuevo, idx, true); // es nuevo -> limpia valores
      ensureTablaAnalisis(nuevo, idx);
      wireEliminar(nuevo);
    });
  }
})();

// === Vincular preview según el Tipo de Equipo (imagen proviene del admin) ===
item.querySelectorAll(".tipo-equipo-select").forEach(sel => {
  const img = item.querySelector("img[id^='preview_equipo_']");
  const def = img?.getAttribute("data-default") || "";

  function applyFromSelect() {
    const opt = sel.selectedOptions && sel.selectedOptions[0];
    const url = opt ? (opt.dataset.img || "") : "";
    img.src = url || def; // usa la del admin o el ícono por defecto
  }

  // Al cambiar el tipo → actualizar preview
  sel.addEventListener("change", applyFromSelect);

  // Si el item es nuevo, forzar a default; si ya viene con selección, aplicar
  if (resetValues) {
    if (img) img.src = def;
  } else {
    applyFromSelect();
  }
});
