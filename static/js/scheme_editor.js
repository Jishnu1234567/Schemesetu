document.addEventListener("click", function (event) {
  if (event.target.matches("[data-add-row]")) {
    const target = event.target.dataset.addRow;
    const template = document.getElementById(target + "-template");
    const container = document.getElementById(target + "-rows");
    if (template && container) {
      container.appendChild(template.content.cloneNode(true));
      renumberDocuments();
    }
  }
  if (event.target.matches("[data-remove-row]")) {
    event.target.closest(".row-editor-row")?.remove();
    renumberDocuments();
  }
});

function renumberDocuments() {
  document.querySelectorAll("#document-rows .row-editor-row").forEach(function (row, index) {
    const checkbox = row.querySelector("input[type='checkbox']");
    if (checkbox) {
      checkbox.name = "document_mandatory_" + index;
      checkbox.id = "document_mandatory_" + index;
      const label = row.querySelector("label[for^='document_mandatory_']");
      if (label) label.setAttribute("for", checkbox.id);
    }
  });
}
