"""Figuras do artigo do Trabalho 7, em largura de coluna (3,45 pol.).

circuito(): circuito de potencia redesenhado a partir do Apendice 1 (requer schemdraw).
controle(): diagrama de blocos do controle por corrente media (matplotlib).
dados(): formas de onda e espectro lidos dos CSVs do PLECS (resultados PLECS/*.csv), com o hash
conferido contra o registro de execucao. Nenhuma forma de onda e calculada aqui.
Uso: python artigo/fonte/gerar_figuras_artigo.py [circuito] [controle] [dados]
"""
from pathlib import Path
import csv, hashlib, json, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / 'artigo' / 'figuras'
FIG.mkdir(parents=True, exist_ok=True)
RES = ROOT / 'resultados PLECS'
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.grid': True, 'grid.alpha': 0.35,
                     'lines.linewidth': 0.9, 'legend.fontsize': 6.3, 'axes.labelsize': 7.5})
TINTA = '#1f1f1f'
COR = dict(i4='#c0392b', vrede='#1f4e9c', irede='#d35400', vbus='#1e8449')


def salvar(fig, nome):
    fig.tight_layout(pad=0.25, h_pad=0.3)
    for ext in ('png', 'pdf'):
        fig.savefig(FIG / f'{nome}.{ext}', dpi=300)
    plt.close(fig)


def circuito():
    import schemdraw
    import schemdraw.elements as elm
    schemdraw.config(fontsize=11, lw=1.1, font='serif', bgcolor='white')
    yt, ym, yr = 6.0, 3.0, 1.5
    xB, xA, xn, xg = 5.2, 8.4, 11.8, 15.2
    with schemdraw.Drawing(show=False) as d:
        d.add(elm.SourceI().at((0, 0)).to((0, yt)).label('$I_{in}$\n(FV)', loc='bottom', ofst=0.2))
        d.add(elm.Line().at((0, yt)).to((xA, yt)))
        d.add(elm.Line().at((0, 0)).to((xA, 0)))
        for x in (2.4, xB):
            d.add(elm.Dot().at((x, yt)))
            d.add(elm.Dot().at((x, 0)))
        d.add(elm.Resistor().at((2.4, yt)).to((2.4, ym + 0.2)).label('$R_5$', loc='bottom'))
        d.add(elm.Capacitor().at((2.4, ym + 0.2)).to((2.4, 0)).label('$C_1$', loc='bottom'))
        d.add(elm.Label().at((3.55, 1.0)).label('$V_8$', loc='center'))
        for x, sup, inf in ((xB, '$S_3$', '$S_4$'), (xA, '$S_2$', '$S_1$')):
            f1 = d.add(elm.NFet(bulk=False).at((x, yt)).anchor('drain').theta(0).reverse())
            d.add(elm.Line().at(f1.source).to((x, ym)))
            f2 = d.add(elm.NFet(bulk=False).at((x, ym)).anchor('drain').theta(0).reverse())
            d.add(elm.Line().at(f2.source).to((x, 0)))
            d.add(elm.Label().at((f1.gate[0] - 0.55, f1.gate[1] + 0.45)).label(sup))
            d.add(elm.Label().at((f2.gate[0] - 0.55, f2.gate[1] + 0.45)).label(inf))
            d.add(elm.Dot().at((x, ym)))
        d.add(elm.Inductor2(loops=3).at((xA, ym)).to((xn, ym)).label('$L_2$', loc='top'))
        d.add(elm.Dot().at((xn, ym)))
        d.add(elm.Inductor2(loops=2).at((xn, ym)).to((xg, ym)).label('$L_1$', loc='top'))
        d.add(elm.Resistor().at((xn, ym)).to((xn, ym - 0.75)).scale(0.5).label('$R_8$', loc='bottom'))
        d.add(elm.Capacitor().at((xn, ym - 0.75)).to((xn, yr)).scale(0.5).label('$C_4$', loc='bottom'))
        d.add(elm.SourceSin().at((xg, ym)).down().length(ym - yr).label('$v_{rede}$', loc='bottom', ofst=0.15))
        d.add(elm.Line().at((xg, yr)).to((xB + 1.1, yr)))
        d.add(elm.Line().at((xB + 1.1, yr)).to((xB + 1.1, ym)))
        d.add(elm.Line().at((xB + 1.1, ym)).to((xB, ym)))
        d.add(elm.Dot().at((xn, yr)))
        d.add(elm.Label().at(((xA + xn) / 2, ym - 0.75)).label('$i_{L2}$ (I1)', loc='center'))
        d.add(elm.Label().at(((xn + xg) / 2, ym - 0.75)).label('$i_{inj}$ (I8)', loc='center'))
        d.save(str(FIG / 'circuito.png'), dpi=300)
        d.save(str(FIG / 'circuito.svg'))


def caixa(ax, x, y, w, h, txt, cor='#1f4e9c', fs=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec=cor, lw=1.0))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', color=TINTA, fontsize=fs, linespacing=1.1)


def seta(ax, x0, y0, x1, y1, txt=None, dx=0, dy=0.12):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=TINTA, lw=0.8, shrinkA=0, shrinkB=0))
    if txt:
        ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha='center', va='bottom', fontsize=6.4)


def controle():
    fig, ax = plt.subplots(figsize=(3.45, 1.75))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.4)
    ax.axis('off')
    ax.grid(False)
    T, C = P['tensao'], P['corrente']
    caixa(ax, 0.0, 3.5, 1.5, 1.0, '$H_v V_8$\n$-$ 2,5 V', fs=6.4)
    caixa(ax, 2.0, 3.5, 1.5, 1.0, '$C_v(s)$\nTipo 2')
    ax.add_patch(plt.Circle((4.35, 4.0), 0.32, fc='white', ec=TINTA, lw=0.9))
    ax.text(4.35, 4.0, r'$\times$', ha='center', va='center', fontsize=8)
    caixa(ax, 3.5, 1.4, 1.7, 1.0, '%s $v_{rede}$' % ('%.6f' % T['K_rede']).replace('.', ','), fs=6.2)
    caixa(ax, 5.3, 3.5, 1.6, 1.0, '$C_i(s)$\nTipo 2')
    caixa(ax, 7.4, 3.5, 1.6, 1.0, 'PWM\nunipolar', fs=6.6)
    caixa(ax, 9.4, 3.5, 1.55, 1.0, 'Ponte\ne LCL', fs=6.6)
    seta(ax, 1.5, 4.0, 2.0, 4.0)
    seta(ax, 3.5, 4.0, 4.03, 4.0, '$v_{cv}$')
    seta(ax, 4.35, 2.4, 4.35, 3.68)
    seta(ax, 4.67, 4.0, 5.3, 4.0, '$v_{ri}$')
    seta(ax, 6.9, 4.0, 7.4, 4.0, '$v_{ci}$')
    seta(ax, 9.0, 4.0, 9.4, 4.0)
    ax.plot([10.2, 10.2, 6.1, 6.1], [3.5, 0.5, 0.5, 3.5], color=TINTA, lw=0.8)
    ax.text(8.2, 0.62, '$H_i\\,i_{L2}$', fontsize=6.4, ha='center')
    ax.plot([10.7, 10.7, 0.75, 0.75], [4.5, 5.2, 5.2, 4.5], color=TINTA, lw=0.8)
    ax.text(5.7, 4.85, 'tensão do barramento $V_8$', fontsize=6.2, ha='center')
    salvar(fig, 'controle')


def ler(nome):
    rec = json.loads((RES / f'{nome}_execucao.json').read_text(encoding='utf-8'))
    arq = RES / f'{nome}.csv'
    assert hashlib.sha256(arq.read_bytes()).hexdigest() == rec['sha256_csv'], nome
    with open(arq, encoding='utf-8') as fh:
        r = csv.reader(fh)
        cab = next(r)
        d = np.array([[float(x) for x in ln] for ln in r])
    return {c: d[:, k] for k, c in enumerate(cab)}


def janela(d, a, b):
    k = (d['tempo_s'] >= a) & (d['tempo_s'] <= b)
    return {c: v[k] for c, v in d.items()}


def tres(d, a, b, nome, altura=3.3, i4=True):
    w = janela(d, a, b)
    t = w['tempo_s']
    n = 3 if i4 else 2
    fig, ax = plt.subplots(n, 1, figsize=(3.45, altura), sharex=True)
    k = 0
    if i4:
        ax[0].plot(t, w['I4_i_entrada_A'], color=COR['i4'])
        ax[0].set_ylabel('I4 (A)')
        ax[0].set_ylim(0, 20)
        k = 1
    ax[k].plot(t, w['VP1_v_rede_V'], color=COR['vrede'], label='VP1 (V)')
    ax[k].plot(t, 5 * w['I8_i_rede_A'], color=COR['irede'], label='5·I8 (A)')
    ax[k].set_ylabel('VP1, 5·I8')
    ax[k].set_ylim(-400, 400)
    ax[k].legend(loc='upper right', ncol=2, framealpha=0.9, borderpad=0.25, handlelength=1.2)
    ax[k + 1].plot(t, w['V8_v_barramento_V'], color=COR['vbus'])
    ax[k + 1].set_ylabel('V8 (V)')
    ax[k + 1].set_ylim(340, 465)
    ax[k + 1].set_xlabel('Tempo (s)')
    ax[k + 1].set_xlim(a, b)
    salvar(fig, nome)


def espectro():
    M = json.loads((RES / 'metricas.json').read_text(encoding='utf-8'))
    casos = [('6.1, 100 %', M['ensaio61_psim']['regime']['regime_100']), ('6.1, 20 %', M['ensaio61_psim']['regime']['regime_20']),
             ('6.2, FV', M['ensaio62_fv']['regime']['regime_100'])]
    fig, ax = plt.subplots(figsize=(3.45, 1.7))
    h = np.arange(2, 16)
    lg = 0.27
    for k, (rot, m) in enumerate(casos):
        ax.bar(h + (k - 1) * lg, [m['harmonicas_I8_pct_fund'][str(i)] for i in h], lg, label=rot)
    ax.set_xlabel('Ordem harmônica da corrente injetada')
    ax.set_ylabel('% da fundamental')
    ax.set_xticks(h)
    ax.legend()
    salvar(fig, 'espectro')


def ondulacao(d, a):
    w = janela(d, a, a + 0.25e-3)
    t = (w['tempo_s'] - a) * 1e3
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 2.4), sharex=True)
    ax[0].plot(t, w['I1_i_L2_A'], color='#7d3c98', label='I1 (L2)')
    ax[0].plot(t, w['I8_i_rede_A'], color=COR['irede'], label='I8 (rede)')
    ax[0].set_ylabel('Corrente (A)')
    ax[0].legend(loc='lower right', ncol=2)
    ax[1].plot(t, w['VP2_v_ponte_V'], color='k', lw=0.8)
    ax[1].set_ylabel('VP2 (V)')
    ax[1].set_xlabel('Tempo a partir de %s s (ms)' % ('%.4f' % a).replace('.', ','))
    salvar(fig, 'ondulacao')


def comparacao(d1, d2):
    fig, ax = plt.subplots(figsize=(3.45, 1.9))
    for d, rot, cor in ((d1, 'valores do PSIM', COR['vbus']), (d2, 'valores calculados', '#7d3c98')):
        w = janela(d, 0.2, 0.8)
        ax.plot(w['tempo_s'], w['V8_v_barramento_V'], color=cor, label=rot, lw=0.8)
    ax.set_ylabel('V8 (V)')
    ax.set_xlabel('Tempo (s)')
    ax.set_xlim(0.2, 0.8)
    ax.legend(loc='upper left')
    salvar(fig, 'comparacao_v8')


def sinais_controle(d1, d2):
    fig, ax = plt.subplots(figsize=(3.45, 1.8))
    for d, rot, cor in ((d1, 'PSIM', COR['vrede']), (d2, 'calculados', '#7d3c98')):
        ax.plot(d['tempo_s'], d['vcv_V'], color=cor, label=f'$v_{{cv}}$, valores {rot}', lw=0.8)
    ax.set_ylabel('$v_{cv}$ (V)')
    ax.set_xlabel('Tempo (s)')
    ax.set_xlim(0, 1.2)
    ax.legend(loc='upper right', ncol=1)
    salvar(fig, 'sinais_controle')


def dados():
    d = ler('ensaio61_psim')
    tres(d, 0.0, 1.2, 'ensaio61_completo', 3.4)
    tres(d, 0.42, 0.46, 'ensaio61_detalhe_20', 2.3, i4=False)
    tres(d, 0.70, 0.74, 'ensaio61_detalhe_100', 2.3, i4=False)
    ondulacao(d, 0.7 + 0.25 / 60 - 0.125e-3)
    dp = ler('ensaio61_projeto')
    comparacao(d, dp)
    sinais_controle(d, dp)
    tres(ler('ensaio62_fv'), 0.30, 0.34, 'ensaio62_fv', 3.0)
    espectro()


if __name__ == '__main__':
    pedidos = sys.argv[1:] or ['circuito', 'controle', 'dados']
    for nome in pedidos:
        globals()[nome]()
        print(nome, 'ok')
