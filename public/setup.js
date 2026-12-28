(function () {
  'use strict';

  const AVATARS = ['👦', '👧', '🦊', '🦁', '🚀', '🌟', '🦉', '🐼'];
  let currentConfig = null;

  function parseWords(raw) {
    return Array.from(new Set(
      String(raw || '')
        .split(/[\s,;\n]+/)
        .map((w) => w.replace(/^\d+\.?/, '').trim().toLowerCase())
        .filter((w) => /^[a-z][a-z'-]{1,29}$/.test(w))
    ));
  }

  function renderKidsList() {
    const container = document.getElementById('kids-editor-list');
    container.innerHTML = '';
    const kids = currentConfig.kids || [];
    if (kids.length === 0) {
      container.innerHTML = '<p style="color:var(--text-muted);margin:0;">No kids configured yet. Click "+ Add Kid" above.</p>';
      return;
    }

    kids.forEach((kid, idx) => {
      const card = document.createElement('div');
      card.className = 'kid-editor-card';
      card.innerHTML = `
        <div class="kid-editor-head">
          <strong>${kid.avatar || '👦'} Profile #${idx + 1}</strong>
          <button type="button" class="btn btn-danger remove-kid-btn" data-idx="${idx}">Remove</button>
        </div>
        <div class="form-grid">
          <div class="field">
            <label>Name</label>
            <input type="text" class="kid-name" maxlength="24" value="" placeholder="Child's name" />
          </div>
          <div class="field">
            <label>Avatar</label>
            <select class="kid-avatar">
              ${AVATARS.map((av) => `<option value="${av}">${av}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>Age Group</label>
            <select class="kid-age">
              <option value="age4_5">Age 4–5 (Pre-Reader &amp; Early Math)</option>
              <option value="age8_9">Age 8–9 (Spelling Bee &amp; System 2 Math)</option>
            </select>
          </div>
          <div class="field">
            <label>Default Spelling Tier</label>
            <select class="kid-tier">
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
              <option value="stretch">Stretch</option>
            </select>
          </div>
        </div>
        <div class="field" style="margin-top:0.75rem;">
          <label>School Spelling Words (comma or newline separated)</label>
          <textarea class="kid-words" rows="2" placeholder="volcano, glacier, autumn, library..."></textarea>
        </div>
      `;
      card.querySelector('.kid-name').value = kid.name || '';
      card.querySelector('.kid-avatar').value = AVATARS.includes(kid.avatar) ? kid.avatar : AVATARS[0];
      card.querySelector('.kid-age').value = kid.ageMode === 'age4_5' ? 'age4_5' : 'age8_9';
      card.querySelector('.kid-tier').value = kid.defaultSpellingTier || 'easy';
      card.querySelector('.kid-words').value = Array.isArray(kid.schoolWords) ? kid.schoolWords.join(', ') : '';

      card.querySelector('.remove-kid-btn').addEventListener('click', () => {
        syncKidsFromDom();
        currentConfig.kids.splice(idx, 1);
        renderKidsList();
      });

      container.appendChild(card);
    });
  }

  function syncKidsFromDom() {
    const cards = Array.from(document.querySelectorAll('.kid-editor-card'));
    currentConfig.kids = cards.map((card, idx) => {
      const prev = (currentConfig.kids && currentConfig.kids[idx]) || {};
      return {
        id: prev.id || `kid_${idx + 1}_${Date.now()}`,
        name: card.querySelector('.kid-name').value.trim() || `Kid ${idx + 1}`,
        avatar: card.querySelector('.kid-avatar').value || '👦',
        ageMode: card.querySelector('.kid-age').value === 'age4_5' ? 'age4_5' : 'age8_9',
        defaultSpellingTier: card.querySelector('.kid-tier').value || 'easy',
        schoolWords: parseWords(card.querySelector('.kid-words').value),
      };
    });
  }

  function collectFormConfig() {
    syncKidsFromDom();
    return {
      schema: 'bulb-home.family-config.v1',
      familyName: document.getElementById('family-name').value.trim() || 'Our Family Learning Hub',
      tagline: document.getElementById('family-tagline').value.trim() || 'Calm, distraction-free practice on our home Wi-Fi.',
      theme: document.getElementById('family-theme').value || 'auto',
      kids: currentConfig.kids,
      spellbulb: currentConfig.spellbulb || { customWeeklyPacks: [] },
      mathbulb: {
        defaultThinkingMode: document.getElementById('math-mode').value || 'step',
        deckSize: Math.max(5, Math.min(25, Number(document.getElementById('math-deck-size').value) || 12)),
      },
    };
  }

  function setStatus(msg, isError) {
    const el = document.getElementById('save-status');
    el.textContent = msg;
    el.style.color = isError ? 'var(--error)' : 'var(--success)';
  }

  async function saveConfig() {
    const cfg = collectFormConfig();
    try {
      const res = await fetch('/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cfg),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setStatus(data.error || 'Could not save config.', true);
        return;
      }
      currentConfig = data.config;
      document.documentElement.setAttribute('data-theme', currentConfig.theme || 'auto');
      renderKidsList();
      setStatus('✓ Saved to data/family-config.json on your home server!', false);
    } catch (_err) {
      setStatus('Could not reach home server.', true);
    }
  }

  async function initSetup() {
    const res = await fetch('/api/config', { cache: 'no-store' });
    currentConfig = res.ok ? await res.json() : { kids: [], spellbulb: {}, mathbulb: {} };
    document.documentElement.setAttribute('data-theme', currentConfig.theme || 'auto');
    document.getElementById('family-name').value = currentConfig.familyName || '';
    document.getElementById('family-tagline').value = currentConfig.tagline || '';
    document.getElementById('family-theme').value = currentConfig.theme || 'auto';
    document.getElementById('math-mode').value = (currentConfig.mathbulb && currentConfig.mathbulb.defaultThinkingMode) || 'step';
    document.getElementById('math-deck-size').value = (currentConfig.mathbulb && currentConfig.mathbulb.deckSize) || 12;
    renderKidsList();

    document.getElementById('add-kid-btn').addEventListener('click', () => {
      syncKidsFromDom();
      currentConfig.kids.push({
        id: 'kid_' + Date.now(),
        name: '',
        avatar: AVATARS[currentConfig.kids.length % AVATARS.length],
        ageMode: 'age8_9',
        defaultSpellingTier: 'easy',
        schoolWords: [],
      });
      renderKidsList();
    });

    document.getElementById('setup-form').addEventListener('submit', (e) => {
      e.preventDefault();
      saveConfig();
    });
    document.getElementById('save-top-btn').addEventListener('click', saveConfig);

    document.getElementById('export-config-btn').addEventListener('click', () => {
      const cfg = collectFormConfig();
      const blob = new Blob([JSON.stringify(cfg, null, 2)], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'family-config.json';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setStatus('✓ Downloaded family-config.json', false);
    });

    document.getElementById('copy-agent-prompt-btn').addEventListener('click', async () => {
      const cfg = collectFormConfig();
      const prompt = [
        '# Customize Bulb Home (`data/family-config.json`)',
        '',
        'Update `data/family-config.json` in my local `bulb-home` repo (and/or add custom weekly spelling packs or math decks) based on my family config below:',
        '',
        '```json',
        JSON.stringify(cfg, null, 2),
        '```',
      ].join('\n');
      try {
        await navigator.clipboard.writeText(prompt);
        setStatus('✓ Copied Agent customization prompt to clipboard!', false);
      } catch (_err) {
        setStatus('Clipboard unavailable — use Export JSON instead.', true);
      }
    });
  }

  initSetup();
})();
