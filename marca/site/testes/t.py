import sys, base64, json, time, tempfile
from pathlib import Path
sys.path.insert(0, '/Users/enzofst/.kiro/crew/skills/widgets/scripts'); sys.dont_write_bytecode = True
import lint
PAGE = (Path(__file__).resolve().parent.parent / 'veritas.html').as_uri()
OUT = Path(sys.argv[1]); W, Hh = int(sys.argv[2]), int(sys.argv[3]); PASSOS = json.loads(sys.argv[4]); calmo = 'calmo' in sys.argv
b = lint.open_browser(Path(tempfile.mkdtemp()))
try:
    s = b.call('Target.attachToTarget', {'targetId': b.call('Target.createTarget', {'url': 'about:blank'})['targetId'], 'flatten': True})['sessionId']
    ev = lambda x: b.call('Runtime.evaluate', {'expression': x, 'returnByValue': True, 'awaitPromise': True}, s, timeout=60)['result'].get('value')
    def mouse(x, y, t='mouseMoved', **kw): b.call('Input.dispatchMouseEvent', {'type': t, 'x': x, 'y': y, **kw}, s)
    def rect(sel): return json.loads(ev(f'(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return JSON.stringify([r.left+r.width/2,r.top+r.height/2,r.width,r.height])}})()'))
    b.call('Page.enable', {}, s)
    b.call('Page.addScriptToEvaluateOnNewDocument', {'source': 'window.__e=[];addEventListener("error",e=>__e.push(e.message+" @"+e.lineno+":"+e.colno));addEventListener("unhandledrejection",e=>__e.push(String(e.reason)))'}, s)
    b.call('Emulation.setDeviceMetricsOverride', {'width': W, 'height': Hh, 'deviceScaleFactor': 1, 'mobile': W < 600}, s)
    if W < 600: b.call('Emulation.setTouchEmulationEnabled', {'enabled': True}, s)
    if calmo: b.call('Emulation.setEmulatedMedia', {'features': [{'name': 'prefers-reduced-motion', 'value': 'reduce'}]}, s)
    b.call('Page.navigate', {'url': PAGE}, s); time.sleep(2)
    print('erros', ev('JSON.stringify(__e)'), '| pronto', ev('!!(window.__veritas&&__veritas.pronto)'), '| porta aberta', ev('document.querySelector("#porta").open'))
    for p in PASSOS:  # [acao, argumento, espera]
        a, arg, esp = p
        if a == 'js': print('  js ->', ev(arg))
        elif a == 'rolar': ev(f'window.scrollTo(0, document.querySelector({json.dumps(arg)}).getBoundingClientRect().top + scrollY); 1')
        elif a == 'clicar':
            x, y, *_ = rect(arg)
            for t in ('mouseMoved', 'mousePressed', 'mouseReleased'): mouse(x, y, t, button='left', clickCount=1)
        elif a == 'mover': x, y, w, h = rect(arg[0]); mouse(x + w * arg[1], y + h * arg[2])
        elif a == 'arrastar':
            x, y, w, h = rect(arg[0]); mouse(x + w * arg[1], y + h * arg[2], 'mousePressed', button='left', clickCount=1)
            for i in range(1, 9): mouse(x + w * (arg[1] + (arg[3] - arg[1]) * i / 8), y + h * (arg[2] + (arg[4] - arg[2]) * i / 8), buttons=1); time.sleep(.03)
            mouse(x + w * arg[3], y + h * arg[4], 'mouseReleased', button='left', clickCount=1)
        elif a == 'tecla':
            for t in ('keyDown', 'keyUp'): b.call('Input.dispatchKeyEvent', {'type': t, 'key': arg, 'code': 'Key' + arg.upper(), 'text': arg if t == 'keyDown' else ''}, s)
        elif a == 'foto': (OUT / f'{arg}.png').write_bytes(base64.b64decode(b.call('Page.captureScreenshot', {'format': 'png'}, s, timeout=60)['data']))
        time.sleep(esp)
    print('erros no fim', ev('JSON.stringify(__e)'), '| rolagem lateral', ev('document.documentElement.scrollWidth-innerWidth'))
finally:
    b.close()
