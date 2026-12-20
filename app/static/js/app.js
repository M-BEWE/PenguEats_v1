const menuButton = document.querySelector('#menu-button');
const sidebar = document.querySelector('#sidebar');

if (menuButton && sidebar) {
    menuButton.addEventListener('click', () => {
        const isOpen = sidebar.classList.toggle('open');
        menuButton.setAttribute('aria-expanded', String(isOpen));
    });

    document.querySelectorAll('.nav-link').forEach((link) => {
        link.addEventListener('click', () => {
            sidebar.classList.remove('open');
            menuButton.setAttribute('aria-expanded', 'false');
        });
    });
}

function addRemovableRow(addButtonId, templateId, rowsId, removeClass) {
    const addButton = document.querySelector(`#${addButtonId}`);
    const template = document.querySelector(`#${templateId}`);
    const rows = document.querySelector(`#${rowsId}`);
    if (!addButton || !template || !rows) return;

    addButton.addEventListener('click', () => {
        rows.append(template.content.cloneNode(true));
    });

    rows.addEventListener('click', (event) => {
        const removeButton = event.target.closest(`.${removeClass}`);
        if (!removeButton) return;
        const row = removeButton.closest('.order-item-row, .ingredient-row');
        if (row && rows.children.length > 1) row.remove();
    });
}

addRemovableRow('add-order-item', 'order-item-template', 'order-item-rows', 'remove-order-item');
addRemovableRow('add-ingredient', 'ingredient-template', 'ingredient-rows', 'remove-ingredient');
