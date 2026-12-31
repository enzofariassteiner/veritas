"""Mede, sem ouvir, como cada nota do fundo cresce e some ao longo de 36 s: volume, faixa e número de ondas."""
import json, subprocess, sys, tempfile
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from som_teste import GANCHO  # noqa: E402  (mesmo gancho; o teste de lá não roda ao importar)
ONDAS = r"""(async () => {
  const a = __ac.__ana, f = new Float32Array(a.frequencyBinCount), t = new Float32Array(a.fftSize), hz = __ac.sampleRate / a.fftSize;
  const tons = [132, 198, 264, 444, 528, 888], serie = tons.map(() => []), ini = performance.now();
  let pico = 0;
  while (performance.now() - ini < 36000) {
    a.getFloatFrequencyData(f); a.getFloatTimeDomainData(t);
    for (const v of t) pico = Math.max(pico, Math.abs(v));
    tons.forEach((tom, k) => { const i = Math.round(tom / hz); serie[k].push(Math.round(Math.max(f[i - 1], f[i], f[i + 1]) + 13.6)); });
    await new Promise(r => setTimeout(r, 400));
  }
  return JSON.stringify({ tons, pico: +(20 * Math.log10(pico)).toFixed(1), serie });
})()"""
passos = [['js', GANCHO, .2], ['clicar', '#porta-som', 5], ['js', ONDAS, .1]]
r = subprocess.run([sys.executable, str(AQUI / 't.py'), tempfile.gettempdir(), '1440', '900', json.dumps(passos)], capture_output=True, text=True, timeout=110)
linha = [l for l in r.stdout.splitlines() if '"serie"' in l]
if not linha:
    print(r.stdout[-2000:]); print(r.stderr[-1500:]); sys.exit(1)
d = json.loads(linha[0].split('js ->', 1)[1])
print('pico total em 36 s:', d['pico'], 'dBFS |', [l for l in r.stdout.splitlines() if l.startswith('erros')])
for tom, s in zip(d['tons'], d['serie']):
    # uma "onda" = um máximo local que sobe pelo menos 2 dB acima dos vales vizinhos
    ondas, sobe, vale = 0, False, s[0]
    topo = s[0]
    for v in s[1:]:
        if not sobe:
            vale = min(vale, v)
            if v >= vale + 2: sobe, topo = True, v
        else:
            topo = max(topo, v)
            if v <= topo - 2: ondas, sobe, vale = ondas + 1, False, v
    print(f'{tom:>4} Hz  de {min(s):>4} a {max(s):>4} dB  ondas em 36 s: {ondas}  ', ' '.join(str(v) for v in s[::6]))
