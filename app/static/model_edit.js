/* Column row add/remove for the model create and edit forms. */
(function () {
  "use strict";

  var form = document.querySelector("[data-model-form]");
  if (!form) {
    return;
  }
  var rowContainer = form.querySelector("[data-column-rows]");
  var template = document.getElementById("column-row-template");
  if (!rowContainer || !template) {
    return;
  }

  function renumber() {
    var rows = rowContainer.querySelectorAll("tr.column-row");
    rows.forEach(function (row, index) {
      var position = index + 1;
      var nameInput = row.querySelector('input[name="col_name"]');
      var typeSelect = row.querySelector('select[name="col_type"]');
      var descInput = row.querySelector('input[name="col_description"]');
      var remove = row.querySelector("[data-remove-column]");
      if (nameInput) {
        nameInput.setAttribute("aria-label", "Column " + position + " name");
      }
      if (typeSelect) {
        typeSelect.setAttribute("aria-label", "Column " + position + " data type");
      }
      if (descInput) {
        descInput.setAttribute("aria-label", "Column " + position + " description");
      }
      if (remove) {
        remove.setAttribute("aria-label", "Remove column " + position);
      }
    });
  }

  function clearRow(row) {
    row.querySelectorAll('input[type="text"]').forEach(function (input) {
      input.value = "";
    });
    var hidden = row.querySelector('input[name="col_id"]');
    if (hidden) {
      hidden.value = "";
    }
    var select = row.querySelector('select[name="col_type"]');
    if (select) {
      select.selectedIndex = 0;
    }
  }

  form.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || typeof target.closest !== "function") {
      return;
    }
    if (target.closest("[data-add-column]")) {
      rowContainer.appendChild(template.content.cloneNode(true));
      renumber();
      var rows = rowContainer.querySelectorAll("tr.column-row");
      var added = rows[rows.length - 1];
      var input = added && added.querySelector('input[name="col_name"]');
      if (input) {
        input.focus();
      }
      return;
    }

    var removeButton = target.closest("[data-remove-column]");
    if (!removeButton) {
      return;
    }
    var row = removeButton.closest("tr");
    if (!row) {
      return;
    }
    if (rowContainer.querySelectorAll("tr.column-row").length <= 1) {
      // Always keep one editable row on the page.
      clearRow(row);
    } else {
      row.remove();
    }
    renumber();
  });
})();
