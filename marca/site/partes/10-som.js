  /* ---------- som: um motor só. Notas, fundo, vento, motor e sons de interface saem pelo mesmo
     barramento, e um analisador entrega o espectro para o campo dançar ---------- */
  // Tudo no mesmo tom: dó maior de cinco notas (dó, ré, mi, sol, lá), afinado em lá = 444 Hz.
  // Assim o 528 (atração) e o 888 (prosperidade) são notas da escala, e nenhum som do site briga com o fundo.
  const ESCALA = [111, 132, 148.5, 166.5, 198, 222, 264, 297, 333, 396, 444, 528];
  const GRAUS = [1, 9 / 8, 333 / 264, 3 / 2, 222 / 132, 2].map(Math.log2);
  // A nota que acende em cada lugar da página. Sol (396, 792) ficou de fora: fica a um tom do lá do fundo,
  // e duas notas puras a um tom uma da outra soam como sinal de alerta.
  const CORES = [528, 333, 666, 264];
  const som = {
    on: false, ac: null, bus: null, ana: null, bins: null, fundoG: null, cores: null, vento: null, carro: null, sopro: 0,
    afinar(f) { // leva qualquer frequência à nota mais próxima da escala
      const n = Math.log2(f / 132), oitava = Math.floor(n), resto = n - oitava;
      return 132 * 2 ** (oitava + GRAUS.reduce((a, g) => (Math.abs(g - resto) < Math.abs(a - resto) ? g : a)));
    },
    abrir() {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return false;
      const a = this.ac ||= new AC();
      a.resume();
      if (this.bus) return true;
      this.bus = a.createGain();
      this.ana = a.createAnalyser();
      this.ana.fftSize = 128;
      this.bins = new Uint8Array(this.ana.frequencyBinCount);
      this.bus.connect(this.ana).connect(a.destination);
      // fundo: um acorde parado e macio, grave. 528 Hz é a frequência ligada à atração; 888 Hz, à prosperidade.
      // As outras notas (132, 198, 264, 444) são da mesma família e deixam as duas redondas.
      // Cada nota tem duas vozes quase iguais, que ondulam devagar, e respira no seu próprio tempo.
      // Sai fora do analisador, para o campo não ficar agitado o tempo todo.
      this.fundoG = a.createGain(); this.fundoG.gain.value = 0;
      const macio = a.createBiquadFilter();
      macio.type = 'lowpass'; macio.frequency.value = 1400;
      macio.connect(this.fundoG).connect(a.destination);
      const voz = (f, forca, tempo, saida = macio) => {
        const g = a.createGain(), mare = a.createOscillator(), vai = a.createGain(), o = a.createOscillator(), par = a.createOscillator(), meio = a.createGain();
        g.gain.value = forca * .7; vai.gain.value = forca * .3; meio.gain.value = .5;
        mare.frequency.value = 1 / tempo; mare.connect(vai).connect(g.gain);
        // a segunda voz fica uma fração de hertz acima: a nota cresce e some em ondas de 8 a 23 segundos.
        // Mais rápido que isso vira um tom que pulsa, e tom que pulsa lembra alarme.
        o.frequency.value = f; par.frequency.value = f + 1.618 / tempo;
        o.connect(g); par.connect(meio).connect(g); g.connect(saida);
        [mare, o, par].forEach(n => n.start());
      };
      [[132, .5, 23], [198, .26, 29], [264, .34, 17], [528, .22, 19], [444, .14, 31], [888, .045, 37]].forEach(v => voz(...v));
      // a nota de cada lugar: uma voz parada por nota, e só uma fica acesa. A troca é por volume.
      // Nenhum tom desliza: tom que sobe ou desce devagar soa como sirene.
      this.cores = CORES.map((f, i) => {
        const porta = a.createGain();
        porta.gain.value = i ? 0 : 1;
        porta.connect(macio);
        voz(f, .09, 13, porta);
        return porta;
      });
      // vento: ruído filtrado, que cresce com a rolagem e com o movimento do campo
      const ruido = a.createBuffer(1, a.sampleRate, a.sampleRate), d = ruido.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      const fonte = a.createBufferSource(), banda = a.createBiquadFilter(), sopro = a.createGain();
      fonte.buffer = ruido; fonte.loop = true; banda.type = 'bandpass'; banda.Q.value = .8; sopro.gain.value = 0;
      fonte.connect(banda).connect(sopro).connect(this.bus); fonte.start();
      this.vento = { banda, g: sopro };
      // motor do cubo da pista
      const o = a.createOscillator(), passa = a.createBiquadFilter(), m = a.createGain();
      o.type = 'sawtooth'; passa.type = 'lowpass'; passa.frequency.value = 300; m.gain.value = 0;
      o.connect(passa).connect(m).connect(this.bus); o.start();
      this.carro = { o, m };
      return true;
    },
    ligar(sim) {
      this.on = !!sim && this.abrir();
      this.abafar(false);
    },
    abafar(sim) { // a experiência tem o som dela: o som do site espera
      if (!this.bus) return;
      const t = this.ac.currentTime, vivo = this.on && !sim;
      this.bus.gain.setTargetAtTime(vivo ? 1 : 0, t, .08);
      this.fundoG.gain.setTargetAtTime(vivo ? .03 : 0, t, 1.5);
    },
    nota(f, dur = .2, g = .05, t = 0) {
      if (!this.on) return;
      const a = this.ac, o = a.createOscillator(), v = a.createGain(), ini = a.currentTime + t;
      o.type = 'triangle'; o.frequency.value = this.afinar(f);
      v.gain.setValueAtTime(.0001, ini);
      v.gain.exponentialRampToValueAtTime(g, ini + .012);
      v.gain.exponentialRampToValueAtTime(.0001, ini + dur);
      o.connect(v).connect(this.bus); o.start(ini); o.stop(ini + dur + .05);
    },
    acorde(fs) { fs.forEach((f, i) => this.nota(f, 1.1, .035, i * .05)); },
    lugar(i) { // cada lugar da página põe uma nota diferente por cima do fundo
      if (!this.on || i < 0) return;
      const t = this.ac.currentTime;
      this.cores.forEach((porta, k) => porta.gain.setTargetAtTime(k === i % CORES.length ? 1 : 0, t, 1.2));
    },
    soprar(k) { // k de 0 a 1
      if (!this.on || Math.abs(k - this.sopro) < .02) return;
      this.sopro = k;
      this.vento.g.gain.setTargetAtTime(k * .035, this.ac.currentTime, .1);
      this.vento.banda.frequency.setTargetAtTime(280 + k * 900, this.ac.currentTime, .1);
    },
    motor(k) { // k = velocidade do cubo, de 0 a 1
      if (!this.on) return;
      this.carro.o.frequency.setTargetAtTime(49.5 + k * 49.5, this.ac.currentTime, .08);
      this.carro.m.gain.setTargetAtTime(k * .04, this.ac.currentTime, .1);
    },
    espectro() {
      if (!this.on) return null;
      this.ana.getByteFrequencyData(this.bins);
      return this.bins;
    },
  };
  const botaoSom = $('#som');
  const porSom = sim => {
    som.ligar(sim);
    botaoSom.setAttribute('aria-pressed', som.on);
    botaoSom.lastElementChild.textContent = som.on ? 'Som ligado' : 'Som desligado';
    if (som.on) som.acorde([264, 333, 396, 528]);
  };
  botaoSom.addEventListener('click', () => porSom(!som.on));
