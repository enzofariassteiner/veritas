  /* ---------- pista: dirigir um cubo e tirar o "im" de "impossível" ----------
     A palavra é um muro de cubos (y = coluna, z = altura). As letras I e M se soltam com a batida;
     as outras são parede. O cubo anda no chão, na frente do muro (x de 1 a 7). */
  function pista(fundo) {
    const palco = new Palco($('#pista-cv')), cv = palco.cv, dica = $('#pista-dica'), montar = $('#pista-montar');
    const GLIFOS = {
      I: ['###', '.#.', '.#.', '.#.', '###'], M: ['#...#', '##.##', '#.#.#', '#...#', '#...#'], P: ['###', '#.#', '###', '#..', '#..'],
      O: ['###', '#.#', '#.#', '#.#', '###'], S: ['###', '#..', '###', '..#', '###'], V: ['#.#', '#.#', '#.#', '#.#', '.#.'],
      E: ['###', '#..', '###', '#..', '###'], L: ['#..', '#..', '#..', '#..', '###'],
    };
    const blocos = [];
    let larg = 0;
    [...'IMPOSSIVEL'].forEach((letra, n) => {
      GLIFOS[letra].forEach((linha, r) => [...linha].forEach((ponto, c) => { if (ponto === '#') blocos.push({ casa: [0, larg + c, 4 - r], solto: n < 2, letra: n }); }));
      if (n === 6) blocos.push({ casa: [0, larg + 2, 5], solto: false }); // o acento do í
      larg += GLIFOS[letra][0].length + 1;
    });
    const erguer = () => blocos.forEach(b => Object.assign(b, { p: [...b.casa], v: null, a: 1, luz: 0, corte: 0 }));
    erguer();
    const carro = { p: [5, 1, 0], v: [0, 0], a: 1, luz: .92, corte: 0 };
    const cam = camAE(14, 24), DICA = dica.textContent;
    let v = null, alvo = null, venceu = false, antes = performance.now(), ronco = 0;
    palco.aoMedir = () => { v = vista(ajuste([...blocos.map(b => b.casa), [8, -3, 0], [8, larg + 2, 0]], cam, palco.w, palco.h, .96)); };
    palco.medir();
    const chao = (sx, sy) => { // o ponto do chão (z = 0) que está sob um ponto da tela
      const a = (sx - v.ox) / v.s + v.c[2] * cam.r[2], b = -(sy - v.oy) / v.s + v.c[2] * cam.u[2], det = cam.r[0] * cam.u[1] - cam.r[1] * cam.u[0];
      return [v.c[0] + (a * cam.u[1] - b * cam.r[1]) / det, v.c[1] + (b * cam.r[0] - a * cam.u[0]) / det];
    };
    // dirigir: o cubo vai atrás do ponteiro; com o foco na pista, as setas mandam
    const setas = new Set();
    const noMuro = (sx, sy) => { // a coluna do muro (plano x = 1) que está sob um ponto da tela
      const X = 1 - v.c[0], a = (sx - v.ox) / v.s - X * cam.r[0], b = -(sy - v.oy) / v.s - X * cam.u[0];
      return v.c[1] + (a * cam.u[2] - b * cam.r[2]) / (cam.r[1] * cam.u[2] - cam.r[2] * cam.u[1]);
    };
    const mirar = e => { // apontar para uma letra leva o cubo até o pé dela
      const r = cv.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top, [gx, gy] = chao(sx, sy);
      alvo = gx < 1 ? [0, noMuro(sx, sy) - .5] : [gx - .5, gy - .5];
    };
    cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); mirar(e); });
    cv.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' || e.buttons) mirar(e); });
    cv.addEventListener('pointerleave', () => { alvo = null; });
    cv.addEventListener('keydown', e => { if (e.key.startsWith('Arrow')) { e.preventDefault(); setas.add(e.key); alvo = null; } });
    cv.addEventListener('keyup', e => setas.delete(e.key));
    cv.addEventListener('blur', () => setas.clear());
    montar.addEventListener('click', () => { erguer(); venceu = false; montar.hidden = true; dica.textContent = DICA; cv.focus(); });
    quadros.push(() => {
      const agora = performance.now(), dt = Math.min((agora - antes) / 1000, .05);
      antes = agora;
      if (!palco.visivel || !v) { if (ronco) { ronco = 0; som.motor(0); } return; }
      const tem = k => (setas.has(k) ? 1 : 0), atrito = Math.pow(.015, dt);
      let ax = tem('ArrowDown') - tem('ArrowUp'), ay = tem('ArrowRight') - tem('ArrowLeft');
      if (alvo) { ax = limita((alvo[0] - carro.p[0]) * .8, -1, 1); ay = limita((alvo[1] - carro.p[1]) * .8, -1, 1); }
      carro.v = [(carro.v[0] + ax * 46 * dt) * atrito, (carro.v[1] + ay * 46 * dt) * atrito];
      carro.p[0] = Math.min(carro.p[0] + carro.v[0] * dt, 7);
      carro.p[1] = limita(carro.p[1] + carro.v[1] * dt, -3, larg + 1);
      if (carro.p[0] < 1) { // encostou no muro: a letra solta que for tocada cai inteira, com qualquer força; "possível" é parede e nunca cai
        const forca = -carro.v[0], perto = blocos.filter(b => !b.v && Math.abs(b.casa[1] - carro.p[1]) < 1.7);
        const tocadas = new Set(perto.filter(b => b.solto).map(b => b.letra));
        const soltos = blocos.filter(b => !b.v && tocadas.has(b.letra));
        carro.p[0] = 1; carro.v[0] = Math.max(0, forca) * .45;
        soltos.forEach((b, i) => {
          b.v = [-(3 + Math.random() * 6), carro.v[1] * .3 + Math.random() * 4 - 2, 2 + Math.random() * 4];
          som.nota(ESCALA[b.casa[2] + 4] * 2, .4, .04, i * .025);
        });
        const [sx, sy] = v.p(add(carro.p, [.5, .5, .5]), cam), r = cv.getBoundingClientRect();
        if (soltos.length) { fundo.onda(r.left + sx, r.top + sy, 1.4); if (som.on) navigator.vibrate?.(30); }
        else if (forca > 2 && perto.some(b => Math.abs(b.casa[1] - carro.p[1]) < 1)) som.nota(65, .25, .07); // parede: só o som da batida
      }
      for (const b of blocos) {
        b.luz *= .9;
        if (!b.v) continue;
        b.v[2] -= 26 * dt;
        b.p = add(b.p, mul(b.v, dt));
        if (b.p[2] < 0) b.a = Math.max(0, b.a - dt * 3); // atrás do muro não há chão: a letra cai e some
      }
      if (!venceu && blocos.every(b => !b.solto || b.v)) {
        venceu = true; montar.hidden = false;
        dica.textContent = 'Agora se lê “possível”. É isso que a Véritas faz.';
        som.acorde([220, 277.18, 329.63, 440]);
      }
      const k = Math.min(Math.hypot(...carro.v) / 11, 1);
      if (Math.abs(k - ronco) > .03) { ronco = k; som.motor(k); }
      const x = palco.x;
      palco.limpar();
      x.beginPath();
      [[1, -3], [8, -3], [8, larg + 2], [1, larg + 2]].forEach(([a, b], i) => { const [px, py] = v.p([a, b, 0], cam); if (i) x.lineTo(px, py); else x.moveTo(px, py); });
      x.closePath();
      x.strokeStyle = 'rgba(133,114,255,.3)'; x.lineWidth = 1; x.stroke();
      desenhar(x, [...blocos, carro], cam, v);
    });
  }
