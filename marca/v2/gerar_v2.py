#!/usr/bin/env python3
"""Véritas, marca v2: o impossível que se constrói.

Saída, nesta pasta:
  experiencia.html  a marca explicada forma por forma, com o objeto que gira
  manual.html       manual de marca atualizado
  veritas-kit.zip   logos, ícones, capa e abertura animada

Usa a base da v1 (../gerar_marca.py). Requer fonttools e macOS (sips).
"""
import itertools
import json
import math
import re
import sys
import tempfile
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import gerar_marca as base  # noqa: E402

H, NOITE, LUA = base.H, base.NOITE, base.LUA
INDIGO, ULTRA, VIOLETA, LILAS = base.INDIGO, base.ULTRA, base.VIOLETA, base.LILAS
K = 4
# 12 cubos em três vigas: dor (x), engenharia (y), produto (z). O último leva o corte.
CAMINHO = [(i, 0, 0) for i in range(K + 1)] + [(K, j, 0) for j in range(1, K + 1)] + [(K, K, n) for n in range(1, K)]
SETOR_DO_NOME = {"SAÚDE": 4, "EDUCAÇÃO": 5, "FINANÇAS": 0, "INOVAÇÃO": 1, "AEROESPACIAL": 2, "GAMES": 3}
LUZ_NEG = {"y": "#FFFFFF", "z": "#E6E2FF", "x": "#BEB4FF"}
LUZ_POS = {"y": "#D8D1FF", "z": "#B3A5FF", "x": "#9A89FF"}  # aceso é sempre mais claro
NEG3D = {"y": LILAS, "z": VIOLETA, "x": ULTRA, "-x": "#5A49C8", "-y": "#2C1F9E", "-z": "#3A2BB5", "corte": "#FFFFFF"}
POS3D = {"y": VIOLETA, "z": ULTRA, "x": INDIGO, "-x": "#6D5BE0", "-y": "#1E1275", "-z": "#24178A", "corte": NOITE}
LADO = (math.radians(38), math.radians(22))  # vista de lado, com o corte à mostra


# ---------------------------------------------------------------- símbolo plano
def triangulos():
    """Malha triangular do ponto de vista certo: {triângulo: (face, setor)}."""
    ex, ey, ez = (1, 0), (-1, 1), (0, -1)

    def soma(p, v, s=1):
        return (p[0] + s * v[0], p[1] + s * v[1])

    cobre = {}
    for q, (i, j, l) in enumerate(CAMINHO):
        c = (i * ex[0] + j * ey[0] + l * ez[0], i * ex[1] + j * ey[1] + l * ez[1])
        faces = {"x": [c, soma(c, ez, -1), soma(c, ex), soma(c, ey, -1)],
                 "y": [c, soma(c, ex, -1), soma(c, ey), soma(c, ez, -1)],
                 "z": [c, soma(c, ey, -1), soma(c, ez), soma(c, ex, -1)]}
        for f, (a, b, cc, d) in faces.items():
            for t in ((a, b, cc), (a, cc, d)):
                t = frozenset((-x - y, x) for x, y in t)  # giro de 120°: o produto fica no topo
                cobre.setdefault(t, []).append((q, i + j + l, f))
    dono = {}
    for t, lista in cobre.items():
        fim = any(q == len(CAMINHO) - 1 for q, _, _ in lista)
        q, _, f = max(lista, key=lambda c, fim=fim: c[1] + (3 * K if fim and c[0] < K / 2 else 0))
        dono[t] = (f, q // 2, q)
    return dono


def construir_simbolo(altura=150):
    malha = triangulos()
    dono = {t: v[0] for t, v in malha.items()}
    u = altura / ((K + 2) * H)
    pontos = [p for t in dono for p in t]
    origem = (min(a + b / 2 for a, b in pontos) * u, min(b * H for _, b in pontos) * u)

    def xy(a, b):
        return ((a + b / 2) * u - origem[0], b * H * u - origem[1])

    def tri(t):
        return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in (xy(*p) for p in t)) + "Z"

    setores = [{f: "".join(tri(t) for t, v in malha.items() if v[0] == f and v[1] == s) for f in "xyz"}
               for s in range(6)]
    arestas = {}
    for t, f in dono.items():
        for a in itertools.combinations(sorted(t), 2):
            arestas.setdefault(a, []).append(f)
    linhas = "".join("M{:.2f} {:.2f}L{:.2f} {:.2f}".format(*xy(*a), *xy(*b))
                     for (a, b), fs in arestas.items() if len(fs) == 1 or fs[0] != fs[1])
    rotulos = []
    for q in range(len(CAMINHO)):
        meus = [xy(*p) for t, v in malha.items() if v[2] == q for p in t]
        rotulos.append((sum(x for x, _ in meus) / len(meus), sum(y for _, y in meus) / len(meus)))
    return dict(cor={f: base._poligono(*base._contorno(dono, f), u, origem, 0) for f in "xyz"},
                um={f: base._poligono(*base._contorno(dono, f), u, origem, altura * 0.013) for f in "xyz"},
                largura=max(a + b / 2 for a, b in pontos) * u - origem[0], altura=altura, passo=u,
                origem=origem, setores=setores, v0=xy(0, 0), rotulos=rotulos, linhas=linhas)


SIM = construir_simbolo()
U = SIM["passo"]
# A sobra do corte, vista do ponto certo (em unidades da grade): é o acento.
PECA = [(0.5, -H), (1, 0), (0.5, H), (-0.5, H)]
CASA = (SIM["v0"][0] - U, SIM["v0"][1])                                   # onde ela estava
_dy = -(2 * H + 0.4) * U
ALTO = (CASA[0] - _dy / math.tan(math.radians(60)), CASA[1] + _dy)        # onde ela paira no símbolo


def peca(cx, cy, u):
    return "M" + "L".join(f"{cx + x * u:.2f} {cy + y * u:.2f}" for x, y in PECA) + "Z"


# ---------------------------------------------------------------- nome: cortes nas direções da grade
M = 9
BARRA, CONTRA = (0.5, -0.866), (0.5, 0.866)  # direções "/" e "\"
U_ACENTO = 2 * M / H                          # largura da sobra = espessura da letra
ACENTO_EM = (174, 86 - H * U_ACENTO)
LARG_NOME = 567


def _fita(pts, m=M):
    n, e, d = len(pts), [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        comp = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / comp * m, (b[0] - a[0]) / comp * m
        e.append((p[0] + nx, p[1] + ny))
        d.append((p[0] - nx, p[1] - ny))
    return e + d[::-1]


def _recorta(poly, p, dr, ref):
    """Mantém o lado da reta (p, dr) onde está o ponto `ref`."""
    def lado(q):
        return dr[0] * (q[1] - p[1]) - dr[1] * (q[0] - p[0])

    s = 1 if lado(ref) > 0 else -1
    saida = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        fa, fb = s * lado(a), s * lado(b)
        if fa >= 0:
            saida.append(a)
        if fa * fb < 0:
            t = fa / (fa - fb)
            saida.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return saida


def _poli(pts):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + "Z"


def _reta(a, b, ini=None, fim=None, folga=40):
    comp = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / comp, (b[1] - a[1]) / comp
    a2 = (a[0] - ux * folga, a[1] - uy * folga) if ini else a
    b2 = (b[0] + ux * folga, b[1] + uy * folga) if fim else b
    poly, meio = _fita([a2, b2]), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for p, dr in ((a, ini), (b, fim)):
        if dr:
            poly = _recorta(poly, p, dr, meio)
    return _poli(poly)


def _arco(cx, cy, rx, ry, t0, t1):
    n = max(8, int(abs(t1 - t0) / 3))
    return [(cx + rx * math.cos(math.radians(t0 + (t1 - t0) * i / n)),
             cy + ry * math.sin(math.radians(t0 + (t1 - t0) * i / n))) for i in range(n + 1)]


def _ponta(pts, corte, folga=26):
    """Trecho curvo cujo primeiro ponto é uma ponta cortada."""
    p, q = pts[0], pts[1]
    comp = math.dist(p, q)
    antes = (p[0] + (p[0] - q[0]) / comp * folga, p[1] + (p[1] - q[1]) / comp * folga)
    return _poli(_recorta(_fita([antes] + pts), p, corte, pts[-1]))


def _bez(seg, n=20):
    p0, p1, p2, p3 = seg
    return [tuple((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * p1[k] + 3 * (1 - t) * t * t * p2[k] + t**3 * p3[k]
                  for k in (0, 1)) for t in (i / n for i in range(n + 1))]


def _letras():
    out = []
    # v: os mesmos 60° do símbolo
    th, b = 2 * M / math.sin(math.radians(60)), 14
    w = 200 / math.tan(math.radians(60)) + b
    yi = 100 + (w / 2 - th) * math.tan(math.radians(60))
    out.append(_poli([(0, 100), (th, 100), (w / 2, yi), (w - th, 100), (w, 100), (w / 2 + b / 2, 200), (w / 2 - b / 2, 200)]))
    # e
    cx = 170
    out.append(_poli([(cx - 39, 141), (cx + 46, 141), (cx + 48, 150), (cx + 48, 159), (cx - 39, 159)]))
    out.append(_ponta(_arco(cx, 150, 39, 41, 45, 100), CONTRA))
    out.append(_poli(_fita(_arco(cx, 150, 39, 41, 96, 360))))
    # r
    s = 240
    out.append(_reta((s, 100), (s, 200)))
    out.append(_poli(_fita(_arco(s + 38, 147, 38, 38, 180, 270))))
    out.append(_reta((s + 37, 109), (s + 53, 109), fim=CONTRA))
    # i: o ponto é o contorno de um cubo visto pela quina
    out.append(_reta((312, 100), (312, 200)))
    out.append(_poli([(312 + 12 * math.cos(math.radians(a)), 77 + 12 * math.sin(math.radians(a))) for a in range(0, 360, 60)]))
    # t
    s = 355
    out.append(_reta((s, 176), (s, 76)))  # topo reto: só o acento chama atenção
    out.append(_poli(_fita(_arco(s + 16, 175, 16, 16, 180, 90))))
    out.append(_reta((s + 15, 191), (s + 30, 191), fim=BARRA))
    out.append(_reta((339, 109), (379, 109), ini=BARRA, fim=BARRA))
    # a
    cx = 438
    out.append(base._anel(cx, 150, 39, 41, M))
    out.append(_reta((477, 100), (477, 200)))
    # s
    curva = [((520, 117), (514, 111), (506, 109), (497, 109)), ((497, 109), (482, 109), (473, 117), (473, 128)),
             ((473, 128), (473, 140), (484, 145), (498, 148)), ((498, 148), (513, 151), (522, 157), (522, 170)),
             ((522, 170), (522, 183), (511, 191), (496, 191)), ((496, 191), (485, 191), (476, 188), (470, 181))]
    curva = [tuple((x + 36, y) for x, y in seg) for seg in curva]
    out.append(_ponta(_bez(curva[0]) + _bez(curva[1])[1:3], BARRA, 14))
    meio = _bez(curva[0])[-2:]
    for seg in curva[1:-1]:
        meio += _bez(seg)[1:]
    out.append(_poli(_fita(meio + _bez(curva[-1])[1:3])))
    out.append(_ponta(_bez(curva[-1])[::-1], BARRA, 14))
    return "".join(out)


NOME = _letras()
ACENTO = peca(*ACENTO_EM, U_ACENTO)


# ---------------------------------------------------------------- o objeto em 3D
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rot(v, k, a):
    c, s, x, d = math.cos(a), math.sin(a), cross(k, v), dot(k, v)
    return tuple(v[i] * c + x[i] * s + k[i] * d * (1 - c) for i in range(3))


R2 = 2 ** -0.5
R0 = tuple(x / 6 ** 0.5 for x in (-1, -1, 2))
U0 = (R2, -R2, 0.0)
F0 = tuple(3 ** -0.5 for _ in range(3))
MUNDO = [(j, i, l) for i, j, l in CAMINHO]  # troca x e y para a câmera não espelhar


def _faces(o, lista):
    return [(n, tipo, [tuple(o[k] + v[k] for k in range(3)) for v in vs]) for n, tipo, vs in lista]


CUBO = [((1, 0, 0), "y", [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
        ((0, 1, 0), "x", [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)]),
        ((0, 0, 1), "z", [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
        ((-1, 0, 0), "-x", [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)]),
        ((0, -1, 0), "-y", [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
        ((0, 0, -1), "-z", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])]
_DIAG = [(0, 0, 0), (1, 0, 1), (1, 1, 1), (0, 1, 0)]  # plano do corte: z = x
# Cubo cortado (fica z <= x) e a sobra (z >= x).
CORTADO = [((1, 0, 0), "y", [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
           ((0, 1, 0), "x", [(0, 1, 0), (1, 1, 0), (1, 1, 1)]),
           ((0, -1, 0), "-y", [(0, 0, 0), (1, 0, 0), (1, 0, 1)]),
           ((0, 0, -1), "-z", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]),
           ((-R2, 0, R2), "corte", _DIAG)]
SOBRA = [((0, 0, 1), "z", [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
         ((0, 1, 0), "x", [(0, 1, 0), (0, 1, 1), (1, 1, 1)]),
         ((-1, 0, 0), "-x", [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)]),
         ((0, -1, 0), "-y", [(0, 0, 0), (1, 0, 1), (0, 0, 1)]),
         ((R2, 0, -R2), "corte", _DIAG)]


def montar_objeto():
    cheio = set(MUNDO)
    cubos = []
    for q, o in enumerate(MUNDO):
        faces = [(n, tipo, vs) for n, tipo, vs in (CORTADO if q == len(MUNDO) - 1 else CUBO)
                 if tipo == "corte" or tuple(o[k] + n[k] for k in range(3)) not in cheio]
        cubos.append(dict(c=tuple(o[k] + 0.5 for k in range(3)), s=q // 2, q=q, f=_faces(o, faces)))
    return cubos


OBJ = montar_objeto()
CENTRO = tuple(sum(c["c"][k] for c in OBJ) / len(OBJ) for k in range(3))
ESC = U / math.sqrt(2 / 3)
_v = tuple(OBJ[0]["c"][k] - CENTRO[k] for k in range(3))
OX, OY = SIM["v0"][0] - dot(_v, R0) * ESC, SIM["v0"][1] + dot(_v, U0) * ESC


def camera(giro, tomba):
    r, u, f = R0, U0, F0
    r, f = rot(r, u, giro), rot(f, u, giro)
    u, f = rot(u, r, tomba), rot(f, r, tomba)
    return r, u, f


def projetar(v, cam):
    q = tuple(v[k] - CENTRO[k] for k in range(3))
    return (OX + dot(q, cam[0]) * ESC, OY - dot(q, cam[1]) * ESC)


def cena(giro=0.0, tomba=0.0, cores=NEG3D, setor=None, corte=None, arestas=None):
    """O objeto visto de (giro, tomba), em coordenadas do símbolo. (0, 0) é o ponto certo."""
    cam = camera(giro, tomba)
    saida = []
    for cubo in sorted(OBJ, key=lambda c: dot(c["c"], cam[2])):
        for n, tipo, vs in cubo["f"]:
            if dot(n, cam[2]) <= 1e-6:
                continue
            cor = cores[tipo]
            if setor is not None and cubo["s"] == setor and tipo in LUZ_NEG:
                cor = (LUZ_NEG if cores is NEG3D else LUZ_POS)[tipo]
            if tipo == "corte" and corte:
                cor = corte
            borda = f'stroke="{arestas}" stroke-width="1"' if arestas else f'stroke="{cor}" stroke-width=".6"'
            pts = "L".join(f"{x:.2f} {y:.2f}" for x, y in (projetar(v, cam) for v in vs))
            saida.append(f'<path fill="{cor}" {borda} stroke-linejoin="round" d="M{pts}Z"/>')
    return "".join(saida)


def vista(giro=0.0, tomba=0.0, folga=6, **kw):
    """(viewBox, corpo) de uma vista do objeto."""
    cam = camera(giro, tomba)
    pts = [projetar(v, cam) for c in OBJ for _, _, vs in c["f"] for v in vs]
    x0, x1 = min(x for x, _ in pts) - folga, max(x for x, _ in pts) + folga
    y0, y1 = min(y for _, y in pts) - folga, max(y for _, y in pts) + folga
    return (x0, y0, x1 - x0, y1 - y0), cena(giro, tomba, **kw)


# ---------------------------------------------------------------- assinaturas v2 (substituem as da base)
def simbolo(esq, x=0.0, y=0.0, escala=1.0, setor=None, com_peca=False):
    e = base.ESQUEMAS[esq]
    paths = ""
    for face, d in SIM["um" if e["mono"] else "cor"].items():
        cor = e["faces"][face]
        borda = "" if e["mono"] else f' stroke="{cor}" stroke-width=".5" stroke-linejoin="round"'
        paths += f'<path fill="{cor}"{borda} d="{d}"/>'
    if setor is not None and not e["mono"]:
        for face, d in SIM["setores"][setor].items():
            cor = (LUZ_NEG if esq == "negativo" else LUZ_POS)[face]
            paths += f'<path fill="{cor}" stroke="{cor}" stroke-width=".5" d="{d}"/>'
    if com_peca:
        paths += f'<path fill="{e["acento"]}" d="{peca(*ALTO, U)}"/>'
    return f'<g transform="translate({x:.2f} {y:.2f}) scale({escala:.4f})">{paths}</g>'


def so_simbolo(esq):
    topo, direita = ALTO[1] - H * U, max(SIM["largura"], ALTO[0] + U)  # a peça passa das bordas do V
    return (-4, topo - 4, direita + 8, SIM["altura"] - topo + 8), simbolo(esq, com_peca=True)


def horizontal(esq, descritor=None):
    x0 = -SIM["largura"] - 52
    corpo, fundo = simbolo(esq, x0, 50, setor=SETOR_DO_NOME.get(descritor)) + base.nome(esq), 204
    if descritor:
        cor = base.ESQUEMAS[esq]["texto" if descritor == "HOLDING" else "acento"]
        d, _ = base.SORA_600.caminho(descritor, 30, LARG_NOME, 258, 12, "end")
        corpo, fundo = corpo + f'<path fill="{cor}" d="{d}"/>', 270
    return (x0 - 4, 46, LARG_NOME - x0 + 8, fundo - 46), corpo


def icone(px, raio=0.0, proporcao=0.68):
    (x, y, w, h), corpo = so_simbolo("negativo")
    lado = 1024
    s = lado * proporcao / max(w, h)
    g = f'<g transform="translate({(lado - w * s) / 2 - x * s:.1f} {(lado - h * s) / 2 - y * s:.1f}) scale({s:.4f})">{corpo}</g>'
    return base.svg((0, 0, lado, lado), f'<rect width="{lado}" height="{lado}" rx="{lado * raio:.0f}" fill="{NOITE}"/>{g}', px)


def capa_linkedin():
    larg, alt = 1584, 396
    corpo = f'<rect width="{larg}" height="{alt}" fill="{NOITE}"/>' + base.grade(larg, alt, 44, base.GRADE_ESCURA)
    # O nome está na capa, então o símbolo vai sem a peça: ela já está no e.
    k = 270 / SIM["altura"]
    corpo += simbolo("negativo", larg - SIM["largura"] * k - 80, (alt - 270) / 2, k)
    d, _ = base.SORA_600.caminho("Engenharia do impossível.", 50, 440, 200)
    corpo += f'<path fill="{LUA}" d="{d}"/>'
    (x, y, w, _), logo = horizontal("negativo")
    k = 260 / w
    corpo += f'<g transform="translate({440 - x * k:.1f} {250 - y * k:.1f}) scale({k:.4f})">{logo}</g>'
    return base.svg((0, 0, larg, alt), corpo, larg)


base.SIM, base.NOME, base.ACENTO, base.LARG_NOME = SIM, NOME, ACENTO, LARG_NOME
base.simbolo, base.so_simbolo, base.horizontal = simbolo, so_simbolo, horizontal
base.icone, base.capa_linkedin = icone, capa_linkedin


# ---------------------------------------------------------------- abertura animada
def abertura():
    """SVG animado: o objeto gira até fechar e a sobra pousa no e."""
    x0 = -SIM["largura"] - 52
    caixa = (x0 - 110, -70, LARG_NOME - x0 + 190, 340)
    gira, voa, total = 2.6, 1.0, 7.0
    n = 36

    def quadro(corpo, ini, fim):
        chaves = [0, ini / total, fim / total]
        valores = ["hidden", "visible", "hidden"]
        if ini == 0:
            chaves, valores = chaves[1:], valores[1:]
        if fim >= total:
            chaves, valores = chaves[:-1], valores[:-1]
        anim = (f'<animate attributeName="visibility" calcMode="discrete" dur="{total}s" repeatCount="indefinite" '
                f'values="{";".join(valores)}" keyTimes="{";".join(f"{c:.4f}" for c in chaves)}"/>') if len(chaves) > 1 else ""
        return f'<g visibility="{"visible" if ini == 0 else "hidden"}">{anim}{corpo}</g>'

    partes = []
    for i in range(n):
        k = i / (n - 1)
        e = 4 * k**3 if k < 0.5 else 1 - (-2 * k + 2) ** 3 / 2
        ini, fim = gira * i / n, gira * (i + 1) / n
        partes.append(quadro(f'<g transform="translate({x0:.1f} 50)">{cena(LADO[0] * (1 - e), LADO[1] * (1 - e))}</g>', ini, fim))
    # No ponto certo, o objeto é o símbolo plano (sem as emendas entre cubos).
    partes.append(quadro(simbolo("negativo", x0, 50), gira, total))
    de = (x0 + CASA[0], 50 + CASA[1])
    for i in range(20):
        k = (i + 1) / 20
        e = 4 * k**3 if k < 0.5 else 1 - (-2 * k + 2) ** 3 / 2
        meio = ((de[0] + ACENTO_EM[0]) / 2, min(de[1], ACENTO_EM[1]) - 90)
        x = (1 - e) ** 2 * de[0] + 2 * (1 - e) * e * meio[0] + e * e * ACENTO_EM[0]
        y = (1 - e) ** 2 * de[1] + 2 * (1 - e) * e * meio[1] + e * e * ACENTO_EM[1]
        ini, fim = 3.2 + voa * i / 20, 3.2 + voa * (i + 1) / 20 if i < 19 else total
        partes.append(quadro(f'<path fill="{VIOLETA}" d="{peca(x, y, U + (U_ACENTO - U) * e)}"/>', ini, fim))
    nome = (f'<path fill="{LUA}" opacity="0" d="{NOME}"><animate attributeName="opacity" dur="{total}s" '
            f'repeatCount="indefinite" values="0;0;1;1" keyTimes="0;{3.3 / total:.3f};{4.1 / total:.3f};1"/></path>')
    x, y, w, h = caixa
    return base.svg(caixa, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{NOITE}"/>{"".join(partes)}{nome}', 1200)


# ---------------------------------------------------------------- manual: telas novas
def _linhas_da_grade():
    """Retas a 0°, 60° e 120° que passam pelos cortes do nome (coordenadas do nome)."""
    ax, ay = ACENTO_EM
    h = U_ACENTO
    pontos = [(0, 100, 60), (200 / math.tan(math.radians(60)) + 14, 100, 120), (ax - 0.5 * h, ay + H * h, -60),
              (ax + h, ay, 60), (293, 109, 60), (339, 109, -60), (385, 191, -60)]
    linhas = [f"M-40 {y}H{LARG_NOME + 40}" for y in (100, 200)]
    for x, y, ang in pontos:
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        linhas.append(f"M{x - dx * 190:.1f} {y - dy * 190:.1f}L{x + dx * 190:.1f} {y + dy * 190:.1f}")
    return "".join(linhas)


GUIAS = _linhas_da_grade()


def telas_novas():
    lado = vista(*LADO, corte="#FFFFFF")
    frente = ((-6, -6, SIM["largura"] + 12, 162), simbolo("negativo"))
    caixa = base.tela
    leg = base.legenda

    def p(tema, rotulo, titulo, corpo):
        return f'<section class="p {tema}"><p class="rot">{rotulo}</p><h2>{titulo}</h2>{corpo}<span class="pag">véritas · 00</span></section>'

    telas = [p("escuro", "03 · Símbolo", "O impossível que se constrói", (
        '<div class="g" style="grid-template-columns:1fr 1fr 1fr">'
        f'<div>{caixa(base.art(frente, 300), "#15132A", "height:330px")}{leg("Do ponto certo: um V que não poderia existir.")}</div>'
        f'<div>{caixa(base.art(lado, 320), "#15132A", "height:330px")}{leg("De lado: três vigas retas que não se fecham.")}</div>'
        '<div style="padding-top:8px"><p>Um triângulo impossível desenhado é uma ilusão. '
        "Uma marca chamada Verdade precisa de algo real.</p><p style=\"margin-top:18px\">Este objeto pode ser construído. "
        "O que o fecha é o ponto de vista, e achar o ponto de vista é o trabalho da Véritas em cada setor.</p></div></div>"
        '<p class="mono" style="margin-top:28px">A dor (viga direita) e a engenharia (viga esquerda) se tocam de verdade. '
        "O produto (viga de cima) sai da engenharia e só encontra a dor quando visto do lugar certo.</p>"))]

    passos = [(LADO[0], LADO[1], "De lado: a face cortada aparece."),
              (LADO[0] * 0.4, LADO[1] * 0.4, "Chegando: a face afina."),
              (0.0, 0.0, "No ponto certo: o corte some.")]
    quadros = ""
    for g, t, texto in passos:
        cam = camera(g, t)
        cx, cy = projetar(OBJ[-1]["c"], cam)
        recorte = ((cx - 2.4 * U, cy - 2.2 * U, 4.8 * U, 4.4 * U), cena(g, t, corte="#FFFFFF"))
        visivel = max(0.0, dot(CORTADO[-1][0], cam[2])) / dot(CORTADO[-1][0], camera(*LADO)[2])
        quadros += (f'<div>{caixa(base.art(recorte, 300), "#15132A", "height:300px")}{leg(texto)}'
                    f'<p style="font-size:28px;font-weight:600">{visivel:.0%}</p><p class="mono">de face cortada à vista</p></div>')
    telas.append(p("escuro", "03 · Símbolo", "Um único corte a 45°", (
        f'<div class="g" style="grid-template-columns:repeat(3,1fr)">{quadros}</div>'
        '<p style="margin-top:22px">A ponta da terceira viga é cortada na direção exata do olhar. '
        "Do ponto certo, o corte vira uma linha sem largura. A melhor engenharia não aparece.</p>")))

    marca_casa = (f'<path fill="none" stroke="{NOITE}" stroke-width="2.5" stroke-dasharray="6 4" d="{peca(*CASA, U)}"/>')
    vb_s = (-20, ALTO[1] - H * U - 12, SIM["largura"] + 40, SIM["altura"] - ALTO[1] + H * U + 24)
    seta = (f'<path fill="none" stroke="{ULTRA}" stroke-width="2" stroke-dasharray="3 5" '
            f'd="M{CASA[0]} {CASA[1]}L{ALTO[0]} {ALTO[1]}"/>')
    um = (vb_s, simbolo("positivo") + marca_casa)
    dois = (vb_s, simbolo("positivo", com_peca=True) + marca_casa + seta)
    telas.append(p("claro", "03 · Símbolo", "O acento é a sobra do corte", (
        '<div class="g" style="grid-template-columns:repeat(3,1fr)">'
        f'<div>{caixa(base.art(um, 280), "#FFFFFF", "height:300px")}{leg("1. O corte retira esta peça.")}</div>'
        f'<div>{caixa(base.art(dois, 280), "#FFFFFF", "height:300px")}{leg("2. Ela sai. Vista do mesmo ponto, é um acento agudo.")}</div>'
        f'<div>{caixa(base.art(horizontal("positivo"), 330), "#FFFFFF", "height:300px")}{leg("3. Ela pousa no e.")}</div></div>'
        '<p style="margin-top:30px;font-size:22px;font-weight:600">Existe uma peça só. Com o nome, ela está no e. '
        "Sem o nome, volta para o símbolo.</p>"
        '<p class="mono" style="margin-top:10px">A forma do acento saiu da geometria do corte. Ninguém a desenhou.</p>')))

    numeros = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{NOITE}"/><text x="{x:.1f}" y="{y + 3.5:.1f}" '
                      f'text-anchor="middle" font-family="Plex" font-size="10" fill="{LUA}">{i + 1}</text>'
                      for i, (x, y) in enumerate(SIM["rotulos"]))
    cubos = ((-8, -8, SIM["largura"] + 16, SIM["altura"] + 16), cena(arestas=NOITE) + numeros)
    setores = "".join(
        f'<div style="text-align:center">{base.art(((-4, -4, SIM["largura"] + 8, 158), simbolo("negativo", setor=SETOR_DO_NOME[n.upper()])), 130, "margin:0 auto")}'
        f'<p class="mono" style="margin-top:8px">{n}</p></div>' for _, n in base.SETORES)
    telas.append(p("escuro", "03 · Símbolo", "Doze cubos, seis setores", (
        f'<div style="display:flex;gap:56px">{caixa(base.art(cubos, 380), "#15132A", "width:460px;height:420px;flex:none")}'
        '<div style="flex:1"><p>A figura tem 12 cubos. A Véritas tem 6 setores. Cada setor acende 2 cubos vizinhos.</p>'
        f'<div class="g" style="grid-template-columns:repeat(3,1fr);margin-top:30px">{setores}</div>'
        '<p class="mono" style="margin-top:28px">O setor muda o trecho aceso. A cor da marca não muda. '
        "Sem um trecho, o V não fecha.</p></div></div>")))

    guias = f'<path fill="none" stroke="{VIOLETA}" stroke-width="1" d="{GUIAS}"/>'
    palavra = ((-40, 20, LARG_NOME + 80, 205), guias + base.nome("negativo"))
    notas = [("v", "Os mesmos 60° do símbolo."), ("Pontas", "Cortadas nas três direções da grade."),
             ("Ponto do i", "Um cubo visto pela quina."), ("Acento", "A sobra do corte.")]
    telas.append(p("escuro", "03 · Nome", "Cada letra obedece à mesma grade", (
        base.art(palavra, 1000, "margin:0 auto")
        + '<div class="g" style="grid-template-columns:repeat(4,1fr);margin-top:34px">'
        + "".join(f'<div style="border-top:2px solid var(--ultra);padding-top:14px"><p style="font-weight:600">{a}</p><p class="peq">{b}</p></div>'
                  for a, b in notas) + "</div>")))

    espectro = ('<div style="height:90px;border-radius:12px;background:linear-gradient(90deg,#6A00D4 0,#4B36E8 8%,#1F5BFF 19%,'
                '#00B7E8 30%,#1FC45A 41%,#E8E337 54%,#FF9A1F 62%,#F0332A 76%,#8A0000 100%);position:relative">'
                '<div style="position:absolute;left:0;width:14.9%;top:-10px;bottom:-10px;border:3px solid #fff;border-radius:14px"></div></div>'
                '<div style="display:flex;justify-content:space-between;margin-top:14px" class="mono"><span>380 nm</span><span>750 nm</span></div>')
    tons = "".join(f'<div style="display:flex;gap:14px;align-items:center"><span style="width:44px;height:44px;border-radius:8px;background:{c}"></span>'
                   f'<p class="peq"><b>{n}</b><br>{d}</p></div>'
                   for c, n, d in [(LILAS, "Lilás", "Face que recebe a luz."), (VIOLETA, "Violeta", "Face de frente."),
                                   (ULTRA, "Violeta fundo", "Face na sombra.")])
    telas.append(p("escuro", "05 · Cores", "Violeta, a borda do visível", (
        '<p style="max-width:900px">Violeta é a luz de menor comprimento de onda que o olho vê, entre 380 e 435 nanômetros. '
        "Abaixo disso vem o ultravioleta, invisível. É a cor de quem trabalha no limite do que se enxerga.</p>"
        f'<div style="margin:44px 0 40px">{espectro}</div><div class="g" style="grid-template-columns:repeat(3,1fr)">{tons}</div>'
        '<p class="mono" style="margin-top:36px">Os três tons são uma luz só batendo em três faces. Noite é o vão. Lua é o que ficou claro.</p>')))
    return telas


def manual(destino):
    originais = base.paginas

    def paginas():
        telas = originais()
        telas[7:8] = telas_novas()
        # O símbolo sozinho ficou mais alto (leva a peça): os cartões de valores crescem junto.
        telas = [t.replace("versão 1", "versão 2").replace("Não girar o símbolo", "Não girar: o ângulo é a marca")
                 .replace("height:290px", "height:314px")
                 .replace("Ultravioleta", "Violeta fundo").replace("Face 1 do símbolo", "Face na luz").replace("Face 3 no claro", "Sombra no claro") for t in telas]
        return [re.sub(r'<span class="pag">véritas · \d\d</span>', f'<span class="pag">véritas · {i:02d}</span>', t)
                for i, t in enumerate(telas, 1)]

    base.paginas = paginas
    base.gerar_manual(destino)
    base.paginas = originais


# ---------------------------------------------------------------- a experiência
def experiencia(destino):
    obj = [dict(c=c["c"], s=c["s"], f=c["f"]) for c in OBJ]
    dados = dict(obj=obj, centro=CENTRO, r0=R0, u0=U0, f0=F0, esc=ESC, ox=OX, oy=OY, u=U, v0=SIM["v0"],
                 larg=SIM["largura"], faces=SIM["cor"], setores=SIM["setores"], rotulos=SIM["rotulos"], linhas=SIM["linhas"],
                 nome=NOME, acento=ACENTO, largNome=LARG_NOME, acentoEm=ACENTO_EM, uAcento=U_ACENTO, peca=PECA,
                 casa=CASA, alto=ALTO, lado=LADO, guias=GUIAS, corteN=CORTADO[-1][0], cubo12=OBJ[-1]["c"],
                 cores=dict(neg=NEG3D, pos=POS3D, luz=LUZ_NEG, noite=NOITE, lua=LUA, violeta=VIOLETA, ultra=ULTRA),
                 nomesSetor=[[n, SETOR_DO_NOME[n.upper()]] for _, n in base.SETORES])
    fontes = "".join(f'@font-face{{font-family:{fam};src:url({base.fonte_web(arq)}) format("woff");font-weight:{peso}}}'
                     for fam, arq, peso in [("Sora", "Sora.ttf", "100 800"), ("Plex", "PlexMono-Regular.ttf", "400"),
                                            ("Plex", "PlexMono-SemiBold.ttf", "600")])
    modelo = (AQUI / "experiencia_modelo.html").read_text(encoding="utf-8")
    destino.write_text(modelo.replace("/*FONTES*/", fontes).replace("/*DADOS*/null", json.dumps(dados, ensure_ascii=False)),
                       encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp) / "veritas-kit"
        base.gerar_kit(pasta)
        (pasta / "movimento").mkdir()
        (pasta / "movimento" / "veritas-abertura.svg").write_text(abertura(), encoding="utf-8")
        leia = (pasta / "LEIA-ME.txt").read_text(encoding="utf-8").replace("versão 1", "versão 2")
        (pasta / "LEIA-ME.txt").write_text(
            leia + "movimento/  abertura animada (abra no navegador)\n"
            "Uma peça só: com o nome, o acento fica no e. Sem o nome, fica no símbolo.\n", encoding="utf-8")
        with zipfile.ZipFile(AQUI / "veritas-kit.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for arquivo in sorted(pasta.rglob("*")):
                if arquivo.is_file():
                    z.write(arquivo, arquivo.relative_to(pasta.parent))
    manual(AQUI / "manual.html")
    experiencia(AQUI / "experiencia.html")


if __name__ == "__main__":
    main()
