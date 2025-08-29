let contadorEquipo = 1;

function activarPreview(inputFile, previewImg) {
    inputFile.addEventListener('change', function() {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = e => previewImg.src = e.target.result;
            reader.readAsDataURL(file);
        }
    });
}

document.addEventListener("DOMContentLoaded", () => {
    const inputFile1 = document.getElementById("imagen_equipo_1");
    const previewImg1 = document.getElementById("preview_equipo_1");
    if (inputFile1 && previewImg1) activarPreview(inputFile1, previewImg1);
});

document.getElementById('agregar-equipo').addEventListener('click', function() {
    contadorEquipo++;
    const container = document.getElementById('equipos-container');
    const primerEquipo = document.querySelector('.equipo-item');
    const nuevoEquipo = primerEquipo.cloneNode(true);

    // Limpiar inputs de texto
    nuevoEquipo.querySelectorAll('input[type="text"]').forEach(input => input.value = "");

    // Limpiar selects
    nuevoEquipo.querySelectorAll('select').forEach(sel => sel.selectedIndex = 0);

    // Actualizar inputs de análisis de agua (min_ y max_)
    nuevoEquipo.querySelectorAll('input[name^="min_"], input[name^="max_"]').forEach(input => {
        const nameOriginal = input.name;
        // Cambiar solo el número al final
        input.name = nameOriginal.replace(/\d+$/, contadorEquipo);
        input.value = "";
    });

    // Actualizar IDs y preview de imagen
    const inputFile = nuevoEquipo.querySelector('input[type="file"]');
    const previewImg = nuevoEquipo.querySelector('img');
    inputFile.id = `imagen_equipo_${contadorEquipo}`;
    previewImg.id = `preview_equipo_${contadorEquipo}`;
    previewImg.src = "/static/ProyectoWebApp/vendor/icons/picture2.svg";
    inputFile.value = "";

    // Activar preview para el nuevo equipo
    activarPreview(inputFile, previewImg);

    container.appendChild(nuevoEquipo);
});
