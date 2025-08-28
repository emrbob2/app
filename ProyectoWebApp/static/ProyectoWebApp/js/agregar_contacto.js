document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("contactos-container");
    const btnAgregar = document.getElementById("agregar-contacto");

    let contador = 1; // contador para generar IDs únicos

    btnAgregar.addEventListener("click", () => {
        contador++; // incrementamos en cada contacto nuevo

        // Crear contenedor del nuevo contacto
        const nuevoContacto = document.createElement("div");
        nuevoContacto.classList.add("contacto-item", "mb-3", "p-3", "border", "rounded");

        // Contenido del contacto con IDs únicos
        nuevoContacto.innerHTML = `
        <div class="row g-2 align-items-end">
            <div class="col-12 col-md-3">
                <label for="nombre_${contador}" class="form-label fw-semibold">Nombre</label>
                <input type="text" id="nombre_${contador}" name="nombre[]" class="form-control" placeholder="Ej: Juan Pérez">
            </div>
            <div class="col-12 col-md-3">
                <label for="cargo_${contador}" class="form-label fw-semibold">Cargo</label>
                <input type="text" id="cargo_${contador}" name="cargo[]" class="form-control" placeholder="Ej: Administrador">
            </div>
            <div class="col-12 col-md-3">
                <label for="telefono_${contador}" class="form-label fw-semibold">Teléfono</label>
                <input type="text" id="telefono_${contador}" name="telefono[]" class="form-control" placeholder="Ej: 096909090">
            </div>
            <div class="col-12 col-md-3">
                <label for="email_${contador}" class="form-label fw-semibold">Email</label>
                <input type="email" id="email_${contador}" name="email_contacto[]" class="form-control" placeholder="Ej: usuario@dominio.com">
            </div>
            <div class="col-12 text-start mt-2">
                <button type="button" class="btn btn-danger eliminar-contacto">Eliminar</button>
            </div>
        </div>
        `;

        // Evento para eliminar este contacto
        nuevoContacto.querySelector(".eliminar-contacto").addEventListener("click", () => {
            container.removeChild(nuevoContacto);
        });

        // Agregar al contenedor
        container.appendChild(nuevoContacto);
    });
});
