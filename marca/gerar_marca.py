#!/usr/bin/env python3
"""Gera o kit de marca da Véritas (rota C, "Impossível").

Saída, nesta pasta:
  manual.html       manual de marca em telas 16:9 (imprime em PDF)
  veritas-kit.zip   logos, ícones e capa em SVG e PNG

Requer macOS (usa sips) e fonttools (pip install fonttools).
Baixa Sora e IBM Plex Mono (licença OFL). FONTES_DIR aponta cópias locais.
"""
import base64
import io
import itertools
import math
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

AQUI = Path(__file__).resolve().parent
H = math.sqrt(3) / 2

NOITE, LUA = "#0B0A14", "#F4F3FB"
INDIGO, ULTRA, VIOLETA, LILAS = "#2A1A9E", "#4B36E8", "#8572FF", "#CBC3FF"
GRADE_ESCURA, GRADE_CLARA = "#1B1831", "#E3E0F4"

# Faces do símbolo: y = dor, z = engenharia, x = produto
ESQUEMAS = {
    "positivo": dict(faces={"y": VIOLETA, "z": ULTRA, "x": INDIGO}, texto=NOITE, acento=ULTRA, mono=False),
    "negativo": dict(faces={"y": LILAS, "z": VIOLETA, "x": ULTRA}, texto=LUA, acento=VIOLETA, mono=False),
    "preto": dict(faces=dict.fromkeys("xyz", "#000000"), texto="#000000", acento="#000000", mono=True),
    "branco": dict(faces=dict.fromkeys("xyz", "#FFFFFF"), texto="#FFFFFF", acento="#FFFFFF", mono=True),
}
SETORES = [("saude", "Saúde"), ("educacao", "Educação"), ("financas", "Finanças"),
           ("inovacao", "Inovação"), ("aeroespacial", "Aeroespacial"), ("games", "Games")]
DOMINIO = "somosveritas.com.br"
FONTES = {
    "Sora.ttf": "sora/Sora%5Bwght%5D.ttf",
    "PlexMono-Regular.ttf": "ibmplexmono/IBMPlexMono-Regular.ttf",
    "PlexMono-SemiBold.ttf": "ibmplexmono/IBMPlexMono-SemiBold.ttf",
    "OFL-Sora.txt": "sora/OFL.txt",
    "OFL-PlexMono.txt": "ibmplexmono/OFL.txt",
}


# ---------------------------------------------------------------- símbolo
def _triangulos(k):
    """Triângulo de Penrose em uma malha triangular: {triângulo: face}."""
    ex, ey, ez = (1, 0), (-1, 1), (0, -1)

    def soma(p, v, s=1):
        return (p[0] + s * v[0], p[1] + s * v[1])

    cubos = [("b", i, (i, 0, 0)) for i in range(k + 1)]
    cubos += [("r", j, (k, j, 0)) for j in range(1, k + 1)]
    cubos += [("l", n, (k, k, n)) for n in range(1, k)]
    cobre = {}
    for barra, n, (i, j, l) in cubos:
        c = (i * ex[0] + j * ey[0] + l * ez[0], i * ex[1] + j * ey[1] + l * ez[1])
        faces = {"x": [c, soma(c, ez, -1), soma(c, ex), soma(c, ey, -1)],
                 "y": [c, soma(c, ex, -1), soma(c, ey), soma(c, ez, -1)],
                 "z": [c, soma(c, ey, -1), soma(c, ez), soma(c, ex, -1)]}
        for f, (p, q, r, s) in faces.items():
            for tri in (frozenset([p, q, r]), frozenset([p, r, s])):
                cobre.setdefault(tri, []).append((barra, n, i + j + l, f))
    dono = {}
    for tri, lista in cobre.items():
        fim = any(b == "l" and n > k / 2 for b, n, _, _ in lista)

        def profundidade(c, fim=fim):
            barra, n, d, _ = c
            # O truque do impossível: o começo passa na frente do fim.
            return d + 3 * k if fim and barra == "b" and n < k / 2 else d

        dono[tri] = max(lista, key=profundidade)[3]
    return dono


def _contorno(dono, face):
    """Laço de uma face e, por aresta, se ela encosta em outra face."""
    arestas = {}
    for tri, f in dono.items():
        for a in itertools.combinations(sorted(tri), 2):
            arestas.setdefault(a, []).append(f)
    borda = {a: len(fs) > 1 for a, fs in arestas.items() if fs.count(face) == 1}
    viz = {}
    for a, b in borda:
        viz.setdefault(a, []).append(b)
        viz.setdefault(b, []).append(a)
    inicio = min(viz)
    laco, antes, atual = [inicio], None, inicio
    while True:
        prox = next(p for p in viz[atual] if p != antes)
        if prox == inicio:
            break
        laco.append(prox)
        antes, atual = atual, prox
    n = len(laco)
    colado = [borda[tuple(sorted((laco[i], laco[(i + 1) % n])))] for i in range(n)]
    return laco, colado


def _poligono(laco, colado, escala, origem, recuo):
    """Caminho SVG da face. `recuo` abre um filete só onde há outra face."""
    pts = [((a + b / 2) * escala - origem[0], b * H * escala - origem[1]) for a, b in laco]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sinal = 1 if area > 0 else -1
    segs = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        comp = math.dist(a, b)
        u = ((b[0] - a[0]) / comp, (b[1] - a[1]) / comp)
        d = recuo if colado[i] else 0
        # Uma reta só recebe um recuo, para o filete sair sem degraus.
        if segs and math.dist(segs[-1][1], u) < 1e-6:
            segs[-1] = (segs[-1][0], u, max(segs[-1][2], d))
            continue
        segs.append((a, u, d))
    if len(segs) > 1 and math.dist(segs[-1][1], segs[0][1]) < 1e-6:
        inicio, u, d = segs.pop()
        segs[0] = (inicio, u, max(d, segs[0][2]))
    # Cada reta, deslocada para dentro da face; os vértices são os cruzamentos.
    linhas = [((a[0] - u[1] * sinal * d, a[1] + u[0] * sinal * d), u) for a, u, d in segs]
    saida = []
    for i, (a, u) in enumerate(linhas):
        pa, pu = linhas[i - 1]
        t = ((a[0] - pa[0]) * u[1] - (a[1] - pa[1]) * u[0]) / (pu[0] * u[1] - pu[1] * u[0])
        saida.append((pa[0] + pu[0] * t, pa[1] + pu[1] * t))
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in saida) + "Z"


def construir_simbolo(altura=150, k=5):
    dono = _triangulos(k)
    escala = altura / ((k + 2) * H)
    pontos = [p for tri in dono for p in tri]
    origem = (min(a + b / 2 for a, b in pontos) * escala, min(b * H for _, b in pontos) * escala)
    largura = max(a + b / 2 for a, b in pontos) * escala - origem[0]
    cor = {f: _poligono(*_contorno(dono, f), escala, origem, 0) for f in "xyz"}
    um = {f: _poligono(*_contorno(dono, f), escala, origem, altura * 0.013) for f in "xyz"}
    return dict(cor=cor, um=um, largura=largura, altura=altura, passo=escala, origem=origem)


SIM = construir_simbolo()


# ---------------------------------------------------------------- nome
def _ret(x, y, w, h):
    return f"M{x:g} {y:g}h{w:g}v{h:g}h{-w:g}Z"


def _arco(cx, cy, rx, ry, m, t0, t1):
    """Arco grosso, sentido horário, de t0 a t1 graus."""
    def ponto(a, b, t):
        return f"{cx + a * math.cos(math.radians(t)):.2f} {cy + b * math.sin(math.radians(t)):.2f}"

    g = 1 if t1 - t0 > 180 else 0
    return (f"M{ponto(rx + m, ry + m, t0)}A{rx + m} {ry + m} 0 {g} 1 {ponto(rx + m, ry + m, t1)}"
            f"L{ponto(rx - m, ry - m, t1)}A{rx - m} {ry - m} 0 {g} 0 {ponto(rx - m, ry - m, t0)}Z")


def _anel(cx, cy, rx, ry, m):
    a, b, c, d = rx + m, ry + m, rx - m, ry - m
    return (f"M{cx + a} {cy}A{a} {b} 0 1 1 {cx - a} {cy}A{a} {b} 0 1 1 {cx + a} {cy}Z"
            f"M{cx + c} {cy}A{c} {d} 0 1 0 {cx - c} {cy}A{c} {d} 0 1 0 {cx + c} {cy}Z")


def _letra_s(m, passos=24):
    curva = [((520, 117), (514, 111), (506, 109), (497, 109)), ((497, 109), (482, 109), (473, 117), (473, 128)),
             ((473, 128), (473, 140), (484, 145), (498, 148)), ((498, 148), (513, 151), (522, 157), (522, 170)),
             ((522, 170), (522, 183), (511, 191), (496, 191)), ((496, 191), (485, 191), (476, 188), (470, 181))]
    esq, dire = [], []
    for n, (p0, p1, p2, p3) in enumerate(curva):
        for i in range(0 if n == 0 else 1, passos + 1):
            t = i / passos
            s = 1 - t
            p = [s**3 * p0[k] + 3 * s * s * t * p1[k] + 3 * s * t * t * p2[k] + t**3 * p3[k] for k in (0, 1)]
            d = [s * s * (p1[k] - p0[k]) + 2 * s * t * (p2[k] - p1[k]) + t * t * (p3[k] - p2[k]) for k in (0, 1)]
            comp = math.hypot(*d)
            nx, ny = -d[1] / comp * m, d[0] / comp * m
            esq.append((p[0] + nx, p[1] + ny))
            dire.append((p[0] - nx, p[1] - ny))
    pts = esq + dire[::-1]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts.reverse()
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + "Z"


NOME = "".join([
    "M0 100H20L41 173L62 100H82L51 200H31Z",
    _ret(101, 142, 78, 16), _arco(140, 150, 39, 41, 8, 45, 360), _ret(179, 150, 8, 8),
    _ret(203, 100, 16, 100), _arco(249, 147, 38, 38, 8, 180, 270), _ret(249, 101, 9, 16),
    _ret(269, 100, 16, 100), _ret(269, 62, 16, 16),
    _ret(308, 76, 16, 99), _arco(332, 175, 16, 16, 8, 90, 180), _ret(332, 183, 12, 16), _ret(298, 101, 44, 16),
    _anel(400, 150, 39, 41, 8), _ret(431, 100, 16, 100),
    _letra_s(8),
])
ACENTO = "M127 86L149 50H175L145 86Z"
LARG_NOME = 530


# ---------------------------------------------------------------- fontes
def pasta_fontes():
    pasta = Path(os.environ.get("FONTES_DIR") or tempfile.mkdtemp())
    for arquivo, rota in FONTES.items():
        if not (pasta / arquivo).exists():
            url = "https://github.com/google/fonts/raw/main/ofl/" + rota
            subprocess.run(["curl", "-sfL", "-o", str(pasta / arquivo), url], check=True)
    return pasta


class Fonte:
    """Converte texto em curvas, para o logo não depender de fonte instalada."""

    def __init__(self, caminho, peso):
        f = instancer.instantiateVariableFont(TTFont(str(caminho)), {"wght": peso})
        self.glifos, self.cmap = f.getGlyphSet(), f.getBestCmap()
        self.upem = f["head"].unitsPerEm

    def caminho(self, texto, tam, x, y, espaco=0.0, ancora="start"):
        escala = tam / self.upem
        nomes = [self.cmap[ord(c)] for c in texto]
        larg = sum(self.glifos[g].width for g in nomes) * escala + espaco * (len(nomes) - 1)
        x -= larg if ancora == "end" else 0
        pena = SVGPathPen(self.glifos, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        for g in nomes:
            self.glifos[g].draw(TransformPen(pena, (escala, 0, 0, -escala, x, y)))
            x += self.glifos[g].width * escala + espaco
        return pena.getCommands(), larg


PASTA_FONTES = pasta_fontes()
SORA_600 = Fonte(PASTA_FONTES / "Sora.ttf", 600)
SORA_400 = Fonte(PASTA_FONTES / "Sora.ttf", 400)


# ---------------------------------------------------------------- assinaturas
def simbolo(esq, x=0.0, y=0.0, escala=1.0):
    e = ESQUEMAS[esq]
    paths = ""
    for face, d in SIM["um" if e["mono"] else "cor"].items():
        cor = e["faces"][face]
        borda = "" if e["mono"] else f' stroke="{cor}" stroke-width=".5" stroke-linejoin="round"'
        paths += f'<path fill="{cor}"{borda} d="{d}"/>'
    return f'<g transform="translate({x:.2f} {y:.2f}) scale({escala:.4f})">{paths}</g>'


def nome(esq, acento=True):
    e = ESQUEMAS[esq]
    extra = f'<path fill="{e["acento"]}" d="{ACENTO}"/>' if acento else ""
    return f'<path fill="{e["texto"]}" d="{NOME}"/>{extra}'


def so_nome(esq, acento=True):
    return (-4, 46, LARG_NOME + 8, 158), nome(esq, acento)


def so_simbolo(esq):
    return (-4, -4, SIM["largura"] + 8, SIM["altura"] + 8), simbolo(esq)


def horizontal(esq, descritor=None):
    x0 = -SIM["largura"] - 48
    corpo, base = simbolo(esq, x0, 50) + nome(esq), 204
    if descritor:
        cor = ESQUEMAS[esq]["texto" if descritor == "HOLDING" else "acento"]
        d, _ = SORA_600.caminho(descritor, 30, LARG_NOME, 258, 12, "end")
        corpo, base = corpo + f'<path fill="{cor}" d="{d}"/>', 270
    return (x0 - 4, 46, LARG_NOME - x0 + 8, base - 46), corpo


def empilhado(esq):
    escala = 1.4
    w, h = SIM["largura"] * escala, SIM["altura"] * escala
    corpo = simbolo(esq, LARG_NOME / 2 - w / 2, 6 - h, escala) + nome(esq)
    return (-4, 2 - h, LARG_NOME + 8, 202 + h), corpo


def produto(esq):
    cor = ESQUEMAS[esq]["texto"]
    x0 = -SIM["largura"] - 48
    fio = x0 - 52
    d, larg = SORA_400.caminho("uma empresa", 62, fio - 44, 145, 0, "end")
    corpo = (f'<path fill="{cor}" d="{d}"/><rect x="{fio:.1f}" y="50" width="3" height="150" fill="{cor}" opacity=".45"/>'
             + simbolo(esq, x0, 50) + nome(esq))
    inicio = fio - 48 - larg
    return (inicio, 46, LARG_NOME + 4 - inicio, 158), corpo


def svg(vb, corpo, px=None):
    x, y, w, h = vb
    tam = f' width="{px}" height="{round(px * h / w)}"' if px else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.1f} {y:.1f} {w:.1f} {h:.1f}"{tam}>'
            f"{corpo}</svg>")


def art(peca, largura, estilo=""):
    """SVG dentro do manual, com largura em px."""
    (x, y, w, h), corpo = peca
    return (f'<svg viewBox="{x:.1f} {y:.1f} {w:.1f} {h:.1f}" '
            f'style="width:{largura}px;height:{largura * h / w:.1f}px;display:block;flex:none;{estilo}">{corpo}</svg>')


def grade(larg, alt, passo, cor, ox=0.0, oy=0.0):
    """Grade isométrica (0°, 60°, 120°) passando pelo ponto (ox, oy)."""
    hl, k = passo * H, 1 / math.sqrt(3)
    d = []
    y = oy % hl
    while y <= alt:
        d.append(f"M0 {y:.1f}H{larg}")
        y += hl
    for sentido in (1, -1):
        x = (ox - sentido * oy * k) % passo - (math.ceil(alt * k / passo) + 1) * passo
        while x <= larg + alt * k + passo:
            d.append(f"M{x:.1f} 0l{sentido * alt * k:.1f} {alt}")
            x += passo
    return f'<path fill="none" stroke="{cor}" stroke-width="1" d="{"".join(d)}"/>'


def icone(px, raio=0.0, proporcao=0.64):
    lado = 1024
    escala = lado * proporcao / SIM["largura"]
    x = (lado - SIM["largura"] * escala) / 2
    y = (lado - SIM["altura"] * escala) / 2 + lado * 0.025
    corpo = f'<rect width="{lado}" height="{lado}" rx="{lado * raio:.0f}" fill="{NOITE}"/>'
    return svg((0, 0, lado, lado), corpo + simbolo("negativo", x, y, escala), px)


def capa_linkedin():
    larg, alt = 1584, 396
    escala = 270 / SIM["altura"]
    corpo = f'<rect width="{larg}" height="{alt}" fill="{NOITE}"/>' + grade(larg, alt, 44, GRADE_ESCURA)
    corpo += simbolo("negativo", larg - SIM["largura"] * escala - 80, (alt - 270) / 2, escala)
    d, _ = SORA_600.caminho("Engenharia do impossível.", 50, 440, 200)
    corpo += f'<path fill="{LUA}" d="{d}"/>'
    (x, y, w, _), logo = horizontal("negativo")
    k = 250 / w
    corpo += f'<g transform="translate({440 - x * k:.1f} {248 - y * k:.1f}) scale({k:.4f})">{logo}</g>'
    return svg((0, 0, larg, alt), corpo, larg)


# ---------------------------------------------------------------- kit
def gerar_kit(pasta):
    def grava(rota, texto):
        destino = pasta / rota
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        return destino

    def png(rota, texto):
        with tempfile.TemporaryDirectory() as tmp:
            fonte = Path(tmp) / "a.svg"
            fonte.write_text(texto, encoding="utf-8")
            (pasta / rota).parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["sips", "-s", "format", "png", str(fonte), "--out", str(pasta / rota)],
                           check=True, capture_output=True)

    for esq in ESQUEMAS:
        grava(f"logos/veritas-horizontal-{esq}.svg", svg(*horizontal(esq)))
        grava(f"logos/veritas-simbolo-{esq}.svg", svg(*so_simbolo(esq)))
    for esq in ("positivo", "negativo"):
        grava(f"logos/veritas-empilhado-{esq}.svg", svg(*empilhado(esq)))
        grava(f"logos/veritas-holding-{esq}.svg", svg(*horizontal(esq, "HOLDING")))
        grava(f"produto/uma-empresa-veritas-{esq}.svg", svg(*produto(esq)))
        for slug, setor in SETORES:
            grava(f"setores/veritas-{slug}-{esq}.svg", svg(*horizontal(esq, setor.upper())))
        png(f"logos/veritas-horizontal-{esq}.png", svg(*horizontal(esq), 2000))
        png(f"logos/veritas-empilhado-{esq}.png", svg(*empilhado(esq), 1600))
        png(f"logos/veritas-simbolo-{esq}.png", svg(*so_simbolo(esq), 1024))
    grava("icones/app-icon.svg", icone(1024))
    grava("icones/favicon.svg", icone(64, 0.22, 0.76))
    png("icones/app-icon-1024.png", icone(1024))
    png("icones/apple-touch-180.png", icone(180))
    png("icones/favicon-32.png", icone(32, 0.22, 0.8))
    grava("redes/capa-linkedin.svg", capa_linkedin())
    png("redes/capa-linkedin-1584x396.png", capa_linkedin())
    for arquivo in ("OFL-Sora.txt", "OFL-PlexMono.txt"):
        grava(f"fontes/{arquivo}", (PASTA_FONTES / arquivo).read_text(encoding="utf-8"))
    grava("LEIA-ME.txt", "\n".join([
        "Véritas: kit de marca, versão 1", "",
        "logos/    principal (horizontal), empilhada, símbolo e holding",
        "setores/  uma assinatura por setor",
        "produto/  'uma empresa véritas', para produtos com sócios",
        "icones/   app e favicon",
        "redes/    capa de perfil do LinkedIn",
        "fontes/   licenças da Sora e da IBM Plex Mono (Google Fonts, OFL)", "",
        "positivo = para fundo claro. negativo = para fundo escuro.",
        "preto e branco = uma cor só.", ""]))


# ---------------------------------------------------------------- manual
def fonte_web(arquivo):
    f = TTFont(str(PASTA_FONTES / arquivo))
    corte = subset.Subsetter(subset.Options())
    corte.populate(unicodes=[*range(0x20, 0x7F), *range(0xA0, 0x100), 0x2013, 0x2018, 0x2019,
                             0x201C, 0x201D, 0x2022, 0x2026, 0x2192, 0x2715])
    corte.subset(f)
    f.flavor = "woff"
    saida = io.BytesIO()
    f.save(saida)
    return "data:font/woff;base64," + base64.b64encode(saida.getvalue()).decode()


def contraste(a, b):
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

    alto, baixo = sorted([lum(a), lum(b)], reverse=True)
    return (alto + 0.05) / (baixo + 0.05)


def bloco(titulo, texto, extra=""):
    return f'<div class="cx" style="{extra}"><p class="rot">{titulo}</p><p style="margin-top:12px">{texto}</p></div>'


def tela(conteudo, fundo, estilo=""):
    return (f'<div style="background:{fundo};border-radius:16px;display:flex;align-items:center;'
            f'justify-content:center;position:relative;overflow:hidden;{estilo}">{conteudo}</div>')


def legenda(texto):
    return f'<p class="mono" style="margin-top:10px">{texto}</p>'


def paginas():
    telas = []

    def pg(tema, rotulo, titulo, corpo):
        cab = f'<p class="rot">{rotulo}</p><h2>{titulo}</h2>' if titulo else ""
        num = f"{len(telas) + 1:02d}"
        telas.append(f'<section class="p {tema}">{cab}{corpo}<span class="pag">véritas · {num}</span></section>')

    # 1 capa
    e = 440 / SIM["altura"]
    pg("escuro", "", "", (
        f'<svg width="1280" height="720" style="position:absolute;left:0;top:0">{grade(1280, 720, 56, GRADE_ESCURA)}'
        f'{simbolo("negativo", 1200 - SIM["largura"] * e, 140, e)}</svg>'
        '<div style="position:relative;height:100%;display:flex;flex-direction:column;justify-content:space-between">'
        '<p class="rot">Manual de marca · versão 1 · dezembro de 2026</p>'
        f'<div>{art(so_nome("negativo"), 500)}'
        '<p style="font-size:34px;font-weight:600;margin-top:36px">Engenharia do impossível.</p></div>'
        '<p class="mono">Véritas Holding</p></div>'))

    # 2 ideia
    passos = ["Toda empresa tem um limite técnico que aceita como verdade.",
              "A Véritas testa esse limite com engenharia e tecnologia emergente.",
              "Depois constrói o produto que vai além dele."]
    pg("escuro", "01 · A ideia", "A ideia central", (
        '<h1 style="font-size:80px;line-height:1.1;font-weight:700;max-width:960px;margin:30px 0 90px">'
        'Reescrever a <span style="color:var(--violeta)">verdade técnica</span>.</h1>'
        '<div class="g" style="grid-template-columns:repeat(3,1fr)">'
        + "".join(f'<div style="border-top:2px solid var(--ultra);padding-top:18px"><p class="mono">{i}</p><p>{t}</p></div>'
                  for i, t in enumerate(passos, 1)) + "</div>"))

    # 3 história
    historia = [("Origem", "Dois engenheiros fundam a Véritas."),
                ("Gap", "Eles olham os gaps de tecnologia das empresas."),
                ("Setor", "A Véritas entra num setor e estuda até dominar."),
                ("Sócio", "Junta-se a quem vive a dor do negócio."),
                ("Produto", "Juntos, constroem o produto."),
                ("Empresa", "O produto vira uma empresa Véritas."),
                ("Ciclo", "O ciclo recomeça no próximo setor.")]
    pg("claro", "02 · História", "Como a Véritas trabalha, em ordem", (
        '<div class="g" style="grid-template-columns:repeat(4,1fr);margin-top:20px">'
        + "".join(f'<div class="cx" style="height:208px"><p style="font-size:52px;font-weight:700;color:var(--ultra);'
                  f'line-height:1">{i}</p><p style="font-weight:600;margin-top:18px">{t}</p><p class="peq">{d}</p></div>'
                  for i, (t, d) in enumerate(historia, 1)) + "</div>"))

    # 4 propósito, missão, visão
    pg("escuro", "02 · Estratégia", "Propósito, missão e visão", (
        '<div class="g" style="grid-template-columns:repeat(3,1fr);margin-top:40px">'
        + bloco("Propósito", "Possibilitar que empresas tenham desenvolvimento tecnológico sustentável.", "height:230px")
        + bloco("Missão", "Traduzir gaps tecnológicos em produtos, com tecnologia emergente, junto de quem conhece a dor do negócio.", "height:230px")
        + bloco("Visão", "Ser especialista em cada setor em que entra.", "height:230px")
        + "</div>"))

    # 5 valores
    valores = [("Verdade técnica", "Dizemos o que funciona e o que não funciona, com número."),
               ("Profundidade", "Estudamos o setor antes de escrever código."),
               ("Parceria", "Construímos com quem vive o problema."),
               ("Sustentação", "Entregamos tecnologia que dá para manter e evoluir."),
               ("Ambição", "Testamos o que parece impossível e decidimos com evidência.")]
    pg("claro", "02 · Estratégia", "Valores", (
        '<div class="g" style="grid-template-columns:repeat(5,1fr);margin-top:40px">'
        + "".join(f'<div class="cx" style="height:290px">{art(so_simbolo("positivo"), 44)}'
                  f'<p style="font-weight:600;font-size:21px;margin:60px 0 12px;line-height:1.25">{t}</p><p class="peq">{d}</p></div>'
                  for t, d in valores) + "</div>"))

    # 6 públicos e posicionamento
    publicos = [("Empreendedor do setor", "Engenharia para a sua dor", "Time técnico como sócio"),
                ("Empresa com gap", "Tradução do problema", "Produto funcionando"),
                ("Engenheiros", "Problemas difíceis", "Tecnologia emergente aplicada"),
                ("Investidores", "Tese clara", "Portfólio por setor")]
    pg("escuro", "02 · Estratégia", "Posicionamento", (
        '<p style="font-size:24px;line-height:1.55;max-width:1040px">Para empreendedores e empresas com um gap '
        "tecnológico, a Véritas é a holding de engenharia que cria produtos por setor, junto com quem vive a dor. "
        "Ela não para no diagnóstico nem na entrega do código: é sócia do produto.</p>"
        '<table style="margin-top:44px"><tr><th>Público</th><th>Precisa de</th><th>A Véritas oferece</th></tr>'
        + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in publicos) + "</table>"))

    # 7 voz
    voz = [("Solução revolucionária com IA disruptiva.", "A IA lê o exame e marca o caso urgente."),
           ("Somos líderes em inovação.", "Criamos produtos com quem vive o problema."),
           ("Sinergia para o seu negócio.", "Pedido, estoque e caixa no mesmo sistema."),
           ("Tecnologia de ponta a ponta.", "Do dado bruto à tela do médico.")]
    pg("claro", "02 · Voz", "Técnica, simples e direta", (
        "<p>Explicar o mecanismo. Mostrar número e fonte quando houver. Contar em ordem. Sem tom de brincadeira.</p>"
        '<table style="margin-top:36px"><tr><th style="width:50%">Evite</th><th>Escreva</th></tr>'
        + "".join(f'<tr><td style="opacity:.62;text-decoration:line-through">{a}</td><td style="font-weight:600">{b}</td></tr>'
                  for a, b in voz) + "</table>"
        '<p class="mono" style="margin-top:28px">Os textos da coluna "Escreva" são exemplos de estilo.</p>'))

    # 8 símbolo
    e = 380 / SIM["altura"]
    sx, sy = 280 - SIM["largura"] * e / 2, 65
    ox, oy = sx - SIM["origem"][0] * e, sy - SIM["origem"][1] * e
    pecas = [(LILAS, "1 · Dor", "Quem vive o negócio traz o problema."),
             (VIOLETA, "2 · Engenharia", "A Véritas traduz o problema e constrói."),
             (ULTRA, "3 · Produto", "O resultado vira uma empresa.")]
    pg("escuro", "03 · Símbolo", "Um triângulo impossível em forma de V", (
        '<div style="display:flex;gap:56px">'
        f'<svg width="560" height="500" style="flex:none;border-radius:16px">{grade(560, 500, SIM["passo"] * e, "#2A2649", ox, oy)}'
        f'{simbolo("negativo", sx, sy, e)}</svg>'
        '<div style="padding-top:30px">'
        + "".join(f'<div style="display:flex;gap:18px;margin-bottom:34px"><span style="width:22px;height:22px;flex:none;'
                  f'margin-top:3px;border-radius:5px;background:{c}"></span><div><p style="font-weight:600">{t}</p>'
                  f'<p class="peq">{d}</p></div></div>' for c, t, d in pecas)
        + '<p style="font-size:24px;font-weight:600;margin-top:48px">A figura só fecha<br>com as três peças.</p>'
        '<p class="mono" style="margin-top:20px">Construído sobre uma grade isométrica.</p></div></div>'))

    # 9 assinaturas
    def caixa(peca, largura, fundo, texto, alt=232):
        return f"<div>{tela(art(peca, largura), fundo, f'height:{alt}px')}{legenda(texto)}</div>"

    pg("claro", "04 · Assinaturas", "Um sistema, cinco formas", (
        '<div class="g" style="grid-template-columns:repeat(2,1fr)">'
        + caixa(horizontal("positivo"), 430, "#FFFFFF", "Principal, fundo claro", 196)
        + caixa(horizontal("negativo"), 430, NOITE, "Principal, fundo escuro", 196) + "</div>"
        '<div class="g" style="grid-template-columns:repeat(3,1fr);margin-top:22px">'
        + caixa(empilhado("positivo"), 190, "#FFFFFF", "Empilhada: espaços quadrados")
        + caixa(horizontal("positivo", "HOLDING"), 310, "#FFFFFF", "Holding: contratos e investidores")
        + caixa(so_simbolo("positivo"), 150, "#FFFFFF", "Símbolo: quando o nome já apareceu") + "</div>"))

    # 10 versões
    pg("escuro", "04 · Assinaturas", "Versões de cor", (
        '<div class="g" style="grid-template-columns:repeat(2,1fr)">'
        + caixa(horizontal("positivo"), 400, LUA, "Positiva: fundo claro", 208)
        + caixa(horizontal("negativo"), 400, "#15132A", "Negativa: fundo escuro", 208)
        + caixa(horizontal("preto"), 400, "#FFFFFF", "Preta: impressão em uma cor", 208)
        + caixa(horizontal("branco"), 400, ULTRA, "Branca: sobre cor ou foto escura", 208) + "</div>"))

    # 11 respiro e tamanho
    vb, corpo = horizontal("positivo")
    r = SIM["altura"] / 3
    caixa_vb = (vb[0] + 4 - r, 50 - r, vb[2] - 8 + 2 * r, 150 + 2 * r)
    marca = (f'<rect x="{caixa_vb[0] + 1}" y="{caixa_vb[1] + 1}" width="{caixa_vb[2] - 2}" height="{caixa_vb[3] - 2}" '
             f'fill="none" stroke="{VIOLETA}" stroke-width="2" stroke-dasharray="8 6"/>')
    for x, y in [(vb[0] + 4 - r, 100), (LARG_NOME, 100), (100, 50 - r), (100, 200)]:
        marca += f'<rect x="{x}" y="{y}" width="{r}" height="{r}" fill="{VIOLETA}" opacity=".22"/>'
    minimos = [(horizontal("positivo"), 120, "Horizontal: 120 px ou 30 mm"),
               (so_simbolo("positivo"), 24, "Símbolo: 24 px ou 8 mm")]
    pg("claro", "04 · Uso", "Respiro e tamanho mínimo", (
        '<div style="display:flex;gap:56px;align-items:flex-start"><div>'
        + tela(art((caixa_vb, marca + corpo), 620), "#FFFFFF", "width:700px;height:380px")
        + legenda("Respiro = 1/3 da altura do símbolo, em todos os lados.") + "</div><div>"
        + "".join(f'<div style="margin-bottom:40px">{tela(art(p, w), "#FFFFFF", "width:364px;height:120px")}{legenda(t)}</div>'
                  for p, w, t in minimos)
        + f'<p class="peq">Abaixo de 24 px, use o favicon do kit.</p></div></div>'))

    # 12 cores
    cores = [("Noite", NOITE, "Fundo principal"), ("Lua", LUA, "Fundo claro e texto"),
             ("Ultravioleta", ULTRA, "Destaque no claro"), ("Violeta", VIOLETA, "Destaque no escuro"),
             ("Lilás", LILAS, "Face 1 do símbolo"), ("Índigo", INDIGO, "Face 3 no claro")]

    def amostra(n, c, uso):
        rgb = " ".join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5))
        frente = LUA if contraste(c, LUA) > contraste(c, NOITE) else NOITE
        return (f'<div style="background:{c};color:{frente};border-radius:14px;height:300px;padding:18px;'
                f'display:flex;flex-direction:column;justify-content:flex-end;border:1px solid #2E2A4A">'
                f'<p style="font-weight:600">{n}</p><p class="mono" style="color:inherit;opacity:1">{c}<br>RGB {rgb}</p>'
                f'<p style="font-size:13px;margin-top:8px">{uso}</p></div>')

    barra = "".join(f'<span style="width:{p}%;background:{c}"></span>'
                    for c, p in [(NOITE, 60), (LUA, 25), (ULTRA, 7), (VIOLETA, 5), (LILAS, 3)])
    pg("escuro", "05 · Cores", "Noite e lua, com violeta no destaque", (
        '<div class="g" style="grid-template-columns:repeat(6,1fr)">' + "".join(amostra(*c) for c in cores) + "</div>"
        '<p class="mono" style="margin:36px 0 10px">Proporção de uso: 60% noite, 25% lua, 15% violetas</p>'
        f'<div style="display:flex;height:34px;border-radius:8px;overflow:hidden;border:1px solid #2E2A4A">{barra}</div>'
        '<p class="peq" style="margin-top:20px">Os valores são de tela. Para impressão, peça prova de cor à gráfica.</p>'))

    # 13 contraste
    pares = [("Lua sobre Noite", LUA, NOITE), ("Violeta sobre Noite", VIOLETA, NOITE),
             ("Lilás sobre Noite", LILAS, NOITE), ("Branco sobre Ultravioleta", "#FFFFFF", ULTRA),
             ("Noite sobre Lua", NOITE, LUA), ("Ultravioleta sobre Lua", ULTRA, LUA),
             ("Violeta sobre Lua", VIOLETA, LUA)]
    linhas = ""
    for n, f, b in pares:
        c = contraste(f, b)
        uso = "Qualquer texto" if c >= 4.5 else "Só texto grande" if c >= 3 else "Não usar em texto"
        linhas += (f'<tr><td><span style="display:inline-block;background:{b};color:{f};padding:2px 16px;border-radius:6px;'
                   f'font-weight:600;border:1px solid #CFCBE6">Aa</span></td><td>{n}</td><td class="mono" style="opacity:1">'
                   f'{f"{c:.1f}".replace(".", ",")}:1</td><td style="font-weight:600">{uso}</td></tr>')
    pg("claro", "05 · Cores", "Contraste para leitura", (
        '<table class="justa"><tr><th>Amostra</th><th>Par</th><th>Razão</th><th>Uso</th></tr>' + linhas + "</table>"
        '<p class="mono" style="margin-top:18px">Critério WCAG 2.1: 4,5:1 para texto normal, 3:1 para texto grande.</p>'))

    # 14 tipografia
    escala = [("Título", "font-size:44px;font-weight:700", "Sora 700 · 44"),
              ("Subtítulo", "font-size:28px;font-weight:600", "Sora 600 · 28"),
              ("Texto corrido para ler sem esforço.", "font-size:17px", "Sora 400 · 17"),
              ("RÓTULO E DADO 0123456789", "font-family:Plex;font-size:13px;letter-spacing:.14em", "IBM Plex Mono · 13")]
    pg("escuro", "06 · Tipografia", "Sora para falar, Plex Mono para medir", (
        '<div style="display:flex;gap:72px"><div style="width:400px">'
        '<p style="font-size:180px;font-weight:600;line-height:1.05">Aa</p><p style="font-weight:600">Sora</p>'
        '<p class="peq">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>áàâãéêíóôõúç 0123456789</p>'
        '<p style="font-family:Plex;font-size:64px;margin-top:30px">01<span style="color:var(--violeta)">_</span></p>'
        '<p style="font-weight:600">IBM Plex Mono</p><p class="peq">Dados, rótulos e código.</p></div><div style="flex:1">'
        + "".join(f'<div style="border-bottom:1px solid #2E2A4A;padding:24px 0"><p style="{s}">{t}</p>'
                  f'<p class="mono" style="margin-top:8px">{m}</p></div>' for t, s, m in escala)
        + '<p class="mono" style="margin-top:22px">Fontes livres, do Google Fonts.</p></div></div>'))

    # 15 arquitetura
    def no(x, y, w, t, s, cheio=False):
        fundo, cor = (NOITE, LUA) if cheio else ("#FFFFFF", NOITE)
        return (f'<rect x="{x}" y="{y}" width="{w}" height="70" rx="12" fill="{fundo}" stroke="{ULTRA}"/>'
                f'<text x="{x + w / 2}" y="{y + 32}" text-anchor="middle" font-family="Sora" font-weight="600" font-size="17" fill="{cor}">{t}</text>'
                f'<text x="{x + w / 2}" y="{y + 54}" text-anchor="middle" font-family="Plex" font-size="11" fill="{cor}">{s}</text>')

    arvore = no(420, 0, 280, "Véritas Holding", "contratos e investidores", True)
    arvore += no(420, 120, 280, "Véritas", "marca pública")
    arvore += f'<path d="M560 70V120M560 190V232M85 232H1035" stroke="{ULTRA}" fill="none"/>'
    for i, (_, setor) in enumerate(SETORES):
        x = 85 + i * 190
        arvore += f'<path d="M{x} 232V262" stroke="{ULTRA}" fill="none"/>' + no(x - 85, 262, 170, setor, "setor")
        arvore += f'<path d="M{x} 332V372" stroke="{ULTRA}" stroke-dasharray="4 4" fill="none"/>'
    arvore += no(0, 372, 1120, "Produtos com sócios", "nome próprio + assinatura “uma empresa véritas”")
    pg("claro", "07 · Arquitetura", "Uma marca mãe, um nome por setor", (
        f'<svg width="1120" height="446" style="margin-top:14px">{arvore}</svg>'))

    # 16 setores
    pg("escuro", "07 · Arquitetura", "Assinaturas por setor", (
        '<div class="g" style="grid-template-columns:repeat(3,1fr)">'
        + "".join(f'{tela(art(horizontal("negativo", s.upper()), 300), "#15132A", "height:154px")}' for _, s in SETORES)
        + "</div><div style=\"margin-top:20px\">"
        + tela(art(produto("negativo"), 520), "#15132A", "height:104px")
        + legenda("Assinatura para produtos criados com sócios.") + "</div>"))

    # 17 elementos
    def barra3d(x, altura_b, cor_frente, cor_lado, cor_topo):
        y = 240 - altura_b
        return (f'<path fill="{cor_frente}" d="M{x} {y}h44v{altura_b}h-44z"/>'
                f'<path fill="{cor_lado}" d="M{x + 44} {y}l22 -13v{altura_b}l-22 13z"/>'
                f'<path fill="{cor_topo}" d="M{x} {y}l22 -13h44l-22 13z"/>')

    barras = "".join(barra3d(40 + i * 82, a, VIOLETA, ULTRA, LILAS) for i, a in enumerate([70, 110, 150, 196]))
    g = 520 / SIM["altura"]
    pg("claro", "08 · Elementos", "Três recursos gráficos", (
        '<div class="g" style="grid-template-columns:repeat(3,1fr);margin-top:20px"><div>'
        + tela(f'<svg width="360" height="330">{grade(360, 330, 40, "#C9C3EE")}</svg>', "#FFFFFF", "height:330px")
        + legenda("Grade isométrica: fundos e diagramas.") + "</div><div>"
        + tela(f'<svg width="360" height="330">{simbolo("negativo", 40, -60, g)}</svg>', NOITE, "height:330px")
        + legenda("Símbolo grande e cortado: capas.") + "</div><div>"
        + tela(f'<svg width="360" height="260">{barras}<path d="M20 240h340" stroke="#4A4570"/></svg>', NOITE, "height:330px")
        + legenda("Barras em três tons: gráficos de dados.") + "</div></div>"))

    # 18 aplicações de identidade
    def icone_web(largura, raio):
        return art(((0, 0, 1024, 1024), icone(None, raio).split(">", 1)[1].rsplit("</svg>", 1)[0]), largura)

    contato = f"nome@{DOMINIO}<br>+55 11 00000-0000<br>{DOMINIO}"
    frente = tela(art(empilhado("negativo"), 130), NOITE, "width:360px;height:200px;border-radius:8px")
    verso = ('<div style="width:360px;height:200px;background:#fff;border-radius:8px;padding:22px;display:flex;'
             f'flex-direction:column;justify-content:space-between">{art(horizontal("positivo"), 160)}<div>'
             '<p style="font-weight:600;font-size:15px">Nome Sobrenome</p><p class="mono" style="margin-top:0">Fundador · Engenharia</p>'
             f'<p style="font-size:11px;line-height:1.5;margin-top:8px">{contato}</p></div></div>')
    assinatura = ('<div style="background:#fff;border-radius:8px;padding:20px 24px;display:flex;gap:20px;align-items:center">'
                  f'{art(so_simbolo("positivo"), 64)}<div style="border-left:2px solid {ULTRA};padding-left:18px">'
                  '<p style="font-weight:600;font-size:15px">Nome Sobrenome</p>'
                  '<p style="font-size:12px">Fundador · Véritas Saúde</p>'
                  f'<p style="font-size:12px;color:{ULTRA}">nome@{DOMINIO}</p></div></div>')
    aba = ('<div style="background:#DDDAEF;border-radius:10px;padding:8px 8px 0;width:300px">'
           '<div style="background:#fff;border-radius:8px 8px 0 0;padding:9px 12px;display:flex;gap:10px;align-items:center;width:220px">'
           f'{icone_web(18, 0.22)}<span style="font-size:12px">Véritas</span></div></div>')
    pg("claro", "09 · Aplicações", "Cartão, e-mail, app e navegador", (
        '<div style="display:flex;gap:48px"><div>' + frente + legenda("Cartão 9 × 5 cm, frente") + '<div style="height:20px"></div>'
        + verso + legenda("Cartão, verso") + '</div><div style="flex:1">' + assinatura + legenda("Assinatura de e-mail")
        + '<div style="display:flex;gap:36px;align-items:flex-end;margin-top:36px"><div>' + icone_web(150, 0.22)
        + legenda("Ícone de app") + "</div><div>" + aba + legenda("Favicon") + "</div></div>"
        f'<p class="mono" style="margin-top:36px">{DOMINIO} é uma proposta de domínio, ainda não registrado.</p></div></div>'))

    # 19 site
    e = 330 / SIM["altura"]
    chips = "".join(f'<span style="border:1px solid #2E2A4A;border-radius:99px;padding:7px 16px;font-size:13px">{s}</span>'
                    for _, s in SETORES)
    pg("escuro", "09 · Aplicações", "Site", (
        '<div style="border:1px solid #2E2A4A;border-radius:16px;overflow:hidden">'
        '<div style="background:#1C1933;padding:10px 18px;display:flex;gap:8px;align-items:center">'
        + '<span style="width:10px;height:10px;border-radius:9px;background:#4A4570"></span>' * 3
        + f'<span class="mono" style="margin:0 0 0 18px">{DOMINIO}</span></div>'
        '<div style="position:relative;height:470px;padding:28px 40px">'
        f'<svg width="1120" height="470" style="position:absolute;left:0;top:0">{grade(1120, 470, 48, GRADE_ESCURA)}'
        f'{simbolo("negativo", 1050 - SIM["largura"] * e, 100, e)}</svg>'
        '<div style="position:relative">'
        f'<div style="display:flex;justify-content:space-between;align-items:center">{art(horizontal("negativo"), 180)}'
        '<p style="font-size:14px">Setores&emsp;&emsp;Como trabalhamos&emsp;&emsp;Contato</p></div>'
        '<p style="font-size:52px;font-weight:700;line-height:1.12;margin-top:72px;max-width:560px">Engenharia do impossível.</p>'
        '<p style="margin-top:16px;max-width:520px">Criamos produtos com quem vive a dor do negócio.</p>'
        f'<span style="display:inline-block;background:{ULTRA};color:#fff;border-radius:10px;padding:13px 24px;'
        'font-weight:600;font-size:15px;margin-top:26px">Falar com a Véritas</span>'
        f'<div style="display:flex;gap:10px;margin-top:48px">{chips}</div></div></div></div>'))

    # 20 redes e apresentação
    capa = capa_linkedin().replace('width="1584" height="396"',
                                   'style="width:720px;height:180px;display:block;border-radius:10px"', 1)
    e = 300 / SIM["altura"]
    slide = (f'<svg width="480" height="270" style="border-radius:10px;display:block;background:{NOITE}">'
             f'{simbolo("negativo", 300, -30, e)}'
             f'<text x="34" y="52" font-family="Plex" font-size="11" letter-spacing="2" fill="{VIOLETA}">VÉRITAS SAÚDE · 2027</text>'
             f'<text x="34" y="132" font-family="Sora" font-weight="700" font-size="30" fill="{LUA}">Título da</text>'
             f'<text x="34" y="170" font-family="Sora" font-weight="700" font-size="30" fill="{LUA}">apresentação</text>'
             f'<g transform="translate(70 220) scale(.16)">{horizontal("negativo")[1]}</g></svg>')
    pg("claro", "09 · Aplicações", "LinkedIn e apresentação", (
        capa + legenda("Capa de perfil no LinkedIn, 1584 × 396 px")
        + '<div style="display:flex;gap:32px;margin-top:22px;align-items:flex-end">' + slide
        + '<p class="mono">Capa de apresentação, 16:9</p></div>'))

    # 21 não fazer
    def errado(conteudo, texto, fundo="#FFFFFF"):
        return (f'<div>{tela(conteudo, fundo, "height:196px")}<p style="margin-top:10px;font-size:15px">'
                f'<span style="color:#FF6B6B;font-weight:700">✕</span>&ensp;{texto}</p></div>')

    cores_erradas = simbolo("positivo")
    for certa, trocada in [(VIOLETA, "#F2C200"), (ULTRA, "#1F9D55"), (INDIGO, "#D7263D")]:
        cores_erradas = cores_erradas.replace(certa, trocada)
    vbs = so_simbolo("positivo")[0]
    vbh, ch = horizontal("positivo")
    esticado = (f'<svg viewBox="{vbh[0]} {vbh[1]} {vbh[2]} {vbh[3]}" preserveAspectRatio="none" '
                f'style="width:320px;height:40px">{ch}</svg>')
    listras = "repeating-linear-gradient(45deg,#8572FF 0 14px,#F2C200 14px 28px,#0B0A14 28px 42px)"
    pg("escuro", "10 · Cuidados", "O que não fazer", (
        '<div class="g" style="grid-template-columns:repeat(3,1fr)">'
        + errado(esticado, "Não esticar")
        + errado(art(so_simbolo("positivo"), 120, "transform:rotate(38deg)"), "Não girar o símbolo")
        + errado(art((vbs, cores_erradas), 130), "Não trocar as cores")
        + errado(art(horizontal("positivo"), 300, "filter:drop-shadow(6px 8px 4px rgba(133,114,255,.9))"), "Não usar sombra ou brilho")
        + errado(art(so_nome("positivo", acento=False), 240), "Não tirar o acento")
        + errado(art(horizontal("positivo"), 300), "Não usar sobre fundo confuso", listras)
        + "</div>"))
    return telas


def gerar_manual(destino):
    css = f"""
@font-face{{font-family:Sora;src:url({fonte_web('Sora.ttf')}) format("woff");font-weight:100 800}}
@font-face{{font-family:Plex;src:url({fonte_web('PlexMono-Regular.ttf')}) format("woff");font-weight:400}}
@font-face{{font-family:Plex;src:url({fonte_web('PlexMono-SemiBold.ttf')}) format("woff");font-weight:600}}
:root{{--noite:{NOITE};--lua:{LUA};--ultra:{ULTRA};--violeta:{VIOLETA}}}
@page{{size:1280px 720px;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{background:#232136;font-family:Sora,sans-serif;padding:20px 0}}
.p{{width:1280px;height:720px;position:relative;overflow:hidden;margin:0 auto 20px;padding:56px 80px;zoom:var(--z,1)}}
.escuro{{background:var(--noite);color:var(--lua)}}
.claro{{background:var(--lua);color:var(--noite)}}
.rot{{font-family:Plex;font-weight:600;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--violeta)}}
.claro .rot{{color:var(--ultra)}}
h2{{font-size:36px;font-weight:600;line-height:1.2;margin:10px 0 28px}}
p{{font-size:18px;line-height:1.55}}
.peq{{font-size:15px}}
.mono{{font-family:Plex;font-size:12px;line-height:1.6;opacity:.75}}
.g{{display:grid;gap:22px}}
.cx{{border:1px solid rgba(133,114,255,.35);border-radius:14px;padding:22px}}
table{{border-collapse:collapse;width:100%;font-size:17px}}
th{{text-align:left;font:600 12px Plex;letter-spacing:.12em;text-transform:uppercase;padding:0 12px 12px 0}}
td{{padding:17px 12px 17px 0;border-top:1px solid rgba(133,114,255,.35)}}
.justa td{{padding-top:12px;padding-bottom:12px}}
.pag{{position:absolute;right:36px;bottom:22px;font-family:Plex;font-size:11px;opacity:.6}}
@media print{{body{{background:none;padding:0}}.p{{margin:0;zoom:1;break-after:page}}}}
"""
    js = ("function z(){document.documentElement.style.setProperty('--z',Math.min(1,(innerWidth-16)/1280))}"
          "addEventListener('resize',z);z()")
    destino.write_text(
        '<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Véritas · Manual de marca</title>\n"
        "<!-- Sora e IBM Plex Mono: SIL Open Font License 1.1. -->\n"
        f"<style>{css}</style></head>\n<body>\n" + "\n".join(paginas()) + f"\n<script>{js}</script></body></html>\n",
        encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp) / "veritas-kit"
        gerar_kit(pasta)
        with zipfile.ZipFile(AQUI / "veritas-kit.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for arquivo in sorted(pasta.rglob("*")):
                if arquivo.is_file():
                    z.write(arquivo, arquivo.relative_to(pasta.parent))
    gerar_manual(AQUI / "manual.html")


if __name__ == "__main__":
    main()
