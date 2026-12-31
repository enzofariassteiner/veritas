  /* ---------- rolagem: a velocidade inclina os títulos, sopra o vento e empurra o campo;
     cada lugar muda o acorde da trilha; a interface tem o seu som ---------- */
  function rolagem(fundo) {
    const raiz = document.documentElement;
    let vel = 0, antes = 0;
    if (!calmo) ScrollTrigger.create({ start: 0, end: 'max', onUpdate: s => { vel = s.getVelocity(); } });
    quadros.push(() => {
      vel *= .9;
      const inclina = limita(vel / 900, -4, 4);
      if (Math.abs(inclina - antes) > .02) { antes = inclina; raiz.style.setProperty('--vel', inclina.toFixed(2)); }
      if (Math.abs(vel) > 300) fundo.vento(vel * .3);
      som.soprar(limita(Math.abs(vel) / 3200 + fundo.energia() * .5));
    });
    const lugares = $$('main > section, main > .pin-spacer > section');
    const olho = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) som.lugar(lugares.indexOf(e.target)); }), { rootMargin: '-45% 0px -50% 0px' });
    lugares.forEach(s => olho.observe(s));
    // interface: um tique ao chegar num controle, uma batida ao apertar
    let ultimo = null;
    document.addEventListener('pointerover', e => {
      const el = e.target.closest?.('a, button');
      if (el && el !== ultimo) som.nota(880 + el.textContent.length % 5 * 110, .05, .012);
      ultimo = el;
    });
    document.addEventListener('pointerdown', e => { if (e.target.closest?.('a, button')) som.nota(98, .16, .05); });
  }

  /* ---------- porta: o site toca, então a entrada pergunta se é com som ---------- */
  function porta(topo) {
    const dlg = $('#porta');
    if (!dlg.showModal) { topo.entrar(); return; }
    const [x, y, w, h] = D.logo.vb, logo = $('.volta-logo', dlg);
    logo.setAttribute('viewBox', `${x} ${y} ${w} ${h}`);
    logo.innerHTML = `${D.logo.simbolo}<path fill="#F4F3FB" d="${D.letras.join('')}"/><path fill="#8572FF" d="${D.acento}"/>`;
    $('#porta-som').addEventListener('click', () => { porSom(true); dlg.close(); });
    $('#porta-mudo').addEventListener('click', () => dlg.close());
    dlg.addEventListener('close', () => { // Esc também entra, sem som
      document.body.classList.add('voltando');
      setTimeout(() => document.body.classList.remove('voltando'), 900);
      topo.entrar();
    });
    dlg.showModal();
  }
