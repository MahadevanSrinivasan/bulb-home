'use strict';

/**
 * Minimal zero-dependency QR Code generator (Byte mode, Error Correction Level L, Versions 1-4).
 * Supports URLs up to 78 UTF-8 bytes — ideal for LAN URLs like http://192.168.1.42:8080.
 */

const VERSION_SPECS = [
  null,
  { size: 21, dataCodewords: 19, ecCodewords: 7, align: [] },
  { size: 25, dataCodewords: 34, ecCodewords: 10, align: [6, 18] },
  { size: 29, dataCodewords: 55, ecCodewords: 15, align: [6, 22] },
  { size: 33, dataCodewords: 80, ecCodewords: 20, align: [6, 26] },
];

// GF(256) with primitive polynomial 0x11d
const GF_EXP = new Uint8Array(512);
const GF_LOG = new Uint8Array(256);
(function initGalois() {
  let x = 1;
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x;
    GF_LOG[x] = i;
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) {
    GF_EXP[i] = GF_EXP[i - 255];
  }
})();

function gfMul(a, b) {
  if (a === 0 || b === 0) return 0;
  return GF_EXP[GF_LOG[a] + GF_LOG[b]];
}

function rsGeneratorPoly(degree) {
  let poly = [1];
  for (let i = 0; i < degree; i++) {
    const next = new Array(poly.length + 1).fill(0);
    const factor = GF_EXP[i];
    for (let j = 0; j < poly.length; j++) {
      next[j] ^= poly[j];
      next[j + 1] ^= gfMul(poly[j], factor);
    }
    poly = next;
  }
  return poly;
}

function rsEncode(data, ecCount) {
  const gen = rsGeneratorPoly(ecCount);
  const res = new Uint8Array(data.length + ecCount);
  res.set(data, 0);
  for (let i = 0; i < data.length; i++) {
    const coef = res[i];
    if (coef !== 0) {
      for (let j = 1; j < gen.length; j++) {
        res[i + j] ^= gfMul(gen[j], coef);
      }
    }
  }
  return res.slice(data.length);
}

function encodeData(text) {
  const bytes = Buffer.from(String(text || ''), 'utf8');
  let version = 0;
  for (let v = 1; v < VERSION_SPECS.length; v++) {
    // 4-bit mode + 8-bit length + payload bytes <= dataCodewords * 8
    if (bytes.length + 2 <= VERSION_SPECS[v].dataCodewords) {
      version = v;
      break;
    }
  }
  if (!version) {
    throw new Error('URL too long for compact QR encoder (max 78 bytes)');
  }

  const spec = VERSION_SPECS[version];
  const bits = [];
  const pushBits = (val, len) => {
    for (let i = len - 1; i >= 0; i--) {
      bits.push((val >>> i) & 1);
    }
  };

  pushBits(0b0100, 4); // Byte mode
  pushBits(bytes.length, 8);
  for (const b of bytes) pushBits(b, 8);

  const maxBits = spec.dataCodewords * 8;
  const term = Math.min(4, maxBits - bits.length);
  for (let i = 0; i < term; i++) bits.push(0);
  while (bits.length % 8 !== 0) bits.push(0);

  const data = new Uint8Array(spec.dataCodewords);
  let idx = 0;
  for (let i = 0; i < bits.length; i += 8) {
    let val = 0;
    for (let j = 0; j < 8; j++) val = (val << 1) | bits[i + j];
    data[idx++] = val;
  }
  const padBytes = [0xec, 0x11];
  let padIdx = 0;
  while (idx < spec.dataCodewords) {
    data[idx++] = padBytes[padIdx++ & 1];
  }

  const ec = rsEncode(data, spec.ecCodewords);
  const full = new Uint8Array(data.length + ec.length);
  full.set(data, 0);
  full.set(ec, data.length);
  return { version, spec, codewords: full };
}

function buildMatrix(text) {
  const { spec, codewords } = encodeData(text);
  const n = spec.size;
  const mod = Array.from({ length: n }, () => new Int8Array(n).fill(-1));
  const isFunc = Array.from({ length: n }, () => new Uint8Array(n));

  const setFunc = (r, c, dark) => {
    if (r < 0 || r >= n || c < 0 || c >= n) return;
    mod[r][c] = dark ? 1 : 0;
    isFunc[r][c] = 1;
  };

  const drawFinder = (r0, c0) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const r = r0 + dr;
        const c = c0 + dc;
        if (r < 0 || r >= n || c < 0 || c >= n) continue;
        const inOuter = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6;
        const border = dr === 0 || dr === 6 || dc === 0 || dc === 6;
        const inner = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
        setFunc(r, c, inOuter && (border || inner));
      }
    }
  };

  drawFinder(0, 0);
  drawFinder(0, n - 7);
  drawFinder(n - 7, 0);

  // Timing patterns
  for (let i = 8; i < n - 8; i++) {
    setFunc(6, i, i % 2 === 0);
    setFunc(i, 6, i % 2 === 0);
  }

  // Alignment pattern (Versions 2-4 have one at [align[1], align[1]])
  if (spec.align.length >= 2) {
    const ar = spec.align[1];
    const ac = spec.align[1];
    for (let dr = -2; dr <= 2; dr++) {
      for (let dc = -2; dc <= 2; dc++) {
        const dark = Math.max(Math.abs(dr), Math.abs(dc)) !== 1;
        setFunc(ar + dr, ac + dc, dark);
      }
    }
  }

  // Reserve format info strips + dark module
  for (let i = 0; i <= 8; i++) {
    if (i !== 6) {
      setFunc(8, i, false);
      setFunc(i, 8, false);
    }
  }
  for (let i = 0; i < 8; i++) {
    setFunc(8, n - 1 - i, false);
    setFunc(n - 1 - i, 8, false);
  }
  setFunc(n - 8, 8, true);

  // Place data + EC bits in zigzag columns
  const allBits = [];
  for (const byte of codewords) {
    for (let b = 7; b >= 0; b--) allBits.push((byte >>> b) & 1);
  }
  let bitIdx = 0;
  let upward = true;
  for (let col = n - 1; col >= 1; col -= 2) {
    if (col === 6) col = 5;
    for (let step = 0; step < n; step++) {
      const r = upward ? n - 1 - step : step;
      for (let dc = 0; dc < 2; dc++) {
        const c = col - dc;
        if (!isFunc[r][c]) {
          const bit = bitIdx < allBits.length ? allBits[bitIdx++] : 0;
          // Mask pattern 0: (r + c) % 2 === 0
          const masked = ((r + c) % 2 === 0) ? (bit ^ 1) : bit;
          mod[r][c] = masked;
        }
      }
    }
    upward = !upward;
  }

  // Format info for EC Level L (01) + Mask 0 (000) => 5-bit data 01000 => 15-bit BCH + mask 0x5412 = 0x77c4
  const fmt = 0x77c4;
  const fmtBit = (i) => (fmt >>> i) & 1;
  // Around top-left finder
  const tlCoords = [
    [8, 0], [8, 1], [8, 2], [8, 3], [8, 4], [8, 5], [8, 7], [8, 8],
    [7, 8], [5, 8], [4, 8], [3, 8], [2, 8], [1, 8], [0, 8],
  ];
  for (let i = 0; i < 15; i++) {
    const [r, c] = tlCoords[i];
    mod[r][c] = fmtBit(14 - i);
  }
  // Split across bottom-left & top-right
  for (let i = 0; i < 7; i++) {
    mod[n - 1 - i][8] = fmtBit(14 - i);
  }
  for (let i = 0; i < 8; i++) {
    mod[8][n - 8 + i] = fmtBit(7 - i);
  }

  return mod;
}

function renderTerminal(text) {
  const mod = buildMatrix(text);
  const n = mod.length;
  const quiet = 2;
  const total = n + quiet * 2;
  const isDark = (r, c) => {
    const mr = r - quiet;
    const mc = c - quiet;
    if (mr < 0 || mr >= n || mc < 0 || mc >= n) return false;
    return mod[mr][mc] === 1;
  };
  const lines = [];
  for (let r = 0; r < total; r += 2) {
    let line = '';
    for (let c = 0; c < total; c++) {
      const top = isDark(r, c);
      const bot = r + 1 < total ? isDark(r + 1, c) : false;
      // Inverted for dark terminals: light quiet zone = full block, dark module = space
      if (!top && !bot) line += '█';
      else if (top && !bot) line += '▄';
      else if (!top && bot) line += '▀';
      else line += ' ';
    }
    lines.push('  ' + line);
  }
  return lines.join('\n');
}

function renderSvg(text, cellSize = 8) {
  const mod = buildMatrix(text);
  const n = mod.length;
  const quiet = 3;
  const dim = (n + quiet * 2) * cellSize;
  const rects = [];
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (mod[r][c] === 1) {
        rects.push(`<rect x="${(c + quiet) * cellSize}" y="${(r + quiet) * cellSize}" width="${cellSize}" height="${cellSize}"/>`);
      }
    }
  }
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${dim} ${dim}" width="${dim}" height="${dim}" shape-rendering="crispEdges">`,
    `<rect width="100%" height="100%" fill="#ffffff"/>`,
    `<g fill="#0f172a">${rects.join('')}</g>`,
    `</svg>`,
  ].join('');
}

module.exports = { buildMatrix, renderTerminal, renderSvg };
