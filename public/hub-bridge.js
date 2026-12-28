(function () {
  'use strict';

  function injectHomeButton() {
    if (document.getElementById('bulb-home-back-link')) return;
    const header = document.querySelector('.top-bar');
    if (!header) return;

    const link = document.createElement('a');
    link.id = 'bulb-home-back-link';
    link.href = '/';
    link.textContent = '← Hub';
    link.title = 'Back to Family Learning Hub';
    link.style.cssText = [
      'display:inline-flex',
      'align-items:center',
      'gap:0.25rem',
      'padding:0.32rem 0.65rem',
      'border-radius:999px',
      'font-size:0.8rem',
      'font-weight:700',
      'text-decoration:none',
      'border:1px solid var(--border, #cbd5e1)',
      'background:var(--surface-subtle, rgba(148,163,184,0.12))',
      'color:var(--text, inherit)',
      'margin-right:0.45rem',
      'white-space:nowrap',
      'flex-shrink:0',
    ].join(';');

    const brandGroup = header.querySelector('.brand-group, .logo-section');
    if (brandGroup) {
      brandGroup.insertBefore(link, brandGroup.firstChild);
    } else {
      header.insertBefore(link, header.firstChild);
    }
  }

  function applySpellBulbConfig(cfg) {
    if (!window.SpellBulbApp || !cfg) return;
    const state = window.SpellBulbApp.getState();
    if (!state || !Array.isArray(state.profiles)) return;

    let changed = false;
    const kids = Array.isArray(cfg.kids) ? cfg.kids : [];
    if (kids.length > 0) {
      kids.forEach((kid) => {
        if (!kid || !kid.name) return;
        let existing = state.profiles.find((p) => p.id === kid.id)
          || state.profiles.find((p) => p.name.toLowerCase() === kid.name.toLowerCase())
          || state.profiles.find((p) => p.id === (kid.ageMode === 'age4_5' ? 'p_age4_5' : 'p_age8_9') && !p._hubMapped);

        if (existing) {
          existing._hubMapped = true;
          if (existing.name !== kid.name) { existing.name = kid.name; changed = true; }
          if (kid.avatar && existing.avatar !== kid.avatar) { existing.avatar = kid.avatar; changed = true; }
          if (kid.ageMode && existing.ageMode !== kid.ageMode) { existing.ageMode = kid.ageMode; changed = true; }
          if (Array.isArray(kid.schoolWords) && kid.schoolWords.length > 0) {
            const merged = Array.from(new Set([...(existing.customWords || []), ...kid.schoolWords]));
            if (merged.length !== (existing.customWords || []).length) {
              existing.customWords = merged;
              changed = true;
            }
          }
        } else {
          state.profiles.push({
            id: kid.id || ('kid_' + Date.now()),
            name: kid.name,
            avatar: kid.avatar || (kid.ageMode === 'age4_5' ? '👧' : '👦'),
            ageMode: kid.ageMode === 'age4_5' ? 'age4_5' : 'age8_9',
            age4SubMode: 'prereader',
            tier: kid.defaultSpellingTier || 'easy',
            score: 0,
            streak: 0,
            wordStats: {},
            attemptHistory: [],
            roundHistory: [],
            enabledPacks: [],
            knownPacks: [],
            customWords: Array.isArray(kid.schoolWords) ? kid.schoolWords.slice() : [],
            focusCustomOnly: false,
            _hubMapped: true,
          });
          changed = true;
        }
      });
    }

    if (cfg.spellbulb && Array.isArray(cfg.spellbulb.customWeeklyPacks) && cfg.spellbulb.customWeeklyPacks.length > 0) {
      const existingIds = new Set((state.weeklyPacks || []).map((p) => p && p.id));
      cfg.spellbulb.customWeeklyPacks.forEach((pack) => {
        if (pack && pack.id && !existingIds.has(pack.id)) {
          state.weeklyPacks.push(pack);
          existingIds.add(pack.id);
          changed = true;
        }
      });
    }

    if (changed) {
      try {
        localStorage.setItem('spellbulb_profiles_v2', JSON.stringify({
          activeProfileId: state.activeProfileId,
          profiles: state.profiles.map((p) => {
            const copy = Object.assign({}, p);
            delete copy._hubMapped;
            return copy;
          }),
        }));
      } catch (_err) {}
      const activeProf = window.SpellBulbApp.getActiveProfile();
      const switcher = document.getElementById('profile-switcher-btn');
      if (switcher && activeProf) {
        switcher.textContent = `${activeProf.avatar} ${activeProf.name} ▾`;
      }
    }
  }

  function applyMathBulbConfig(cfg) {
    if (!window.app || !cfg) return;
    const kids = Array.isArray(cfg.kids) ? cfg.kids : [];
    const kid4 = kids.find((k) => k.ageMode === 'age4_5');
    const kid8 = kids.find((k) => k.ageMode === 'age8_9');

    const btn4 = document.getElementById('age-btn-age4');
    const btn8 = document.getElementById('age-btn-age8_9');
    if (btn4 && kid4) btn4.textContent = `${kid4.avatar || '👧'} ${kid4.name}`;
    if (btn8 && kid8) btn8.textContent = `${kid8.avatar || '👦'} ${kid8.name}`;

    if (cfg.mathbulb) {
      if (
        cfg.mathbulb.defaultThinkingMode &&
        !localStorage.getItem('mathclub_thinking_mode') &&
        ['step', 'slow', 'fast'].includes(cfg.mathbulb.defaultThinkingMode)
      ) {
        window.app.sessionMode = cfg.mathbulb.defaultThinkingMode;
        if (typeof window.app.updateModeButtonsUI === 'function') {
          window.app.updateModeButtonsUI();
        }
      }
      if (typeof cfg.mathbulb.deckSize === 'number' && window.AGE_PROFILES) {
        Object.keys(window.AGE_PROFILES).forEach((k) => {
          window.AGE_PROFILES[k].deckSize = cfg.mathbulb.deckSize;
        });
      }
    }
  }

  async function initBridge() {
    injectHomeButton();
    try {
      const res = await fetch('/api/config', { cache: 'no-store' });
      if (!res.ok) return;
      const cfg = await res.json();
      if (window.SpellBulbApp) applySpellBulbConfig(cfg);
      if (window.app) applyMathBulbConfig(cfg);
    } catch (_err) {
      // Standalone/offline mode — ignore
    }
  }

  if (document.readyState === 'complete') {
    initBridge();
  } else {
    window.addEventListener('load', initBridge);
  }
})();
