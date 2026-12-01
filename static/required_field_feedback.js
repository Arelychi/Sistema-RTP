(function () {
  function isFormControl(element) {
    return element instanceof HTMLInputElement
      || element instanceof HTMLSelectElement
      || element instanceof HTMLTextAreaElement;
  }

  function markInvalid(field) {
    if (!isFormControl(field) || field.id === 'module-action-password') return;
    field.classList.add('required-field-invalid');
    field.classList.remove('required-field-shaking');
    void field.offsetWidth;
    field.classList.add('required-field-shaking');
    field.setAttribute('aria-invalid', 'true');
  }

  function clearInvalid(field) {
    if (!isFormControl(field)) return;
    field.classList.remove('required-field-invalid', 'required-field-shaking');
    if (field.getAttribute('aria-invalid') === 'true') {
      field.setAttribute('aria-invalid', 'false');
    }
  }

  function clearWhenValid(event) {
    const field = event.target;
    if (!isFormControl(field) || !field.classList.contains('required-field-invalid')) return;
    const hasValue = field.type === 'checkbox' || field.type === 'radio'
      ? field.checked
      : String(field.value || '').trim().length > 0;
    if (field.validity.valid && hasValue) clearInvalid(field);
  }

  document.addEventListener('invalid', (event) => {
    if (isFormControl(event.target)) markInvalid(event.target);
  }, true);
  document.addEventListener('input', clearWhenValid, true);
  document.addEventListener('change', clearWhenValid, true);
  document.addEventListener('reset', (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    window.setTimeout(() => {
      form.querySelectorAll('.required-field-invalid').forEach(clearInvalid);
    }, 0);
  }, true);

  window.requiredFieldFeedback = { markInvalid, clearInvalid };
})();
