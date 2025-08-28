let contadorEquipo = 1;

// Array de variables de análisis de agua
const variables = [
    "alcalinidad_p", "alcalinidad_m", "alcalinidad_carbonatos", "alcalinidad_bicarbonatos",
    "alcalinidad_hidroxidos", "dureza_total", "hierro", "oxigeno_disuelto",
    "sulfito", "fosfato", "posca_residual", "solidos_suspendidos",
    "solidos_totales", "conductividad", "cloruros", "ph",
    "ciclos_concentracion", "purga", "silice", "indice_langellier",
    "nitritos", "turbidez", "transporte_dureza", "transporte_silice"
];

// 🔹 Función para activar preview de imagen en cada input
function activarPreview(inputFile, previewImg) {
    inputFile.addEventListener('change', function() {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = e => {
                previewImg.src = e.target.result;
            };
            reader.readAsDataURL(file);
        }
    });
}

// 🔹 Activar preview para el primer equipo (ya en HTML)
document.addEventListener("DOMContentLoaded", () => {
    const inputFile1 = document.getElementById("imagen_equipo_1");
    const previewImg1 = document.getElementById("preview_equipo_1");
    if (inputFile1 && previewImg1) {
        activarPreview(inputFile1, previewImg1);
    }
});

// 🔹 Lógica para añadir equipos
document.getElementById('agregar-equipo').addEventListener('click', function() {
    contadorEquipo++;
    const container = document.getElementById('equipos-container');
    const nuevoEquipo = document.createElement('div');
    nuevoEquipo.classList.add('equipo-item', 'border', 'rounded', 'p-3', 'mb-4', 'shadow-sm');

    let htmlAnalisis = variables.map(v => `
        <tr>
            <td>${v}</td>
            <td><input type="text" name="min_${v}_${contadorEquipo}" class="form-control"></td>
            <td><input type="text" name="max_${v}_${contadorEquipo}" class="form-control"></td>
        </tr>`).join('');

    nuevoEquipo.innerHTML = `
        <div class="row g-2 align-items-start">
            <div class="col-12 col-md-6 d-flex justify-content-center">
                <aside>
                    <a href="#" onclick="document.getElementById('imagen_equipo_${contadorEquipo}').click(); return false;" class="d-flex flex-column align-items-center text-decoration-none">
                        <img id="preview_equipo_${contadorEquipo}" src="/static/ProyectoWebApp/vendor/icons/picture2.svg" width="175" height="175" class="mb-2">
                        <span>Subir imagen</span>
                    </a>
                        <input type="file" id="imagen_equipo_${contadorEquipo}" name="imagen_equipo[]" class="d-none" accept="image/*">
                </aside>
            </div>
            <div class="col-12 col-md-6">
                <div class="mb-3">
                    <label class="form-label fw-semibold">Nombre Equipo*</label>
                    <input type="text" name="equipo[]" class="form-control" placeholder="Ej: Teléfono">
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold">Tipo Equipo*</label>
                    <input type="text" name="tipo_equipo[]" class="form-control" placeholder="Ej: Inalámbrico">
                </div>
            </div>
        </div>

        <div class="card-header text-white text-center bg-secondary mt-3">Análisis de Agua</div>
        <table class="table table-bordered align-middle">
            <thead class="table-light">
                <tr><th>Variable</th><th>Valor Mínimo</th><th>Valor Máximo</th></tr>
            </thead>
            <tbody>
                ${htmlAnalisis}
            </tbody>
        </table>
    `;

    container.appendChild(nuevoEquipo);

    // 🔹 Activar preview para el nuevo equipo
    const inputFile = nuevoEquipo.querySelector(`#imagen_equipo_${contadorEquipo}`);
    const previewImg = nuevoEquipo.querySelector(`#preview_equipo_${contadorEquipo}`);
    activarPreview(inputFile, previewImg);
});
