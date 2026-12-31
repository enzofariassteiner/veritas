  /* ---------- contato: não há. O botão foge do ponteiro e o V fica selado em gelo ----------
     A seção abre por uma janela com a forma do acento, que cresce com a rolagem. */
  function contato() {
    const sec = $('#contato'), area = $('.fuga', sec), caixa = $('.fujao', sec), botao = $('#fugir'), fala = $('#fuga-fala');
    const FALAS = ['Quase.', 'Não adianta.', 'A Véritas não é contatada.', 'Ela entra em contato com os negócios certos. Se o seu for um deles, você vai saber.'];
    const FIM = [220, 277.18, 329.63, 440];
    let n = 0, ultima = 0;
    const acabou = () => n >= FALAS.length;
    const falar = () => {
      fala.textContent = FALAS[n++];
      som.nota(ESCALA[n + 3], .4, .05);
      if (!acabou()) return;
      botao.textContent = 'Nós entramos em contato';
      gsap.to(caixa, { x: 0, y: 0, duration: calmo ? 0 : .6, overwrite: true });
      som.acorde(FIM);
    };
    const fugir = (px, py) => { // pula para o ponto mais longe do ponteiro, entre oito sorteados
      const r = area.getBoundingClientRect(), b = botao.getBoundingClientRect(), mx = (r.width - b.width) / 2 - 10, my = (r.height - b.height) / 2 - 10;
      let melhor = [0, 0], longe = -1;
      for (let i = 0; i < 8; i++) {
        const c = [(Math.random() * 2 - 1) * mx, (Math.random() * 2 - 1) * my];
        const d = Math.hypot(r.left + r.width / 2 + c[0] - px, r.top + r.height / 2 + c[1] - py);
        if (d > longe) { longe = d; melhor = c; }
      }
      gsap.to(caixa, { x: melhor[0], y: melhor[1], duration: .28, ease: 'power3.out', overwrite: true });
      ultima = performance.now();
      falar();
    };
    area.addEventListener('pointermove', e => {
      if (acabou() || calmo || e.pointerType !== 'mouse' || performance.now() - ultima < 500) return;
      const b = botao.getBoundingClientRect();
      if (Math.hypot(e.clientX - b.left - b.width / 2, e.clientY - b.top - b.height / 2) < b.width / 2 + 40) fugir(e.clientX, e.clientY);
    });
    botao.addEventListener('click', e => { // toque, teclado ou um clique mais rápido que a fuga
      if (acabou()) som.acorde(FIM);
      else if (calmo) falar();
      else fugir(e.clientX, e.clientY);
    });
    // o V de gelo: dá para ver através dele; ele vira devagar com o ponteiro
    const palco = new Palco($('#contato-cv')), cubos = cubosDoV();
    let v = null, g = 0, t = 0;
    palco.aoMedir = () => { v = vista(ajuste(V, camera(), palco.w, palco.h, .72)); };
    palco.medir();
    quadros.push(() => {
      if (!palco.visivel || !v) return;
      const r = palco.cv.getBoundingClientRect();
      g += ((rato.on ? (rato.x - r.left) / r.width - .5 : 0) * .9 - g) * .06;
      t += ((rato.on ? (rato.y - r.top) / r.height - .5 : 0) * .5 - t) * .06;
      palco.limpar();
      desenhar(palco.x, cubos, camera(g, t), v, { gelo: true });
    });
    if (!calmo) gsap.fromTo(sec, { clipPath: 'polygon(54% 30%, 62% 50%, 54% 70%, 42% 70%)' }, {
      clipPath: 'polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)', ease: 'none',
      scrollTrigger: { trigger: sec, start: 'top 92%', end: 'top 25%', scrub: .5 },
    });
  }
