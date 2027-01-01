'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');
const vm = require('node:vm');
const qr = require('../lib/qr');

const REPO_ROOT = path.resolve(__dirname, '..');

function copyDirRecursive(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === '.git' || entry.name === 'node_modules') continue;
    const srcPath = path.join(src, entry.name);
    const dstPath = path.join(dst, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(srcPath, dstPath);
    } else if (
      entry.name !== 'family-config.json' &&
      entry.name !== 'progress.json'
    ) {
      fs.copyFileSync(srcPath, dstPath);
    }
  }
}

async function waitForServer(baseUrl, timeoutMs = 8000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`${baseUrl}/api/info`);
      if (res.ok) return;
    } catch {}
    await new Promise((r) => setTimeout(r, 120));
  }
  throw new Error(`Server at ${baseUrl} did not become ready within ${timeoutMs}ms`);
}

test('QR code generator produces valid finder patterns and SVG', () => {
  const sampleUrl = 'http://192.168.1.42:8080';
  const matrix = qr.buildMatrix(sampleUrl);
  const n = matrix.length;
  assert.ok(n >= 21 && n <= 33, `Unexpected QR size ${n}`);

  // Verify 7x7 finder corners are dark on outer border and center 3x3
  const checkFinder = (r0, c0) => {
    assert.equal(matrix[r0][c0], 1);
    assert.equal(matrix[r0 + 6][c0 + 6], 1);
    assert.equal(matrix[r0 + 3][c0 + 3], 1);
    assert.equal(matrix[r0 + 1][c0 + 1], 0);
  };
  checkFinder(0, 0);
  checkFinder(0, n - 7);
  checkFinder(n - 7, 0);

  const svg = qr.renderSvg(sampleUrl, 8);
  assert.ok(svg.startsWith('<svg '), 'Expected SVG root element');
  assert.ok(svg.includes('<rect '), 'Expected QR module rects');

  const term = qr.renderTerminal(sampleUrl);
  assert.ok(term.includes('█'), 'Expected terminal block characters');
});

test('Clean first-run server setup, APIs, customization, privacy, and drop-in app discovery', async (t) => {
  const sandbox = fs.mkdtempSync(path.join(os.tmpdir(), 'bulb-home-test-'));
  copyDirRecursive(REPO_ROOT, sandbox);

  // Confirm clean state before starting
  assert.equal(fs.existsSync(path.join(sandbox, 'data', 'family-config.json')), false);

  const port = 18000 + Math.floor(Math.random() * 10000);
  const baseUrl = `http://127.0.0.1:${port}`;
  let stdout = '';
  let stderr = '';

  const proc = spawn(process.execPath, ['start.js'], {
    cwd: sandbox,
    env: { ...process.env, PORT: String(port), HOST: '127.0.0.1' },
  });
  proc.stdout.on('data', (d) => { stdout += d.toString(); });
  proc.stderr.on('data', (d) => { stderr += d.toString(); });

  t.after(() => {
    proc.kill();
    try {
      fs.rmSync(sandbox, { recursive: true, force: true });
    } catch {}
  });

  await waitForServer(baseUrl);

  // 1. First-run auto-created family-config.json & printed Wi-Fi banner
  assert.equal(fs.existsSync(path.join(sandbox, 'data', 'family-config.json')), true);
  assert.ok(stdout.includes('Home Wi-Fi URL:'), `Missing Wi-Fi URL in banner:\n${stdout}\n${stderr}`);

  // 2. Hub & Setup pages serve 200 HTML
  const hubRes = await fetch(`${baseUrl}/`);
  assert.equal(hubRes.status, 200);
  const hubHtml = await hubRes.text();
  assert.ok(hubHtml.includes('Bulb Home'));

  const setupRes = await fetch(`${baseUrl}/setup.html`);
  assert.equal(setupRes.status, 200);
  const setupHtml = await setupRes.text();
  assert.ok(setupHtml.includes('Family Setup'));

  // 3. Apps discovery returns SpellBulb, MathBulb & ChessBulb
  const appsRes = await fetch(`${baseUrl}/api/apps`);
  const appsJson = await appsRes.json();
  assert.deepEqual(appsJson.apps.map((a) => a.id), ['spellbulb', 'mathbulb', 'chessbulb']);

  // 4. QR SVG endpoint
  const qrRes = await fetch(`${baseUrl}/api/qr.svg`);
  assert.equal(qrRes.status, 200);
  assert.ok((qrRes.headers.get('content-type') || '').includes('image/svg+xml'));
  const qrSvg = await qrRes.text();
  assert.ok(qrSvg.startsWith('<svg '));

  // 5. Config GET & POST persistence
  const cfgRes = await fetch(`${baseUrl}/api/config`);
  const cfg = await cfgRes.json();
  assert.equal(cfg.schema, 'bulb-home.family-config.v1');

  const updated = {
    ...cfg,
    familyName: 'The Demo Family Hub',
    kids: [
      {
        id: 'kid_1',
        name: 'Maya',
        avatar: '🌟',
        ageMode: 'age8_9',
        defaultSpellingTier: 'medium',
        schoolWords: ['volcano', 'glacier', 'autumn'],
      },
    ],
    mathbulb: { defaultThinkingMode: 'slow', deckSize: 10 },
  };
  const saveRes = await fetch(`${baseUrl}/api/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updated),
  });
  const saveJson = await saveRes.json();
  assert.equal(saveRes.status, 200);
  assert.equal(saveJson.ok, true);
  assert.equal(saveJson.config.familyName, 'The Demo Family Hub');
  assert.deepEqual(saveJson.config.kids[0].schoolWords, ['volcano', 'glacier', 'autumn']);

  // Verify persisted on disk
  const diskCfg = JSON.parse(fs.readFileSync(path.join(sandbox, 'data', 'family-config.json'), 'utf8'));
  assert.equal(diskCfg.familyName, 'The Demo Family Hub');
  assert.equal(diskCfg.mathbulb.deckSize, 10);

  // 6. Progress sync API
  const progPost = await fetch(`${baseUrl}/api/kids/progress`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mathclub: { stars: 15, streak: 3 } }),
  });
  const progPostJson = await progPost.json();
  assert.equal(progPostJson.ok, true);
  assert.equal(progPostJson.progress.mathclub.stars, 15);

  const progGet = await (await fetch(`${baseUrl}/api/kids/progress`)).json();
  assert.equal(progGet.progress.mathclub.streak, 3);

  const chessPayload = {
    chessbulb: {
      active_profile_id: 'player-1',
      profiles: {
        'player-1': {
          id: 'player-1',
          name: 'Player 1',
          cycle: 2,
          shuffle_seed: 2,
          attempts: [{ puzzle_id: 1, correct: true, elapsed_ms: 1200 }],
          voice_telemetry: [
            {
              timestamp_utc: '2026-12-30T00:00:00.000Z',
              puzzle_id: 1,
              expected_move: 'Qe4',
              transcript: 'queen before',
              parsed_move: 'Qb4',
              outcome: 'matched_wrong',
            },
          ],
          settings: {
            puzzle_pack: 'custom',
            puzzle_start: 1,
            puzzle_end: 1,
            keep_screen_awake: true,
            shuffle_mode: 'always',
          },
          custom_puzzles: [
            {
              id: 'custom-1',
              pack: 'custom',
              name: 'Custom Drill #1 · Queen Safety',
              fen: '4k3/8/8/8/8/3Q4/8/4K3 w - - 0 1',
              last_move: { from: 'f7', to: 'e8' },
              orientation: 'white',
              side_to_move: 'w',
              solution_san: ['Qe4'],
              solution_steps: [{ san: 'Qe4', from: 'd3', to: 'e4', side: 'w', uci: 'd3e4' }],
              alt_solutions: [{ san: 'Qe3', from: 'd3', to: 'e3' }],
              hint: 'Centralize the Queen safely',
              themes: ['middlegame', 'oneMove'],
            },
          ],
        },
      },
    },
  };
  const chessPost = await fetch(`${baseUrl}/api/kids/progress`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(chessPayload),
  });
  assert.equal(chessPost.status, 200);
  const chessPostJson = await chessPost.json();
  assert.equal(chessPostJson.ok, true);
  assert.equal(chessPostJson.progress.chessbulb.active_profile_id, 'player-1');
  assert.equal(chessPostJson.progress.chessbulb.profiles['player-1'].cycle, 2);
  assert.equal(chessPostJson.progress.chessbulb.profiles['player-1'].custom_puzzles.length, 1);

  const chessGet = await (await fetch(`${baseUrl}/api/kids/progress`)).json();
  assert.equal(chessGet.ok, true);
  assert.equal(chessGet.progress.chessbulb.active_profile_id, 'player-1');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].attempts.length, 1);
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].voice_telemetry.length, 1);
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].voice_telemetry[0].outcome, 'matched_wrong');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].settings.puzzle_pack, 'custom');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].settings.keep_screen_awake, true);
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].settings.shuffle_mode, 'always');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].shuffle_seed, 2);
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].custom_puzzles[0].id, 'custom-1');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].custom_puzzles[0].pack, 'custom');
  assert.equal(chessGet.progress.chessbulb.profiles['player-1'].custom_puzzles[0].alt_solutions[0].san, 'Qe3');
  assert.equal(chessGet.progress.mathclub.streak, 3);

  // 7. Bundled apps redirect, load hub-bridge.js, and have zero external analytics
  const redirRes = await fetch(`${baseUrl}/apps/spellbulb`, { redirect: 'manual' });
  assert.equal(redirRes.status, 302);
  assert.equal(redirRes.headers.get('location'), '/apps/spellbulb/');

  const spellHtml = await (await fetch(`${baseUrl}/apps/spellbulb/`)).text();
  assert.ok(spellHtml.includes('/hub-bridge.js'));
  assert.equal(spellHtml.includes('googletagmanager'), false, 'Self-hosted SpellBulb must not include external analytics');

  const mathHtml = await (await fetch(`${baseUrl}/apps/mathbulb/`)).text();
  assert.ok(mathHtml.includes('/hub-bridge.js'));

  // ChessBulb static assets & markdown checklist serve HTTP 200
  const chessHtmlRes = await fetch(`${baseUrl}/apps/chessbulb/index.html`);
  assert.equal(chessHtmlRes.status, 200);
  const chessHtml = await chessHtmlRes.text();
  assert.ok(chessHtml.includes('Chess<span class="brand-accent">Bulb</span>'));
  assert.ok(chessHtml.includes('href="/"'));
  assert.ok(chessHtml.includes('recordVoiceTelemetry'));
  assert.ok(chessHtml.includes('acquireWakeLock'));
  assert.ok(chessHtml.includes('setting-keep-screen-awake'));
  assert.ok(chessHtml.includes('setting-wait-for-next'));
  assert.ok(chessHtml.includes('id="setting-shuffle-mode"'));
  assert.ok(chessHtml.includes('id="reshuffle-btn"'));
  assert.ok(chessHtml.includes('shuffleArraySeeded'));
  assert.ok(chessHtml.includes('wait_for_next_on_study_packs'));
  assert.ok(chessHtml.includes('id="explain-box"'));
  assert.ok(chessHtml.includes('completePuzzle'));
  assert.ok(chessHtml.includes('Voice Misrecognitions'));

  const chessPuzzlesRes = await fetch(`${baseUrl}/apps/chessbulb/puzzles.json`);
  assert.equal(chessPuzzlesRes.status, 200);
  const chessPuzzles = await chessPuzzlesRes.json();
  assert.equal(chessPuzzles.puzzles.length, 428);

  const chessChecklistRes = await fetch(`${baseUrl}/apps/chessbulb/checklist.md`);
  assert.equal(chessChecklistRes.status, 200);
  assert.ok((chessChecklistRes.headers.get('content-type') || '').includes('text/markdown'));
  const chessChecklist = await chessChecklistRes.text();
  assert.ok(chessChecklist.includes('Starter Openings'));

  // 8. Path traversal protection
  const travRes = await fetch(`${baseUrl}/apps/spellbulb/../../package.json`);
  assert.ok(travRes.status === 404 || travRes.status === 403);

  // 9. Drop-in app auto-discovery
  const dropInDir = path.join(sandbox, 'apps', 'musicbulb');
  fs.mkdirSync(dropInDir, { recursive: true });
  fs.writeFileSync(path.join(dropInDir, 'index.html'), '<!doctype html><h1>MusicBulb</h1>');
  fs.writeFileSync(
    path.join(dropInDir, 'app.json'),
    JSON.stringify({ id: 'musicbulb', name: 'MusicBulb', icon: '🎵', order: 4 })
  );
  const appsAfter = await (await fetch(`${baseUrl}/api/apps`)).json();
  assert.deepEqual(appsAfter.apps.map((a) => a.id), ['spellbulb', 'mathbulb', 'chessbulb', 'musicbulb']);
});

test('ChessBulb inline script compiles and Missed queue removes solved retries cleanly', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'apps', 'chessbulb', 'index.html'), 'utf8').replace(/\r\n/g, '\n');
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>\s*<\/body>/);
  assert.ok(scriptMatch, 'Expected main inline <script> in apps/chessbulb/index.html');
  const src = scriptMatch[1];

  // Validate full inline script syntax
  new vm.Script(src, { filename: 'apps/chessbulb/index.html' });

  const extractFn = (name) => {
    const match = src.match(new RegExp(`function ${name}\\([\\s\\S]*?\\n      \\}`));
    assert.ok(match, `Could not extract ${name}`);
    return match[0];
  };

  const tabs = {
    all: { textContent: '' },
    remaining: { textContent: '' },
    missed: { textContent: '' },
  };
  const feedbackCalls = [];
  const ctx = {
    state: {
      activeProfileId: 'player-1',
      settings: { puzzle_pack: 'foundations', puzzle_start: 1, puzzle_end: 4, shuffle_mode: 'off' },
      sessions: { cycle: 1, shuffle_seed: 0, attempts: [] },
      filter: 'missed',
      filteredIndices: [],
      queuePos: 0,
      queueAlreadyAdvanced: false,
      puzzles: [1, 2, 3, 4].map((id) => ({
        id,
        pack: 'foundations',
        pack_index: id,
        name: `P${id}`,
        fen: '4k3/8/8/8/8/8/8/4K3 w - - 0 1',
        side_to_move: 'w',
        solution_steps: [{ from: 'e1', to: 'e2', san: 'Ke2' }],
        solution_san: ['Ke2'],
      })),
      customPuzzles: [],
      packs: [{ id: 'foundations', count: 4, label: 'Foundations' }],
    },
    el: {
      statCycle: { textContent: '' },
      statProgress: { textContent: '' },
      progressBar: { style: { width: '' } },
      statAccuracy: { textContent: '' },
      statAvgTime: { textContent: '' },
      packPosPill: { textContent: '' },
      queuePos: { textContent: '' },
      turnPill: { textContent: '', className: '' },
      moveInput: { value: '' },
      promoBar: { classList: { remove() {} } },
    },
    document: {
      querySelectorAll(sel) {
        if (sel.includes('"all"')) return [tabs.all];
        if (sel.includes('"remaining"')) return [tabs.remaining];
        if (sel.includes('"missed"')) return [tabs.missed];
        return [];
      },
    },
    clearTimers() {},
    parseFen: () => ({}),
    hideExplainBox() {},
    setNextButtonWaiting() {},
    setFeedback: (kind, msg) => feedbackCalls.push({ kind, msg }),
    updatePauseUi() {},
    updateTimerDisplay() {},
    renderBoard() {},
    focusMoveInputDesktopOnly() {},
    toggleVoiceMode() {},
    PACK_SHORT_LABELS: { foundations: 'Foundations' },
    PACK_FALLBACK_LABELS: { foundations: 'Foundations' },
    PACK_FALLBACK_COUNTS: { foundations: 4 },
  };

  vm.createContext(ctx);
  vm.runInContext(
    [
      extractFn('getActivePackId'),
      extractFn('getPackShortName'),
      extractFn('getPackMaxCount'),
      extractFn('getActivePackEntries'),
      extractFn('getPuzzleRange'),
      extractFn('shouldShuffleQueue'),
      extractFn('getCurrentPuzzle'),
      extractFn('getCycleAttemptsMap'),
      extractFn('rebuildFilterQueue'),
      extractFn('updateDashboard'),
      extractFn('loadPuzzleAtQueuePos'),
      extractFn('nextPuzzle'),
    ].join('\n\n'),
    ctx
  );

  // Case 1: P4 solved cleanly on first visit -> NOT in missedSet.
  // Case 2: P1 missed then immediately solved on 2nd try of same visit -> STAYS in missedSet.
  // Case 4 (setup): P2 & P3 missed and skipped without solving -> in missedSet.
  ctx.state.sessions.attempts = [
    { cycle: 1, pack: 'foundations', puzzle_id: 1, correct: false, elapsed_ms: 1000 },
    { cycle: 1, pack: 'foundations', puzzle_id: 1, correct: true, elapsed_ms: 800 },
    { cycle: 1, pack: 'foundations', puzzle_id: 2, correct: false, elapsed_ms: 1000 },
    { cycle: 1, pack: 'foundations', puzzle_id: 3, correct: false, elapsed_ms: 1000 },
    { cycle: 1, pack: 'foundations', puzzle_id: 4, correct: true, elapsed_ms: 1000 },
  ];
  let map = ctx.getCycleAttemptsMap();
  assert.equal(map.solvedSet.has(4), true);
  assert.equal(map.missedSet.has(4), false);
  assert.equal(map.solvedSet.has(1), true);
  assert.equal(map.missedSet.has(1), true);

  ctx.rebuildFilterQueue();
  ctx.updateDashboard();
  ctx.loadPuzzleAtQueuePos(0);
  assert.equal(tabs.missed.textContent, 'Missed (3)');
  assert.equal(ctx.el.statAccuracy.textContent, '25%');
  assert.equal(ctx.getCurrentPuzzle().id, 1);

  // Case 3: Later retry on P1 solved cleanly on 1st try -> removed from Missed (2), Next lands on 2
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 1, correct: true, elapsed_ms: 700 });
  ctx.rebuildFilterQueue(1);
  ctx.updateDashboard();
  assert.equal(tabs.missed.textContent, 'Missed (2)');
  assert.equal(ctx.el.statAccuracy.textContent, '25%');
  ctx.nextPuzzle();
  assert.equal(ctx.getCurrentPuzzle().id, 2);

  // Case 5: Retry on P2 misses again then solves on 2nd try of same visit -> stays in Missed (2)
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: false, elapsed_ms: 900 });
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: true, elapsed_ms: 700 });
  ctx.rebuildFilterQueue(2);
  ctx.updateDashboard();
  assert.equal(ctx.getCycleAttemptsMap().missedSet.has(2), true);
  assert.equal(tabs.missed.textContent, 'Missed (2)');

  // Case 4: Skip to P3 (missed earlier then skipped) and solve cleanly on 1st try -> removed from Missed (1), wraps to 2
  ctx.nextPuzzle();
  assert.equal(ctx.getCurrentPuzzle().id, 3);
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 3, correct: true, elapsed_ms: 600 });
  ctx.rebuildFilterQueue(3);
  ctx.updateDashboard();
  assert.equal(tabs.missed.textContent, 'Missed (1)');
  ctx.nextPuzzle();
  assert.equal(ctx.getCurrentPuzzle().id, 2);

  // Solve final missed puzzle 2 cleanly -> Missed (0), Next shows filter complete state
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: true, elapsed_ms: 500 });
  ctx.rebuildFilterQueue(2);
  ctx.updateDashboard();
  assert.equal(tabs.missed.textContent, 'Missed (0)');
  ctx.nextPuzzle();
  assert.equal(ctx.getCurrentPuzzle(), null);
  assert.equal(feedbackCalls.at(-1).msg, 'Filter complete! Open Stats to switch or start next cycle.');

  // Immediate retry on the very last 1 puzzle in Missed: miss+solve stays Missed (1), immediate clean solve clears to Missed (0)
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: false, elapsed_ms: 900 });
  ctx.rebuildFilterQueue();
  assert.equal(tabs.missed.textContent, 'Missed (1)');
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: true, elapsed_ms: 700 });
  ctx.rebuildFilterQueue(2);
  assert.equal(tabs.missed.textContent, 'Missed (1)');
  ctx.state.sessions.attempts.push({ cycle: 1, pack: 'foundations', puzzle_id: 2, correct: true, elapsed_ms: 450 });
  ctx.rebuildFilterQueue(2);
  assert.equal(tabs.missed.textContent, 'Missed (0)');
});

test('ChessBulb accepts any legal immediate checkmate on final puzzle step', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'apps', 'chessbulb', 'index.html'), 'utf8').replace(/\r\n/g, '\n');
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>\s*<\/body>/);
  assert.ok(scriptMatch, 'Expected main inline <script> in apps/chessbulb/index.html');
  const src = scriptMatch[1];

  const extractFn = (name) => {
    const match = src.match(new RegExp(`function ${name}\\([\\s\\S]*?\\n      \\}`));
    assert.ok(match, `Could not extract ${name}`);
    return match[0];
  };

  const fen = '2RQ4/p4ppk/4p2p/7P/6P1/4qPK1/1r6/8 w - - 0 1';
  const feedbackCalls = [];
  const postAttemptCalls = [];
  const puzzle = {
    id: 999,
    pack: 'foundations',
    name: 'Dual Mate Regression',
    fen,
    side_to_move: 'w',
    solution_san: ['Qg8#'],
    solution_steps: [{ san: 'Qg8#', from: 'd8', to: 'g8', side: 'w', uci: 'd8g8' }],
  };

  const ctx = {
    FILES: 'abcdefgh',
    RANKS: '12345678',
    PIECE_NAMES: { K: 'King', Q: 'Queen', R: 'Rook', B: 'Bishop', N: 'Knight', P: 'Pawn' },
    state: {
      puzzleSolved: false,
      paused: false,
      replyTimer: null,
      stepIndex: 0,
      boardState: null,
      selectedSquare: null,
      wrongSquare: null,
      hintSquare: null,
      lastMove: null,
      arrows: [],
      puzzleFailedThisRun: false,
      puzzleRevealedThisRun: false,
      elapsedBeforePauseMs: 0,
      autoAdvanceTimer: null,
      settings: { wait_for_next_on_study_packs: false, auto_advance_ms: 0 },
    },
    getCurrentPuzzle: () => puzzle,
    getElapsedMs: () => 500,
    playChime() {},
    renderBoard() {},
    updatePauseUi() {},
    updateTimerDisplay() {},
    setFeedback: (kind, msg) => feedbackCalls.push({ kind, msg }),
    postAttempt: (_p, userMove, expectedMove, correct) => {
      postAttemptCalls.push({ userMove, expectedMove, correct });
    },
    showExplainBox() {},
    setNextButtonWaiting() {},
    retryPuzzle() {},
    setTimeout,
  };

  vm.createContext(ctx);
  vm.runInContext(
    [
      extractFn('parseFen'),
      extractFn('sqToCoords'),
      extractFn('coordsToSq'),
      extractFn('pieceSide'),
      extractFn('cloneState'),
      extractFn('applyMoveOnState'),
      extractFn('isSquareAttacked'),
      extractFn('generateLegalMoves'),
      extractFn('isInCheck'),
      extractFn('isImmediateCheckmate'),
      extractFn('formatMoveSan'),
      extractFn('parseUserMoveText'),
      extractFn('matchesSolutionStep'),
      extractFn('completePuzzle'),
      extractFn('executeValidatedMove'),
      extractFn('submitTextMove'),
    ].join('\n\n'),
    ctx
  );

  const resetPosition = (stepIndex = 0) => {
    ctx.state.boardState = ctx.parseFen(fen);
    ctx.state.stepIndex = stepIndex;
    ctx.state.puzzleSolved = false;
    ctx.state.puzzleFailedThisRun = false;
    ctx.state.puzzleRevealedThisRun = false;
    feedbackCalls.length = 0;
    postAttemptCalls.length = 0;
  };

  const board = ctx.parseFen(fen);
  assert.equal(ctx.isImmediateCheckmate(board, { from: 'd8', to: 'g8' }), true);
  assert.equal(ctx.isImmediateCheckmate(board, { from: 'd8', to: 'h8' }), true);
  assert.equal(ctx.isImmediateCheckmate(board, { from: 'd8', to: 'd7' }), false);
  assert.equal(ctx.isImmediateCheckmate(board, { from: 'd8', to: 'e7' }), false);
  assert.equal(ctx.isImmediateCheckmate(board, { from: 'd8', to: 'd3' }), false); // Qd3+ is check, not checkmate

  // 1. Canonical Qg8# (d8g8) is accepted
  resetPosition(0);
  const qg8Res = ctx.executeValidatedMove({ from: 'd8', to: 'g8', piece: 'Q' }, 'd8g8');
  assert.equal(qg8Res.outcome, 'matched_correct');
  assert.equal(qg8Res.label, 'Qg8#');
  assert.equal(ctx.state.puzzleSolved, true);
  assert.ok(feedbackCalls.at(-1).msg.startsWith('Correct! Qg8#'));

  // 2. Alternate immediate checkmate Qh8# (d8h8) via board click is accepted with actual SAN Qh8#
  resetPosition(0);
  const qh8ClickRes = ctx.executeValidatedMove({ from: 'd8', to: 'h8', piece: 'Q' }, 'd8h8');
  assert.equal(qh8ClickRes.outcome, 'matched_correct');
  assert.equal(qh8ClickRes.label, 'Qh8#');
  assert.equal(ctx.state.puzzleSolved, true);
  assert.ok(feedbackCalls.at(-1).msg.startsWith('Correct! Qh8#'));
  assert.equal(postAttemptCalls.at(-1).userMove, 'Qh8#');
  assert.equal(postAttemptCalls.at(-1).correct, true);

  // 3. Alternate immediate checkmate Qh8# via text/voice SAN is accepted with actual SAN Qh8#
  resetPosition(0);
  const qh8TextRes = ctx.submitTextMove('Qh8');
  assert.equal(qh8TextRes.outcome, 'matched_correct');
  assert.equal(qh8TextRes.label, 'Qh8#');
  assert.ok(feedbackCalls.at(-1).msg.startsWith('Correct! Qh8#'));

  // 4. Non-mate moves (Qd7, Qe7) and non-mate check (Qd3+) are rejected
  for (const badMove of ['Qd7', 'Qe7', 'Qd3']) {
    resetPosition(0);
    const badRes = ctx.submitTextMove(badMove);
    assert.equal(badRes.outcome, 'matched_wrong', `Expected ${badMove} to be rejected`);
    assert.equal(ctx.state.puzzleSolved, false);
    assert.equal(postAttemptCalls.at(-1).correct, false);
  }

  // 5. Final step of a multi-step checkmate puzzle also accepts alternate immediate checkmate
  puzzle.solution_san = ['d8=Q+', 'Kh7', 'Qg8#'];
  puzzle.solution_steps = [
    { san: 'd8=Q+', from: 'd7', to: 'd8', side: 'w', uci: 'd7d8q' },
    { san: 'Kh7', from: 'g8', to: 'h7', side: 'b', uci: 'g8h7' },
    { san: 'Qg8#', from: 'd8', to: 'g8', side: 'w', uci: 'd8g8' },
  ];
  resetPosition(2);
  const multiFinalRes = ctx.executeValidatedMove({ from: 'd8', to: 'h8', piece: 'Q' }, 'd8h8');
  assert.equal(multiFinalRes.outcome, 'matched_correct');
  assert.equal(multiFinalRes.label, 'Qh8#');
  assert.ok(feedbackCalls.at(-1).msg.startsWith('Correct! Qh8#'));
});
