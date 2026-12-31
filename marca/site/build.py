#!/usr/bin/env python3
"""Monta veritas.html (site interativo) em um único arquivo, que abre sem internet.

Uso: python3 build.py    (requer fonttools e macOS, como os geradores da marca)
Baixa o GSAP do npm na primeira vez e confere o sha512 antes de usar.
"""
import base64
import hashlib
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "v2"))
import gerar_v2 as marca  # noqa: E402
from fontTools import subset  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

GSAP_URL = "https://registry.npmjs.org/gsap/-/gsap-3.15.1.tgz"
GSAP_SHA512 = "63yjWRFWj3QRP1UOuD8kcidCcy3nxb1mMRpwHr/xJRvPfm9GtWOXFAYUiL0ro1fgPq2nY53LR+98pAgy9BumBg=="
GSAP_PARTES = ["gsap.min.js", "ScrollTrigger.min.js", "CustomEase.min.js"]


def gsap():
    pasta = AQUI / "vendor"
    if not all((pasta / p).exists() for p in GSAP_PARTES):
        dados = urllib.request.urlopen(GSAP_URL, timeout=60).read()
        if base64.b64encode(hashlib.sha512(dados).digest()).decode() != GSAP_SHA512:
            raise SystemExit("GSAP: o arquivo baixado não bate com o sha512 esperado")
        pasta.mkdir(exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as tar:
            for p in GSAP_PARTES:
                (pasta / p).write_bytes(tar.extractfile(f"package/dist/{p}").read())
    return "\n".join((pasta / p).read_text(encoding="utf-8").split("//# sourceMappingURL")[0] for p in GSAP_PARTES)


def fonte():
    f = TTFont(str(marca.base.PASTA_FONTES / "Sora.ttf"))
    corte = subset.Subsetter(subset.Options())
    corte.populate(unicodes=[*range(0x20, 0x7F), *range(0xA0, 0x100), 0x131, 0x2013, 0x2019, 0x201C, 0x201D])
    corte.subset(f)
    f.flavor = "woff"
    saida = io.BytesIO()
    f.save(saida)
    b64 = base64.b64encode(saida.getvalue()).decode()
    return f'@font-face{{font-family:Sora;src:url(data:font/woff;base64,{b64}) format("woff");font-weight:100 800;font-display:block}}'


def letras():
    """O nome separado letra a letra (v é r i t a s), para o rodapé."""
    partes = [f"M{p}" for p in marca.NOME.split("M") if p]
    tamanhos = [1, 3, 3, 2, 4, 3, 3]  # pedaços de cada letra, na ordem do desenho
    assert len(partes) == sum(tamanhos), "o desenho do nome mudou"
    saida, i = [], 0
    for n in tamanhos:
        saida.append("".join(partes[i:i + n]))
        i += n
    return saida


def dados():
    vb, _ = marca.horizontal("negativo")
    simbolo = marca.simbolo("negativo", -marca.SIM["largura"] - 52, 50)
    # o símbolo em uma cor só: é ele que fica amarelo na experiência
    mono = dict(larg=round(marca.SIM["largura"], 2), alt=marca.SIM["altura"], faces=list(marca.SIM["um"].values()))
    return dict(logo=dict(vb=[round(v, 1) for v in vb], simbolo=simbolo), letras=letras(), acento=marca.ACENTO, mono=mono)


def app():
    """app.js com os pedaços de partes/*.js colados, em ordem de nome, no ponto //PARTES.

    Os pedaços vivem dentro da mesma função do app.js, por isso enxergam os seus auxiliares.
    """
    codigo = (AQUI / "app.js").read_text(encoding="utf-8")
    assert codigo.count("  //PARTES\n") == 1, "falta o ponto //PARTES no app.js"
    partes = "\n".join(p.read_text(encoding="utf-8").rstrip() + "\n" for p in sorted((AQUI / "partes").glob("*.js")))
    return codigo.replace("  //PARTES\n", partes)


def main():
    vb, corpo = marca.horizontal("negativo")
    logo = f'<svg viewBox="{" ".join(f"{v:.1f}" for v in vb)}" aria-hidden="true">{corpo}</svg>'
    trocas = {
        "/*FONTE*/": fonte(),
        "/*CSS*/": (AQUI / "style.css").read_text(encoding="utf-8"),
        "<!--LOGO-->": logo,
        "/*GSAP*/": gsap(),
        "/*DADOS*/null": json.dumps(dados(), ensure_ascii=False),
        "/*APP*/": app(),
    }
    html = (AQUI / "index.html").read_text(encoding="utf-8")
    for marcador, valor in trocas.items():
        assert html.count(marcador) == 1, marcador
        html = html.replace(marcador, valor)
    assert not re.search(r"</script", trocas["/*APP*/"] + trocas["/*GSAP*/"], re.I)
    (AQUI / "veritas.html").write_text(html, encoding="utf-8")
    print(f"veritas.html: {len(html.encode()) // 1024} KB")


if __name__ == "__main__":
    main()
