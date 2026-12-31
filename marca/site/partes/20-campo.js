  /* ---------- campo: um fluido feito de cubos. O ponteiro deixa rastro (equação de onda numa malha
     de seis vizinhos), o som levanta a borda de baixo, cada tecla desenha uma figura e cada dedo faz a sua onda ---------- */
  function campo() {
    const cv = $('#campo'), x = cv.getContext('2d');
    const A = 40, LIN = A * H, RAIO = 150, W = A * .42, T = W * .577;
    const TINTAS = [[133, 114, 255], [203, 195, 255], [76, 125, 255], [196, 92, 255], [244, 243, 251]];
    let w, h, cols, lins, alt, vel, fundo, resto = 0, antes = performance.now(), tinta = TINTAS[0], tintaK = 0, energia = 0, sujo = true;
    const dedos = new Map();
    const pos = (c, l) => [c * A + (l % 2) * A / 2 - A / 2, l * LIN];
    function montar() {
      const d = Math.min(devicePixelRatio || 1, 2);
      w = innerWidth; h = innerHeight;
      cv.width = w * d; cv.height = h * d; cv.style.width = `${w}px`; cv.style.height = `${h}px`;
      x.setTransform(d, 0, 0, d, 0, 0);
      cols = Math.ceil(w / A) + 2; lins = Math.ceil(h / LIN) + 2;
      alt = new Float32Array(cols * lins); vel = new Float32Array(cols * lins);
      fundo = document.createElement('canvas'); fundo.width = cv.width; fundo.height = cv.height;
      const f = fundo.getContext('2d');
      f.setTransform(d, 0, 0, d, 0, 0); f.fillStyle = 'rgba(133,114,255,.15)';
      for (let l = 0; l < lins; l++) for (let c = 0; c < cols; c++) { const [px, py] = pos(c, l); f.fillRect(px - 1, py - 1, 2, 2); }
      x.drawImage(fundo, 0, 0, w, h);
      sujo = true;
    }
    addEventListener('resize', montar);
    montar();
    // soma velocidade nas células perto de um ponto da tela
    const empurrar = (px, py, f, raio = 70) => {
      const l0 = Math.round(py / LIN), n = Math.ceil(raio / LIN);
      for (let l = Math.max(1, l0 - n); l <= Math.min(lins - 2, l0 + n); l++) for (let c = 1; c < cols - 1; c++) {
        const [qx, qy] = pos(c, l), d = Math.hypot(qx - px, qy - py);
        if (d < raio) vel[l * cols + c] += f * (1 - d / raio) ** 2;
      }
    };
    const api = { onda() {}, figura() {}, vento() {}, energia: () => energia };
    if (calmo) return api;
    api.onda = (px, py, f = 1) => empurrar(px, py, 9 * f);
    api.vento = v => { // a rolagem empurra a borda de onde a página vem
      const l = v > 0 ? lins - 3 : 2, f = Math.min(Math.abs(v) / 2600, 1.6);
      for (let c = 1; c < cols - 1; c++) vel[l * cols + c] += f;
    };
    // cada tecla tem a sua figura e a sua cor
    const FIGURAS = [
      (c, l, k) => Math.abs(Math.hypot(c - cols / 2, (l - lins / 2) * H) - 3 - k % 5) < .7,
      (c, l, k) => l === 2 + (k * 5) % (lins - 4),
      (c, l, k) => c === 2 + (k * 7) % (cols - 4),
      (c, l, k) => (c + l + k) % 6 === 0,
      (c, l, k) => Math.abs(c - cols / 2 - (l - lins / 2) * .58 * (k % 2 ? 1 : -1)) < .8,
      (c, l) => Math.abs(Math.abs(c - cols / 2) * 1.15 - (lins * .75 - l)) < .9 && l > lins * .2,
      (c, l, k) => (c * 31 + l * 17 + k * 13) % 23 === 0,
      (c, l, k) => Math.abs(c - cols / 2) < 2 + k % 3 && Math.abs(l - lins / 2) < 2 + k % 3,
    ];
    api.figura = k => {
      const f = FIGURAS[k % FIGURAS.length];
      for (let l = 1; l < lins - 1; l++) for (let c = 1; c < cols - 1; c++) if (f(c, l, k)) vel[l * cols + c] += 7;
      tinta = TINTAS[k % TINTAS.length]; tintaK = 1;
    };
    // ponteiros: o rato fica na lista; cada dedo entra ao tocar e sai ao soltar
    const guardar = e => dedos.set(e.pointerId, [e.clientX, e.clientY]);
    addEventListener('pointermove', e => { if (e.pointerType === 'mouse' || dedos.has(e.pointerId)) guardar(e); }, { passive: true });
    addEventListener('pointerdown', e => {
      guardar(e);
      api.onda(e.clientX, e.clientY);
      if (e.pointerType === 'mouse') return;
      som.nota(ESCALA[11 - Math.min(11, Math.floor(e.clientY / h * 12))], .3, .04); // o toque também é nota: mais alto, mais agudo
      if (som.on) navigator.vibrate?.(8);
    });
    const soltar = e => { if (e.pointerType !== 'mouse') dedos.delete(e.pointerId); };
    addEventListener('pointerup', soltar);
    addEventListener('pointercancel', soltar);
    document.documentElement.addEventListener('pointerleave', e => dedos.delete(e.pointerId));
    const passo = () => {
      // cada ponteiro segura uma elevação; ao andar, ela fica para trás e vira rastro
      for (const [px, py] of dedos.values()) {
        const l0 = Math.round(py / LIN);
        for (let l = Math.max(1, l0 - 5); l <= Math.min(lins - 2, l0 + 5); l++) for (let c = 1; c < cols - 1; c++) {
          const [qx, qy] = pos(c, l), d = Math.hypot(qx - px, qy - py);
          if (d < RAIO) { const i = l * cols + c; vel[i] += (20 * (1 - d / RAIO) ** 2 - alt[i]) * .06; }
        }
      }
      // o som empurra a borda de baixo: graves à esquerda, agudos à direita
      const e = som.espectro();
      if (e) for (let c = 1; c < cols - 1; c++) vel[(lins - 3) * cols + c] += (e[Math.floor(c / cols * 40)] / 255) ** 2 * 1.4;
      // onda: cada célula é puxada para a média das seis vizinhas (as linhas ímpares ficam meio passo à direita)
      for (let l = 1; l < lins - 1; l++) {
        const i0 = l * cols, cima = i0 - cols - 1 + l % 2, baixo = i0 + cols - 1 + l % 2;
        for (let c = 1; c < cols - 1; c++) {
          const i = i0 + c, media = (alt[i - 1] + alt[i + 1] + alt[cima + c] + alt[cima + c + 1] + alt[baixo + c] + alt[baixo + c + 1]) / 6;
          vel[i] = (vel[i] + (media - alt[i]) * .34) * .972;
        }
      }
      energia = 0;
      for (let i = 0; i < alt.length; i++) { alt[i] += vel[i]; energia += Math.abs(vel[i]); }
      energia /= alt.length;
    };
    const poligono = (pts, c) => {
      x.beginPath(); x.moveTo(pts[0], pts[1]); x.lineTo(pts[2], pts[3]); x.lineTo(pts[4], pts[5]); x.lineTo(pts[6], pts[7]);
      x.closePath(); x.fillStyle = c; x.fill();
    };
    quadros.push(() => {
      const agora = performance.now();
      resto = Math.min(resto + (agora - antes) / 16.7, 3); antes = agora; // 60 passos por segundo, em qualquer tela
      for (; resto >= 1; resto--) passo();
      tintaK *= .97;
      const vivo = energia > .004 || dedos.size > 0;
      if (!vivo && !sujo) return;
      sujo = vivo;
      x.clearRect(0, 0, w, h);
      x.drawImage(fundo, 0, 0, w, h);
      const face = base => { const [r, g, b] = mistura(base, tinta, tintaK); return a => `rgba(${r | 0},${g | 0},${b | 0},${a.toFixed(3)})`; };
      const topo = face([203, 195, 255]), esq = face([75, 54, 232]), dir = face([133, 114, 255]);
      for (let l = 0; l < lins; l++) for (let c = 0; c < cols; c++) {
        const n = Math.min(alt[l * cols + c], 34);
        if (n < .8) continue;
        const [px, py] = pos(c, l), y = py - n, k = Math.min(1, n / 22) * (.42 + tintaK * .4);
        poligono([px, y - T, px + W, y, px, y + T, px - W, y], topo(k * .75));
        poligono([px - W, y, px, y + T, px, py + T, px - W, py], esq(k));
        poligono([px + W, y, px, y + T, px, py + T, px + W, py], dir(k * .7));
      }
    });
    return api;
  }

  /* ---------- teclado: cada letra é uma figura, uma cor e uma nota ---------- */
  function teclas(fundo) {
    addEventListener('keydown', e => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || !/^[a-z]$/i.test(e.key)) return;
      if (e.target.closest?.('input, textarea, select, [contenteditable], dialog')) return;
      const k = e.key.toLowerCase().charCodeAt(0) - 97;
      fundo.figura(k);
      som.nota(ESCALA[k % 12] * (k < 12 ? 1 : k < 24 ? 2 : 4), .5, .05);
    });
  }
