document.getElementById('agregar-equipo').addEventListener('click', function() {
    contadorEquipo++;
    const container = document.getElementById('equipos-container');
    const primerEquipo = document.querySelector('.equipo-item');
    const nuevoEquipo = primerEquipo.cloneNode(true);

    // Limpiar inputs de texto
    nuevoEquipo.querySelectorAll('input[type="text"]').forEach(input => input.value = "");

    // Resetear selects y copiar opciones del primer equipo
    const selectsOriginales = primerEquipo.querySelectorAll('select');
    const selectsNuevos = nuevoEquipo.querySelectorAll('select');
    selectsNuevos.forEach((sel, i) => {
        sel.innerHTML = selectsOriginales[i].innerHTML; // copiar todas las opciones
        sel.selectedIndex = 0; // marcar opción por defecto
    });

    // Actualizar inputs de análisis de agua (min_ y max_)
    nuevoEquipo.querySelectorAll('input[name^="min_"], input[name^="max_"]').forEach(input => {
        input.name = input.name.replace(/\d+$/, contadorEquipo);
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
