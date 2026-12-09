"""Figuras do artigo do Trabalho 8, em largura de coluna (3,45 pol.) ou de pagina.

topologia(): circuito de potencia redesenhado a partir da Fig. 14 (matplotlib, sem dependencias extras).
controle(): diagrama de blocos do controle por corrente media.
dados(): formas de onda e espectro lidos dos CSVs do PLECS (resultados PLECS/*.csv), com o hash
conferido contra o registro de execucao. Nenhuma forma de onda e calculada aqui.
Os Bodes vem de desenvolvimento/calculos (gerados por calculos.py).
Uso: python artigo/fonte/gerar_figuras_artigo.py [topologia] [controle] [dados]
"""
from pathlib import Path
import hashlib, json, math, shutil, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Arc

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / 'artigo' / 'figuras'
FIG.mkdir(parents=True, exist_ok=True)
RES = ROOT / 'resultados PLECS'
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
ENS = json.loads((ROOT / 'simulação PLECS/ensaios.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.grid': True, 'grid.alpha': 0.35,
                     'lines.linewidth': 0.9, 'legend.fontsize': 6.3, 'axes.labelsize': 7.5,
                     'mathtext.fontset': 'stix'})
TINTA = '#1f1f1f'
COR = dict(vrede='#2e8b2e', irede='#e67e22', vo='#c0392b', io='#8e1b1b', il='#1f4e9c', vci='#7d3c98', tri='#7f8c8d',
           pwm='#16a085', v176='#c0392b', v220='#e67e22', v264='#1e8449')


def salvar(fig, nome, pad=0.25):
    fig.tight_layout(pad=pad, h_pad=0.3)
    for ext in ('png', 'pdf'):
        fig.savefig(FIG / f'{nome}.{ext}', dpi=300)
    plt.close(fig)


# ------------------------------------------------------------------ simbolos
def fio(ax, *pts):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=TINTA, lw=0.9, solid_capstyle='round')


def ponto(ax, x, y):
    ax.add_patch(Circle((x, y), 0.06, color=TINTA))


def resistor_v(ax, x, y0, y1, n=6, w=0.16):
    """Resistor vertical entre y0 (baixo) e y1 (cima), corpo de 0,9 no centro."""
    yc = (y0 + y1) / 2
    a, b = yc - 0.45, yc + 0.45
    fio(ax, (x, y0), (x, a))
    fio(ax, (x, b), (x, y1))
    ys = np.linspace(a, b, 2 * n + 1)
    xs = [x] + [x + (w if k % 2 else -w) for k in range(1, 2 * n)] + [x]
    ax.plot(xs, ys, color=TINTA, lw=0.9)


def indutor_h(ax, x0, x1, y, n=4):
    xc = (x0 + x1) / 2
    L = 1.2
    a = xc - L / 2
    fio(ax, (x0, y), (a, y))
    fio(ax, (a + L, y), (x1, y))
    r = L / (2 * n)
    for k in range(n):
        ax.add_patch(Arc((a + r * (2 * k + 1), y), 2 * r, 2 * r * 1.3, theta1=0, theta2=180, color=TINTA, lw=0.9))


def capacitor_v(ax, x, y0, y1, w=0.32, g=0.09):
    yc = (y0 + y1) / 2
    fio(ax, (x, y0), (x, yc - g))
    fio(ax, (x, yc + g), (x, y1))
    fio(ax, (x - w, yc + g), (x + w, yc + g))
    fio(ax, (x - w, yc - g), (x + w, yc - g))


def diodo(ax, x, y, ang, s=0.22):
    """Diodo centrado em (x, y) conduzindo no sentido ang (graus: 90 = para cima, 0 = para a direita)."""
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rot = lambda u, v: (x + u * c - v * sn, y + u * sn + v * c)
    ax.add_patch(Polygon([rot(-s, -s), rot(-s, s), rot(s, 0)], closed=True, fc='white', ec=TINTA, lw=0.9))
    fio(ax, rot(s, -s), rot(s, s))


def diodo_v(ax, x, y0, y1, s=0.22):
    yc = (y0 + y1) / 2
    fio(ax, (x, y0), (x, yc - s))
    fio(ax, (x, yc + s), (x, y1))
    diodo(ax, x, yc, 90, s)


def chave_v(ax, x, y0, y1, nome, s=0.35):
    """MOSFET simplificado (canal vertical com porta a esquerda) entre y0 e y1."""
    yc = (y0 + y1) / 2
    fio(ax, (x, y0), (x, yc - s), (x - 0.18, yc - s))
    fio(ax, (x, y1), (x, yc + s), (x - 0.18, yc + s))
    fio(ax, (x - 0.18, yc - s - 0.08), (x - 0.18, yc + s + 0.08))
    fio(ax, (x - 0.3, yc - s), (x - 0.3, yc + s))
    fio(ax, (x - 0.3, yc), (x - 0.65, yc))
    ax.text(x - 0.72, yc + 0.12, nome, ha='right', va='bottom', fontsize=7.5)


def fonte_ca(ax, x, y, r=0.38):
    ax.add_patch(Circle((x, y), r, fc='white', ec=TINTA, lw=0.9))
    t = np.linspace(-0.6, 0.6, 40)
    ax.plot(x + t * r * 0.9, y + 0.35 * r * np.sin(t / 0.6 * math.pi), color=TINTA, lw=0.8)


def seta_txt(ax, x0, y0, x1, y1, txt, **kw):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=TINTA, lw=0.7, shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, txt, **kw)


def topologia():
    fig, ax = plt.subplots(figsize=(3.45, 1.9))
    ax.set_xlim(-0.75, 10.15)
    ax.set_ylim(-0.55, 5.55)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.grid(False)
    yt, yb = 5.0, 0.0
    xa, xb = 1.6, 2.6                    # pernas da ponte
    ya, yb_ = 3.2, 1.8                   # nos CA das duas pernas
    # rede
    fonte_ca(ax, 0.0, 2.5)
    fio(ax, (0, 2.88), (0, ya), (xa, ya))
    fio(ax, (0, 2.12), (0, yb_), (xb, yb_))
    ax.text(-0.5, 2.5, '$v_{in}$', ha='right', va='center')
    seta_txt(ax, 0.45, ya + 0.22, 1.1, ya + 0.22, '', )
    ax.text(0.78, ya + 0.3, '$i_{in}$', ha='center', va='bottom', fontsize=7)
    # ponte
    # D3 e D4 desenhados abaixo de yb_, para o fio da rede cruzar a perna de D1/D3 sem tocar no diodo
    diodo_v(ax, xa, ya, yt)
    diodo_v(ax, xa, yb, 1.4)
    fio(ax, (xa, 1.4), (xa, ya))
    diodo_v(ax, xb, 3.2, yt)
    fio(ax, (xb, yb_), (xb, 3.2))
    diodo_v(ax, xb, yb, 1.4)
    fio(ax, (xb, 1.4), (xb, yb_))
    for x, y, n in ((xa, 4.1, '$D_1$'), (xa, 0.7, '$D_3$'), (xb, 4.1, '$D_2$'), (xb, 0.7, '$D_4$')):
        ax.text(x + 0.3, y, n, ha='left', va='center', fontsize=6.8)
    for x, y in ((xa, ya), (xb, yb_)):
        ponto(ax, x, y)
    # boost
    fio(ax, (xa, yt), (3.2, yt))
    indutor_h(ax, 3.2, 5.0, yt)
    ax.text(4.1, yt + 0.32, '$L_b$', ha='center', va='bottom')
    seta_txt(ax, 3.55, yt - 0.35, 4.65, yt - 0.35, '')
    ax.text(4.1, yt - 0.45, '$i_{L}$', ha='center', va='top', fontsize=7)
    xs = 5.5
    fio(ax, (5.0, yt), (xs, yt))
    ponto(ax, xs, yt)
    chave_v(ax, xs, yb, yt, '$S$')
    fio(ax, (xs, yt), (6.0, yt))
    diodo(ax, 6.3, yt, 0)
    ax.text(6.3, yt + 0.32, '$D_o$', ha='center', va='bottom')
    xo = 7.1
    fio(ax, (6.52, yt), (xo, yt))
    ponto(ax, xo, yt)
    resistor_v(ax, xo, 2.6, yt, n=4, w=0.13)
    capacitor_v(ax, xo, yb, 2.6)
    ax.text(xo + 0.25, 3.8, '$R_{se}$', ha='left', va='center', fontsize=6.8)
    ax.text(xo + 0.38, 1.3, '$C_o$', ha='left', va='center')
    xr9, xr10 = 8.4, 9.6
    fio(ax, (xo, yt), (xr10, yt))
    ponto(ax, xr9, yt)
    resistor_v(ax, xr9, yb, yt)
    ax.text(xr9 + 0.25, 2.5, '$R_9$', ha='left', va='center', fontsize=6.8)
    resistor_v(ax, xr10, 2.6, yt, n=4, w=0.13)
    ax.text(xr10 + 0.25, 3.8, '$R_{10}$', ha='left', va='center', fontsize=6.8)
    chave_v(ax, xr10, yb, 2.6, '$S_c$', s=0.28)
    fio(ax, (xa, yb), (xr10, yb))
    for x in (xb, xs, xo, xr9):
        ponto(ax, x, yb)
    ax.text(7.75, 2.5, '$v_o$', ha='center', va='center', fontsize=7.5)
    ax.annotate('', xy=(7.75, 4.5), xytext=(7.75, 2.8), arrowprops=dict(arrowstyle='-|>', color=TINTA, lw=0.6))
    salvar(fig, 'topologia', pad=0.05)


def caixa(ax, x, y, w, h, txt, cor='#1f4e9c', fs=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec=cor, lw=1.0))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', color=TINTA, fontsize=fs, linespacing=1.1)


def seta(ax, x0, y0, x1, y1, txt=None, dx=0, dy=0.12, fs=6.4):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=TINTA, lw=0.8, shrinkA=0, shrinkB=0))
    if txt:
        ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha='center', va='bottom', fontsize=fs)


def somador(ax, x, y, r=0.28):
    ax.add_patch(Circle((x, y), r, fc='white', ec=TINTA, lw=0.9))
    ax.plot([x - r * 0.7, x + r * 0.7], [y, y], color=TINTA, lw=0.6)
    ax.plot([x, x], [y - r * 0.7, y + r * 0.7], color=TINTA, lw=0.6)


def controle():
    fig, ax = plt.subplots(figsize=(3.45, 2.0))
    ax.set_xlim(-0.1, 12.9)
    ax.set_ylim(-0.15, 5.6)
    ax.axis('off')
    ax.grid(False)
    y = 3.6
    ax.text(0.05, y + 0.12, '$V_{ref}$', fontsize=6.6, va='bottom')
    seta(ax, 0.0, y, 0.72, y)
    somador(ax, 1.0, y)
    ax.text(0.62, y - 0.55, '$-$', fontsize=7)
    caixa(ax, 1.55, y - 0.5, 1.45, 1.0, '$C_v(s)$')
    seta(ax, 1.28, y, 1.55, y)
    ax.add_patch(Circle((3.75, y), 0.3, fc='white', ec=TINTA, lw=0.9))
    ax.text(3.75, y, r'$\times$', ha='center', va='center', fontsize=8)
    seta(ax, 3.0, y, 3.45, y, '$v_{cv}$', dy=0.1)
    caixa(ax, 3.05, 1.2, 1.4, 0.9, '$|v_{s}|$', fs=6.6)
    ax.text(3.75, 0.95, '1 V, 60 Hz', ha='center', va='top', fontsize=5.4)
    seta(ax, 3.75, 2.1, 3.75, y - 0.3)
    somador(ax, 4.9, y)
    seta(ax, 4.05, y, 4.62, y, '$v_{ri}$', dy=0.1)
    ax.text(4.55, y - 0.6, '$-$', fontsize=7)
    caixa(ax, 5.45, y - 0.5, 1.4, 1.0, '$C_i(s)$')
    seta(ax, 5.18, y, 5.45, y)
    caixa(ax, 7.2, y - 0.5, 1.2, 1.0, '$\\frac{1}{V_s}$\nPWM', fs=6.2)
    seta(ax, 6.85, y, 7.2, y, '$v_{ci}$', dy=0.1)
    caixa(ax, 8.75, y - 0.5, 1.3, 1.0, '$G_i(s)$\nBoost', fs=6.2)
    seta(ax, 8.4, y, 8.75, y, '$d$', dy=0.1)
    caixa(ax, 10.6, y - 0.5, 1.3, 1.0, '$Z(s)$', fs=6.6)
    seta(ax, 10.05, y, 10.6, y, '$i_L$', dy=0.1)
    # realimentacao de corrente
    ax.plot([10.32, 10.32, 4.9], [y, 2.0, 2.0], color=TINTA, lw=0.8)
    seta(ax, 4.9, 2.0, 4.9, y - 0.28)
    caixa(ax, 6.6, 1.55, 1.3, 0.9, '$H_i$', fs=6.6)
    # realimentacao de tensao
    ax.plot([11.9, 12.6, 12.6, 1.0], [y, y, 0.35, 0.35], color=TINTA, lw=0.8)
    seta(ax, 1.0, 0.35, 1.0, y - 0.28)
    caixa(ax, 6.6, 0.0, 1.3, 0.7, '$H_v$', fs=6.6)
    ax.text(12.25, y + 0.12, '$v_o$', fontsize=6.6, ha='center', va='bottom')
    ax.text(6.15, 5.15, 'malha de corrente (rápida)', fontsize=6.0, ha='center', color='#1f4e9c')
    ax.plot([4.5, 4.5, 10.3, 10.3], [4.85, 4.95, 4.95, 4.85], color='#1f4e9c', lw=0.6)
    salvar(fig, 'controle', pad=0.05)


# ------------------------------------------------------------------ dados do PLECS
def ler(nome):
    rec = json.loads((RES / f'{nome}_execucao.json').read_text(encoding='utf-8'))
    arq = RES / f'{nome}.csv'
    assert hashlib.sha256(arq.read_bytes()).hexdigest() == rec['sha256_csv'], nome
    import csv
    d = np.loadtxt(arq, delimiter=',', skiprows=1)
    with open(arq, encoding='utf-8') as fh:
        cab = next(csv.reader(fh))
    return {c: d[:, k] for k, c in enumerate(cab)}


def uniforme(d, a, b, passo):
    n = int(round((b - a) / passo))
    t = a + passo * np.arange(n)
    return {c: (t if c == 'tempo_s' else np.interp(t, d['tempo_s'], v)) for c, v in d.items()}


def degraus_tres(dados):
    """Pagina inteira: para cada tensao, VP2 e 3 Iin, Vo e Io de 0 a 1 s (como as Figs. 15 a 17)."""
    fig, ax = plt.subplots(3, 3, figsize=(7.0, 4.6), sharex=True)
    for c, (Vr, d) in enumerate(dados):
        d = uniforme(d, 0.0, 1.0 + 2.5e-5, 5e-5)  # so a grade grossa do PLECS
        k = np.ones(len(d['tempo_s']), bool)
        t = d['tempo_s']
        ax[0, c].plot(t, d['v_rede_V'][k], color=COR['vrede'], lw=0.45, label='$v_{in}$ (V)')
        ax[0, c].plot(t, 3 * d['i_rede_A'][k], color=COR['irede'], lw=0.45, label='$3\\,i_{in}$ (A)')
        ax[0, c].set_ylim(-420, 420)
        ax[0, c].set_title(f'{Vr} V', fontsize=8)
        ax[1, c].plot(t, d['v_o_V'][k], color=COR['vo'], lw=0.5)
        ax[1, c].set_ylim(360, 440)
        ax[2, c].plot(t, d['i_o_A'][k], color=COR['io'], lw=0.8)
        ax[2, c].set_ylim(0, 20)
        ax[2, c].set_xlabel('Tempo (s)')
        ax[2, c].set_xlim(0, 1)
    ax[0, 0].set_ylabel('$v_{in}$, $3\\,i_{in}$')
    ax[1, 0].set_ylabel('$v_o$ (V)')
    ax[2, 0].set_ylabel('$i_o$ (A)')
    ax[0, 0].legend(loc='lower left', ncol=2, fontsize=5.8, framealpha=0.9)
    salvar(fig, 'degraus_tres_tensoes')


def regime(d, Vr):
    """Coluna: tres ciclos em plena carga e em 50 %, com a corrente em escala propria."""
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 2.7))
    for k, (rot, (a, b)) in enumerate((('100 %', (0.2, 0.25)), ('50 %', (0.45, 0.5)))):
        w = uniforme(d, a, b, 2.5e-6)
        t = (w['tempo_s'] - a) * 1e3
        ax[k].plot(t, w['v_rede_V'], color=COR['vrede'], lw=0.8, label='$v_{in}$')
        a2 = ax[k].twinx()
        n = int(round(1 / 20e3 / 2.5e-6))       # media movel de um periodo de comutacao (20 kHz)
        im = np.convolve(w['i_rede_A'], np.ones(n) / n, mode='same')
        a2.plot(t, w['i_rede_A'], color=COR['irede'], lw=0.3, alpha=0.35)
        a2.plot(t[n:-n], im[n:-n], color='#a04000', lw=0.8, label='$i_{in}$')
        lim = 1.15 * np.abs(w['i_rede_A']).max()
        a2.set_ylim(-lim, lim)
        a2.grid(False)
        ax[k].set_ylim(-420, 420)
        ax[k].set_ylabel('$v_{in}$ (V)')
        a2.set_ylabel('$i_{in}$ (A)')
        ax[k].set_title(f'{Vr} V, carga de {rot}', fontsize=7.5)
    ax[1].set_xlabel('Tempo na janela (ms)')
    salvar(fig, f'regime_{Vr}')


def espectro(M):
    fig, ax = plt.subplots(figsize=(3.45, 1.9))
    h = np.arange(2, 41)
    nomes = [('degrau_176', '176 V', COR['v176']), ('degrau_220', '220 V', COR['v220']), ('degrau_264', '264 V', COR['v264'])]
    larg = 0.8 / 3
    for k, (n, rot, cor) in enumerate(nomes):
        m = M[n]['regime']['regime_100']
        ax.bar(h + (k - 1) * larg, [m['harmonicas_Iin_pct_fund'][str(i)] for i in h], larg, color=cor,
               label=f"{rot} (DHT {m['DHT_Iin_pct']:.2f} %)".replace('.', ','))
    ax.set_xlim(1.3, 25.7)
    ax.set_xlabel('Ordem harmônica')
    ax.set_ylabel('% da fundamental')
    ax.legend(fontsize=6)
    salvar(fig, 'espectro')


def alta_frequencia(d, e, M):
    j = e['janelas']
    Hi = e['ModelVars']['Hi']
    fig = plt.figure(figsize=(3.45, 3.6))
    g0 = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.55], hspace=0.42, left=0.15, right=0.98, top=0.98, bottom=0.1)
    g = g0[1].subgridspec(2, 2, height_ratios=[0.9, 0.7], hspace=0.1, wspace=0.3)
    a0 = fig.add_subplot(g0[0])
    a, b = j['meio_ciclo_100']
    w = uniforme(d, a, a + 1 / 120, 5e-7)
    t = (w['tempo_s'] - a) * 1e3
    a0.plot(t, w['i_L_A'], color=COR['il'], lw=0.35, label='$i_L$')
    a0.plot(t, w['vref_i_V'] / Hi, color='k', lw=0.8, label='$v_{ri}/H_i$')
    a0.set_xlabel('Tempo no meio ciclo (ms)')
    a0.set_ylabel('$i_L$ (A)')
    a0.legend(loc='upper right', fontsize=6)
    for col, (rot, chave) in enumerate((('perto do pico', 'hf_pico'), ('perto de 200 V', 'hf_200V'))):
        a1 = fig.add_subplot(g[0, col])
        a2 = fig.add_subplot(g[1, col], sharex=a1)
        x0, x1 = j[chave]
        w = uniforme(d, x0, x1, 1e-7)
        t = (w['tempo_s'] - x0) * 1e6
        a1.plot(t, w['i_L_A'], color=COR['il'], lw=0.8)
        a1.set_title(rot, fontsize=7)
        plt.setp(a1.get_xticklabels(), visible=False)
        a2.plot(t, w['portadora_V'], color=COR['tri'], lw=0.6)
        a2.plot(t, w['vci_V'], color=COR['vci'], lw=0.8)
        a2.fill_between(t, 0, 5 * w['pwm'], color=COR['pwm'], alpha=0.18, step='post', lw=0)
        a2.set_ylim(-0.2, 5.4)
        a2.set_xlabel('Tempo (µs)')
        if col == 0:
            a1.set_ylabel('$i_L$ (A)')
            a2.set_ylabel('$v_{ci}$, port. (V)')
    for ext in ('png', 'pdf'):          # sem tight_layout: o espacamento ja esta nos gridspecs
        fig.savefig(FIG / f'alta_frequencia.{ext}', dpi=300)
    plt.close(fig)


def ondulacao_pf(M):
    """Pequena tabela grafica nao e usada; as metricas vao para tabelas no texto."""
    return None


def dados():
    M = json.loads((RES / 'metricas.json').read_text(encoding='utf-8'))
    D = {n: ler(n) for n in ('degrau_176', 'degrau_220', 'degrau_264')}
    degraus_tres([(176, D['degrau_176']), (220, D['degrau_220']), (264, D['degrau_264'])])
    regime(D['degrau_176'], 176)
    regime(D['degrau_264'], 264)
    espectro(M)
    alta_frequencia(D['degrau_176'], ENS['degrau_176'], M)
    if (RES / 'degrau_220_projeto.csv').exists():
        dp = ler('degrau_220_projeto')
        fig, ax = plt.subplots(figsize=(3.45, 1.7))
        n = int(round(1 / 120 / 5e-5))
        for rot, dd, cor in (('componentes de [8]', D['degrau_220'], COR['v220']), ('calculados', dp, COR['il'])):
            w = uniforme(dd, 0.2, 1.0, 5e-5)
            vm = np.convolve(w['v_o_V'], np.ones(n) / n, mode='valid')
            ax.plot(w['tempo_s'][n - 1:], vm, color=cor, label=rot)
        ax.axhspan(392, 408, color='gray', alpha=0.15, label='400 V ± 2 %')
        ax.set_xlabel('Tempo (s)')
        ax.set_ylabel('$v_o$ médio (V)')
        ax.legend(fontsize=6, loc='lower right')
        salvar(fig, 'comparacao_220')
    for nome in ('bode_malha_corrente', 'bode_malha_tensao'):
        shutil.copy2(ROOT / 'desenvolvimento/calculos' / f'{nome}.png', FIG / f'{nome}.png')


if __name__ == '__main__':
    quais = sys.argv[1:] or ['topologia', 'controle', 'dados']
    for q in quais:
        globals()[q]()
        print(q, 'ok')
