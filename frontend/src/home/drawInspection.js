const CRACK = [
  [0.58, 0.18],
  [0.61, 0.28],
  [0.57, 0.39],
  [0.63, 0.5],
  [0.59, 0.62],
  [0.66, 0.74],
  [0.62, 0.86],
];

const textureCache = new Map();

function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function hash(n) {
  const x = Math.sin(n * 127.1) * 43758.5453;
  return x - Math.floor(x);
}

function noise(x, y) {
  const xi = Math.floor(x);
  const yi = Math.floor(y);
  const xf = x - xi;
  const yf = y - yi;
  const u = xf * xf * (3 - 2 * xf);
  const v = yf * yf * (3 - 2 * yf);
  const a = hash(xi * 19 + yi * 47);
  const b = hash((xi + 1) * 19 + yi * 47);
  const c = hash(xi * 19 + (yi + 1) * 47);
  const d = hash((xi + 1) * 19 + (yi + 1) * 47);
  return lerp(lerp(a, b, u), lerp(c, d, u), v);
}

function fbm(x, y) {
  return noise(x, y) * 0.55 + noise(x * 2.1, y * 2.1) * 0.28 + noise(x * 4.3, y * 4.3) * 0.17;
}

function crackPoint(t) {
  const scaled = t * (CRACK.length - 1);
  const i = Math.min(CRACK.length - 2, Math.floor(scaled));
  const f = scaled - i;
  return [lerp(CRACK[i][0], CRACK[i + 1][0], f), lerp(CRACK[i][1], CRACK[i + 1][1], f)];
}

function drawCrack(ctx, w, h, amount, color, width) {
  if (amount <= 0) return;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  const steps = 48;
  const last = Math.max(1, Math.floor(steps * amount));
  for (let i = 0; i <= last; i += 1) {
    const [x, y] = crackPoint(i / steps);
    const px = x * w;
    const py = y * h;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();
  ctx.restore();
}

function makeTexture(w, h, photo) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(w, h);
  const data = img.data;
  const step = w > 1400 ? 2 : 1;
  for (let y = 0; y < h; y += step) {
    for (let x = 0; x < w; x += step) {
      const n = fbm(x / 42, y / 42);
      const g = fbm(x / 11, y / 11);
      let r;
      let gv;
      let b;
      if (photo) {
        const base = 92 + n * 58 + g * 18;
        r = base + 8;
        gv = base + 2;
        b = base - 6;
      } else {
        const paper = 214 + n * 18;
        r = paper + 6;
        gv = paper;
        b = paper - 12;
      }
      for (let oy = 0; oy < step && y + oy < h; oy += 1) {
        for (let ox = 0; ox < step && x + ox < w; ox += 1) {
          const i = ((y + oy) * w + (x + ox)) * 4;
          data[i] = r;
          data[i + 1] = gv;
          data[i + 2] = b;
          data[i + 3] = 255;
        }
      }
    }
  }
  ctx.putImageData(img, 0, 0);
  return canvas;
}

function textures(w, h) {
  const key = `${w}x${h}`;
  if (!textureCache.has(key)) {
    textureCache.set(key, {
      sketch: makeTexture(w, h, false),
      photo: makeTexture(w, h, true),
    });
  }
  return textureCache.get(key);
}

function drawTiles(ctx, w, h, alpha) {
  if (alpha <= 0) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = "rgba(242,238,232,.28)";
  ctx.lineWidth = 1;
  const cols = 6;
  const rows = 4;
  for (let c = 1; c < cols; c += 1) {
    const x = (c / cols) * w;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }
  for (let r = 1; r < rows; r += 1) {
    const y = (r / rows) * h;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }
  ctx.restore();
}

function drawHeat(ctx, w, h, amount) {
  if (amount <= 0) return;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  const steps = 28;
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    if (t > amount) break;
    const [x, y] = crackPoint(t);
    const g = ctx.createRadialGradient(x * w, y * h, 4, x * w, y * h, w * 0.12);
    g.addColorStop(0, `rgba(255, 92, 42, ${0.34 * amount})`);
    g.addColorStop(0.45, `rgba(232, 168, 48, ${0.16 * amount})`);
    g.addColorStop(1, "rgba(232, 168, 48, 0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x * w, y * h, w * 0.12, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

let lastDraw = { w: 0, h: 0, p: -1 };

export function drawInspection(canvas, progress) {
  const parent = canvas.parentElement;
  const cssW = parent.clientWidth;
  const cssH = parent.clientHeight;
  const dpr = Math.min(window.devicePixelRatio || 1, 1.25);
  const w = Math.max(1, Math.round(cssW * dpr));
  const h = Math.max(1, Math.round(cssH * dpr));
  const pKey = Math.round(progress * 400);
  if (
    canvas.width === w &&
    canvas.height === h &&
    lastDraw.w === w &&
    lastDraw.h === h &&
    lastDraw.p === pKey
  ) {
    return;
  }
  lastDraw = { w, h, p: pKey };
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }

  const ctx = canvas.getContext("2d");
  const p = clamp(progress, 0, 1);
  const photo = clamp((p - 0.18) / 0.34, 0, 1);
  const crack = clamp((p - 0.28) / 0.3, 0, 1);
  const heat = clamp((p - 0.52) / 0.28, 0, 1);
  const tiles = clamp((p - 0.46) / 0.22, 0, 1);
  const pan = clamp((p - 0.62) / 0.38, 0, 1);
  const maps = textures(w, h);

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, w, h);

  ctx.save();
  const scale = 1 + pan * 0.12;
  const ox = lerp(0.08, -0.06, pan) * w;
  ctx.translate(w * 0.5 + ox, h * 0.5);
  ctx.scale(scale, scale);
  ctx.translate(-w * 0.5, -h * 0.5);

  ctx.globalAlpha = 1;
  ctx.drawImage(maps.sketch, 0, 0);
  ctx.globalAlpha = photo;
  ctx.drawImage(maps.photo, 0, 0);
  ctx.globalAlpha = 1;

  drawCrack(ctx, w, h, Math.max(0.55, crack), "rgba(70,58,48,.55)", 3.2 * dpr);
  drawCrack(ctx, w, h, Math.max(0.55, crack), "rgba(42,28,22,.9)", 1.8 * dpr);
  drawHeat(ctx, w, h, heat);
  drawTiles(ctx, w, h, tiles * 0.9);

  if (heat > 0.2) {
    ctx.strokeStyle = `rgba(196,90,50,${0.85 * heat})`;
    ctx.lineWidth = 2 * dpr;
    ctx.strokeRect(w * 0.5, h * 0.25, w / 6, h / 4);
    ctx.fillStyle = `rgba(20,18,16,${0.72 * heat})`;
    ctx.fillRect(w * 0.5, h * 0.25 - 22 * dpr, 128 * dpr, 20 * dpr);
    ctx.fillStyle = `rgba(243,238,230,${heat})`;
    ctx.font = `${11 * dpr}px "Inter Tight", sans-serif`;
    ctx.fillText("TUILE 04  ·  FISSURE", w * 0.5 + 8 * dpr, h * 0.25 - 8 * dpr);
  }

  ctx.restore();
}

export function drawLoadBars(canvas, ms, gc, stag, bar, color) {
  const w = canvas.width;
  const h = canvas.height;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = color;
  for (let c = 0; c < gc; c += 1) {
    const x = Math.max(0, Math.min(1, (ms - c * stag) / bar));
    const p = 0.5 - 0.5 * Math.cos(Math.PI * x);
    if (p >= 1) continue;
    const x0 = Math.round((c * w) / gc);
    const x1 = Math.round(((c + 1) * w) / gc);
    const y0 = Math.round(p * h);
    ctx.fillRect(x0, y0, x1 - x0, h - y0);
  }
}
