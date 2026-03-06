// static/ProyectoWebApp/js/agregar_equipo.js
document.addEventListener("DOMContentLoaded", () => {
  const container = document.getElementById("equipos-container");
  if (!container) return;

  const btnAgregar = document.getElementById("agregar-equipo"); // puede no existir en algunas pantallas
  const tpl = document.getElementById("equipo-template");       // puede no existir en algunas pantallas
  const deletedBox = document.getElementById("deleted-equipos"); // opcional (solo editar_cliente)

  // Cambia imagen del preview según opción seleccionada (data-img)
  function actualizarPreviewDeItem(item) {
    const select = item.querySelector(".tipo-equipo-select");
    const img = item.querySelector('img[id^="preview_equipo_"]');
    if (!select || !img) return;

    const selected = select.selectedOptions && select.selectedOptions[0];
    const url = selected ? (selected.getAttribute("data-img") || "") : "";
    const fallback = img.getAttribute("data-default") || img.src;

    img.src = (url && url.trim() !== "") ? url : fallback;
  }

  // Delegación: cuando cambie el select de tipo equipo
  container.addEventListener("change", (e) => {
    const select = e.target.closest(".tipo-equipo-select");
    if (!select) return;
    const item = select.closest(".equipo-item");
    if (!item) return;
    actualizarPreviewDeItem(item);
  });

  // ✅ Eliminar equipo (si tenía ID -> mandar equipo_delete_id[] para borrar en BD)
  container.addEventListener("click", (e) => {
    const btn = e.target.closest(".eliminar-equipo");
    if (!btn) return;

    const item = btn.closest(".equipo-item");
    if (!item) return;

    const idInput = item.querySelector('input[name="equipo_id[]"]');
    const equipoId = (idInput?.value || "").trim();

    // Si existe en BD, marcar para borrar en backend
    if (equipoId && deletedBox) {
      // evitar duplicados
      const ya = deletedBox.querySelector(`input[name="equipo_delete_id[]"][value="${equipoId}"]`);
      if (!ya) {
        const hidden = document.createElement("input");
        hidden.type = "hidden";
        hidden.name = "equipo_delete_id[]";
        hidden.value = equipoId;
        deletedBox.appendChild(hidden);
      }
    }

    // Quitar del DOM SIEMPRE
    item.remove();
  });

  // ✅ Agregar equipo (solo si existen botón + template)
  if (btnAgregar && tpl) {
    btnAgregar.addEventListener("click", () => {
      const fragment = tpl.content.cloneNode(true);
      const newItem = fragment.querySelector(".equipo-item");
      if (!newItem) return;

      // Asegurar que el hidden equipo_id[] exista y esté vacío
      const idInput = newItem.querySelector('input[name="equipo_id[]"]');
      if (idInput) idInput.value = "";

      container.appendChild(fragment);

      // Actualizar preview del último agregado
      const items = container.querySelectorAll(".equipo-item");
      const last = items[items.length - 1];
      if (last) actualizarPreviewDeItem(last);
    });
  }

  // Inicializar previews para equipos ya existentes (render servidor)
  container.querySelectorAll(".equipo-item").forEach(actualizarPreviewDeItem);
});