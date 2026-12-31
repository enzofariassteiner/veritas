# Véritas

Rebrand da Véritas Holding: estratégia, marca, manual e site interativo.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `marca/` | estratégia, rotas A, B e C, manual e kit da v1 |
| `marca/v2/` | marca v2, "O impossível que se constrói": experiência, manual (HTML e PDF) e kit |
| `marca/site/` | site interativo; `veritas.html` é o arquivo final |
| `marca/site/partes/` | pedaços do `app.js`, colados no ponto `//PARTES` |
| `marca/site/testes/` | testes de navegador e do som |
| `AirNex - Product/` | vazia, reservada para o produto AirNex |

Decisões do site e mapa das 12 inspirações: `marca/site/NOTAS.md`.

## Ver o site

Abra `marca/site/veritas.html` no navegador. É um arquivo só e funciona sem internet.

## Montar o site

```sh
cd marca/site
python3 -m venv .venv && .venv/bin/pip install fonttools
.venv/bin/python build.py
```

O build baixa as fontes Sora e IBM Plex Mono. Para usar cópias locais, passe `FONTES_DIR=/pasta/das/fontes`.

## Testar

Os testes abrem o Chrome pelo `lint.py` do skill `widgets` do Kiro Crew
(`~/.kiro/crew/skills/widgets/scripts/lint.py`).

```sh
cd marca/site
python3 testes/t.py /tmp 1440 900 '[["clicar","#porta-mudo",2],["foto","inicio",1]]'
python3 testes/som_teste.py
python3 testes/som_ondas.py
```

## Licenças

- Marca, textos e código: Véritas, todos os direitos reservados.
- GSAP 3.15.1 (`marca/site/vendor/`): licença padrão sem custo da GSAP.
- Sora e IBM Plex Mono: SIL Open Font License 1.1.
