"""Mede o som do site sem ouvir: que tons soam, em que volume, e se algum tom desliza (sirene)."""
import json, subprocess, sys, tempfile
from pathlib import Path
AQUI = Path(__file__).resolve().parent
GANCHO = r"""(() => {
  window.__osc = []; window.__desliza = []; window.__portas = new Set();
  const AC = window.AudioContext || window.webkitAudioContext;
  const cria = AC.prototype.createOscillator;
  AC.prototype.createOscillator = function () { const o = cria.call(this); __osc.push(o); return o; };
  const alvo = AudioParam.prototype.setTargetAtTime;
  AudioParam.prototype.setTargetAtTime = function (v, t, c) {
    const dono = __osc.find(o => o.frequency === this);
    if (dono) __desliza.push(dono.type + ':' + Math.round(v));
    if (c === 1.2) __portas.add(this);
    return alvo.call(this, v, t, c);
  };
  const liga = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (dest, ...r) {
    if (dest === this.context.destination) {
      const c = this.context;
      c.__ana ||= Object.assign(c.createAnalyser(), { fftSize: 8192, smoothingTimeConstant: 0 });
      liga.call(this, c.__ana); window.__ac = c;
    }
    return liga.call(this, dest, ...r);
  };
  return 1;
})()"""
TONS = r"""JSON.stringify({
  seno: [...new Set(__osc.filter(o => o.type === 'sine' && o.frequency.value > 20).map(o => +o.frequency.value.toFixed(1)))].sort((a, b) => a - b),
  outros: [...new Set(__osc.filter(o => o.type !== 'sine').map(o => o.type + ':' + Math.round(o.frequency.value)))],
  desliza: [...new Set(__desliza)], portas: [...__portas].map(p => +p.value.toFixed(2)), total: __osc.length })"""
NIVEL = r"""(() => {
  const a = __ac.__ana, t = new Float32Array(a.fftSize), f = new Float32Array(a.frequencyBinCount);
  a.getFloatTimeDomainData(t); a.getFloatFrequencyData(f);
  let pico = 0, soma = 0; for (const v of t) { pico = Math.max(pico, Math.abs(v)); soma += v * v; }
  const hz = __ac.sampleRate / a.fftSize, picos = [];
  for (let i = 3; i < f.length - 3; i++) if (f[i] > f[i - 1] && f[i] >= f[i + 1] && f[i] > f[i - 2] && f[i] >= f[i + 2]) picos.push([Math.round(i * hz), Math.round(f[i] + 13.6)]);
  picos.sort((x, y) => y[1] - x[1]);
  return JSON.stringify({ estado: __ac.state, taxa: __ac.sampleRate, picoDb: +(20 * Math.log10(pico || 1e-9)).toFixed(1),
    rmsDb: +(10 * Math.log10(soma / t.length || 1e-18)).toFixed(1), picos: picos.slice(0, 10).map(p => p[0] + 'Hz ' + p[1] + 'dB').join(', ') });
})()"""
if __name__ == '__main__':
    passos = [['js', GANCHO, .2], ['clicar', '#porta-som', 6], ['js', TONS, .1], ['js', NIVEL, .1]]
    for s in ['reescrever', 'metodo', 'setores', 'parceria', 'angulo', 'desenho', 'pista', 'contato']:
        passos += [['rolar', '#' + s, 1.4]]
        if s in ('metodo', 'angulo'): passos += [['js', TONS, .1], ['js', NIVEL, .1]]
    passos += [['js', '1', 6], ['js', TONS, .1], ['js', NIVEL, .1]]
    r = subprocess.run([sys.executable, str(AQUI / 't.py'), tempfile.gettempdir(), '1440', '900', json.dumps(passos)], capture_output=True, text=True, timeout=110)
    print(r.stdout[-6000:]); print(r.stderr[-1500:], file=sys.stderr)
