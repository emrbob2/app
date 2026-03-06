// Clonado de “Análisis de Agua” (+ / –) + reindex según orden VISUAL (soporta row y row-reverse)
(function () {
  const cont = document.getElementById("analisis-container");
  const tpl = document.getElementById("tpl-analisis");
  const btnAdd = document.getElementById("btn-add-analisis");
  const btnDel = document.getElementById("btn-del-analisis");

  if (!cont || !tpl || !btnAdd || !btnDel) return;

  // === Catálogo de variables ===
  const LABELS = {
    alcalinidad_p: "Alcalinidad P, FENOFTALEINA (ppm de CaCO3)",
    alcalinidad_m: "Alcalinidad M, TOTAL (ppm de CaCO3)",
    alcalinidad_carbonatos: "Alcalinidad por CARBONATOS (ppm de CaCO3)",
    alcalinidad_bicarbonatos: "Alcalinidad por BICARBONATOS (ppm de CaCO3)",
    alcalinidad_hidroxidos: "Alcalinidad por HIDROXIDOS (ppm de CaCO3)",
    dureza_total: "DUREZA TOTAL (ppm CaCO3)",
    hierro: "HIERRO (ppm Fe)",
    oxigeno_disuelto: "OXÍGENO DISUELTO (ppm CO₂)",
    sulfito: "SULFITO (ppm S03)",
    fosfato: "FOSFATO (ppm PO4)",
    posca_residual: "POSCA RESIDUAL (ppm)",
    solidos_suspendidos: "SÓLIDOS SUSPENDIDOS (ppm)",
    solidos_totales: "SÓLIDOS TOTALES (ppm)",
    conductividad: "CONDUCTIVIDAD (microomhs)",
    cloruros: "CLORUROS (ppm Cl)",
    ph: "pH",
    ciclos_concentracion: "CICLOS DE CONCENTRACIÓN",
    purga: "% PURGA",
    silice: "SÍLICE ppm S02",
    indice_langellier: "ÍNDICE LANGELLIER",
    nitritos: "NITRITOS",
    turbidez: "TURBIDEZ",
    transporte_dureza: "% TRANSPORTE DUREZA",
    transporte_silice: "% TRANSPORTE SÍLICE",
  };
  const VARS = Object.keys(LABELS);

  function rowsHtml(idx) {
    return VARS.map(
      (v) => `
        <tr>
          <td>${LABELS[v]}</td>
          <td><input type="text" class="form-control" name="dato_${v}_${idx}" placeholder="Ingrese valor"></td>
        </tr>
      `
    ).join("");
  }

  function isReverse() {
    const fd = getComputedStyle(cont).flexDirection || "";
    return fd.includes("reverse");
  }

  function emitChanged() {
    document.dispatchEvent(new CustomEvent("analisis:changed"));
  }

  // Helpers label <-> select
  function findLabelForSelect(selectEl) {
    if (!selectEl) return null;

    const prev = selectEl.previousElementSibling;
    if (prev && prev.tagName === "LABEL") return prev;

    const col = selectEl.closest(".col-12, .col-md-6, .col");
    if (col) {
      const lbl = col.querySelector("label");
      if (lbl) return lbl;
    }
    return null;
  }

  function setIdAndFor(selectEl, baseId) {
    if (!selectEl) return;

    // Siempre setea el id exacto (evita ids duplicados)
    selectEl.id = baseId;

    const lbl = findLabelForSelect(selectEl);
    if (lbl && lbl.tagName === "LABEL") {
      lbl.setAttribute("for", baseId);
    }
  }

  // Reindexa según ORDEN VISUAL
  function reindexAll() {
    const items = Array.from(cont.querySelectorAll(".analisis-item"));
    const list = isReverse() ? items.slice().reverse() : items;

    list.forEach((item, i) => {
      const idx = i + 1;
      item.dataset.idx = String(idx);

      const badge = item.querySelector(".analisis-idx");
      if (badge) badge.textContent = String(idx);

      // inputs (dato_var_idx)
      item.querySelectorAll('tbody input[name^="dato_"]').forEach((inp) => {
        inp.name = inp.name.replace(/_(\d+)$/, `_${idx}`);
      });

      // select equipo
      const selEquipo = item.querySelector('[data-role="sel-equipo"]') ||
                        item.querySelector('select[name="equipo_global"]') ||
                        item.querySelector('select[name^="equipo_"]');

      if (selEquipo) {
        selEquipo.name = `equipo_${idx}`;
        setIdAndFor(selEquipo, `equipo_${idx}`);
      }

      // select tipo muestra
      const selTM = item.querySelector('[data-role="sel-muestra"]') ||
                    item.querySelector('select[name="tipo_muestra_global"]') ||
                    item.querySelector('select[name^="tipo_muestra_"]');

      if (selTM) {
        selTM.name = `tipo_muestra_${idx}`;
        setIdAndFor(selTM, `tipo_muestra_${idx}`);
      }
    });

    emitChanged();
  }

  function addAnalisis() {
    const item = tpl.content.firstElementChild.cloneNode(true);

    // Provisional siempre 1, reindexAll lo corrige (evita problemas con reverse)
    const tbody = item.querySelector("tbody");
    if (tbody) tbody.innerHTML = rowsHtml(1);

    // Asegura roles (por si el template cambia)
    const selEquipo = item.querySelector('[data-role="sel-equipo"]') || item.querySelector('select[name="equipo_global"]');
    const selTM = item.querySelector('[data-role="sel-muestra"]') || item.querySelector('select[name="tipo_muestra_global"]');

    if (selEquipo) setIdAndFor(selEquipo, "equipo_1");
    if (selTM) setIdAndFor(selTM, "tipo_muestra_1");

    // Insertar según reverse/normal para que el orden visual sea correcto
    if (isReverse()) {
      cont.insertBefore(item, cont.firstChild);
      cont.scrollLeft = 0;
    } else {
      cont.appendChild(item);
      cont.scrollLeft = cont.scrollWidth;
    }

    // Reindex inmediatamente
    reindexAll();
  }

  function removeLastAnalisis() {
    const items = Array.from(cont.querySelectorAll(".analisis-item"));
    if (items.length <= 1) return;

    if (isReverse()) {
      items[0].remove();
      cont.scrollLeft = 0;
    } else {
      items[items.length - 1].remove();
      cont.scrollLeft = cont.scrollWidth;
    }

    reindexAll();
  }

  btnAdd.addEventListener("click", addAnalisis);
  btnDel.addEventListener("click", removeLastAnalisis);

  // primer análisis
  addAnalisis();
})();