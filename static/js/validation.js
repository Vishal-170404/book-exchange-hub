/* Client-side validation (mirrors the server-side rules in Django). */
(function () {
  "use strict";

  // ISBN-10 / ISBN-13 with check-digit verification.
  function isValidIsbn(value) {
    var c = value.replace(/[\s-]/g, "").toUpperCase(), t = 0, i;
    if (/^\d{9}[\dX]$/.test(c)) {
      for (i = 0; i < 10; i++) t += (10 - i) * (c[i] === "X" ? 10 : parseInt(c[i], 10));
      return t % 11 === 0;
    }
    if (/^\d{13}$/.test(c)) {
      for (i = 0; i < 13; i++) t += parseInt(c[i], 10) * (i % 2 === 0 ? 1 : 3);
      return t % 10 === 0;
    }
    return false;
  }

  document.querySelectorAll("input[data-isbn]").forEach(function (input) {
    function check() {
      input.setCustomValidity(
        input.value && !isValidIsbn(input.value)
          ? "Enter a valid ISBN-10 or ISBN-13 (correct check digit)."
          : ""
      );
    }
    input.addEventListener("input", check);
    check();
  });

  // Title / author / message must not be blank or whitespace only.
  document.querySelectorAll("input[required][minlength], textarea[required][minlength]").forEach(function (el) {
    el.addEventListener("input", function () {
      var min = parseInt(el.getAttribute("minlength"), 10) || 1;
      el.setCustomValidity(el.value.trim().length < min ? "Please enter at least " + min + " characters (spaces don't count)." : "");
    });
  });

  // Number bounds with friendly messages.
  document.querySelectorAll("input[type=number][min][max]").forEach(function (el) {
    el.addEventListener("input", function () {
      var v = Number(el.value);
      el.setCustomValidity(el.value === "" || v < Number(el.min) || v > Number(el.max)
        ? "Enter a number between " + el.min + " and " + el.max + "." : "");
    });
  });

  // Avatar: extension + 2 MB size check, with live preview.
  var ALLOWED = ["jpg", "jpeg", "png", "gif"], MAX = 2 * 1024 * 1024;
  document.querySelectorAll("input[type=file][data-avatar]").forEach(function (input) {
    input.addEventListener("change", function () {
      var preview = document.getElementById("avatar-preview");
      var file = input.files[0];
      input.setCustomValidity("");
      if (preview) preview.hidden = true;
      if (!file) return;
      var ext = file.name.split(".").pop().toLowerCase();
      if (ALLOWED.indexOf(ext) === -1) {
        input.setCustomValidity("Only JPG, PNG or GIF images are allowed.");
      } else if (file.size > MAX) {
        input.setCustomValidity("Image must be 2 MB or smaller.");
      } else if (preview) {
        preview.src = URL.createObjectURL(file);
        preview.hidden = false;
      }
      input.reportValidity();
    });
  });
})();
