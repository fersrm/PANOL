(() => {
  const actions = document.querySelector("[data-confirm-email-removal]");
  const removeButton = actions?.querySelector('[name="action_remove"]');
  removeButton?.addEventListener("click", (event) => {
    if (!window.confirm(actions.dataset.confirmEmailRemoval)) {
      event.preventDefault();
    }
  });
})();
