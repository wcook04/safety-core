/* The Plectis family theme preference, shared across the public site and its readers. */
(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  let saved;
  try { saved = localStorage.getItem('plectis-theme'); } catch {}

  function updateTheme() {
    const dark = saved === 'dark' || (saved !== 'light' && system.matches);
    root.dataset.theme = dark ? 'dark' : 'light';
    root.style.colorScheme = root.dataset.theme;
    document.querySelector('[data-theme-toggle]')?.setAttribute('aria-checked', String(dark));
    document.querySelectorAll('.reader-article picture source').forEach(source => {
      source.media = dark ? 'all' : 'not all';
    });
  }

  updateTheme();
  system.addEventListener('change', updateTheme);
  window.addEventListener('storage', event => {
    if (event.key === 'plectis-theme') {
      saved = event.newValue;
      updateTheme();
    }
  });
  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.querySelector('[data-theme-toggle]');
    updateTheme();
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      saved = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('plectis-theme', saved); } catch {}
      updateTheme();
    });
    if (matchMedia('(max-width: 760px)').matches) {
      document.querySelector('.reader-contents')?.removeAttribute('open');
    }

    const map = document.querySelector('#map');
    const download = document.querySelector('[data-map-download]');
    if (!map || !download) return;
    const enableOnRender = new MutationObserver(() => {
      if (!map.querySelector('.node')) return;
      download.hidden = false;
      enableOnRender.disconnect();
    });
    if (map.querySelector('.node')) download.hidden = false;
    else enableOnRender.observe(map, { childList: true, subtree: true });
    download.addEventListener('click', () => downloadMap(map));
  });

  function downloadMap(map) {
    const copy = map.cloneNode(true);
    const { width, height } = map.getBoundingClientRect();
    copy.setAttribute('width', width);
    copy.setAttribute('height', height);
    copy.setAttribute('viewBox', `0 0 ${width} ${height}`);
    copy.removeAttribute('style');
    copy.setAttribute('role', 'img');
    copy.setAttribute('aria-label', 'Safety Core rule map');

    // Keep the current route, viewport and theme when the drawing is opened by itself.
    const properties = ['display', 'visibility', 'opacity', 'fill', 'fill-opacity',
      'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin',
      'stroke-opacity', 'font-family', 'font-size', 'font-style', 'font-weight',
      'letter-spacing', 'text-anchor', 'text-transform', 'dominant-baseline'];
    const original = map.querySelectorAll('*');
    copy.querySelectorAll('*').forEach((node, index) => {
      const style = getComputedStyle(original[index]);
      properties.forEach(name => node.style.setProperty(name, style.getPropertyValue(name)));
      node.removeAttribute('tabindex');
    });
    const background = document.createElementNS(map.namespaceURI, 'rect');
    background.setAttribute('width', '100%');
    background.setAttribute('height', '100%');
    background.setAttribute('fill', getComputedStyle(document.body).backgroundColor);
    copy.prepend(background);

    const data = new XMLSerializer().serializeToString(copy);
    const url = URL.createObjectURL(new Blob([data], { type: 'image/svg+xml' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'safety-core-map.svg';
    document.body.appendChild(link).click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
})();
