// Los accesos del centro permanente no pertenecen al escenario de práctica.
(() => {
  const refresh = () => {
    for (const link of document.querySelectorAll('a[href^="http"]')) {
      const url = new URL(link.href);
      if (['127.0.0.9', '127.0.0.16'].includes(url.hostname)) continue;
      link.href = '/#puestos';
      link.textContent = 'Puestos de esta práctica →';
      link.removeAttribute('target');
    }
    const login = document.querySelector('#sso');
    if (login.getAttribute('href') !== '/') {
      login.href = '/';
      login.textContent = 'Volver al Hub →';
    }
  };
  new MutationObserver(refresh).observe(document.body, { childList: true, subtree: true });
  refresh();
})();
