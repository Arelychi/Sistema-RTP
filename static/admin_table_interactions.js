document.addEventListener('DOMContentLoaded', function () {
  const actionToggleSelector = '[data-table-actions-toggle]';
  const actionMenuSelector = '[data-table-actions-menu]';
  let activeActionMenu = null;

  document.querySelectorAll('tr').forEach(function (row) {
    if (row.querySelector('[data-row-selection-checkbox]')) {
      row.classList.add('is-row-selectable');
    }
  });

  function closeActionMenu(restoreFocus) {
    if (!activeActionMenu) return;
    const { toggle, menu, placeholder } = activeActionMenu;
    menu.hidden = true;
    menu.classList.remove('is-floating');
    menu.style.removeProperty('top');
    menu.style.removeProperty('left');
    if (placeholder.parentNode) {
      placeholder.parentNode.insertBefore(menu, placeholder);
      placeholder.remove();
    }
    toggle.setAttribute('aria-expanded', 'false');
    activeActionMenu = null;
    if (restoreFocus) toggle.focus();
  }

  function positionActionMenu() {
    if (!activeActionMenu) return;
    const { toggle, menu } = activeActionMenu;
    const toggleRect = toggle.getBoundingClientRect();
    const menuRect = menu.getBoundingClientRect();
    const padding = 12;
    const left = Math.max(
      padding,
      Math.min(toggleRect.right - menuRect.width, window.innerWidth - menuRect.width - padding)
    );
    let top = toggleRect.bottom + 6;
    if (top + menuRect.height > window.innerHeight - padding) {
      top = Math.max(padding, toggleRect.top - menuRect.height - 6);
    }
    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
  }

  function openActionMenu(toggle) {
    const cell = toggle.closest('td');
    const menu = cell?.querySelector(actionMenuSelector);
    if (!menu) return;
    closeActionMenu(false);
    const placeholder = document.createComment('table-action-menu');
    menu.parentNode.insertBefore(placeholder, menu);
    activeActionMenu = { toggle, menu, placeholder };
    document.body.appendChild(menu);
    menu.hidden = false;
    menu.classList.add('is-floating');
    toggle.setAttribute('aria-expanded', 'true');
    positionActionMenu();
    menu.querySelector('[role="menuitem"]:not(:disabled)')?.focus();
  }

  document.addEventListener('click', function (event) {
    const target = event.target instanceof Element ? event.target : null;
    if (!target) return;

    const toggle = target.closest(actionToggleSelector);
    if (toggle) {
      event.preventDefault();
      if (toggle.disabled) return;
      if (activeActionMenu?.toggle === toggle) {
        closeActionMenu(false);
      } else {
        openActionMenu(toggle);
      }
      return;
    }

    if (!activeActionMenu) return;
    if (activeActionMenu.menu.contains(target)) {
      if (target.closest('[role="menuitem"]')) {
        window.setTimeout(function () {
          closeActionMenu(false);
        }, 0);
      }
      return;
    }
    closeActionMenu(false);
  });

  document.addEventListener('click', function (event) {
    const target = event.target instanceof Element ? event.target : null;
    const row = target?.closest('tr');
    const checkbox = row?.querySelector('[data-row-selection-checkbox]');
    if (!target || !checkbox || checkbox.disabled) return;
    row.classList.add('is-row-selectable');
    if (
      target.closest(
        'button, input, select, textarea, a, label, form, [role="menu"], ' +
        '.admin-controller-status, .admin-controller-actions, .shift-select-column, .shift-actions-cell'
      )
    ) return;

    checkbox.checked = !checkbox.checked;
    checkbox.dispatchEvent(new Event('change', { bubbles: true }));
  });

  document.addEventListener('change', function (event) {
    const target = event.target instanceof Element ? event.target : null;
    const checkbox = target?.closest('[data-row-selection-checkbox]');
    const row = checkbox?.closest('tr');
    if (activeActionMenu && row?.closest('table') === activeActionMenu.toggle.closest('table')) {
      closeActionMenu(false);
    }
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && activeActionMenu) closeActionMenu(true);
  });
  document.addEventListener('focusin', function (event) {
    if (!activeActionMenu) return;
    const target = event.target;
    if (target !== activeActionMenu.toggle && !activeActionMenu.menu.contains(target)) {
      closeActionMenu(false);
    }
  });
  window.addEventListener('resize', function () {
    closeActionMenu(false);
  });
  window.addEventListener('scroll', function () {
    closeActionMenu(false);
  }, true);

  document.querySelectorAll('[data-admin-catalog-selection]').forEach(function (group) {
    const table = group.querySelector('[data-catalog-selectable]');
    const toolbar = group.querySelector('[data-catalog-toolbar]');
    const checkboxes = Array.from(group.querySelectorAll('[data-catalog-bulk-select]'));
    const selectAll = group.querySelector('[data-catalog-select-all]');
    const cancelButton = group.querySelector('[data-catalog-cancel-selection]');
    const createOrDeleteButton = group.querySelector('[data-catalog-create-or-delete]');
    const bulkDeleteForm = group.querySelector('[data-catalog-bulk-delete-form]');
    const bulkDeleteInputs = bulkDeleteForm?.querySelector('[data-catalog-bulk-delete-inputs]');
    if (!table || !checkboxes.length || !bulkDeleteForm || !bulkDeleteInputs) return;

    const singularLabel = group.dataset.catalogSingular || 'registro';
    const createLabel = createOrDeleteButton?.dataset.catalogCreateLabel || '';

    function updateSelection() {
      const selected = checkboxes.filter((checkbox) => checkbox.checked);
      const selectionMode = selected.length > 0;
      group.classList.toggle('is-catalog-selection-mode', selectionMode);
      table.classList.toggle('is-catalog-selection-mode', selectionMode);
      toolbar?.classList.toggle('is-catalog-selection-mode', selectionMode);

      checkboxes.forEach(function (checkbox) {
        const row = checkbox.closest('tr');
        row?.classList.toggle('is-bulk-selected', checkbox.checked);
        row?.querySelectorAll(
          '.admin-controller-status input[type="checkbox"], [data-table-actions-toggle]'
        ).forEach((control) => {
          control.disabled = selectionMode;
        });
      });

      if (selectAll) {
        const visible = checkboxes.filter((checkbox) => !checkbox.closest('tr')?.hidden);
        const visibleSelected = visible.filter((checkbox) => checkbox.checked);
        selectAll.checked = visible.length > 0 && visibleSelected.length === visible.length;
        selectAll.indeterminate = visibleSelected.length > 0
          && visibleSelected.length < visible.length;
        selectAll.disabled = visible.length === 0;
      }

      if (cancelButton) cancelButton.hidden = !selectionMode;
      if (createOrDeleteButton) {
        createOrDeleteButton.textContent = selectionMode ? 'Eliminar registros' : createLabel;
        createOrDeleteButton.classList.toggle('is-bulk-delete', selectionMode);
        createOrDeleteButton.setAttribute(
          'aria-label',
          selectionMode
            ? `Eliminar ${singularLabel} seleccionados`
            : createLabel
        );
      }
    }

    function submitBulkDelete() {
      const selected = checkboxes.filter((checkbox) => checkbox.checked);
      if (!selected.length) return;
      bulkDeleteInputs.replaceChildren();
      selected.forEach(function (checkbox) {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'item_ids';
        input.value = checkbox.value;
        bulkDeleteInputs.appendChild(input);
      });
      bulkDeleteForm.dataset.deleteMessage =
        `Se eliminarán ${selected.length} ${singularLabel}(s) seleccionados. Esta acción no se puede deshacer.`;
      bulkDeleteForm.requestSubmit();
    }

    checkboxes.forEach((checkbox) => checkbox.addEventListener('change', updateSelection));
    selectAll?.addEventListener('change', function () {
      checkboxes.forEach(function (checkbox) {
        if (!checkbox.closest('tr')?.hidden) checkbox.checked = selectAll.checked;
      });
      updateSelection();
    });
    cancelButton?.addEventListener('click', function () {
      checkboxes.forEach((checkbox) => { checkbox.checked = false; });
      updateSelection();
    });
    toolbar?.addEventListener('admin-filters-updated', updateSelection);
    createOrDeleteButton?.addEventListener('click', function (event) {
      if (!checkboxes.some((checkbox) => checkbox.checked)) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      submitBulkDelete();
    }, true);
    new MutationObserver(updateSelection).observe(table, {
      attributes: true,
      subtree: true,
      attributeFilter: ['hidden'],
    });
    updateSelection();
  });
});
