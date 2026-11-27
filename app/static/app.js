/* Global progressive enhancement: password reveal, demo fill, submit guard. */
(function () {
  "use strict";

  document.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || typeof target.closest !== "function") {
      return;
    }
    var toggle = target.closest("[data-toggle-password]");
    if (toggle) {
      var input = document.getElementById(toggle.getAttribute("data-toggle-password"));
      if (!input) {
        return;
      }
      var showing = input.type === "text";
      input.type = showing ? "password" : "text";
      toggle.textContent = showing ? "show" : "hide";
      toggle.setAttribute("aria-pressed", showing ? "false" : "true");
      input.focus();
      return;
    }

    var demo = target.closest("[data-demo-fill]");
    if (demo) {
      var card = demo.closest(".auth-card");
      if (!card) {
        return;
      }
      var email = card.querySelector('input[name="email"]');
      var password = card.querySelector('input[name="password"]');
      if (email) {
        email.value = demo.getAttribute("data-email") || "";
      }
      if (password) {
        password.value = demo.getAttribute("data-password") || "";
        password.focus();
      }
    }
  });

  // A double click must never create two records.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    if (form.dataset.submitting === "true") {
      event.preventDefault();
      return;
    }
    form.dataset.submitting = "true";
    var submit = form.querySelector("[data-submit]");
    if (submit) {
      submit.disabled = true;
      submit.textContent = "working…";
    }
  });

  // Keyboard-first affordance: "/" jumps to the search box.
  document.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) {
      return;
    }
    var target = event.target;
    var tag = target && target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (target && target.isContentEditable)) {
      return;
    }
    var search = document.querySelector('input[type="search"]');
    if (!search) {
      return;
    }
    event.preventDefault();
    search.focus();
    search.select();
  });

  // Put the caret on the first field the server flagged.
  var invalid = document.querySelector('[aria-invalid="true"]');
  if (invalid && typeof invalid.focus === "function") {
    invalid.focus();
  }
})();
