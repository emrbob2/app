document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("msform");
  const fieldsets = form.querySelectorAll("fieldset");
  let current = 0;

  function toggleRequired(fs, enable) {
    const inputs = fs.querySelectorAll("input, select, textarea");
    inputs.forEach(input => {
      if (enable) {
        if (input.dataset.required === "true") input.required = true;
      } else {
        if (input.required) {
          input.dataset.required = "true"; // recordaba que era requerido
          input.required = false;
        }
      }
    });
  }

  function showStep(index) {
    fieldsets.forEach((fs, i) => {
      fs.classList.remove("active", "fade-in", "fade-out");
      if (i === index) {
        fs.classList.add("active", "fade-in");
        toggleRequired(fs, true);
      } else {
        if (i === current) fs.classList.add("fade-out");
        toggleRequired(fs, false);
      }
    });
  }

  form.addEventListener("click", e => {
    if (e.target.classList.contains("next") && current < fieldsets.length - 1) {
      current++;
      showStep(current);
    }
    if (e.target.classList.contains("previous") && current > 0) {
      current--;
      showStep(current);
    }
  });

  showStep(current);
});
