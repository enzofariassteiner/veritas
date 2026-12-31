import sys, base64, time, tempfile
from pathlib import Path
sys.path.insert(0, '/Users/enzofst/.kiro/crew/skills/widgets/scripts'); sys.dont_write_bytecode = True
import lint
d = Path(sys.argv[1]); nomes = sys.argv[2].split(','); larg = int(sys.argv[3]); cols = int(sys.argv[4]); saida = sys.argv[5]
celulas = ''.join(f'<img src="{(d / (n + ".png")).as_uri()}" style="width:{larg}px;display:block">' for n in nomes)
(d / 'folha.html').write_text(f'<body style="margin:0;display:grid;grid-template-columns:repeat({cols},{larg}px);gap:6px;background:#c33">{celulas}</body>')
b = lint.open_browser(Path(tempfile.mkdtemp()))
try:
    s = b.call('Target.attachToTarget', {'targetId': b.call('Target.createTarget', {'url': 'about:blank'})['targetId'], 'flatten': True})['sessionId']
    W = cols * (larg + 6) - 6
    b.call('Emulation.setDeviceMetricsOverride', {'width': W, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False}, s)
    b.call('Page.navigate', {'url': (d / 'folha.html').as_uri()}, s); time.sleep(1.2)
    h = b.call('Runtime.evaluate', {'expression': 'document.documentElement.scrollHeight', 'returnByValue': True}, s)['result']['value']
    img = b.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': True, 'clip': {'x': 0, 'y': 0, 'width': W, 'height': h, 'scale': 1}}, s, timeout=60)['data']
    (d / saida).write_bytes(base64.b64decode(img)); print(saida, W, h)
finally:
    b.close()
