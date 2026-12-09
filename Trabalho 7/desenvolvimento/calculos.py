"""Trabalho 7: calculos minimos que alimentam os modelos PLECS e o artigo.

Gera desenvolvimento/calculos/parametros.json (fonte numerica unica dos modelos) e os
Bodes analiticos em PNG. Usa apenas numpy e matplotlib. Valores de base: PDF do professor
(secoes 3 a 5) e circuito PSIM do Apendice 1. Uso: python desenvolvimento/calculos.py
"""
from pathlib import Path
import json, math
import numpy as np

AQUI = Path(__file__).resolve().parent
OUT = AQUI / 'calculos'
OUT.mkdir(exist_ok=True)
pi = math.pi
db = lambda x: 20 * np.log10(np.abs(x))
fase = lambda x: np.degrees(np.angle(x))

# --- secao 3: capacitor de entrada --------------------------------------------------
Pi, thold, Vimax, Vimin = 6500.0, 8.33e-3, 400.0, 350.0
Ci_calc = 2 * Pi * thold / (Vimax ** 2 - Vimin ** 2)
Ci, Rci = 2820e-6, 0.03
thold_adot = Ci * (Vimax ** 2 - Vimin ** 2) / (2 * Pi)
# ondulacao de 120 Hz (potencia pulsante Po(1 - cos 2wt) sobre Ci, Pi no barramento)
fr = 60.0
dV120 = Pi / (2 * pi * fr * Ci * Vimax)          # pico a pico
Ici_ef = Pi / Vimax / math.sqrt(2)                # componente de 120 Hz eficaz

# --- secao 4: inversor e filtro -----------------------------------------------------
Voef, Po, fs = 220.0, 6000.0, 20e3
Vopk = math.sqrt(2) * Voef
Ioef = Po / Voef
Iopk = math.sqrt(2) * Ioef
dIL = 0.2 * Iopk
Mmax, Mmin = Vopk / Vimin, Vopk / Vimax
Lf = (Vimax - Vopk) * 0.5 * (1 + Mmin) / (2 * fs * dIL)
Cf_calc = (12 / (2 * pi * fs)) ** 2 / Lf
Cf = 40e-6
fo_LC = 1 / (2 * pi * math.sqrt(Lf * Cf))
# filtro do Apendice 1 (LCL): L2 lado inversor, C4 com R8, L1 lado da rede
L2, C4, R8, L1 = 256e-6, 40e-6, 5e-3, 25.6e-6
f_res_LCL = math.sqrt((L1 + L2) / (L1 * L2 * C4)) / (2 * pi)

# --- secao 5.1: malha de corrente ----------------------------------------------------
Vd, Vrefi, Khall, Kdif = 5.0, 2.5, 0.04, 1.94
Hi_proj = Khall * Kdif
Hi_psim = 0.064818                                 # ISEN1 do Apendice 1 (= 2,5/Iopk)
D = Mmin


def Gi(s):  # planta iLf/d da planilha (avaliada no pico da senoide)
    return (s * Ci * Vimax - Iopk * D * (Rci * Ci * s + 1)) / (s ** 2 * Lf * Ci + D ** 2 * (Rci * Ci * s + 1))


def Gi_LCL(s, Vbus=Vimax):  # iL2/vci com o LCL do Apendice 1, rede em curto (pequenos sinais), modulador unipolar
    return Vbus / Vd * (s ** 2 * L1 * C4 + s * R8 * C4 + 1) / (s * (s ** 2 * L1 * L2 * C4 + s * R8 * C4 * (L1 + L2) + L1 + L2))


def tipo2(R1, R2, C1, C2):
    return lambda s: (1 + s * C1 * R2) / (R1 * s * (C1 + C2 + s * R2 * C1 * C2))


def projeto_tipo2(fc, A_dB, K, R1=10e3):
    G = 10 ** (-A_dB / 20)
    C2 = 1 / (2 * pi * fc * G * K * R1)
    C1 = C2 * (K ** 2 - 1)
    R2 = K / (2 * pi * fc * C1)
    return dict(G=G, R1=R1, R2=R2, C1=C1, C2=C2, fz=fc / K, fp=fc * K)


fci = 2 * fs / 4
s_ci = 2j * pi * fci
FTLAsci = lambda s, Hi=Hi_proj: Gi(s) * Hi / Vd
Ai_dB = float(db(FTLAsci(s_ci)))
Pi_fase = float(fase(FTLAsci(s_ci)))
alfa_i = 60 - Pi_fase - 90
Ki = 3.7
ci_calc = projeto_tipo2(fci, Ai_dB, Ki)
ci_psim = dict(R1=10e3, R2=27e3, C1=2.2e-9, C2=180e-12)
# --- secao 5.2: malha de tensao ------------------------------------------------------
Vrefv = 2.5
Hv_proj = Vrefv / Vimax
Hv_psim = 6.29e3 / (1000e3 + 6.29e3)              # divisor R11/R12 seguido do seguidor OP_AMP3
K_rede = 0.003215                                  # VSEN1


def Z(s):  # vi/iL da planilha; o "j" a mais do denominador impresso foi tratado como erro de digitacao
    return (s * Ci * Rci + 1) * (s * Iopk * Lf + Vimax * D) / (Vimax * Ci * s - D * Iopk * (s * Ci * Rci + 1))


fcv = 20.0
s_cv = 2j * pi * fcv
FTLAscv = lambda s, Hi=Hi_proj, Hv=Hv_proj: Z(s) * Hv / Hi
Av_dB = float(db(FTLAscv(s_cv)))
Pv_fase = float(fase(FTLAscv(s_cv)))
Kv = 6.0
cv_calc = projeto_tipo2(fcv, Av_dB, Kv)
cv_psim = dict(R1=10e3, R2=56e3, C1=820e-9, C2=27e-9)
polo_SPD = D * Iopk / (Vimax * Ci)                  # rad/s, polo de Z(s) no semiplano direito (Rci desprezado)


def cruzamento(L, f):
    m = np.abs(L(2j * pi * f))
    k = np.where((m[:-1] >= 1) & (m[1:] < 1))[0]
    if not len(k):
        return None, None
    k = k[-1]
    fc = float(np.interp(0, [-db(m[k]), -db(m[k + 1])], [f[k], f[k + 1]]))
    return fc, float(180 + fase(L(2j * pi * fc)))


f = np.logspace(-1, 5.3, 6000)
res_i, res_v = {}, {}
for nome, c, Hi in (('projeto', ci_calc, Hi_proj), ('psim', ci_psim, Hi_psim)):
    C = tipo2(c['R1'], c['R2'], c['C1'], c['C2'])
    L = lambda s, C=C, Hi=Hi: FTLAsci(s, Hi) * C(s)
    L_lcl = lambda s, C=C, Hi=Hi: Gi_LCL(s) * Hi * C(s)
    fc, mf = cruzamento(L, f)
    fc2, mf2 = cruzamento(L_lcl, f)
    res_i[nome] = dict(fc_Hz=fc, MF_graus=mf, fc_LCL_Hz=fc2, MF_LCL_graus=mf2,
                       ganho_em_fres_LCL_dB=float(db(L_lcl(2j * pi * f_res_LCL * 1.0001))))
for nome, c, Hi, Hv in (('projeto', cv_calc, Hi_proj, Hv_proj), ('psim', cv_psim, Hi_psim, Hv_psim)):
    C = tipo2(c['R1'], c['R2'], c['C1'], c['C2'])
    # Laco da planilha: L = Cv*Z*Hv/Hi. No Apendice 1 o erro e Hv*V - Vref (entrada nao inversora de OP_AMP1),
    # e a planta fisica do barramento (fonte de corrente na entrada) tem sinal oposto ao de Z(s) em media frequencia
    # e metade do seu ganho (potencia media = metade do produto dos picos); os dois sinais se compensam e o laco
    # fisico fica L_fis = 0,5*Cv*Z*Hv/Hi. Os dois casos sao verificados.
    R1, R2, C1, C2 = c['R1'], c['R2'], c['C1'], c['C2']
    Nc, Dc = np.array([C1 * R2, 1]), np.array([R1 * R2 * C1 * C2, R1 * (C1 + C2), 0])
    Nz = np.polymul([Ci * Rci, 1], [Iopk * Lf, Vimax * D])
    Dz = np.array([Vimax * Ci - D * Iopk * Ci * Rci, -D * Iopk])
    r = {}
    for rot, g in (('planilha', 1.0), ('fisico_0_5', 0.5)):
        L = lambda s, C=C, Hi=Hi, Hv=Hv, g=g: g * FTLAscv(s, Hi, Hv) * C(s)
        fc, mf = cruzamento(L, f)
        polos = np.roots(np.polyadd(np.polymul(Dc, Dz), g * Hv / Hi * np.polymul(Nc, Nz)))
        r[rot] = dict(fc_Hz=fc, MF_graus=mf, polos_malha_fechada=[[float(p.real), float(p.imag)] for p in polos],
                      estavel=bool(np.all(polos.real < 0)))
    res_v[nome] = r

# --- gerador FV (Apendice 1: SCN1 420 V, 17,5 A, 400 V, 16,25 A) -----------------------
Voc, Isc, Vmp, Imp = 420.0, 17.5, 400.0, 16.25
# modelo explicito de um diodo sem resistencias: I = Isc*(1 - C1*(exp(V/(C2*Voc)) - 1)), passa por (0,Isc), (Vmp,Imp), (Voc,0)
pv_C2 = (Vmp / Voc - 1) / math.log(1 - Imp / Isc)
pv_C1 = (1 - Imp / Isc) * math.exp(-Vmp / (pv_C2 * Voc))
V = np.linspace(0, Voc, 42001)
Ipv = np.clip(Isc * (1 - pv_C1 * (np.exp(V / (pv_C2 * Voc)) - 1)), 0, None)
kmp = int(np.argmax(V * Ipv))

# --- constantes do C-Script ----------------------------------------------------------
f_filtro = 500e3   # filtro numerico de primeira ordem nas tres amostras (evita laco algebrico; 1,1 grau a 10 kHz)

P = dict(
    observacoes=[
        'Valores-base do PDF (secoes 3 a 5) e do circuito PSIM do Apendice 1; recalculados aqui.',
        'Filtro do Apendice 1 e LCL (L2 = 256 uH, C4 = 40 uF com 5 mOhm, L1 = 25,6 uH): ressonancia de %.0f Hz, abaixo de fci = 10 kHz; a planta Gi(s) da planilha nao inclui C4 nem L1.' % f_res_LCL,
        'Ganho do sensor de corrente: 0,0776 no projeto (Khall*Kdif) e 0,064818 no PSIM (ISEN1 = 2,5/Iopk).',
        'Componentes dos compensadores do PSIM diferem dos calculados (corrente 27k/2,2n/180p; tensao 56k/820n/27n).',
        'Planta Z(s) da malha de tensao com ganho CC negativo e polo no semiplano direito em %.1f rad/s. No Apendice 1 a amostra do barramento (divisor R11/R12 e seguidor OP_AMP3) entra na entrada nao inversora de OP_AMP1, isto e, erro Hv*V - Vref; com a planta fisica (mais corrente injetada descarrega o barramento) isso equivale ao laco da planilha com metade do ganho.' % polo_SPD,
        'Mmax = %.3f em 350 V, acima do limite de 0,85 recomendado no texto.' % Mmax,
        'Texto do Passo 3 cita 9,9 dB e 15,168 dB; o calculo da %.3f dB e %.3f dB.' % (Ai_dB, Av_dB),
        'O "j" a mais no denominador impresso de Z(s) foi tratado como erro de digitacao.',
        'Ci adotado (2820 uF) e %.1f%% menor que o calculado; tempo de manutencao de %.2f ms.' % (100 * (1 - Ci / Ci_calc), thold_adot * 1e3),
        'Gerador FV: modelo explicito de um diodo sem resistencias pelos quatro pontos do SCN1; o ponto de maxima potencia do modelo fica em %.1f V e %.0f W, e o ponto (400 V; 16,25 A) da 6500 W.' % (V[kmp], V[kmp] * Ipv[kmp]),
    ],
    entrada=dict(Pi=Pi, thold=thold, Vimax=Vimax, Vimin=Vimin, Ci_calc=Ci_calc, Ci=Ci, Rci=Rci, thold_adotado=thold_adot,
                 dV120_pp_estimado=dV120, Ici_120Hz_ef=Ici_ef),
    inversor=dict(Voef=Voef, Po=Po, fr=fr, fs=fs, Vopk=Vopk, Ioef=Ioef, Iopk=Iopk, dIL=dIL, Mmax=Mmax, Mmin=Mmin,
                  Lf=Lf, Cf_calc=Cf_calc, Cf=Cf, fo_LC=fo_LC, Iopk_Pi=2 * Pi / (math.sqrt(2) * Vopk) * math.sqrt(2) / 2 * math.sqrt(2)),
    filtro_apendice=dict(L2=L2, C4=C4, R8=R8, L1=L1, f_res_LCL=f_res_LCL),
    corrente=dict(Vd=Vd, Vrefi=Vrefi, Khall=Khall, Kdif=Kdif, Hi_proj=Hi_proj, Hi_psim=Hi_psim, fci=fci, Ai_dB=Ai_dB,
                  P_graus=Pi_fase, alfa_graus=alfa_i, K=Ki, comp_calc=ci_calc, comp_psim=ci_psim,
                  fo_planta=1 / (2 * pi * math.sqrt(Lf * Ci)), fz_planta=1 / (2 * pi * Ci * Rci), verificacao=res_i),
    tensao=dict(Vrefv=Vrefv, Hv_proj=Hv_proj, Hv_psim=Hv_psim, K_rede=K_rede, fcv=fcv, Av_dB=Av_dB, P_graus=Pv_fase,
                alfa_graus=60 - Pv_fase - 90, K=Kv, comp_calc=cv_calc, comp_psim=cv_psim, polo_SPD_rad_s=polo_SPD,
                verificacao=res_v),
    fv=dict(Voc=Voc, Isc=Isc, Vmp=Vmp, Imp=Imp, C1=pv_C1, C2=pv_C2, V_mpp_modelo=float(V[kmp]), P_mpp_modelo=float(V[kmp] * Ipv[kmp])),
    simulacao=dict(Vg_pk=311.0, K_rede=K_rede, Vsat=5.0, f_filtro=f_filtro, Ron=1e-3,
                   I_baixa=3.25, I_alta=16.25, f_degrau=2.0, Vbus0=400.0,
                   solver=dict(Solver='radau', MaxStep=2.5e-6, RelTol=1e-6, AbsTol=1e-8)),
)
P['inversor'].pop('Iopk_Pi')
# conferencias rapidas pedidas
for nome, v, ref, tol in (('Ci', Ci_calc, 2.888e-3, 2e-3), ('Lf', Lf, 256e-6, 5e-3), ('Cf', Cf_calc, 35.6e-6, 5e-3),
                          ('Ai_dB', Ai_dB, -8.288, 1e-3), ('Av_dB', Av_dB, -15.222, 1e-3),
                          ('R2i', ci_calc['R2'], 28.01e3, 2e-3), ('C1i', ci_calc['C1'], 2.102e-9, 2e-3), ('C2i', ci_calc['C2'], 165.7e-12, 2e-3),
                          ('R2v', cv_calc['R2'], 59.34e3, 2e-3), ('C1v', cv_calc['C1'], 804.6e-9, 2e-3), ('C2v', cv_calc['C2'], 22.99e-9, 2e-3)):
    assert abs(v / ref - 1) < tol, (nome, v, ref)
(OUT / 'parametros.json').write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding='utf-8')

# --- Bodes ---------------------------------------------------------------------------
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 8, 'font.family': 'serif', 'axes.grid': True, 'grid.alpha': 0.4, 'lines.linewidth': 1.2})


def bode(nome, curvas, fmin, fmax, marca):
    ff = np.logspace(np.log10(fmin), np.log10(fmax), 3000)
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 3.3), sharex=True)
    for rot, H, cor, ls in curvas:
        h = H(2j * pi * ff)
        ax[0].semilogx(ff, db(h), color=cor, ls=ls, label=rot)
        ph = np.degrees(np.unwrap(np.angle(h)))
        ph -= 360 * np.ceil((np.interp(marca, ff, ph) - 0) / 360)   # fase no cruzamento entre -360 e 0 graus
        ax[1].semilogx(ff, ph, color=cor, ls=ls)
    ax[0].axhline(0, color='k', lw=0.8)
    for a in ax:
        a.axvline(marca, color='gray', ls=':', lw=1)
    ax[0].set_ylabel('Ganho (dB)')
    ax[1].set_ylabel('Fase (graus)')
    ax[1].set_xlabel('Frequência (Hz)')
    ax[0].legend(fontsize=6.3, loc='best')
    fig.tight_layout(pad=0.3)
    for ext in ('png', 'pdf'):
        fig.savefig(OUT / f'{nome}.{ext}', dpi=300)
    plt.close(fig)


Cic, Cip = tipo2(**{k: ci_calc[k] for k in ('R1', 'R2', 'C1', 'C2')}), tipo2(**ci_psim)
bode('bode_malha_corrente', [
    ('Planta FTLAsci (planilha)', lambda s: FTLAsci(s), 'tab:gray', '--'),
    ('Laço, projeto', lambda s: FTLAsci(s) * Cic(s), 'tab:blue', '-'),
    ('Laço, PSIM (Hi = 0,0648)', lambda s: FTLAsci(s, Hi_psim) * Cip(s), 'tab:orange', '-'),
    ('Laço com LCL, PSIM', lambda s: Gi_LCL(s) * Hi_psim * Cip(s), 'tab:red', ':'),
], 10, 2e5, fci)
Cvc, Cvp = tipo2(**{k: cv_calc[k] for k in ('R1', 'R2', 'C1', 'C2')}), tipo2(**cv_psim)
bode('bode_malha_tensao', [
    ('Planta FTLAscv', lambda s: FTLAscv(s), 'tab:gray', '--'),
    ('Laço, projeto', lambda s: FTLAscv(s) * Cvc(s), 'tab:blue', '-'),
    ('Laço, PSIM', lambda s: FTLAscv(s, Hi_psim, Hv_psim) * Cvp(s), 'tab:orange', '-'),
    ('Laço físico (0,5x), PSIM', lambda s: 0.5 * FTLAscv(s, Hi_psim, Hv_psim) * Cvp(s), 'tab:red', ':'),
], 0.1, 2e3, fcv)
fig, ax = plt.subplots(figsize=(3.45, 2.1))
ax.plot(V, Ipv, label='Corrente (A)')
ax2 = ax.twinx()
ax2.plot(V, V * Ipv / 1e3, color='tab:red', label='Potência (kW)')
ax.set_xlabel('Tensão (V)'); ax.set_ylabel('Corrente (A)'); ax2.set_ylabel('Potência (kW)')
ax.plot([Vmp], [Imp], 'ko')
fig.tight_layout(pad=0.3)
for ext in ('png', 'pdf'):
    fig.savefig(OUT / f'curva_fv.{ext}', dpi=300)
print(json.dumps(dict(corrente=res_i, tensao=res_v, fres=f_res_LCL, mpp=(float(V[kmp]), float(V[kmp] * Ipv[kmp]))), indent=1))
