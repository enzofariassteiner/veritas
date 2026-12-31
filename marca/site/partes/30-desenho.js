  // um cubo visto pela quina: três losangos nos três tons da marca
  function hexa(x, cx, cy, s, luz = 0) {
    const p = [-90, -30, 30, 90, 150, 210].map(g => [cx + s * Math.cos(g * Math.PI / 180), cy + s * Math.sin(g * Math.PI / 180)]), o = [cx, cy];
    [[[p[0], p[1], o, p[5]], MARCA.x], [[p[5], o, p[3], p[4]], MARCA.y], [[p[1], p[2], p[3], o], MARCA.z]].forEach(([pts, c]) => {
      x.beginPath();
      pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b)));
      x.closePath();
      x.fillStyle = x.strokeStyle = cor(mistura(c, BRANCO, luz));
      x.fill(); x.stroke();
    });
  }

  /* ---------- desenho: o risco vira música. 32 tempos de largura, 12 notas de altura ---------- */
  function desenho(fundo) {
    const palco = new Palco($('#desenho-cv')), cv = palco.cv, tocar = $('#desenho-tocar');
    const COLS = 32, LINS = 12;
    const grade = Array.from({ length: COLS }, () => new Set()), pulo = new Float32Array(COLS * LINS), riscos = new Map();
    for (let c = 6; c <= 26; c++) grade[c].add(11 - Math.abs(c - 16)); // começa com um V: desce e sobe
    let tocando = false, cabeca = -1, relogio = 0;
    const nota = l => som.nota(ESCALA[LINS - 1 - l] * 2, .3, .05); // mais alto no quadro, mais agudo
    const riscar = e => {
      const r = cv.getBoundingClientRect();
      const c = Math.floor((e.clientX - r.left) / r.width * COLS), l = Math.floor((e.clientY - r.top) / r.height * LINS);
      const [c0, l0] = riscos.get(e.pointerId) || [c, l], n = Math.max(Math.abs(c - c0), Math.abs(l - l0), 1);
      for (let i = 1; i <= n; i++) { // preenche o caminho, para o risco rápido não ficar furado
        const a = Math.round(c0 + (c - c0) * i / n), b = Math.round(l0 + (l - l0) * i / n);
        if (a < 0 || a >= COLS || b < 0 || b >= LINS || grade[a].has(b)) continue;
        grade[a].add(b); pulo[a * LINS + b] = 1;
        if (i === n) nota(b);
      }
      riscos.set(e.pointerId, [c, l]);
    };
    const por = sim => {
      tocando = sim; cabeca = -1;
      tocar.setAttribute('aria-pressed', sim); tocar.textContent = sim ? 'Parar' : 'Tocar';
      clearInterval(relogio);
      if (sim) relogio = setInterval(() => {
        if (!palco.visivel || document.hidden) return;
        cabeca = (cabeca + 1) % COLS;
        const r = cv.getBoundingClientRect();
        for (const l of grade[cabeca]) { // a nota toca, o cubo pula e o campo recebe uma onda no mesmo ponto
          nota(l); pulo[cabeca * LINS + l] = 1;
          fundo.onda(r.left + (cabeca + .5) / COLS * r.width, r.top + (l + .5) / LINS * r.height, .3);
        }
      }, 140);
    };
    cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); riscos.set(e.pointerId, null); riscar(e); });
    cv.addEventListener('pointermove', e => { if (riscos.has(e.pointerId)) riscar(e); });
    const largar = e => { if (riscos.delete(e.pointerId) && !riscos.size && !tocando) por(true); }; // ao soltar, o desenho toca
    cv.addEventListener('pointerup', largar);
    cv.addEventListener('pointercancel', largar);
    tocar.addEventListener('click', () => por(!tocando));
    $('#desenho-limpar').addEventListener('click', () => { grade.forEach(s => s.clear()); por(false); });
    if (!calmo) por(true);
    quadros.push(() => {
      if (!palco.visivel || !palco.w) return;
      const x = palco.x, cw = palco.w / COLS, ch = palco.h / LINS, raio = Math.min(cw, ch) * .46;
      palco.limpar();
      if (cabeca >= 0) { x.fillStyle = 'rgba(133,114,255,.12)'; x.fillRect(cabeca * cw, 0, cw, palco.h); }
      for (let c = 0; c < COLS; c++) for (let l = 0; l < LINS; l++) {
        const cx = (c + .5) * cw, cy = (l + .5) * ch, i = c * LINS + l;
        if (!grade[c].has(l)) { x.fillStyle = 'rgba(133,114,255,.3)'; x.fillRect(cx - 1, cy - 1, 2, 2); continue; }
        hexa(x, cx, cy - pulo[i] * raio * .8, raio * (1 + pulo[i] * .35), pulo[i] * .6);
        pulo[i] *= .86;
      }
    });
  }
