"""Figuras do artigo do Trabalho 5 (largura de coluna 3,45 pol. ou de pagina 7,0 pol.).

circuito(): topologia do condicionador redesenhada a partir da Fig. 1 e da Fig. A.1 (requer schemdraw).
controle(): diagrama de blocos da malha unica de tensao (matplotlib).
bode(): Bodes analiticos da planilha (pp. 9-15) com os valores de parametros.json.
dados(): formas de onda e curvas lidas dos CSVs do PLECS (resultados PLECS/*.csv), com o hash conferido
contra o registro de execucao, e metricas de resultados PLECS/metricas.json. Nada e simulado aqui.
Uso: python artigo/fonte/gerar_figuras_artigo.py [circuito] [controle] [bode] [dados]
"""
from pathlib import Path
import csv, hashlib, json, math, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / 'artigo' / 'figuras'
FIG.mkdir(parents=True, exist_ok=True)
RES = ROOT / 'resultados PLECS'
PJ = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.grid': True, 'grid.alpha': 0.35,
                     'lines.linewidth': 0.9, 'legend.fontsize': 6.3, 'axes.labelsize': 7.5, 'axes.titlesize': 7.5})
TINTA = '#1f1f1f'
COR = dict(vin='#1f4e9c', iin='#d35400', vout='#1e8449', iout='#c0392b', vsec='#7d3c98', vcomp='#d35400', vdc='#5d6d7e')
CORV = {176: '#c0392b', 220: '#1f4e9c', 264: '#1e8449'}
T0 = 1 / 60


def V(sec, k):
    return PJ[sec][k]['v']


def virg(x, n=1):
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


def _decimal_br(x, pos=None):
    return f'{x:g}'.replace('-', '\u2212').replace('.', ',')


def salvar(fig, nome):
    from matplotlib.ticker import FuncFormatter
    for ax in fig.axes:   # separador decimal com virgula nos eixos lineares
        if ax.get_yscale() == 'linear':
            ax.yaxis.set_major_formatter(FuncFormatter(_decimal_br))
    fig.tight_layout(pad=0.25, h_pad=0.3, w_pad=0.4)
    for ext in ('png', 'pdf'):
        fig.savefig(FIG / f'{nome}.{ext}', dpi=300)
    plt.close(fig)


def circuito():
    import schemdraw
    import schemdraw.elements as elm
    schemdraw.config(fontsize=11, lw=1.1, font='serif', bgcolor='white')
    yo1, ysd, yt, ym, yb, yo2 = 8.0, 6.2, 5.0, 2.5, 0.0, -1.2
    xe, xd, xX, xc, xo = 10.0, 12.4, 15.4, 17.6, 19.2     # pernas, no X, carga e terminais de saida
    with schemdraw.Drawing(show=False) as d:
        # rede e primario
        d.add(elm.SourceSin().at((0, 1.6)).to((0, 6.6)).label('$v_{in}$', loc='top', ofst=0.15))
        d.add(elm.Line().at((0, 6.6)).to((2.0, 6.6)))
        d.add(elm.Line().at((0, 1.6)).to((2.0, 1.6)))
        d.add(elm.Inductor2(loops=6).at((2.0, 6.6)).to((2.0, 1.6)).reverse())
        d.add(elm.Label().at((1.75, 1.0)).label('$N_p$ = 100', loc='center'))
        d.add(elm.Dot(radius=0.07).at((1.75, 6.25)))
        for x in (2.55, 2.7):
            d.add(elm.Line().at((x, 0.9)).to((x, 8.3)).linewidth(1.4))
        # secundario direto (81 espiras) e secundario do retificador (57 espiras)
        d.add(elm.Inductor2(loops=3).at((3.25, yo1 - 0.2)).to((3.25, ysd)))
        d.add(elm.Label().at((4.3, 7.0)).label('$N_s$ = 81', loc='center'))
        d.add(elm.Dot(radius=0.07).at((3.5, yo1 - 0.5)))
        d.add(elm.Inductor2(loops=3).at((3.25, 3.4)).to((3.25, 1.4)))
        d.add(elm.Label().at((3.95, 2.4)).label('$N_t$\n= 57', loc='center'))
        d.add(elm.Dot(radius=0.07).at((3.5, 3.1)))
        d.add(elm.Line().at((3.25, yo1 - 0.2)).to((3.25, yo1)))
        d.add(elm.Line().at((3.25, yo1)).to((xo, yo1)))
        d.add(elm.Line().at((3.25, ysd)).to((xX, ysd)))
        # ponte de diodos BD11
        d.add(elm.Line().at((3.25, 3.4)).to((4.8, 3.4)))
        d.add(elm.Line().at((4.8, 3.4)).to((4.8, ym)))
        d.add(elm.Line().at((3.25, 1.4)).to((6.1, 1.4)))
        d.add(elm.Diode().at((4.8, ym)).to((4.8, yt)).label('$D_1$', loc='bottom'))
        d.add(elm.Diode().at((4.8, yb)).to((4.8, ym)).label('$D_2$', loc='bottom'))
        d.add(elm.Diode().at((6.1, 1.4)).to((6.1, yt)).label('$D_3$', loc='bottom'))
        d.add(elm.Diode().at((6.1, yb)).to((6.1, 1.4)).label('$D_4$', loc='bottom'))
        for p in ((4.8, ym), (6.1, 1.4)):
            d.add(elm.Dot().at(p))
        d.add(elm.Line().at((4.8, yt)).to((xd, yt)))
        d.add(elm.Line().at((4.8, yb)).to((xd, yb)))
        d.add(elm.Resistor().at((7.6, yt)).to((7.6, ym)).scale(0.8).label('$R_2$', loc='bottom'))
        d.add(elm.Capacitor(polar=True).at((7.6, ym)).to((7.6, yb)).label('$C_4$\n$v_{dc}$', loc='bottom'))
        for p in ((6.1, yt), (6.1, yb), (7.6, yt), (7.6, yb), (xe, yt), (xe, yb)):
            d.add(elm.Dot().at(p))
        # ponte completa: perna esquerda S3/S4 (ponto medio = Vout2) e perna direita S2/S1 (para L2)
        for x, sup, inf in ((xe, '$S_3$', '$S_4$'), (xd, '$S_2$', '$S_1$')):
            f1 = d.add(elm.NFet(bulk=False).at((x, yt)).anchor('drain').theta(0).reverse())
            d.add(elm.Line().at(f1.source).to((x, ym)))
            f2 = d.add(elm.NFet(bulk=False).at((x, ym)).anchor('drain').theta(0).reverse())
            d.add(elm.Line().at(f2.source).to((x, yb)))
            d.add(elm.Label().at((f1.gate[0] - 0.5, f1.gate[1] + 0.45)).label(sup))
            d.add(elm.Label().at((f2.gate[0] - 0.5, f2.gate[1] + 0.45)).label(inf))
            d.add(elm.Dot().at((x, ym)))
        d.add(elm.Line().at((xe, ym)).to((xe + 0.6, ym)))
        d.add(elm.Line().at((xe + 0.6, ym)).to((xe + 0.6, yo2)))
        d.add(elm.Inductor2(loops=3).at((xd, ym)).to((xX, ym)).label('$L_2$', loc='top'))
        d.add(elm.Label().at(((xd + xX) / 2, 1.9)).label('$i_L$', loc='center'))
        d.add(elm.Line().at((xX, ysd)).to((xX, ym)))
        d.add(elm.Dot().at((xX, ym)))
        d.add(elm.Label().at((xX + 0.35, ym + 0.35)).label('X', loc='center'))
        d.add(elm.Resistor().at((xX, ym)).to((xX, 0.8)).scale(0.6).label('$R_5$', loc='bottom'))
        d.add(elm.Capacitor().at((xX, 0.8)).to((xX, yo2)).label('$C_1$', loc='bottom'))
        d.add(elm.Label().at((xX - 0.75, -0.2)).label('$v_{comp}$', loc='center'))
        d.add(elm.Line().at((xe + 0.6, yo2)).to((xo, yo2)))
        d.add(elm.Dot().at((xX, yo2)))
        d.add(elm.Ground().at((13.6, yo2)))
        # carga e grandezas
        d.add(elm.Dot().at((xc, yo1)))
        d.add(elm.Dot().at((xc, yo2)))
        d.add(elm.Resistor().at((xc, yo1)).to((xc, yo2)).label('carga\n$R$ ou\nnão linear', loc='bottom', ofst=0.15))
        d.add(elm.Dot(open=True).at((xo, yo1)).label('Vout1', loc='right'))
        d.add(elm.Dot(open=True).at((xo, yo2)).label('Vout2', loc='right'))
        d.add(elm.Label().at((xo + 0.4, 3.4)).label('$v_{out}$', loc='center'))
        d.add(elm.Label().at((xX + 0.75, 7.1)).label('$v_{sec}$', loc='center'))
        d.add(elm.Label().at((xc - 0.6, 8.4)).label('$i_{out}$', loc='center'))
        d.add(elm.Label().at((1.0, 7.0)).label('$i_{in}$', loc='center'))
        d.save(str(FIG / 'circuito.png'), dpi=300)
        d.save(str(FIG / 'circuito.svg'))


def caixa(ax, x, y, w, h, txt, cor='#1f4e9c', fs=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc='white', ec=cor, lw=1.0))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', color=TINTA, fontsize=fs, linespacing=1.1)


def seta(ax, x0, y0, x1, y1, txt=None, dx=0, dy=0.12):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=TINTA, lw=0.8, shrinkA=0, shrinkB=0))
    if txt:
        ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha='center', va='bottom', fontsize=6.4)


def soma(ax, x, y, sinais):
    ax.add_patch(plt.Circle((x, y), 0.28, fc='white', ec=TINTA, lw=0.9))
    for txt, dx, dy in sinais:
        ax.text(x + dx, y + dy, txt, ha='center', va='center', fontsize=6.5)


def controle():
    fig, ax = plt.subplots(figsize=(3.45, 1.55))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.2)
    ax.axis('off')
    ax.grid(False)
    ax.text(0.45, 3.3, '$v_{ref}$\n4 sen $\\omega t$', ha='center', va='center', fontsize=6.3)
    soma(ax, 1.6, 3.3, [('+', -0.45, 0.3), ('−', 0.3, -0.5)])
    caixa(ax, 2.3, 2.8, 1.5, 1.0, '$C_v(s)$\nTipo 3')
    soma(ax, 4.5, 3.3, [('+', -0.45, 0.3), ('+', 0.3, 0.5)])
    caixa(ax, 5.2, 2.8, 1.3, 1.0, '±5 V', fs=6.6)
    caixa(ax, 7.0, 2.8, 1.6, 1.0, '$F_m = 1/5$\n$v_{dc}$, LC', fs=6.2)
    soma(ax, 9.3, 3.3, [('+', -0.42, -0.4), ('+', 0.3, 0.5)])
    seta(ax, 0.95, 3.3, 1.32, 3.3)
    seta(ax, 1.88, 3.3, 2.3, 3.3, '$e$')
    seta(ax, 3.8, 3.3, 4.22, 3.3)
    seta(ax, 4.78, 3.3, 5.2, 3.3)
    seta(ax, 6.5, 3.3, 7.0, 3.3, '$v_c$')
    seta(ax, 8.6, 3.3, 9.02, 3.3)
    ax.text(8.75, 2.45, '$v_{comp}$', fontsize=6.4, ha='center')
    seta(ax, 9.58, 3.3, 11.6, 3.3, '$v_{out}$')
    ax.plot([0.95, 0.95, 4.5], [3.3, 4.7, 4.7], color=TINTA, lw=0.8)
    seta(ax, 4.5, 4.7, 4.5, 3.58)
    ax.text(2.7, 4.8, 'alimentação direta de $v_{ref}$ (OP_AMP14)', fontsize=5.8, ha='center', va='bottom')
    ax.text(9.3, 4.85, '$v_{sec}$ (81/100 $v_{in}$)', fontsize=6.0, ha='center')
    seta(ax, 9.3, 4.7, 9.3, 3.58)
    caixa(ax, 5.9, 0.5, 1.6, 0.9, '$H_v$\n(R6-R7)', fs=6.2)
    ax.plot([10.6, 10.6, 7.5], [3.3, 0.95, 0.95], color=TINTA, lw=0.8)
    ax.plot([5.9, 1.6], [0.95, 0.95], color=TINTA, lw=0.8)
    seta(ax, 1.6, 0.95, 1.6, 3.02)
    ax.text(3.3, 1.05, '$v_m$', fontsize=6.4, ha='center', va='bottom')
    salvar(fig, 'controle')


def bode():
    f = np.logspace(1, 5, 3000)
    s = 2j * np.pi * f
    L, C, R, Vdc = V('inversor', 'L2'), V('inversor', 'C1f'), V('especificacao', 'Ro'), V('inversor', 'Vdc_max')
    Hv, Vd = V('controle', 'Hv'), V('controle', 'Vtri_pk')
    G = Vdc / (L * C * s ** 2 + (L / R) * s + 1) * Hv / Vd

    def Cv(conj):
        R1, R2, R3, C1, C2, C3 = (V('controle', f'{k}_{conj}') for k in ('R1', 'R2', 'R3', 'C1', 'C2', 'C3'))
        return ((R1 + R3) * (s + 1 / (R2 * C1)) * (s + 1 / ((R1 + R3) * C3))
                / (R1 * R3 * C2 * s * (s + 1 / (R3 * C3)) * (s + (C1 + C2) / (R2 * C1 * C2))))
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 3.2), sharex=True)
    for nome, H, cor, ls in (('$FTLA_{scv}$', G, COR['vin'], '-'), ('$C_v$ (Fig. A.1)', Cv('psim'), COR['iin'], '-'),
                             ('$FTLA_{ccv}$ (calculado)', G * Cv('calc'), COR['vout'], '--'),
                             ('$FTLA_{ccv}$ (Fig. A.1)', G * Cv('psim'), COR['vout'], '-')):
        ax[0].semilogx(f, 20 * np.log10(np.abs(H)), color=cor, ls=ls, label=nome)
        ax[1].semilogx(f, np.degrees(np.unwrap(np.angle(H))), color=cor, ls=ls)
    for a in ax:
        a.axvline(V('controle', 'fcv'), color='k', lw=0.6, ls=':')
    ax[1].axhline(-180, color='k', lw=0.6)
    ax[0].set_ylabel('Ganho (dB)')
    ax[1].set_ylabel('Fase (graus)')
    ax[1].set_xlabel('Frequência (Hz)')
    ax[0].set_ylim(-60, 80)
    ax[1].set_ylim(-280, 100)
    ax[1].set_yticks([-270, -180, -90, 0, 90])
    ax[0].legend(loc='lower left', ncol=2, fontsize=5.6)
    salvar(fig, 'bode')


def ler(nome):
    rec = json.loads((RES / f'{nome}_execucao.json').read_text(encoding='utf-8'))
    arq = RES / f'{nome}.csv'
    assert rec['status'] == 'executado' and hashlib.sha256(arq.read_bytes()).hexdigest() == rec['sha256_csv'], nome
    with open(arq, encoding='utf-8') as fh:
        r = csv.reader(fh)
        cab = next(r)
        d = np.array([[float(x) for x in ln] for ln in r])
    return {c: d[:, k] for k, c in enumerate(cab)}


def janela(d, a, b):
    k = (d['tempo_s'] >= a - 1e-12) & (d['tempo_s'] <= b + 1e-12)
    return {c: v[k] for c, v in d.items()}


def duplo(ax, t, v, i, cv, ci, lv, li, lim_v, lim_i, rot_v=True, rot_i=True):
    ax.plot(t, v, color=cv, label=lv)
    ax.set_ylim(-lim_v, lim_v)
    a2 = ax.twinx()
    a2.plot(t, i, color=ci, label=li, lw=0.8)
    a2.set_ylim(-lim_i, lim_i)
    a2.grid(False)
    if rot_v:
        ax.set_ylabel(lv + ' (V)', color=cv)
    if rot_i:
        a2.set_ylabel(li + ' (A)', color=ci)
    return a2


def secoes(M):
    for vin, sec in ((176, '51'), (220, '52'), (264, '53')):
        fig, axs = plt.subplots(2, 3, figsize=(7.0, 2.85), sharex=True)
        for j, carga in enumerate(('vazio', 'res', 'nl')):
            nome = f'sec5_{vin}_{carga}'
            m = M[nome]
            d = janela(ler(nome), 0.5 - 2 * T0, 0.5)
            t = (d['tempo_s'] - d['tempo_s'][0]) * 1e3
            li = 40 if carga == 'nl' else 12
            lo = 32 if carga == 'nl' else 12
            duplo(axs[0, j], t, d['vin_V'], d['iin_A'], COR['vin'], COR['iin'], '$v_{in}$', '$i_{in}$', 400, li, j == 0, j == 2)
            duplo(axs[1, j], t, d['vout_V'], d['iout_A'], COR['vout'], COR['iout'], '$v_{out}$', '$i_{out}$', 400, lo, j == 0, j == 2)
            rot = {'vazio': 'a vazio', 'res': 'resistiva plena', 'nl': 'não linear plena'}[carga]
            axs[0, j].set_title(f"{rot}: $V_{{in}}$ = {virg(m['Vin_ef'])} V, $I_{{in}}$ = {virg(m['Iin_ef'], 2)} A", fontsize=6.8)
            tit = f"$V_o$ = {virg(m['Vo_ef'], 2)} V, $I_o$ = {virg(m['Io_ef'], 2)} A"
            if carga == 'nl':
                tit += f", FC = {virg(m['FC_iout'], 2)}"
            axs[1, j].set_title(tit, fontsize=6.8)
            axs[1, j].set_xlabel('Tempo (ms)')
            axs[1, j].set_xlim(0, 2 * T0 * 1e3)
        salvar(fig, f'secao{sec}')


def soma_tensoes(M):
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 1.75), sharey=True)
    for j, vin in enumerate((176, 220, 264)):
        nome = f'sec5_{vin}_res'
        d = janela(ler(nome), 0.5 - T0, 0.5)
        t = (d['tempo_s'] - d['tempo_s'][0]) * 1e3
        m = M[nome]
        axs[j].plot(t, d['vsec_direto_V'], color=COR['vsec'], label=f"$v_{{sec}}$ ({virg(m['Vsec_ef'])} V)")
        axs[j].plot(t, d['vcomp_V'], color=COR['vcomp'], label=f"$v_{{comp}}$ ({virg(m['Vcomp_ef'])} V)")
        axs[j].plot(t, d['vout_V'], color=COR['vout'], label=f"$v_{{out}}$ ({virg(m['Vo_ef'])} V)")
        axs[j].set_title(f'$V_{{in}}$ = {vin} V, carga resistiva plena', fontsize=6.8)
        axs[j].set_xlabel('Tempo (ms)')
        axs[j].set_xlim(0, T0 * 1e3)
        axs[j].legend(loc='lower left', fontsize=5.6, borderpad=0.25, handlelength=1.2)
    axs[0].set_ylabel('Tensão (V)')
    salvar(fig, 'soma_tensoes')


def regulacao(M):
    E = json.loads((ROOT / 'simulação PLECS' / 'ensaios.json').read_text(encoding='utf-8'))
    fig, axs = plt.subplots(2, 1, figsize=(3.45, 3.3), sharex=True)
    for vin in (176, 220, 264):
        nomes = [f'sec5_{vin}_vazio'] + [f'reg_{vin}_{140 * k:04d}' for k in range(1, 10)] + [f'sec5_{vin}_res']
        p = [M[n]['Po'] for n in nomes]
        v = [M[n]['Vo_ef'] for n in nomes]
        axs[0].plot(p, v, 'o-', ms=2.5, color=CORV[vin], label=f'$V_{{in}}$ = {vin} V')
        axs[1].plot(p, [100 * (x - 220) / 220 for x in v], 'o-', ms=2.5, color=CORV[vin], label=f'$V_{{in}}$ = {vin} V')
    axs[0].axhline(220, color='k', ls='--', lw=0.7, label='220 V')
    axs[0].set_ylabel('$V_o$ eficaz (V)')
    axs[1].set_ylabel('erro (%)')
    axs[1].set_xlabel('$P_o$ medida (W)')
    axs[1].axhline(0, color='k', ls='--', lw=0.7)
    axs[0].set_ylim(219.75, 220.65)
    axs[0].legend(ncol=2, fontsize=5.8, loc='lower right')
    axs[1].set_xlim(-30, 1450)
    salvar(fig, 'regulacao')


def pwm(M):
    d = ler('sec5_220_res')
    a = 0.4 + 0.25 * T0
    w = janela(d, a - 0.2e-3, a + 0.2e-3)
    t = (w['tempo_s'] - a) * 1e6
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 2.5), sharex=True)
    ax[0].plot(t, w['vab_V'], color=COR['vdc'], lw=0.7, label='$v_{ab}$')
    ax[0].plot(t, w['vcomp_V'], color=COR['vcomp'], label='$v_{comp}$')
    ax[0].set_ylabel('Tensão (V)')
    ax[0].legend(loc='center right', fontsize=5.8)
    ax[1].plot(t, w['iL_A'], color=COR['vsec'], label='$i_L$')
    ax[1].plot(t, w['iout_A'], color=COR['iout'], label='$i_{out}$')
    ax[1].set_ylabel('Corrente (A)')
    ax[1].set_xlabel('Tempo em torno do pico de $v_{in}$ (µs)')
    y0, y1 = ax[1].get_ylim()
    ax[1].set_ylim(y0 - 0.3 * (y1 - y0), y1)   # espaco para a legenda abaixo dos vales de i_L
    ax[1].legend(loc='lower right', ncol=2, fontsize=5.8)
    salvar(fig, 'pwm')


def carga_isolada(M):
    d = janela(ler('cnl_isolada_220'), 0.5 - 2 * T0, 0.5)
    t = (d['tempo_s'] - d['tempo_s'][0]) * 1e3
    fig, ax = plt.subplots(figsize=(3.45, 1.7))
    duplo(ax, t, d['vf_V'], d['if_A'], COR['vout'], COR['iout'], '$v$', '$i$', 400, 40)
    ax.plot(t, d['vdc_nl_V'], color=COR['vdc'], lw=0.8)
    ax.set_xlabel('Tempo (ms)')
    ax.set_xlim(0, 2 * T0 * 1e3)
    salvar(fig, 'carga_isolada')


def capturas():
    """Converte as capturas do PLECS (simulação PLECS/figura/*.jpg) para PNG com fundo branco, cortando a margem
    vazia. Cada canal é dividido pela cor da folha do PLECS, o que leva o amarelo a branco e preserva o preto e o verde
    dos fios. Os arquivos originais não são alterados."""
    from PIL import Image
    pasta = ROOT / 'simulação PLECS' / 'figura'
    for origem, destino in (('estabilizador.jpg', 'plecs_estabilizador'),
                            ('carga-nao-linear.jpg', 'plecs_carga_nao_linear')):
        im = Image.open(pasta / origem).convert('RGB')
        a = np.asarray(im).astype(int)
        fundo = np.median(a[:4, :, :].reshape(-1, 3), axis=0)   # cor da folha do PLECS
        ys, xs = np.nonzero(np.abs(a - fundo).sum(axis=2) > 60)
        m = 10
        caixa = (max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m + 1, im.width), min(ys.max() + m + 1, im.height))
        b = np.clip(a * (255.0 / fundo), 0, 255)
        b[(b > 235).all(axis=2)] = 255   # ruido de compressao JPEG na folha
        Image.fromarray(b.astype(np.uint8)).crop(caixa).save(FIG / f'{destino}.png', optimize=True)


def dados():
    M = json.loads((RES / 'metricas.json').read_text(encoding='utf-8'))['ensaios']
    secoes(M)
    soma_tensoes(M)
    regulacao(M)
    pwm(M)
    carga_isolada(M)


if __name__ == '__main__':
    pedidos = sys.argv[1:] or ['circuito', 'controle', 'bode', 'capturas', 'dados']
    for nome in pedidos:
        globals()[nome]()
        print(nome, 'ok')
