const input = document.getElementById('logo_empresa');
const preview = document.getElementById('preview_logo');

input.addEventListener('change', function() {
    const file = this.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            preview.src = e.target.result; // Muestra la imagen seleccionada
        }
        reader.readAsDataURL(file);
    }
});
