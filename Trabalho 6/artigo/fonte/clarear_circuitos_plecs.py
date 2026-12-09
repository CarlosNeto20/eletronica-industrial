"""Prepara as capturas dos modelos do PLECS para o artigo: fundo amarelo vira branco e as margens vazias saem.

Le as capturas feitas pelos autores em "simulação PLECS/" (que permanecem intactas) e grava as figuras em
"artigo/figuras/". Cada canal e dividido pela cor do fundo e multiplicado por 255: o fundo vira branco e o
tracado preto continua preto. Como a suavizacao das linhas e do texto e uma mistura linear entre o tracado e
o fundo, a divisao reproduz o mesmo desenho sobre fundo branco (mesmo metodo do Trabalho 7). Depois a imagem
e recortada ao retangulo que contem o desenho, com uma margem de 12 pixels.
Uso: python artigo/fonte/clarear_circuitos_plecs.py  (requer numpy e Pillow)
"""
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / 'simulação PLECS'
FIG = ROOT / 'artigo' / 'figuras'
FIGURAS = {
    'retificador_barramento.png': 'plecs_retificador.png',
    'elevador_bateria.png': 'plecs_elevador.png',
    'inversor_malha_fechada.png': 'plecs_inversor.png',
}
MARGEM = 12

for origem, destino in FIGURAS.items():
    img = np.asarray(Image.open(SIM / origem).convert('RGB')).astype(float)
    fundo = np.array(Counter(map(tuple, img.reshape(-1, 3).astype(int))).most_common(1)[0][0], float)
    assert fundo.min() > 150, f'{origem}: cor de fundo inesperada {fundo}'
    saida = np.clip(np.round(img * (255.0 / fundo)), 0, 255).astype(np.uint8)
    desenho = (saida < 235).any(axis=2)
    ys, xs = np.nonzero(desenho)
    y0, y1 = max(ys.min() - MARGEM, 0), min(ys.max() + MARGEM + 1, saida.shape[0])
    x0, x1 = max(xs.min() - MARGEM, 0), min(xs.max() + MARGEM + 1, saida.shape[1])
    Image.fromarray(saida[y0:y1, x0:x1], 'RGB').save(FIG / destino, optimize=True)
    print(f'{origem}: fundo {tuple(int(c) for c in fundo)} -> branco, recorte {x1 - x0} x {y1 - y0}; gravado {destino}')
