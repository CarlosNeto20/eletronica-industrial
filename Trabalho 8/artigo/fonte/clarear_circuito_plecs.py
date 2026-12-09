"""Troca o fundo amarelo da captura do circuito no PLECS por branco, para a figura do circuito no artigo.

Le "simulação PLECS/circuito.png" (captura feita pelos autores, que permanece intacta) e grava
"artigo/figuras/circuito_plecs.png". Cada canal e dividido pela cor do fundo e multiplicado por 255:
o fundo vira branco e o tracado preto continua preto. Como a suavizacao das linhas e do texto e uma
mistura linear entre o tracado e o fundo, a divisao reproduz o mesmo desenho sobre fundo branco.
Uso: python artigo/fonte/clarear_circuito_plecs.py  (requer numpy e Pillow)
"""
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
# a captura de maior resolucao feita pelos autores tem preferencia, quando existe
ORIGEM = next(c for c in (ROOT / 'simulação PLECS' / 'circuito_melhor_visualizacao.png',
                          ROOT / 'simulação PLECS' / 'circuito.png') if c.exists())
DESTINO = ROOT / 'artigo' / 'figuras' / 'circuito_plecs.png'

img = np.asarray(Image.open(ORIGEM).convert('RGB')).astype(float)
fundo = np.array(Counter(map(tuple, img.reshape(-1, 3).astype(int))).most_common(1)[0][0], float)
assert fundo.min() > 150, f'cor de fundo inesperada: {fundo}'
saida = np.clip(np.round(img * (255.0 / fundo)), 0, 255).astype(np.uint8)
Image.fromarray(saida, 'RGB').save(DESTINO, optimize=True)
print(f'fundo {tuple(int(c) for c in fundo)} -> branco; gravado {DESTINO}')
