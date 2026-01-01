(function () {
  const root = document.documentElement;
  const storedTheme = localStorage.getItem('theme');
  if (storedTheme) {
    root.dataset.theme = storedTheme;
  }

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  function updateThemeLabel(button) {
    if (!button) {
      return;
    }
    const theme = root.dataset.theme === 'dark' ? 'Dark' : 'Light';
    button.textContent = theme + ' mode';
  }

  const toggle = document.querySelector('[data-theme-toggle]');
  updateThemeLabel(toggle);
  if (toggle) {
    toggle.addEventListener('click', function () {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      localStorage.setItem('theme', next);
      updateThemeLabel(toggle);
      fetch('/preferences/theme/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'X-CSRFToken': getCsrfToken(),
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: 'theme=' + encodeURIComponent(next),
      }).catch(function () {});
    });
  }

  const langSelect = document.querySelector('[data-language-select]');
  if (langSelect && langSelect.form) {
    langSelect.addEventListener('change', function () {
      langSelect.form.submit();
    });
  }

  const profileMenu = document.querySelector('[data-profile-menu]');
  const profileToggle = document.querySelector('[data-profile-toggle]');
  if (profileMenu && profileToggle) {
    profileToggle.addEventListener('click', function (event) {
      event.stopPropagation();
      profileMenu.classList.toggle('open');
    });

    document.addEventListener('click', function () {
      profileMenu.classList.remove('open');
    });
  }
})();
