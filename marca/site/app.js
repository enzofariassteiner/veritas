/* Véritas: site interativo.
   Um sistema só, doze cubos: eles são o símbolo, o método, os setores e o formulário.
   GSAP 3.15 (licença padrão gratuita). Sem outras dependências. */
(() => {
  'use strict';
  const D = window.VERITAS;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fino = matchMedia('(hover: hover) and (pointer: fine)').matches;
  // o ponteiro também é uma lâmpada: as faces viradas para ele clareiam
  const rato = { x: 0, y: 0, on: false };
  if (fino && !calmo) addEventListener('pointermove', e => { rato.x = e.clientX; rato.y = e.clientY; rato.on = true; }, { passive: true });
  gsap.registerPlugin(ScrollTrigger, CustomEase);
  CustomEase.create('marca', '0.4, 0, 0.2, 1');
  gsap.defaults({ ease: 'marca', duration: 0.45 });
  const quadros = [];
  gsap.ticker.add(() => { for (const f of quadros) f(); });

  /* ---------- geometria: cubos em 3D desenhados em 2D ---------- */
  const H = Math.sqrt(3) / 2;
  const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = v => mul(v, 1 / Math.hypot(...v));
  const rot = (v, k, a) => {
    const c = Math.cos(a), s = Math.sin(a), x = cross(k, v), d = dot(k, v) * (1 - c);
    return [v[0] * c + x[0] * s + k[0] * d, v[1] * c + x[1] * s + k[1] * d, v[2] * c + x[2] * s + k[2] * d];
  };
  const lerp = (a, b, t) => a + (b - a) * t;
  const lerp3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
  const limita = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const suave = t => t * t * (3 - 2 * t);

  const R0 = norm([-1, -1, 2]), U0 = norm([1, -1, 0]), F0 = norm([1, 1, 1]);
  const LADO = [38 * Math.PI / 180, 22 * Math.PI / 180]; // vista de lado, com o corte à mostra
  function camera(giro = 0, tomba = 0, rolar = 0) {
    let r = rot(R0, F0, rolar), u = rot(U0, F0, rolar), f = F0;
    r = rot(r, u, giro); f = rot(f, u, giro);
    u = rot(u, r, tomba); f = rot(f, r, tomba);
    return { r, u, f };
  }

  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mistura = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const cor = c => `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})`;
  const BRANCO = [255, 255, 255];
  const paleta = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, hex(v)]));
  // x, y, z = faces positivas; X, Y, Z = negativas
  const MARCA = paleta({ x: '#CBC3FF', y: '#4B36E8', z: '#8572FF', X: '#5A49C8', Y: '#2C1F9E', Z: '#3A2BB5' });
  const FORMA = paleta({ x: '#8572FF', y: '#4B36E8', z: '#CBC3FF', X: '#2C1F9E', Y: '#3A2BB5', Z: '#241A80' });

  function faces(c) { // c = quanto do corte de 45° (0 = cubo inteiro)
    const z = 1 - c;
    return [
      [[1, 0, 0], 'x', [[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]]],
      [[0, 1, 0], 'y', [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, z]]],
      [norm([-c, 0, 1]), 'z', [[0, 0, z], [1, 0, 1], [1, 1, 1], [0, 1, z]]],
      [[-1, 0, 0], 'X', [[0, 0, 0], [0, 1, 0], [0, 1, z], [0, 0, z]]],
      [[0, -1, 0], 'Y', [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, z]]],
      [[0, 0, -1], 'Z', [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]]],
    ];
  }
  const INTEIRO = faces(0);

  function desenhar(x, cubos, cam, v, op = {}) {
    const ocupado = op.fechado ? new Set(cubos.map(q => q.p.join())) : null;
    const lamp = op.fixa ? null : x.lamp;
    const ordem = cubos.filter(q => q.a > .01).sort((a, b) => dot(a.p, cam.f) - dot(b.p, cam.f));
    for (const q of ordem) {
      x.globalAlpha = q.a;
      for (const [n, k, vs] of q.corte > .001 ? faces(q.corte) : INTEIRO) {
        const frente = dot(n, cam.f) > 1e-3;
        if (!frente && !op.gelo) continue;
        if (ocupado && !(q.corte && k === 'z') && ocupado.has(add(q.p, n).join())) continue;
        const pts = vs.map(p => v.p(add(q.p, p), cam));
        let c = op.fixa || mistura(MARCA[k], FORMA[k], op.paleta || 0);
        if (q.corte && k === 'z' && !op.fixa) c = mistura(c, BRANCO, q.corte);
        if (q.luz) c = mistura(c, BRANCO, q.luz);
        if (lamp) { // luz do ponteiro, a 200 px de altura da tela
          const dx = lamp[0] - (pts[0][0] + pts[2][0]) / 2, dy = lamp[1] - (pts[0][1] + pts[2][1]) / 2;
          const perto = Math.exp(-(dx * dx + dy * dy) / 130000);
          if (perto > .02) c = mistura(c, BRANCO, .3 * perto * Math.max(0, dot(n, cam.r) * dx - dot(n, cam.u) * dy + dot(n, cam.f) * 200) / Math.hypot(dx, dy, 200));
        }
        if (op.varre) {
          const mx = (pts[0][0] + pts[2][0]) / 2;
          c = mistura(c, BRANCO, op.varre.k * Math.exp(-(((mx - op.varre.x) / op.varre.w) ** 2)));
        }
        x.beginPath();
        x.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) x.lineTo(pts[i][0], pts[i][1]);
        x.closePath();
        if (op.gelo) { // gelo: faces finas e arestas claras; o lado de trás aparece através do bloco
          x.globalAlpha = q.a * (frente ? .2 : .05); x.fillStyle = cor(c); x.fill();
          x.globalAlpha = q.a * (frente ? .95 : .3); x.strokeStyle = '#F4F3FB'; x.lineWidth = 1; x.stroke();
          continue;
        }
        x.fillStyle = x.strokeStyle = cor(c);
        x.lineWidth = .8;
        x.fill();
        x.stroke();
      }
    }
    x.globalAlpha = 1;
  }

  // câmera por azimute e elevação (z para cima); com 45°, 35.264° e rolar 90° é a vista do V
  const camAE = (az, el, rolar = 0) => {
    const a = az * Math.PI / 180, e = el * Math.PI / 180;
    const f = [Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)];
    const r = [-Math.sin(a), Math.cos(a), 0];
    const u = [-Math.sin(e) * Math.cos(a), -Math.sin(e) * Math.sin(a), Math.cos(e)];
    return { r: rot(r, f, rolar), u: rot(u, f, rolar), f };
  };

  // enquadra um conjunto de posições dentro de w × h
  function ajuste(posicoes, cam, w, h, folga = .8, maximo = Infinity) {
    const c = posicoes.reduce((s, p) => add(s, p), [0, 0, 0]).map(n => n / posicoes.length + .5);
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const p of posicoes) for (let i = 0; i < 8; i++) {
      const q = sub(add(p, [i & 1, (i >> 1) & 1, (i >> 2) & 1]), c), X = dot(q, cam.r), Y = -dot(q, cam.u);
      x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y);
    }
    const s = Math.min(maximo, w * folga / (x1 - x0), h * folga / (y1 - y0));
    return { c, s, ox: w / 2 - (x0 + x1) / 2 * s, oy: h / 2 - (y0 + y1) / 2 * s };
  }
  const vista = a => ({
    ...a,
    p(q, cam) {
      const x = q[0] - this.c[0], y = q[1] - this.c[1], z = q[2] - this.c[2];
      return [this.ox + (x * cam.r[0] + y * cam.r[1] + z * cam.r[2]) * this.s,
        this.oy - (x * cam.u[0] + y * cam.u[1] + z * cam.u[2]) * this.s];
    },
  });
  const entre = (a, b, t) => vista({ c: lerp3(a.c, b.c, t), s: lerp(a.s, b.s, t), ox: lerp(a.ox, b.ox, t), oy: lerp(a.oy, b.oy, t) });

  class Palco {
    constructor(cv) {
      this.cv = cv; this.x = cv.getContext('2d'); this.w = 0; this.h = 0; this.visivel = false; this.aoMedir = null;
      new ResizeObserver(() => this.medir()).observe(cv);
      new IntersectionObserver(([e]) => { this.visivel = e.isIntersecting; }, { rootMargin: '120px' }).observe(cv);
      this.medir();
    }
    medir() {
      const w = this.cv.clientWidth, h = this.cv.clientHeight;
      if (!w || !h) return;
      const d = Math.min(devicePixelRatio || 1, 2);
      this.w = w; this.h = h;
      this.cv.width = Math.round(w * d); this.cv.height = Math.round(h * d);
      this.x.setTransform(d, 0, 0, d, 0, 0);
      this.aoMedir?.();
    }
    limpar() {
      this.x.clearRect(0, 0, this.w, this.h);
      if (!rato.on) return;
      const r = this.cv.getBoundingClientRect();
      this.x.lamp = [rato.x - r.left, rato.y - r.top];
    }
  }

  // os doze cubos do V; o 12º leva o corte
  const CAMINHO = [...[0, 1, 2, 3, 4].map(i => [i, 0, 0]), ...[1, 2, 3, 4].map(j => [4, j, 0]), ...[1, 2, 3].map(n => [4, 4, n])];
  const V = CAMINHO.map(([i, j, l]) => [j, i, l]);
  const cubosDoV = () => V.map((p, i) => ({ p: [...p], corte: i === 11 ? 1 : 0, a: 1, luz: 0 }));

  // a peça que o corte tira (vista do ponto certo, é o acento)
  const PECA = [[.5, -H], [1, 0], [.5, H], [-.5, H]];
  const dPeca = (x, y, u) => `M${PECA.map(([a, b]) => `${(x + a * u).toFixed(1)} ${(y + b * u).toFixed(1)}`).join('L')}Z`;
  const casaDaPeca = (v, cam) => {
    const c = v.p(V[11], cam), u = v.s * Math.sqrt(2 / 3);
    return { x: c[0] + 1.231 * u, y: c[1] - 2.132 * u, u };
  };
  function pintarPeca(x, p, alfa = 1) {
    x.globalAlpha = alfa;
    x.fillStyle = '#8572FF';
    x.fill(new Path2D(dPeca(p.x, p.y, p.u)));
    x.globalAlpha = 1;
  }

  /* ---------- ponteiro: a própria peça, com a ação escrita ao lado ---------- */
  function ponteiro() {
    const c = $('#cursor');
    if (!fino || calmo) { c.remove(); return; }
    const px = gsap.quickTo(c, 'x', { duration: .3, ease: 'power3' }), py = gsap.quickTo(c, 'y', { duration: .3, ease: 'power3' });
    const icone = $('svg', c), txt = $('span', c);
    addEventListener('pointermove', e => { c.style.opacity = 1; px(e.clientX + 16); py(e.clientY + 18); }, { passive: true });
    document.addEventListener('pointerover', e => {
      const area = e.target.closest?.('[data-cursor]'), acao = e.target.closest?.('a,button,input,textarea,[data-cursor]');
      txt.textContent = area ? area.dataset.cursor : '';
      c.classList.toggle('rot', !!area);
      gsap.to(icone, { scale: acao ? 1.45 : 1, rotation: acao ? 30 : 0, transformOrigin: '50% 50%', duration: .25 });
    });
  }

  function magneticos() {
    if (!fino || calmo) return;
    $$('[data-magnetico]').forEach(b => {
      const x = gsap.quickTo(b, 'x', { duration: .45, ease: 'power3' }), y = gsap.quickTo(b, 'y', { duration: .45, ease: 'power3' });
      b.addEventListener('pointermove', e => {
        const r = b.getBoundingClientRect();
        x((e.clientX - r.left - r.width / 2) * .25); y((e.clientY - r.top - r.height / 2) * .3);
      });
      b.addEventListener('pointerleave', () => { x(0); y(0); });
    });
  }

  /* ---------- título: as letras ganham peso e volume onde se olha ---------- */
  function titulo() {
    const h1 = $('#titulo');
    const palavra = p => [...p].map(ch => (ch === 'í'
      ? '<span class="letra alvo">ı<i class="base"></i></span>' : `<span class="letra">${ch}</span>`)).join('');
    h1.innerHTML = `<span aria-hidden="true">${['Engenharia', 'do', 'impossível.'].map(p => `<span class="palavra">${palavra(p)}</span>`).join(' ')}</span>`;
    const letras = $$('.letra', h1);
    let centros = [];
    const medir = () => {
      letras.forEach(l => { l.style.width = ''; l.style.transform = ''; l.style.fontVariationSettings = ''; });
      letras.map(l => l.getBoundingClientRect().width).forEach((w, i) => { letras[i].style.width = `${w}px`; });
      centros = letras.map(l => { const r = l.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2 + scrollY]; });
    };
    document.fonts.ready.then(medir);
    addEventListener('resize', () => requestAnimationFrame(medir));
    if (calmo || !fino) return;
    const k = letras.map(() => 0);
    const m = { x: -1e4, y: -1e4 };
    addEventListener('pointermove', e => { m.x = e.clientX; m.y = e.clientY; }, { passive: true });
    quadros.push(() => {
      if (scrollY > innerHeight || !centros.length) return;
      letras.forEach((l, i) => {
        const meta = limita(1 - Math.hypot(m.x - centros[i][0], m.y + scrollY - centros[i][1]) / 220);
        const n = k[i] + (meta - k[i]) * .16;
        if (Math.abs(n - k[i]) < .002) return;
        k[i] = n;
        const e = suave(n), fundo = Math.round(e * 9);
        l.style.fontVariationSettings = `"wght" ${Math.round(600 + 200 * e)}`;
        l.style.transform = `translate(${(-4 * e).toFixed(2)}px, ${(-7 * e).toFixed(2)}px)`;
        l.style.textShadow = fundo
          ? Array.from({ length: fundo }, (_, j) => `${((j + 1) * .87).toFixed(1)}px ${((j + 1) * .5).toFixed(1)}px 0 ${j < fundo / 2 ? '#4B36E8' : '#2A1A9E'}`).join(',')
          : 'none';
      });
    });
  }

  /* ---------- abertura: o ponto de vista é do visitante ---------- */
  function heroi(fundo) {
    const palco = new Palco($('#hero-cv'));
    const figura = palco.cv.closest('.objeto'), anel = $('.sintonia circle', figura), dica = $('#hero-dica');
    const peca = $('#peca-hero path'), base = $('#titulo .base'), alvo = base.parentElement;
    const cubos = cubosDoV();
    let v, fonte = 0;
    palco.aoMedir = () => { v = vista(ajuste(V, camera(), palco.w, palco.h, .7)); fonte = parseFloat(getComputedStyle(alvo).fontSize); };
    palco.medir();
    const cam = { g: calmo ? 0 : LADO[0], t: calmo ? 0 : LADO[1] }, meta = { g: 0, t: 0 };
    let fechado = false, montado = calmo, varre = null;
    const voo = { p: 0 }; // 0 = a peça está com o símbolo; 1 = está no "i"
    let dicaInicial = ''; // a dica de antes de o V fechar; volta quando a entrada toca de novo

    // os cubos chegam de longe e se juntam: na abertura e sempre que a experiência devolve o visitante ao início
    const entrar = () => {
      if (calmo) return;
      montado = fechado = false;
      if (dicaInicial) dica.textContent = dicaInicial;
      cam.g = LADO[0]; cam.t = LADO[1]; meta.g = meta.t = 0;
      gsap.killTweensOf(voo);
      voo.p = 0;
      cubos.forEach((q, i) => {
        const de = add(V[i], [Math.sin(i * 7) * 5, Math.cos(i * 5) * 5, Math.sin(i * 3) * 5]), o = { t: 0 };
        q.p = de; q.a = 0;
        gsap.to(o, { t: 1, duration: 1, delay: .2 + i * .035, ease: 'power3.out', onUpdate: () => { q.p = lerp3(de, V[i], o.t); q.a = limita(o.t * 2); } });
      });
      gsap.delayedCall(1.65, () => { cubos.forEach((q, i) => { q.p = [...V[i]]; q.a = 1; }); montado = true; });
    }; // quem chama é a porta de entrada, quando ela se fecha

    const mover = (cx, cy) => {
      const r = palco.cv.getBoundingClientRect();
      const dx = (cx - r.left - r.width / 2) / (r.width / 2), dy = (cy - r.top - r.height / 2) / (r.height / 2);
      if (Math.hypot(dx, dy) < .2) { meta.g = meta.t = 0; return; }
      meta.g = limita(dx, -1, 1) * .72; meta.t = limita(dy, -1, 1) * .48;
    };
    if (fino) {
      figura.addEventListener('pointermove', e => mover(e.clientX, e.clientY));
      figura.addEventListener('pointerleave', () => { meta.g = meta.t = 0; });
    } else {
      let ini = null;
      palco.cv.addEventListener('pointerdown', e => { ini = [e.clientX, e.clientY, meta.g, meta.t]; palco.cv.setPointerCapture(e.pointerId); });
      palco.cv.addEventListener('pointermove', e => {
        if (!ini) return;
        meta.g = ini[2] + (e.clientX - ini[0]) * .008;
        meta.t = limita(ini[3] + (e.clientY - ini[1]) * .008, -1, 1);
      });
      const soltar = () => { ini = null; if (Math.hypot(meta.g, meta.t) < .25) meta.g = meta.t = 0; };
      palco.cv.addEventListener('pointerup', soltar);
      palco.cv.addEventListener('pointercancel', soltar);
      dica.textContent = 'Arraste o objeto. De um ponto só, ele fecha.';
    }
    palco.cv.addEventListener('keydown', e => {
      const passo = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.1], ArrowDown: [0, .1] }[e.key];
      if (passo) {
        e.preventDefault();
        meta.g += passo[0]; meta.t += passo[1];
        if (Math.hypot(meta.g, meta.t) < .06) meta.g = meta.t = 0;
      }
      if (e.key === 'Escape') meta.g = meta.t = 0;
    });

    const varrer = () => { // um brilho que atravessa o V
      const meu = varre = { x: -palco.w * .2, w: palco.w * .14, k: .85 };
      gsap.to(meu, { x: palco.w * 1.2, duration: .9, ease: 'power1.inOut', onComplete: () => { if (varre === meu) varre = null; } });
    };
    function aoFechar() {
      dica.textContent = 'Fechou. A peça que o corte tira vira o acento.';
      gsap.to(voo, { p: 1, duration: calmo ? 0 : .95, delay: calmo ? 0 : .15, ease: 'power2.inOut', overwrite: true });
      if (calmo) return;
      varrer();
      const r = palco.cv.getBoundingClientRect();
      if (r.top < innerHeight && r.bottom > 0) fundo.onda(r.left + r.width / 2, r.top + r.height / 2);
      som.acorde([523, 659, 784, 1047]);
    }
    const aoAbrir = () => {
      dica.textContent = 'Aberto: são três vigas. Volte ao centro.';
      gsap.to(voo, { p: 0, duration: calmo ? 0 : .6, ease: 'power2.inOut', overwrite: true });
    };

    quadros.push(() => {
      if (!v) return;
      const r = palco.cv.getBoundingClientRect();
      const perto = r.bottom > -200 && r.top < innerHeight + 200;
      const vel = calmo ? 1 : .085;
      cam.g += (meta.g - cam.g) * vel; cam.t += (meta.t - cam.t) * vel;
      let erro = Math.hypot(cam.g, cam.t);
      if (erro < .012 && !meta.g && !meta.t) { cam.g = cam.t = 0; erro = 0; }
      const agora = montado && erro === 0;
      if (agora !== fechado) { fechado = agora; if (fechado) aoFechar(); else if (montado) aoAbrir(); }
      const abre = calmo ? 0 : limita(scrollY / innerHeight) * .5; // ao rolar, o V se abre: dá para ver que são três vigas
      const c = camera(cam.g, cam.t + abre);
      // ao girar, o objeto encolhe o bastante para não sair do quadro
      const q = vista(ajuste(V, c, palco.w, palco.h, .9, v.s));
      if (perto) {
        anel.style.strokeDashoffset = 301.6 * limita(erro / .7);
        anel.style.opacity = fechado ? .9 : .55;
        palco.limpar();
        desenhar(palco.x, cubos, c, q, { fechado: erro === 0 && montado && !abre, varre });
      }
      // a peça: com o símbolo (ao lado do corte) ou no "i" do título
      const casa = casaDaPeca(q, c), rb = base.getBoundingClientRect(), ra = alvo.getBoundingClientRect();
      const u = fonte * .11;
      const fim = { x: ra.left + ra.width / 2 - u * .25 + fonte * .015, y: rb.top - fonte * (.534 + .075) - H * u };
      const p = voo.p, arco = Math.sin(Math.PI * p) * Math.min(150, innerHeight * .16);
      peca.setAttribute('d', dPeca(lerp(r.left + casa.x, fim.x, p), lerp(r.top + casa.y, fim.y, p) - arco, lerp(casa.u, u, p)));
      peca.style.opacity = montado ? 1 : 0;
    });
    dicaInicial = dica.textContent;
    // quem escreve no campo do topo acende um cubo por letra; doze letras, um V inteiro
    return {
      letra(n) {
        if (calmo || !montado) return;
        gsap.fromTo(cubos[(n - 1) % 12], { luz: .8 }, { luz: 0, duration: .7, ease: 'power2.out', overwrite: true });
        if (n % 12 === 0) varrer();
      },
      entrar,
    };
  }

  /* ---------- reescrever: riscar a verdade antiga e escrever a nova ---------- */
  function verdades() {
    if (!fino) $('#reescrever .lead').textContent = 'Estas são verdades que queremos reescrever. Toque em cada uma.';
    $$('.verdade').forEach((b, i) => {
      const antiga = $('.antiga', b), velha = $('.velha', b), nova = $('.nova', b);
      antiga.insertAdjacentHTML('beforeend', '<svg class="risco" aria-hidden="true"><path/></svg>'
        + '<svg class="pena" viewBox="-0.6 -0.95 1.75 1.9" aria-hidden="true"><path d="M.5 -.866L1 0L.5 .866L-.5 .866Z"/></svg>');
      const svg = $('.risco', antiga), traco = $('path', svg), pena = $('.pena', antiga);
      const auto = b.tagName !== 'BUTTON'; // fora da lista, a frase se reescreve sozinha quando aparece
      let tl = null, ligado = false;
      const montar = () => {
        tl?.kill();
        gsap.set([antiga, nova, pena], { clearProps: 'all' });
        const h = antiga.offsetHeight;
        svg.setAttribute('width', antiga.offsetWidth); svg.setAttribute('height', h);
        // um risco por linha de texto
        const faixa = document.createRange();
        faixa.selectNodeContents(velha);
        const origem = antiga.getBoundingClientRect();
        const linhas = [...faixa.getClientRects()].map(q => ({ x: q.left - origem.left, y: q.top - origem.top + q.height * .56, w: q.width, h: q.height }));
        traco.setAttribute('d', linhas.map(({ x, y, w, h: a }) =>
          `M${x - 6} ${y + a * .04}C${x + w * .3} ${y - a * .09} ${x + w * .62} ${y + a * .12} ${x + w + 8} ${y - a * .06}`).join(''));
        const L = traco.getTotalLength();
        gsap.set(traco, { strokeDasharray: `${L} ${L + 24}`, strokeDashoffset: L + 12 });
        gsap.set(nova, { clipPath: 'inset(0 100% -12% 0)' });
        tl = gsap.timeline({ paused: true }).set(pena, { opacity: 1 }, 0);
        const porLinha = .42 / linhas.length;
        linhas.forEach(({ x, y, w }, n) => tl.fromTo(pena, { x: x - 16, y: y - 10 }, { x: x + w - 4, y: y - 12, duration: porLinha, ease: 'none', immediateRender: false }, n * porLinha));
        tl.to(traco, { strokeDashoffset: 0, duration: .42, ease: 'none' }, 0)
          .to(pena, { opacity: 0, duration: .15 }, .42)
          .to(antiga, { y: -h * .74, scale: fino ? .48 : .62, opacity: .65, duration: .4 }, .38)
          .to(nova, { clipPath: 'inset(0 0% -12% 0)', duration: .5 }, .48);
        if (ligado) tl.progress(1);
      };
      document.fonts.ready.then(montar);
      let espera;
      addEventListener('resize', () => { clearTimeout(espera); espera = setTimeout(montar, 180); });
      const por = sim => {
        if (sim === ligado || !tl) return;
        ligado = sim;
        if (!auto) b.setAttribute('aria-pressed', sim);
        if (calmo) tl.progress(sim ? 1 : 0);
        else if (sim) tl.timeScale(1).play();
        else tl.timeScale(1.7).reverse();
        if (sim) som.nota(330 + i * 55, .3, .04);
      };
      if (auto) new IntersectionObserver(([e]) => por(e.isIntersecting), { threshold: .9 }).observe(b);
      else if (fino) {
        b.addEventListener('pointerenter', () => por(true));
        b.addEventListener('pointerleave', () => por(b.matches(':focus-visible')));
        b.addEventListener('focus', () => { if (b.matches(':focus-visible')) por(true); });
        b.addEventListener('blur', () => por(false));
      } else b.addEventListener('click', () => por(!ligado));
    });
  }

  /* ---------- método: cada passo junta cubos; no último, o V fecha ---------- */
  function metodo() {
    const sec = $('#metodo'), trilho = $('.trilho', sec), itens = $$('li', trilho), palco = new Palco($('#metodo-cv'));
    const PASSO = [3, 3, 3, 3, 2, 0, 0, 1, 1, 4, 4, 5]; // em que passo cada cubo chega
    const cubos = cubosDoV();
    let vl, vf;
    palco.aoMedir = () => { // sobra espaço em cima para a peça que sai no fim
      const abaixo = a => ({ ...a, oy: a.oy + palco.h * .07 });
      vl = abaixo(ajuste(V, camera(...LADO), palco.w, palco.h, .76)); vf = abaixo(ajuste(V, camera(), palco.w, palco.h, .76));
    };
    palco.medir();
    let prog = 0, p = 0, ativo = -1, destaque = -1, fechado = false, varre = null;
    itens.forEach((li, i) => {
      li.addEventListener('pointerenter', () => { destaque = i; });
      li.addEventListener('pointerleave', () => { destaque = -1; });
    });
    const mm = gsap.matchMedia();
    mm.add('(min-width: 981px) and (prefers-reduced-motion: no-preference)', () => {
      sec.classList.remove('vertical');
      const dist = () => Math.max(0, trilho.scrollWidth - innerWidth);
      gsap.to(trilho, {
        x: () => -dist(), ease: 'none',
        scrollTrigger: {
          trigger: sec, start: 'top top', end: () => `+=${Math.max(innerHeight * 2.4, dist() * 1.3)}`,
          pin: true, scrub: .6, invalidateOnRefresh: true, onUpdate: s => { prog = s.progress; },
        },
      });
    });
    mm.add('(max-width: 980px), (prefers-reduced-motion: reduce)', () => {
      sec.classList.add('vertical');
      if (calmo) { prog = 1; return; }
      ScrollTrigger.create({ trigger: trilho, start: 'top 80%', end: 'bottom 80%', onUpdate: s => { prog = s.progress; } });
    });
    quadros.push(() => {
      if (!palco.visivel || !vl) return;
      p += (prog - p) * (calmo ? 1 : .14);
      const s = p * (itens.length - 1), passo = Math.round(s);
      if (passo !== ativo) {
        ativo = passo;
        itens.forEach((li, i) => li.classList.toggle('ativo', i <= passo));
        som.nota(262 * 2 ** (passo / 7), .2, .035);
      }
      const fecha = suave(limita((s - 5.2) / .75));
      const c = camera(LADO[0] * (1 - fecha), LADO[1] * (1 - fecha));
      cubos.forEach((q, k) => {
        const e = suave(limita((s - PASSO[k] + .42 - (k % 3) * .04) / .32));
        q.a = e;
        q.p = add(V[k], mul(U0, (1 - e) * 4));
        q.luz = destaque === 6 || PASSO[k] === destaque ? .42 : 0;
      });
      const agora = fecha >= .999;
      if (agora && !fechado && !calmo) {
        varre = { x: 0, w: palco.w * .07, k: .85 };
        gsap.to(varre, { x: palco.w, duration: .8, onComplete: () => { varre = null; } });
        som.acorde([392, 494, 587]);
      }
      fechado = agora;
      palco.limpar();
      desenhar(palco.x, cubos, c, entre(vl, vf, fecha), { fechado: agora, varre });
      if (agora) {
        const casa = casaDaPeca(vista(vf), c);
        pintarPeca(palco.x, casa);
      }
    });
  }

  /* ---------- setores: os mesmos doze cubos mudam de forma ---------- */
  // 'parede' desenha a forma linha a linha, de cima para baixo (z para cima)
  const parede = linhas => linhas.flatMap((l, r) => [...l].flatMap((ch, c) => (ch === '#' ? [[0, c, linhas.length - 1 - r]] : [])));
  const FORMAS = {
    saude: parede(['....#....', '....#....', '...#.#...', '##.#.#.##', '.....#...', '.....#...']),
    educacao: [0, 1].flatMap(x => [0, 1, 2].flatMap(y => Array.from({ length: y + 1 }, (_, z) => [x, y, z]))),
    // cifrão: um S de dez cubos e a haste, que aparece em cima e embaixo (meio cubo fora da grade, para ficar no centro)
    financas: [...parede(['.###', '#...', '.##.', '...#', '###.']), [0, 1.5, 5], [0, 1.5, -1]],
    inovacao: [1, 2].flatMap(d => [[d, 0, 0], [-d, 0, 0], [0, d, 0], [0, -d, 0], [0, 0, d], [0, 0, -d]]),
    aero: parede(['..#..', '.###.', '.###.', '#.#.#', '#...#']), // foguete
    games: parede(['..##..', '.####.', '##..##', '.#..#.']), // o invasor dos fliperamas
  };
  const NOMES = {
    simbolo: 'O símbolo da Véritas', saude: 'Saúde: um pulso', educacao: 'Educação: uma escada',
    financas: 'Finanças: um cifrão', inovacao: 'Inovação: uma faísca', aero: 'Aeroespacial: um foguete', games: 'Games: um invasor de fliperama',
  };
  const NOTAS = { saude: [392, 494, 659], educacao: [330, 415, 554], financas: [294, 370, 494], inovacao: [440, 554, 740], aero: [262, 392, 587], games: [349, 440, 698] };

  // de onde se olha cada forma: [azimute, elevação, rolagem]
  const OLHAR = {
    simbolo: [45, 35.264, Math.PI / 2], saude: [14, 20, 0], educacao: [32, 30, 0], financas: [14, 20, 0],
    inovacao: [45, 35.264, 0], aero: [14, 20, 0], games: [14, 26, 0],
  };

  function setores() {
    const palco = new Palco($('#setores-cv')), area = palco.cv.parentElement, secao = $('#setores');
    const legenda = $('.forma'), itens = $$('.lista li');
    const cubos = cubosDoV();
    const est = { az: 45, el: 35.264, rolar: Math.PI / 2, paleta: 0, peca: 0 }; // peca: 0 = paira; 1 = voltou ao 12º cubo
    const pontos = n => (n === 'simbolo' ? V : FORMAS[n]);
    const enquadre = n => ajuste(pontos(n), camAE(...OLHAR[n]), palco.w, palco.h * .94, n === 'simbolo' ? .7 : .8);
    let nome = 'simbolo', v = null, tweens = [];
    palco.aoMedir = () => { v = enquadre(nome); };
    palco.medir();
    const giro = { g: 0, t: 0 }, meta = { g: 0, t: 0 };

    function ir(n) {
      if (n === nome || !v) return;
      nome = n;
      tweens.forEach(t => t.kill());
      tweens = [];
      const destino = pontos(n), livres = destino.map((_, i) => i);
      const alvo = cubos.map((q, k) => {
        if (n === 'simbolo') return destino[k]; // o 12º volta ao seu lugar no V
        let melhor = 0;
        livres.forEach((i, j) => { if (Math.hypot(...sub(destino[i], q.p)) < Math.hypot(...sub(destino[livres[melhor]], q.p))) melhor = j; });
        return destino[livres.splice(melhor, 1)[0]];
      });
      const dur = calmo ? .001 : .75;
      cubos.forEach((q, k) => {
        const de = [...q.p], o = { t: 0 };
        tweens.push(gsap.to(o, {
          t: 1, duration: dur, delay: calmo ? 0 : k * .025,
          onUpdate: () => { q.p = add(lerp3(de, alvo[k], o.t), mul(camAE(est.az, est.el, est.rolar).u, Math.sin(Math.PI * o.t) * (calmo ? 0 : 1.8))); },
          onComplete: () => { q.p = [...alvo[k]]; },
        }));
      });
      const [az, el, rolar] = OLHAR[n];
      tweens.push(gsap.to(est, { az, el, rolar, paleta: n === 'simbolo' ? 0 : 1, peca: n === 'simbolo' ? 0 : 1, duration: dur }));
      tweens.push(gsap.to(cubos[11], { corte: n === 'simbolo' ? 1 : 0, duration: dur * .7, delay: calmo ? 0 : .25 }));
      const de = v, para = enquadre(n), o = { t: 0 };
      tweens.push(gsap.to(o, { t: 1, duration: dur, onUpdate: () => { v = entre(de, para, o.t); } }));
      itens.forEach(li => {
        const b = $('button', li), sim = b.dataset.setor === n;
        li.toggleAttribute('data-on', sim);
        b.setAttribute('aria-pressed', sim);
      });
      legenda.textContent = NOMES[n];
      if (n !== 'simbolo') som.acorde(NOTAS[n]);
    }
    itens.forEach(li => {
      const b = $('button', li);
      // pointermove (e não pointerenter): rolar a página não deve trocar a escolha de quem usa o teclado
      if (fino) b.addEventListener('pointermove', () => ir(b.dataset.setor));
      b.addEventListener('focus', () => ir(b.dataset.setor));
      b.addEventListener('click', () => ir(b.dataset.setor));
    });
    if (fino) secao.addEventListener('pointerleave', () => ir('simbolo'));

    area.addEventListener('pointermove', e => {
      const r = area.getBoundingClientRect();
      meta.g = ((e.clientX - r.left) / r.width - .5) * .9;
      meta.t = ((e.clientY - r.top) / r.height - .5) * .6;
    });
    area.addEventListener('pointerleave', () => { meta.g = meta.t = 0; });
    area.addEventListener('click', () => {
      if (calmo) return;
      cubos.forEach((q, k) => {
        const de = [...q.p], longe = add(de, [Math.sin(k * 9.1) * 3, Math.cos(k * 4.3) * 3, Math.sin(k * 2.7) * 3]), o = { t: 0 };
        tweens.push(gsap.to(o, { t: 1, duration: .42, yoyo: true, repeat: 1, ease: 'power2.out', onUpdate: () => { q.p = lerp3(de, longe, o.t); }, onComplete: () => { q.p = de; } }));
      });
      som.nota(180, .5, .06);
    });

    quadros.push(() => {
      if (!palco.visivel || !v) return;
      giro.g += (meta.g - giro.g) * .08; giro.t += (meta.t - giro.t) * .08;
      if (!meta.g && !meta.t && Math.hypot(giro.g, giro.t) < .006) giro.g = giro.t = 0;
      const c = camAE(est.az + giro.g * 36, est.el + giro.t * 26, est.rolar), vv = vista(v);
      palco.limpar();
      desenhar(palco.x, cubos, c, vv, { paleta: est.paleta, fechado: nome === 'simbolo' && !giro.g && !giro.t && est.peca < .001 });
      if (est.peca < .99) {
        const casa = casaDaPeca(vv, c), volta = vv.p(cubos[11].p, c), e = est.peca;
        pintarPeca(palco.x, { x: lerp(casa.x, volta[0], e), y: lerp(casa.y, volta[1], e), u: casa.u }, 1 - e * e);
      }
    });
  }

  /* ---------- parceria: aproximar as vigas até o produto nascer ---------- */
  function parceria(fundo) {
    const area = $('.palco-parc'), palco = new Palco($('#parc-cv')), barra = $('#aproximar');
    const rotulos = Object.fromEntries($$('.rotulo', area).map(r => [r.dataset.r, r]));
    const GRUPO = [0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2]; // 0 dor (direita), 1 engenharia (esquerda), 2 produto
    const cubos = cubosDoV();
    let vl, vf;
    palco.aoMedir = () => {
      const folga = palco.w < 600 ? .56 : .76;
      vl = ajuste(V, camera(...LADO), palco.w, palco.h, folga); vf = ajuste(V, camera(), palco.w, palco.h, folga);
    };
    palco.medir();
    let meta = 0, k = 0, fechado = false, varre = null;
    area.addEventListener('pointermove', e => {
      const r = area.getBoundingClientRect();
      meta = limita(1.12 - Math.abs(e.clientX - r.left - r.width / 2) / (r.width / 2) * 1.25);
      barra.value = Math.round(meta * 100);
    });
    barra.addEventListener('input', () => { meta = barra.value / 100; });
    const centro = (ids, c, v) => ids.map(i => v.p(add(cubos[i].p, [.5, .5, .5]), c))
      .reduce((s, p, _, l) => [s[0] + p[0] / l.length, s[1] + p[1] / l.length], [0, 0]);
    const por = (r, [x, y], dx, dy, op) => {
      const w = r.offsetWidth / 2 + 4;
      r.style.transform = `translate(${limita(x + dx, w, palco.w - w)}px, ${limita(y + dy, 14, palco.h - 14)}px)`;
      r.style.opacity = op;
    };
    quadros.push(() => {
      if (!palco.visivel || !vl) return;
      k += (meta - k) * (calmo ? 1 : .09);
      const junta = suave(limita(k / .7)), fecha = suave(limita((k - .72) / .24));
      const c = camera(LADO[0] * (1 - fecha), LADO[1] * (1 - fecha)), v = entre(vl, vf, fecha);
      const afasta = Math.min(palco.w * .24, 260) / v.s;
      cubos.forEach((q, i) => {
        if (GRUPO[i] < 2) q.p = add(V[i], mul(R0, (GRUPO[i] ? -1 : 1) * afasta * (1 - junta)));
        else {
          const e = suave(limita((k - .58 - (i - 9) * .06) / .12));
          q.a = e; q.p = add(V[i], mul(c.u, (1 - e) * 3));
        }
      });
      const agora = k > .975;
      if (agora && !fechado && !calmo) {
        varre = { x: 0, w: palco.w * .08, k: .85 };
        gsap.to(varre, { x: palco.w, duration: .8, onComplete: () => { varre = null; } });
        const r = palco.cv.getBoundingClientRect();
        fundo.onda(r.left + r.width / 2, r.top + r.height / 2);
        som.acorde([440, 554, 659, 880]);
      }
      fechado = agora;
      palco.limpar();
      desenhar(palco.x, cubos, c, v, { fechado: agora, varre });
      por(rotulos.dor, centro([0, 1, 2, 3], c, v), 92, 34, 1);
      por(rotulos.eng, centro([5, 6, 7, 8], c, v), -112, 34, 1);
      por(rotulos.prod, centro([9, 10, 11], c, v), 0, -58, cubos[9].a);
    });
  }

  /* ---------- ângulo: a frase só fecha vista do ponto certo (o circunflexo do "â") ---------- */
  function angulo(fundo) {
    const sec = $('#angulo'), h2 = $('#frase'), dica = $('#angulo-dica'), ajuda = $('#alinhar');
    if (calmo) { dica.textContent = 'A Véritas acha o ângulo.'; ajuda.hidden = true; return; }
    const frase = h2.textContent.trim();
    h2.setAttribute('aria-label', frase);
    h2.innerHTML = `<span aria-hidden="true">${frase.split(' ').map(p => `<span class="palavra">${[...p].map(ch => `<span class="solta">${ch}</span>`).join('')}</span>`).join(' ')}</span>`;
    const letras = $$('.solta', h2), marca = letras.find(l => l.textContent === 'â') || letras[0];
    // cada letra tem uma profundidade: umas andam com o olhar, outras contra
    const prof = letras.map((_, i) => { const s = Math.sin((i + 1) * 12.9898) * 43758.5453, r = (s - Math.floor(s)) * 2 - 1; return (r < 0 ? -1 : 1) * (.3 + .7 * Math.abs(r)); });
    const vira = letras.map((_, i) => Math.sin((i + 1) * 78.233) * .06);
    let casa = [0, 0], alvo = [540, -260], preso = null, colado = false, achou = false, sujo = true;
    const at = [...alvo];
    const medir = () => {
      letras.forEach(l => { l.style.transform = ''; });
      const s = sec.getBoundingClientRect(), m = marca.getBoundingClientRect();
      casa = [m.left + m.width / 2 - s.left, m.top + m.height * .22 - s.top];
      sujo = true;
    };
    document.fonts.ready.then(medir);
    addEventListener('resize', () => requestAnimationFrame(medir));
    if (fino) sec.addEventListener('pointermove', e => {
      if (preso && Math.hypot(e.clientX - preso[0], e.clientY - preso[1]) < 90) return;
      preso = null;
      const s = sec.getBoundingClientRect();
      alvo = [e.clientX - s.left - casa[0], e.clientY - s.top - casa[1]];
    });
    else dica.textContent = 'Role devagar. No meio da tela, a frase fecha.';
    ajuda.addEventListener('click', e => { preso = [e.clientX, e.clientY]; });
    quadros.push(() => {
      const s = sec.getBoundingClientRect();
      if (s.bottom < 0 || s.top > innerHeight) return;
      if (!fino && !preso) { const p = (s.top + s.height / 2 - innerHeight / 2) / innerHeight; alvo = [p * 900, p * 520]; }
      const d = Math.hypot(alvo[0], alvo[1]);
      if (!colado && (preso || d < 44)) {
        colado = true;
        if (!achou) {
          achou = true;
          dica.textContent = 'Achou. A Véritas faz isso com o impossível.';
          fundo.onda(s.left + casa[0], s.top + casa[1]);
          som.acorde([523, 659, 784, 1047]);
        }
        h2.classList.remove('fechou'); void h2.offsetWidth; h2.classList.add('fechou');
      } else if (colado && !preso && d > 120) colado = false;
      const para = colado ? [0, 0] : alvo;
      at[0] += (para[0] - at[0]) * .12; at[1] += (para[1] - at[1]) * .12;
      if (!sujo && Math.abs(para[0] - at[0]) + Math.abs(para[1] - at[1]) < .05) return;
      sujo = false;
      const longe = limita(Math.hypot(at[0], at[1]) / 520);
      h2.style.setProperty('--foco', (1 - longe).toFixed(3));
      letras.forEach((l, i) => {
        l.style.transform = `translate(${(at[0] * prof[i] * .85).toFixed(1)}px, ${(at[1] * prof[i] * .85).toFixed(1)}px) rotate(${(at[0] * vira[i]).toFixed(2)}deg) scale(${(1 + prof[i] * longe * .3).toFixed(3)})`;
      });
    });
  }

  /* ---------- rodapé: as letras sobem como teclas ---------- */
  function rodape() {
    const svg = $('.marca-grande'), [x, y, w, h] = D.logo.vb;
    svg.setAttribute('viewBox', `${x} ${y - 40} ${w} ${h + 40}`);
    svg.innerHTML = `<g class="simbolo">${D.logo.simbolo}</g>${D.letras.map(d => `<path class="l" fill="#F4F3FB" d="${d}"/>`).join('')}<path class="acento" fill="#8572FF" d="${D.acento}"/>`;
    if (calmo) return;
    const letras = $$('.l', svg), acento = $('.acento', svg), sim = $('.simbolo', svg);
    const meio = el => { const b = el.getBBox(); return b.x + b.width / 2; };
    let centros, cAcento, cSim;
    const mover = [...letras, acento].map(el => gsap.quickTo(el, 'y', { duration: .35, ease: 'power3' }));
    const girar = gsap.quickTo(acento, 'rotation', { duration: .35, ease: 'power3' });
    const escalar = gsap.quickTo(sim, 'y', { duration: .35, ease: 'power3' });
    gsap.set(acento, { transformOrigin: '50% 50%' });
    const pe = svg.parentElement;
    pe.addEventListener('pointermove', e => {
      centros ||= letras.map(meio); cAcento ??= meio(acento); cSim ??= meio(sim);
      const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
      centros.forEach((c, i) => mover[i](-34 * suave(limita(1 - Math.abs(p.x - c) / 120))));
      const k = suave(limita(1 - Math.abs(p.x - cAcento) / 140));
      mover[letras.length](-44 * k); girar(-10 * k);
      escalar(-30 * suave(limita(1 - Math.abs(p.x - cSim) / 180)));
    });
    pe.addEventListener('pointerleave', () => { mover.forEach(m => m(0)); girar(0); escalar(0); });
  }

  /* ---------- a experiência Véritas ----------
     Um V amarelo puro sobre o preto absoluto, por 20 s. A tela apaga e o V fica no olho, em azul estígio:
     uma cor que nenhuma tela mostra. Quando ela some, um documentário de doze frases conta o que houve.
     Três impossíveis juntos: o objeto (Penrose), a cor (estígio) e o som (um tom que sobe sem parar). */
  function estigio(topo) {
    const abrir = $('#estigio-abrir'), aviso = $('#estigio-aviso'), dlg = $('#estigio'), sair = $('#estigio-sair');
    if (!dlg.showModal) { abrir.hidden = aviso.hidden = true; return; }
    const texto = $('#estigio-texto'), conta = $('#estigio-conta'), sumiu = $('#estigio-sumiu');
    const rolo = $('.doc-texto', dlg), doc = $('#estigio-doc'), pausa = $('#estigio-pausa');
    const AMARELO = 20, ESPERA = 3, LIMITE = 45; // segundos: o gatilho, o silêncio antes do aviso, a espera máxima pelo sinal
    const agora = () => performance.now();
    let relogio = 0, fim = 0, corte = 0, pronto = false, comSom = false, durou = null, passo = 0, proxima = 0, roteiro = [];
    let pausado = false, chegou = false; // chegou = a experiência foi até o fim (e não saiu pelo botão)

    // a marca inteira, para a tela de passagem do fim
    const [lx, ly, lw, lh] = D.logo.vb, logo = $('.volta-logo', dlg);
    logo.setAttribute('viewBox', `${lx} ${ly} ${lw} ${lh}`);
    logo.innerHTML = `${D.logo.simbolo}<path fill="#F4F3FB" d="${D.letras.join('')}"/><path fill="#8572FF" d="${D.acento}"/>`;

    // o símbolo em uma cor só e, no vão do meio, o ponto branco que segura o olhar
    const { larg, alt, faces } = D.mono, simbolo = $('.v-exp', dlg);
    simbolo.setAttribute('viewBox', `-6 -6 ${larg + 12} ${alt + 12}`);
    simbolo.innerHTML = `${faces.map(d => `<path d="${d}"/>`).join('')}<circle cx="${larg / 2}" cy="${alt * 7 / 18}" r="1.7"/>`;

    // o documentário: doze frases, uma por peça do V. h = capítulo, p = frase, r = registro, a = assinatura
    const escrever = () => {
      const dia = new Date(), tempo = durou ? `${durou} segundos` : 'alguns segundos';
      const hora = dia.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
      return [
        [['h', 'O que aconteceu'], ['p', 'Você olhou para um V amarelo por vinte segundos.']],
        [['p', 'A visão trabalha com pares de opostos. O par do amarelo é o azul.']],
        [['p', 'As células que respondem ao amarelo trabalharam sem parar. Cansaram.']],
        [['p', 'Quando a tela apagou, o lado do azul respondeu sozinho, no escuro.']],
        [['p', 'Você viu um V azul, tão escuro quanto o preto. O amarelo era agudo. Esse azul é grave.']],
        [['p', 'O nome dessa cor é azul estígio. Nenhuma luz produz. Nenhuma tela mostra. Nenhuma tinta imprime.']],
        [['p', `Ela existiu por ${tempo}. Só em você.`],
          ['r', `Registro de ${dia.toLocaleDateString('pt-BR')}, ${hora}. Azul visto por ${tempo}. Uma testemunha: você.`]],
        [['h', 'Por que isso é a Véritas'], ['p', 'Não quebramos nenhuma lei da física. A tela continua sem conseguir mostrar essa cor.']],
        [['p', 'Mudamos o caminho: usamos os seus olhos. O impossível era o limite da tela, não o seu.']],
        [['p', 'Todo negócio tem um limite assim. Alguém diz: não dá. É a verdade técnica da empresa.']],
        [['p', 'A Véritas estuda o setor, acha o caminho que faltava e constrói o produto, com quem vive a dor.']],
        [['p', 'O impossível acabou de acontecer em você. O próximo pode acontecer no seu negócio.'], ['a', 'Véritas.\nEngenharia do impossível.']],
      ];
    };

    // som: no amarelo, um tom que sobe sem nunca chegar (ilusão de Shepard, o Penrose do ouvido); no azul, um grave parado
    const ESCALA = [110, 123.47, 138.59, 164.81, 185, 220, 246.94, 277.18, 329.63, 369.99, 440, 554.37];
    const audio = {
      ac: null, saida: null, vozes: [], fixos: [], drone: null, t0: 0,
      abrir() {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        this.ac = som.ac ||= new AC();
        this.ac.resume();
        this.saida = this.ac.createGain();
        this.saida.gain.value = .6;
        this.saida.connect(this.ac.createDynamicsCompressor()).connect(this.ac.destination);
      },
      subir() {
        if (!this.saida) return;
        this.t0 = this.ac.currentTime;
        this.vozes = Array.from({ length: 9 }, () => {
          const o = this.ac.createOscillator(), g = this.ac.createGain();
          g.gain.value = 0;
          o.connect(g).connect(this.saida);
          o.start();
          return { o, g };
        });
      },
      atualizar() { // cada voz sobe uma oitava a cada 10 s; some no agudo e renasce no grave
        if (!this.vozes.length) return;
        const dt = this.ac.currentTime - this.t0, entra = Math.min(1, dt / 3);
        this.vozes.forEach(({ o, g }, i) => {
          const x = ((i + dt / 10) % 9) / 9;
          o.frequency.value = 27.5 * 2 ** (x * 9);
          g.gain.value = .1 * entra * Math.sin(Math.PI * x) ** 2;
        });
      },
      cortar() { // o amarelo se cala de uma vez; meio segundo depois, o azul chega grave, com um sino surdo
        if (!this.saida) return;
        const { ac, saida } = this, t = ac.currentTime;
        this.vozes.forEach(({ o, g }) => { g.gain.setTargetAtTime(0, t, .012); o.stop(t + .25); });
        this.vozes = [];
        const filtro = ac.createBiquadFilter(), g = this.drone = ac.createGain();
        filtro.type = 'lowpass';
        filtro.frequency.value = 420;
        g.gain.setValueAtTime(0, t + .45);
        g.gain.linearRampToValueAtTime(.5, t + 2.6);
        filtro.connect(g).connect(saida);
        // 55 Hz e 55,45 Hz batem devagar, como um pulso; a oitava e a quinta fazem o grave soar em caixas pequenas
        [[55, 'triangle', 1], [55.45, 'triangle', 1], [110, 'sine', .5], [164.81, 'sine', .25]].forEach(([f, tipo, k]) => {
          const o = ac.createOscillator(), v = ac.createGain();
          o.type = tipo;
          o.frequency.value = f;
          v.gain.value = k;
          o.connect(v).connect(filtro);
          o.start(t + .45);
          this.fixos.push(o);
        });
        [220, 331, 607, 1190].forEach((f, i) => this.nota(f, 5 - i, .07 / (i + 1), .45));
      },
      nota(f, dur = 1.6, ganho = .06, atraso = 0) {
        if (!this.saida) return;
        const o = this.ac.createOscillator(), g = this.ac.createGain(), t = this.ac.currentTime + atraso;
        o.frequency.value = f;
        g.gain.setValueAtTime(.0001, t);
        g.gain.exponentialRampToValueAtTime(ganho, t + .015);
        g.gain.exponentialRampToValueAtTime(.0001, t + dur);
        o.connect(g).connect(this.saida);
        o.start(t);
        o.stop(t + dur + .05);
      },
      baixar() { this.drone?.gain.setTargetAtTime(.2, this.ac.currentTime, .6); }, // o grave fica ao fundo da narração
      fechar() {
        if (!this.saida) return;
        const { saida } = this, t = this.ac.currentTime;
        saida.gain.setTargetAtTime(0, t, .08);
        for (const o of [...this.vozes.map(v => v.o), ...this.fixos]) try { o.stop(t + .5); } catch { /* já parou */ }
        setTimeout(() => saida.disconnect(), 700);
        this.saida = this.drone = null;
        this.vozes = [];
        this.fixos = [];
      },
    };

    // o V do documentário: uma peça por frase
    const palco = new Palco($('#estigio-v')), cubos = cubosDoV();
    let v = null;
    palco.aoMedir = () => { v = vista(ajuste(V, camera(), palco.w, palco.h, .7)); v.oy += palco.h * .09; };
    quadros.push(() => {
      if (!dlg.open) return;
      audio.atualizar();
      if (dlg.dataset.fase !== 'doc' || !v) return;
      const inteiro = passo === cubos.length && cubos[11].a === 1;
      palco.limpar();
      desenhar(palco.x, cubos, camera(), v, { fechado: inteiro });
      if (inteiro) pintarPeca(palco.x, casaDaPeca(v, camera()));
    });

    const vibrar = p => { if (comSom) navigator.vibrate?.(p); }; // no celular, o corpo também sente o corte
    const fase = f => { dlg.dataset.fase = f; };
    const comecar = ligado => {
      comSom = ligado;
      audio.fechar();
      if (comSom) { audio.abrir(); audio.subir(); }
      fase('amarelo');
      fim = agora() + AMARELO * 1000;
      texto.textContent = 'Olhe para o ponto branco. Não mexa os olhos.';
      sumiu.hidden = true;
      dlg.focus();
    };
    const apagar = () => { // corte seco: o V some da tela e continua no olho
      fase('azul');
      corte = agora();
      pronto = false;
      texto.textContent = '';
      audio.cortar();
      vibrar(70);
    };
    const revelar = () => { // cada frase acende uma peça e toca uma nota; a décima segunda fecha o V
      if (!calmo) $$('p', doc).forEach(p => p.classList.add('passou'));
      let letras = 0;
      for (const [tipo, frase] of roteiro[passo]) {
        const el = document.createElement(tipo === 'h' ? 'h3' : 'p');
        if (tipo === 'r') el.className = 'registro';
        if (tipo === 'a') el.className = 'assina';
        if (tipo === 'p') { // uma oração por linha, como legenda de filme
          el.className = 'fala';
          for (const oracao of frase.match(/[^.]+\./g)) el.append(Object.assign(document.createElement('span'), { textContent: `${oracao.trim()} ` }));
        } else el.textContent = frase;
        doc.append(el);
        letras += frase.length;
      }
      if (calmo) cubos[passo].a = 1;
      else {
        gsap.fromTo(cubos[passo], { a: 0, luz: .9 }, { a: 1, luz: 0, duration: .7, ease: 'power2.out' });
        audio.nota(ESCALA[passo]);
        rolo.scrollTo({ top: rolo.scrollHeight, behavior: 'smooth' }); // a frase nova chega sempre no mesmo ponto da tela
      }
      passo++;
      proxima = agora() + 1500 + letras * 42; // tempo de leitura
      if (passo < roteiro.length) return;
      [220, 277.18, 329.63, 440].forEach(f => audio.nota(f, 4.5, .05, .25));
      vibrar([40, 90, 40]);
    };
    const narrar = segundos => {
      durou = segundos;
      roteiro = escrever();
      passo = 0;
      proxima = agora() + 900;
      doc.textContent = '';
      cubos.forEach(q => { q.a = 0; q.luz = 0; });
      fase('doc');
      audio.baixar();
      continuar();
      rolo.scrollTop = 0;
      rolo.focus();
      abrir.lastChild.textContent = 'Viver de novo';
      aviso.textContent = durou ? `Você viu o azul estígio por ${durou} segundos.` : 'Você viu o azul estígio.';
      if (!calmo) return;
      while (passo < roteiro.length) revelar(); // sem movimento: o texto vem inteiro, com tempo para ler tudo
      proxima = agora() + 1500 * roteiro.length + doc.textContent.length * 42;
    };
    const voltar = () => { // fim do filme: uma passagem rápida e a página inicial, sem esperar clique
      fase('volta');
      fim = agora() + 1600;
      $('#estigio-volta').textContent = 'Voltando ao início';
      audio.drone?.gain.setTargetAtTime(0, audio.ac.currentTime, .35);
    };
    // quem rola o texto para reler pausa a narração; um toque (ou espaço) continua
    const pausar = () => {
      if (dlg.dataset.fase !== 'doc' || pausado) return;
      pausado = true;
      pausa.textContent = 'Pausado. Toque na tela ou aperte espaço para continuar.';
    };
    const continuar = () => { pausado = false; pausa.textContent = ''; };
    const sinal = () => { if (dlg.dataset.fase === 'azul' && pronto) narrar(Math.round((agora() - corte) / 1000)); };
    const adiantar = () => { if (dlg.dataset.fase === 'doc') { continuar(); proxima = 0; } else sinal(); };
    const tique = () => {
      const f = dlg.dataset.fase, t = agora();
      if (f === 'amarelo') {
        conta.textContent = Math.max(0, Math.ceil((fim - t) / 1000));
        if (t >= fim) apagar();
      } else if (f === 'azul') {
        if (!pronto && t - corte > ESPERA * 1000) { // primeiro, só o preto e a cor; depois, o aviso
          pronto = true;
          texto.textContent = 'Piscar traz a cor de volta. Quando ela sumir de vez, toque na tela ou aperte espaço.';
          sumiu.hidden = false;
          sumiu.focus();
        }
        if (t - corte > LIMITE * 1000) narrar(null);
      } else if (f === 'doc' && !pausado && t >= proxima) {
        if (passo < roteiro.length) revelar(); else voltar();
      } else if (f === 'volta' && t >= fim) {
        chegou = true;
        scrollTo(0, 0); // a página inicial já espera no topo, por trás
        dlg.close();
      }
    };
    abrir.addEventListener('click', () => {
      fase('intro');
      texto.textContent = '';
      sumiu.hidden = true;
      dlg.showModal();
      som.abafar(true); // a experiência tem o som dela
      relogio = setInterval(tique, 100);
    });
    $('#estigio-som').addEventListener('click', () => comecar(true));
    $('#estigio-mudo').addEventListener('click', () => comecar(false));
    sumiu.addEventListener('click', sinal);
    sair.addEventListener('click', () => dlg.close());
    // tocar em qualquer lugar (ou a barra de espaço): avisa que a cor sumiu, ou adianta a narração
    dlg.addEventListener('click', e => { if (!e.target.closest('button, a')) adiantar(); });
    dlg.addEventListener('close', () => { // também vale para a tecla Esc
      clearInterval(relogio);
      audio.fechar();
      som.abafar(false);
      document.body.classList.add('voltando');
      setTimeout(() => document.body.classList.remove('voltando'), 900);
      if (!chegou) { abrir.focus({ preventScroll: true }); return; } // saiu antes do fim: volta para onde estava
      chegou = false;
      topo.entrar(); // a página inicial abre de novo, do começo
      abrir.focus({ preventScroll: true });
    });
    // enquanto o olho precisa ficar parado, nada rola: nem a experiência, nem a página por trás
    const parado = () => ['amarelo', 'azul'].includes(dlg.dataset.fase);
    for (const tipo of ['wheel', 'touchmove']) dlg.addEventListener(tipo, e => { if (parado()) e.preventDefault(); else pausar(); }, { passive: false });
    dlg.addEventListener('keydown', e => {
      if (e.key === ' ' && !e.target.closest('button, a')) { e.preventDefault(); adiantar(); }
      if (['ArrowUp', 'PageUp', 'Home'].includes(e.key)) pausar();
      if (parado() && ['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End'].includes(e.key)) e.preventDefault();
    });
  }

  /* ---------- navegação ---------- */
  function navegacao() {
    const links = $$('nav a');
    const olho = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      links.forEach(a => (a.hash === `#${e.target.id}` ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
    }), { rootMargin: '-45% 0px -50% 0px' });
    $$('main > section, main > .pin-spacer > section').forEach(s => olho.observe(s));
    document.addEventListener('click', e => {
      const a = e.target.closest('a[href^="#"]');
      const alvo = a && $(a.getAttribute('href'));
      if (!alvo) return;
      e.preventDefault();
      const fixo = ScrollTrigger.getAll().find(t => t.trigger === alvo && t.pin);
      scrollTo({ top: fixo ? fixo.start : alvo.getBoundingClientRect().top + scrollY, behavior: calmo ? 'auto' : 'smooth' });
      if (a.classList.contains('pular')) alvo.querySelector('a,button,canvas')?.focus({ preventScroll: true });
    });
  }

  //PARTES

  titulo();
  const fundo = campo();
  ponteiro();
  magneticos();
  const topo = heroi(fundo);
  verdades();
  metodo();
  setores();
  parceria(fundo);
  angulo(fundo);
  desenho(fundo);
  pista(fundo);
  contato();
  rodape();
  navegacao();
  estigio(topo);
  mapa();
  teclas(fundo);
  rolagem(fundo);
  porta(topo);
  document.fonts.ready.then(() => ScrollTrigger.refresh());
  window.__veritas = { pronto: true }; // usado pelos testes
})();
