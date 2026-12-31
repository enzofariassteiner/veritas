# Site Véritas: notas de trabalho

Montagem: `cd site && FONTES_DIR=$KIROCREW_SCRATCH/fontes $KIROCREW_SCRATCH/venv/bin/python build.py`
Fontes: `index.html`, `style.css`, `app.js` e `partes/*.js` (pedaços colados no ponto `//PARTES` do app.js).
Saída: `veritas.html` (arquivo único).

## Pedido de 30/12/2026 (feito e testado em 30/12/2026: computador, celular e movimento reduzido)

1. Tirar todos os call to actions de "dor" (botões, formulários, links).
2. Tirar o contato. No lugar, uma brincadeira ousada:
   "A Véritas não é contatada. Ela entra em contato com os negócios certos."
   O botão "Falar com a Véritas" foge do ponteiro.
3. Trazer a melhor ideia de cada site da lista (versões próprias, sem copiar código):

| Site | Ideia | Na Véritas | Feito |
|---|---|---|---|
| Kandinsky | desenho vira som | seção Desenho: quadro 32 x 12, o risco toca | |
| Patatap | tecla vira cor + som | cada letra = figura + cor + nota no campo | |
| Aether 1 | partículas dançam com o som | o espectro do som levanta o campo | |
| Overworld Audio | mapa sonoro | botão Mapa: o V de 12 peças = 12 lugares, cada um com nota | |
| Lando Norris | 3D + som + rolagem | velocidade da rolagem inclina títulos, sopra vento, abre o V | |
| Igloo Inc | gelo 3D + trilha | V de gelo no Contato; trilha que muda de acorde por seção | |
| SPAACE | som de interface | tique ao passar, batida ao clicar | |
| Zentry | vídeo, som, movimento | botão de som com barras; janela em forma de acento que abre | |
| Hatom | história em 5 fases | trilho de 5 fases na experiência | |
| Nameless | som + movimento + toque | toque = onda + nota + vibração; desenho com vários dedos | |
| Lusion | fluido no mouse | campo de cubos com equação de onda (rastro) | |
| Bruno Simon | carrinho 3D | seção Pista: dirigir um cubo e derrubar o "im" de impossível | |

Porta de entrada: "Entrar com som / Entrar sem som" (sem isso o som não começa).

Fundo sonoro (30/12/2026, refeito no mesmo dia): o primeiro fundo eram dois tons puros, 639 Hz e 888 Hz, um
crescendo enquanto o outro recuava. O Enzo ouviu "alarme de bomba nuclear" e ele saiu. Agora é um acorde macio
em dó maior de cinco notas, afinado em lá = 444 Hz: 132, 198, 264, 444, 528 e 888 Hz. 528 Hz = atração;
888 Hz = prosperidade (cerca de 20 dB abaixo das outras). É tradição, sem prova científica.
Regras para não voltar a soar como alarme, todas em `partes/10-som.js`:

- todo som do site passa por `som.afinar` e cai numa nota da mesma escala;
- nenhum tom desliza: a nota de cada lugar (`CORES`) troca por volume, nunca por altura;
- nenhuma nota pura fica a um tom de outra: por isso `CORES` não tem sol (396 e 792 brigam com o lá 444 e 888);
- nada pulsa rápido: cada nota cresce e some em ondas de 8 a 37 segundos;
- volume baixo: pico perto de -30 dBFS.

Medido sem ouvir, no navegador de teste (gancho em `createOscillator` e `connect`, mais um `AnalyserNode` na
saída): só as notas do acorde aparecem, nenhuma frequência desliza ao passar pelas 9 seções, cada nota faz de 1
a 3 ondas em 36 s. Ninguém ouviu o resultado ainda: "gostoso" é o Enzo quem decide.
O som da experiência (o tom que sobe sem parar durante o amarelo) não foi mexido.

Pista (30/12/2026): encostar no "i" ou no "m" derruba a letra inteira, com qualquer força. Apontar para uma
letra leva o cubo até o pé dela. As letras de "possível" são parede: nunca caem.

## Ordem de execução

a. Limpar index.html e app.js (CTAs, contato, convite, chamadas).  
b. build.py: colar `partes/*.js`.  
c. partes: 10-som, 20-campo, 30-desenho, 40-pista, 50-mapa, 60-contato, 70-rolagem, 80-porta.  
d. CSS e HTML das seções novas.  
e. Testar (desktop, celular, movimento reduzido) e marcar "Feito" acima.

Regra prática: escrever no máximo ~50 linhas por chamada de ferramenta.
