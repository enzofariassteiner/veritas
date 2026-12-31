  /* ---------- mapa: o V de doze peças é o mapa do site. Cada peça é um lugar e tem a sua nota ---------- */
  function mapa() {
    const dlg = $('#mapa'), abrir = $('#mapa-abrir'), lista = $('#mapa-lista');
    if (!dlg.showModal) { abrir.hidden = true; return; }
    const LUGARES = [['Início', '#inicio'], ['Reescrever', '#reescrever'], ['Método', '#metodo'], ['Setores', '#setores'], ['Parceria', '#parceria'],
      ['Ângulo', '#angulo'], ['Desenho', '#desenho'], ['Pista', '#pista'], ['Contato', '#contato'], ['Marca', '#marca'], ['Azul estígio', ''], ['Som', '']];
    lista.innerHTML = LUGARES.map(([nome, alvo]) => `<li>${alvo ? `<a href="${alvo}">${nome}</a>` : `<button type="button">${nome}</button>`}</li>`).join('');
    const itens = $$('a, button', lista), palco = new Palco($('#mapa-cv')), cubos = cubosDoV();
    let v = null, ativo = -1;
    palco.aoMedir = () => { v = vista(ajuste(V, camera(), palco.w, palco.h, .78)); };
    const acender = i => {
      if (i === ativo) return;
      ativo = i;
      itens.forEach((el, n) => el.toggleAttribute('data-on', n === i));
      if (i >= 0) som.nota(ESCALA[i], .6, .06);
    };
    itens.forEach((el, i) => { el.addEventListener('pointerenter', () => acender(i)); el.addEventListener('focus', () => acender(i)); });
    const peca = e => { // a peça mais perto do ponteiro
      const r = palco.cv.getBoundingClientRect(), cam = camera();
      const d = cubos.map(q => { const [x, y] = v.p(add(q.p, [.5, .5, .5]), cam); return Math.hypot(x + r.left - e.clientX, y + r.top - e.clientY); });
      const i = d.indexOf(Math.min(...d));
      return d[i] < v.s ? i : -1;
    };
    palco.cv.addEventListener('pointermove', e => { if (v) acender(peca(e)); });
    palco.cv.addEventListener('click', e => { if (v) itens[peca(e)]?.click(); });
    lista.addEventListener('click', e => {
      const i = itens.indexOf(e.target.closest('a, button'));
      if (i < 0) return;
      if (i === 11) { $('#som').click(); return; }
      dlg.close(); // os links seguem para a navegação da página
      if (i === 10) $('#estigio-abrir').click();
    });
    abrir.addEventListener('click', () => {
      const aqui = LUGARES.filter(([, alvo]) => alvo && $(alvo).getBoundingClientRect().top <= innerHeight / 2).length - 1;
      itens.forEach((el, n) => (n === aqui ? el.setAttribute('aria-current', 'location') : el.removeAttribute('aria-current')));
      dlg.showModal();
    });
    $('#mapa-fechar').addEventListener('click', () => dlg.close());
    quadros.push(() => {
      if (!dlg.open || !v) return;
      cubos.forEach((q, i) => { q.luz += ((i === ativo ? .75 : 0) - q.luz) * .2; });
      palco.limpar();
      desenhar(palco.x, cubos, camera(), v, { fechado: true });
    });
  }
