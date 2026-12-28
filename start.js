#!/usr/bin/env node
'use strict';

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const qr = require('./lib/qr');

const PORT = Number(process.env.PORT) || 8080;
const HOST = process.env.HOST || '0.0.0.0';
const ROOT = __dirname;
const PUBLIC_DIR = path.join(ROOT, 'public');
const APPS_DIR = path.join(ROOT, 'apps');
const DATA_DIR = path.join(ROOT, 'data');
const EXAMPLE_CONFIG_PATH = path.join(DATA_DIR, 'family-config.example.json');
const CONFIG_PATH = path.join(DATA_DIR, 'family-config.json');
const PROGRESS_PATH = path.join(DATA_DIR, 'progress.json');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
};

function ensureDataFiles() {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  if (!fs.existsSync(CONFIG_PATH) && fs.existsSync(EXAMPLE_CONFIG_PATH)) {
    fs.copyFileSync(EXAMPLE_CONFIG_PATH, CONFIG_PATH);
  }
}

function readJsonSafe(filePath, fallback) {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch {
    return fallback;
  }
}

function writeJsonAtomic(filePath, obj) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  const tmp = filePath + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(obj, null, 2) + '\n', 'utf8');
  fs.renameSync(tmp, filePath);
}

function sanitizeConfig(raw) {
  const base = raw && typeof raw === 'object' ? raw : {};
  const familyName = typeof base.familyName === 'string' && base.familyName.trim()
    ? base.familyName.trim().slice(0, 60)
    : 'Our Family Learning Hub';
  const tagline = typeof base.tagline === 'string' && base.tagline.trim()
    ? base.tagline.trim().slice(0, 140)
    : 'Calm, distraction-free practice on our home Wi-Fi.';
  const theme = ['auto', 'light', 'dark'].includes(base.theme) ? base.theme : 'auto';

  const validTiers = new Set(['easy', 'medium', 'hard', 'stretch']);
  const kids = Array.isArray(base.kids)
    ? base.kids
      .filter((k) => k && typeof k === 'object' && typeof k.name === 'string' && k.name.trim())
      .slice(0, 12)
      .map((k, idx) => {
        const words = Array.isArray(k.schoolWords)
          ? Array.from(new Set(
            k.schoolWords
              .map((w) => String(w || '').trim().toLowerCase())
              .filter((w) => /^[a-z][a-z'-]{1,29}$/.test(w))
          )).slice(0, 100)
          : [];
        return {
          id: typeof k.id === 'string' && k.id.trim() ? k.id.trim().slice(0, 40) : `kid_${idx + 1}`,
          name: k.name.trim().slice(0, 24),
          avatar: typeof k.avatar === 'string' && k.avatar.trim() ? k.avatar.trim().slice(0, 8) : (k.ageMode === 'age4_5' ? '👧' : '👦'),
          ageMode: k.ageMode === 'age4_5' ? 'age4_5' : 'age8_9',
          defaultSpellingTier: validTiers.has(k.defaultSpellingTier) ? k.defaultSpellingTier : 'easy',
          schoolWords: words,
        };
      })
    : [];

  const spellRaw = base.spellbulb && typeof base.spellbulb === 'object' ? base.spellbulb : {};
  const customWeeklyPacks = Array.isArray(spellRaw.customWeeklyPacks)
    ? spellRaw.customWeeklyPacks.filter((p) => p && typeof p === 'object' && typeof p.id === 'string' && p.id.trim()).slice(0, 20)
    : [];

  const mathRaw = base.mathbulb && typeof base.mathbulb === 'object' ? base.mathbulb : {};
  const defaultThinkingMode = ['step', 'slow', 'fast'].includes(mathRaw.defaultThinkingMode)
    ? mathRaw.defaultThinkingMode
    : 'step';
  const deckSizeNum = Number(mathRaw.deckSize);
  const deckSize = Number.isFinite(deckSizeNum) ? Math.max(5, Math.min(25, Math.round(deckSizeNum))) : 12;

  return {
    schema: 'bulb-home.family-config.v1',
    familyName,
    tagline,
    theme,
    kids,
    spellbulb: { customWeeklyPacks },
    mathbulb: { defaultThinkingMode, deckSize },
  };
}

function getLanIpAddresses() {
  const ifaces = os.networkInterfaces();
  const preferred = [];
  const other = [];
  for (const name of Object.keys(ifaces)) {
    for (const info of ifaces[name] || []) {
      if (info.family !== 'IPv4' || info.internal) continue;
      if (/^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[0-1])\.)/.test(info.address)) {
        preferred.push(info.address);
      } else {
        other.push(info.address);
      }
    }
  }
  return preferred.concat(other);
}

function getPrimaryLanUrl() {
  const ips = getLanIpAddresses();
  const ip = ips[0] || 'localhost';
  return `http://${ip}:${PORT}`;
}

function discoverApps() {
  if (!fs.existsSync(APPS_DIR)) return [];
  const entries = fs.readdirSync(APPS_DIR, { withFileTypes: true });
  const apps = [];
  for (const dirent of entries) {
    if (!dirent.isDirectory() || dirent.name.startsWith('.')) continue;
    const appDir = path.join(APPS_DIR, dirent.name);
    const indexHtml = path.join(appDir, 'index.html');
    if (!fs.existsSync(indexHtml)) continue;
    const manifest = readJsonSafe(path.join(appDir, 'app.json'), {});
    apps.push({
      id: manifest.id || dirent.name,
      name: manifest.name || dirent.name,
      icon: manifest.icon || '💡',
      tagline: manifest.tagline || 'Local Bulb learning app',
      accent: manifest.accent || '#f59e0b',
      order: typeof manifest.order === 'number' ? manifest.order : 50,
      url: `/apps/${encodeURIComponent(dirent.name)}/`,
    });
  }
  apps.sort((a, b) => a.order - b.order || a.name.localeCompare(b.name));
  return apps;
}

function sendJson(res, statusCode, data) {
  const body = JSON.stringify(data, null, 2);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(body);
}

function readRequestBody(req, maxBytes = 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > maxBytes) {
        reject(new Error('PAYLOAD_TOO_LARGE'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function serveStaticFile(req, res, baseDir, relPath) {
  const normalized = path.posix.normalize(relPath).replace(/^\/+/, '');
  const segments = normalized.split('/');
  if (!normalized || segments.some((s) => s === '..' || s.startsWith('.'))) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not Found');
    return;
  }
  const fullPath = path.resolve(baseDir, normalized);
  if (!fullPath.startsWith(baseDir + path.sep) && fullPath !== baseDir) {
    res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Forbidden');
    return;
  }

  fs.stat(fullPath, (err, stats) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not Found');
      return;
    }
    if (stats.isDirectory()) {
      return serveStaticFile(req, res, baseDir, path.posix.join(normalized, 'index.html'));
    }
    const ext = path.extname(fullPath).toLowerCase();
    res.writeHead(200, {
      'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
      'Content-Length': stats.size,
      'Cache-Control': ext === '.html' || ext === '.json' ? 'no-cache' : 'public, max-age=300',
      'X-Content-Type-Options': 'nosniff',
    });
    if (req.method === 'HEAD') {
      res.end();
      return;
    }
    const stream = fs.createReadStream(fullPath);
    stream.on('error', () => {
      if (!res.headersSent) res.writeHead(500);
      res.end('Internal Server Error');
    });
    stream.pipe(res);
  });
}

ensureDataFiles();

const server = http.createServer(async (req, res) => {
  let pathname;
  try {
    pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  } catch {
    res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Bad Request');
    return;
  }

  // ---- Local Family Hub APIs ----
  if (pathname === '/api/config') {
    if (req.method === 'GET') {
      const cfg = sanitizeConfig(readJsonSafe(CONFIG_PATH, readJsonSafe(EXAMPLE_CONFIG_PATH, {})));
      return sendJson(res, 200, cfg);
    }
    if (req.method === 'POST') {
      try {
        const body = await readRequestBody(req);
        const parsed = JSON.parse(body || '{}');
        const clean = sanitizeConfig(parsed);
        writeJsonAtomic(CONFIG_PATH, clean);
        return sendJson(res, 200, { ok: true, config: clean });
      } catch (err) {
        return sendJson(res, 400, { ok: false, error: err.message === 'PAYLOAD_TOO_LARGE' ? 'Payload too large' : 'Invalid JSON config' });
      }
    }
    res.writeHead(405);
    return res.end('Method Not Allowed');
  }

  if (pathname === '/api/apps' && req.method === 'GET') {
    return sendJson(res, 200, { apps: discoverApps() });
  }

  if (pathname === '/api/info' && req.method === 'GET') {
    const lanIps = getLanIpAddresses();
    const lanUrl = getPrimaryLanUrl();
    return sendJson(res, 200, {
      port: PORT,
      hostname: os.hostname(),
      lanIps,
      lanUrl,
      localUrl: `http://localhost:${PORT}`,
      qrSvgUrl: '/api/qr.svg',
      configPath: 'data/family-config.json',
    });
  }

  if (pathname === '/api/qr.svg' && req.method === 'GET') {
    try {
      const urlObj = new URL(req.url, 'http://localhost');
      const target = urlObj.searchParams.get('text') || getPrimaryLanUrl();
      const svg = qr.renderSvg(target, 8);
      res.writeHead(200, {
        'Content-Type': 'image/svg+xml; charset=utf-8',
        'Cache-Control': 'no-store',
      });
      return res.end(svg);
    } catch {
      res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Could not generate QR code');
    }
  }

  if (pathname === '/api/kids/progress') {
    if (req.method === 'GET') {
      const progress = readJsonSafe(PROGRESS_PATH, {});
      return sendJson(res, 200, { ok: true, progress });
    }
    if (req.method === 'POST') {
      try {
        const body = await readRequestBody(req);
        const incoming = JSON.parse(body || '{}');
        const current = readJsonSafe(PROGRESS_PATH, {});
        if (incoming && typeof incoming === 'object') {
          Object.keys(incoming).forEach((appKey) => {
            if (incoming[appKey] && typeof incoming[appKey] === 'object') {
              current[appKey] = Object.assign({}, current[appKey] || {}, incoming[appKey], {
                updatedAt: new Date().toISOString(),
              });
            }
          });
          writeJsonAtomic(PROGRESS_PATH, current);
        }
        return sendJson(res, 200, { ok: true, progress: current });
      } catch {
        return sendJson(res, 400, { ok: false, error: 'Invalid progress JSON' });
      }
    }
    res.writeHead(405);
    return res.end('Method Not Allowed');
  }

  // ---- Apps routing (/apps/<name>/...) ----
  if (pathname === '/apps' || pathname === '/apps/') {
    res.writeHead(302, { Location: '/' });
    return res.end();
  }
  if (pathname.startsWith('/apps/')) {
    const subPath = pathname.slice('/apps/'.length);
    const parts = subPath.split('/');
    // Ensure trailing slash for /apps/spellbulb -> /apps/spellbulb/ so relative assets resolve!
    if (parts.length === 1 && parts[0] && !parts[0].includes('.')) {
      res.writeHead(302, { Location: `/apps/${encodeURIComponent(parts[0])}/` });
      return res.end();
    }
    return serveStaticFile(req, res, APPS_DIR, subPath);
  }

  // ---- Hub static files (public/) ----
  const targetRel = pathname === '/' ? 'index.html' : pathname.slice(1);
  return serveStaticFile(req, res, PUBLIC_DIR, targetRel);
});

server.listen(PORT, HOST, () => {
  const lanUrl = getPrimaryLanUrl();
  const apps = discoverApps();
  console.log('');
  console.log('  💡 Bulb Home — Family Learning Hub is running!');
  console.log('  ────────────────────────────────────────────────────────');
  console.log(`  This computer:   http://localhost:${PORT}`);
  console.log(`  Home Wi-Fi URL:  ${lanUrl}`);
  console.log(`  Family Setup:    ${lanUrl}/setup.html`);
  console.log(`  Loaded apps:     ${apps.map((a) => `${a.icon} ${a.name}`).join(' · ') || '(none)'}`);
  console.log('');
  console.log('  Scan on any iPad, phone, or tablet on the same Wi-Fi:');
  console.log('');
  try {
    console.log(qr.renderTerminal(lanUrl));
  } catch {
    console.log(`  (Open ${lanUrl} in your browser)`);
  }
  console.log('');
  console.log('  Press Ctrl+C to stop.');
  console.log('');
});
