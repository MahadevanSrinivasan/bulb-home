(function () {
  'use strict';

  async function initHub() {
    const [cfgRes, appsRes, infoRes] = await Promise.all([
      fetch('/api/config', { cache: 'no-store' }),
      fetch('/api/apps', { cache: 'no-store' }),
      fetch('/api/info', { cache: 'no-store' }),
    ]);

    const cfg = cfgRes.ok ? await cfgRes.json() : {};
    const appsData = appsRes.ok ? await appsRes.json() : { apps: [] };
    const info = infoRes.ok ? await infoRes.json() : {};

    if (cfg.theme) {
      document.documentElement.setAttribute('data-theme', cfg.theme);
    }

    const familyName = cfg.familyName || 'Our Family Learning Hub';
    document.title = familyName;
    document.getElementById('header-family-name').textContent = familyName;
    document.getElementById('hero-title').textContent = familyName;
    document.getElementById('hero-tagline').textContent = cfg.tagline || 'Calm, distraction-free practice on our home Wi-Fi.';

    const kidsPills = document.getElementById('kids-pills');
    kidsPills.innerHTML = '';
    (Array.isArray(cfg.kids) ? cfg.kids : []).forEach((kid) => {
      const span = document.createElement('span');
      span.className = 'kid-pill';
      const wordCount = Array.isArray(kid.schoolWords) && kid.schoolWords.length > 0
        ? ` · ${kid.schoolWords.length} school words`
        : '';
      span.textContent = `${kid.avatar || '👦'} ${kid.name}${wordCount}`;
      kidsPills.appendChild(span);
    });

    const grid = document.getElementById('apps-grid');
    grid.innerHTML = '';
    (appsData.apps || []).forEach((app) => {
      const a = document.createElement('a');
      a.className = 'app-card';
      a.href = app.url;
      a.style.setProperty('--card-accent', app.accent || '#f59e0b');
      a.innerHTML = `
        <div class="app-card-icon"></div>
        <h2 class="app-card-title"></h2>
        <p class="app-card-tagline"></p>
        <div class="app-card-cta">Open App →</div>
      `;
      a.querySelector('.app-card-icon').textContent = app.icon || '💡';
      a.querySelector('.app-card-title').textContent = app.name;
      a.querySelector('.app-card-tagline').textContent = app.tagline;
      grid.appendChild(a);
    });

    // Drop-in slot card (e.g., ChessBulb)
    const slot = document.createElement('a');
    slot.className = 'app-card app-card-slot';
    slot.href = '/setup.html#drop-in';
    slot.innerHTML = `
      <div class="app-card-icon">♟️</div>
      <h2 class="app-card-title">Add Another Bulb App</h2>
      <p class="app-card-tagline">Drop ChessBulb (or any web app) into <code>apps/</code> and it appears here automatically.</p>
      <div class="app-card-cta">See how →</div>
    `;
    grid.appendChild(slot);

    const lanUrl = info.lanUrl || window.location.origin;
    document.getElementById('wifi-url-text').textContent = lanUrl;
    document.getElementById('qr-modal-url').textContent = lanUrl;

    const qrModal = document.getElementById('qr-modal');
    document.getElementById('open-qr-btn').addEventListener('click', () => {
      qrModal.hidden = false;
    });
    document.getElementById('close-qr-btn').addEventListener('click', () => {
      qrModal.hidden = true;
    });
    qrModal.addEventListener('click', (e) => {
      if (e.target === qrModal) qrModal.hidden = true;
    });

    const copyBtn = document.getElementById('copy-wifi-url-btn');
    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(lanUrl);
        copyBtn.textContent = '✓ Copied!';
        setTimeout(() => { copyBtn.textContent = '📋 Copy URL'; }, 2000);
      } catch (_err) {
        copyBtn.textContent = lanUrl;
      }
    });
  }

  initHub();
})();
