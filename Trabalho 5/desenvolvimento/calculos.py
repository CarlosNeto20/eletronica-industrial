"""Calculos do Trabalho 5: condicionador de tensao alternada de 2 kVA com compensacao serie aditiva.

Reproduz as contas da planilha T05-Mathcad - Estabilizador006a.pdf (pp. 2-15 e Anexo 02) e grava
desenvolvimento/calculos/parametros.json, fonte numerica unica do gerador de modelos PLECS e do
pos-processamento. Cada valor guarda unidade, tipo e origem:
  tipo = 'especificacao'  (dado de entrada do PDF)
         'analitico'      (resultado recalculado aqui com as equacoes do PDF)
         'psim'           (valor desenhado no circuito de simulacao da Fig. A.1 / Fig. A.3)
         'hipotese'       (escolha deste trabalho, sem valor no PDF)
Tambem gera os Bodes analiticos (Figs. 5, 8 e 9) em desenvolvimento/calculos/.
Uso: python desenvolvimento/calculos.py   (numpy e matplotlib)
"""
from pathlib import Path
import json, math
import numpy as np

DEV = Path(__file__).resolve().parent
OUT = DEV / 'calculos'
OUT.mkdir(exist_ok=True)
pi, sqrt = math.pi, math.sqrt

P = {}


def put(sec, nome, v, un, tipo, fonte):
    P.setdefault(sec, {})[nome] = dict(v=v, un=un, tipo=tipo, fonte=fonte)
    return v


# ---------------------------------------------------------------------------------------------
# 1. Especificacoes (p. 2)
# ---------------------------------------------------------------------------------------------
E = 'especificacao'
Vimin = put(E, 'Vin_min', 176.0, 'V eficaz', 'especificacao', 'p. 2')
Vinom = put(E, 'Vin_nom', 220.0, 'V eficaz', 'especificacao', 'p. 2')
Vimax = put(E, 'Vin_max', 264.0, 'V eficaz', 'especificacao', 'p. 2')
Voef = put(E, 'Vo', 220.0, 'V eficaz', 'especificacao', 'p. 2')
fr = put(E, 'fr', 60.0, 'Hz', 'especificacao', 'p. 2')
So = put(E, 'So', 2000.0, 'VA', 'especificacao', 'p. 2')
Po = put(E, 'Po', 1400.0, 'W', 'especificacao', 'p. 2')
put(E, 'FC', 3.0, '-', 'especificacao', 'p. 2 (fator de crista da carga nao linear)')
Ioef = put(E, 'Io_res', Po / Voef, 'A eficaz', 'analitico', 'p. 3, Ioef = Po/Voef')
put(E, 'Io_aparente', So / Voef, 'A eficaz', 'analitico', 'So/Voef (base aparente da carga nao linear)')
Ro = put(E, 'Ro', Voef ** 2 / Po, 'Ohm', 'analitico', 'p. 8, Ro = Voef^2/Po (a frase "700 W" da p. 8 conflita)')

# ---------------------------------------------------------------------------------------------
# 2. Transformador (Fig. 1 e Fig. A.1)
# ---------------------------------------------------------------------------------------------
T = 'transformador'
Vsec1 = {176: 143.33, 220: 179.17, 264: 215.00}
Vsec2 = {176: 100.0, 220: 125.0, 264: 150.0}
for vin in (176, 220, 264):
    put(T, f'Vsec_direto_fig1_{vin}', Vsec1[vin], 'V eficaz', 'especificacao', 'Fig. 1')
    put(T, f'Vsec_ret_fig1_{vin}', Vsec2[vin], 'V eficaz', 'especificacao', 'Fig. 1 e p. 3')
    put(T, f'Vinv_ideal_fig1_{vin}', Voef - Vsec1[vin], 'V eficaz', 'analitico', 'Voef - Vsec_direto (Fig. 1)')
put(T, 'relacao_direto_fig1', 143.33 / 176, '-', 'analitico', 'Fig. 1: 143,33/176')
put(T, 'relacao_ret_fig1', 100 / 176, '-', 'analitico', 'Fig. 1: 100/176')
put(T, 'L3_fig1', 1.0, 'H', 'especificacao', 'Fig. 1 (indutores acoplados)')
put(T, 'L5_fig1', 0.66324, 'H', 'especificacao', 'Fig. 1; sqrt(L5/L3) = 0,8144')
put(T, 'L4_fig1', 0.3228, 'H', 'especificacao', 'Fig. 1; sqrt(L4/L3) = 0,5682')
Np = put(T, 'Np', 100.0, 'espiras', 'psim', 'Fig. A.1, T_31')
Ns = put(T, 'Ns_direto', 81.0, 'espiras', 'psim', 'Fig. A.1, T_31 (secundario em serie com a carga)')
Nt = put(T, 'Nt_ret', 57.0, 'espiras', 'psim', 'Fig. A.1, T_31 (secundario do retificador BD11)')
put(T, 'R_enrol', 0.001, 'Ohm', 'psim', 'Fig. A.1, T_31 (Rp = Rs = Rt)')
put(T, 'L_disp', 0.0001, 'H', 'psim', 'Fig. A.1, T_31 (Lp = Ls = Lt, dispersao de cada enrolamento)')
Lm = put(T, 'Lm', 6.0, 'H', 'psim', 'Fig. A.1, T_31 (magnetizacao referida ao primario)')
for vin in (176, 220, 264):
    put(T, f'Vsec_direto_A1_{vin}', vin * Ns / Np, 'V eficaz', 'analitico', 'Vin*81/100, a vazio')
    put(T, f'Vsec_ret_A1_{vin}', vin * Nt / Np, 'V eficaz', 'analitico', 'Vin*57/100, a vazio')
    put(T, f'Vinv_ideal_A1_{vin}', Voef - vin * Ns / Np, 'V eficaz', 'analitico', '220 - Vin*81/100')

# ---------------------------------------------------------------------------------------------
# 3. Retificador e barramento (pp. 3-6), com Vimin = 100 V no secundario
# ---------------------------------------------------------------------------------------------
R = 'retificador'
Vs_min = 100.0
Vsec1_min = 143.33
Vo_inv = put(R, 'Vo_inv', Voef - Vsec1_min, 'V eficaz', 'analitico', 'p. 3')
Po_inv = put(R, 'Po_inv', Vo_inv * Ioef, 'W', 'analitico', 'p. 3 (487,9 W)')
eta = put(R, 'eta', 0.9, '-', 'especificacao', 'p. 3')
Pret = put(R, 'Pret', Po_inv / eta, 'W', 'analitico', 'p. 3 (542,11 W)')
put(R, 'dV_10pct', 0.1 * sqrt(2) * Vs_min, 'V', 'analitico', 'p. 3 (10 %, especificado)')
dV = put(R, 'dV_12pct', 0.12 * sqrt(2) * Vs_min, 'V', 'analitico', 'p. 5 (12 %, usado no dimensionamento)')
VCmax = put(R, 'VC_max', sqrt(2) * Vs_min, 'V', 'analitico', 'p. 5')
VCmin = put(R, 'VC_min', VCmax - dV, 'V', 'analitico', 'p. 5')
thc = put(R, 'theta_c', pi / 2 - math.asin(VCmin / VCmax), 'rad', 'analitico', 'p. 5')
Cbus = put(R, 'C_bus_calc', Pret * (pi - thc) / (pi * fr * (VCmax ** 2 - VCmin ** 2)), 'F', 'analitico', 'p. 5 (1,687 mF)')
put(R, 't_cond', thc / (2 * pi * fr), 's', 'analitico', 'p. 5')
VCmed = put(R, 'VC_med', (VCmax + VCmin) / 2, 'V', 'analitico', 'p. 5')
Ioeq = put(R, 'Io_eq', Pret / VCmed, 'A', 'analitico', 'p. 5')
put(R, 'Ro_eq', VCmed ** 2 / Pret, 'Ohm', 'analitico', 'p. 5')
Ichg = put(R, 'I_chg', Ioeq * pi / thc, 'A', 'analitico', 'p. 6 (pulso retangular)')
IC = sqrt((thc * (Ichg - Ioeq) ** 2 + (pi - thc) * Ioeq ** 2) / pi)
put(R, 'IC_ef', IC, 'A', 'analitico', 'p. 6 (pulso retangular)')
put(R, 'ID_med', thc * Ichg / (2 * pi), 'A', 'analitico', 'p. 6 (pulso retangular)')
put(R, 'ID_ef', Ichg * sqrt(thc / (2 * pi)), 'A', 'analitico', 'p. 6 (pulso retangular)')
put(R, 'ID_pk', 2 * Ichg, 'A', 'analitico', 'p. 6 (estimativa 2*Ichg)')
put(R, 'VD_rev_pk', sqrt(2) * 150, 'V', 'analitico', 'p. 6')
put(R, 'Vbus_min', sqrt(2) * Vs_min - dV, 'V', 'analitico', 'p. 6')
put(R, 'Vbus_max', sqrt(2) * 150, 'V', 'analitico', 'p. 6')
put(R, 'C4', 1880e-6, 'F', 'psim', 'Fig. A.1 (capacitor do barramento)')
put(R, 'R2_esr', 0.075, 'Ohm', 'psim', 'Fig. A.1 (R2 em serie com C4)')

# ---------------------------------------------------------------------------------------------
# 4. Inversor e filtro LC (pp. 7-8)
# ---------------------------------------------------------------------------------------------
I = 'inversor'
Vdc_max = put(I, 'Vdc_max', 213.0, 'V', 'especificacao', 'p. 7')
put(I, 'Vdc_min', 128.0, 'V', 'especificacao', 'p. 7')
put(I, 'Voinv_max', 76.67, 'V eficaz', 'especificacao', 'p. 7')
Voinv_min = put(I, 'Voinv_min', 5.0, 'V eficaz', 'especificacao', 'p. 7')
put(I, 'Ioinv', 6.364, 'A eficaz', 'especificacao', 'p. 7')
Ioinvpk = put(I, 'Ioinv_pk', sqrt(2) * 6.364, 'A', 'analitico', 'p. 7')
dIL = put(I, 'dIL', 0.3 * Ioinvpk, 'A', 'analitico', 'p. 7 (2,7 A)')
fs = put(I, 'fs', 20000.0, 'Hz', 'especificacao', 'p. 7 (PWM unipolar)')
put(I, 'Mmax', 0.80, '-', 'hipotese', 'p. 7 (hipotese do calculo de L)')
Mmin = put(I, 'Mmin', 0.22, '-', 'hipotese', 'p. 7 (hipotese do calculo de L)')
L1c = put(I, 'L_calc', (Vdc_max - Voinv_min * sqrt(2)) * 0.5 * (1 + Mmin) / (2 * fs * dIL), 'H', 'analitico', 'p. 7 (1,163 mH)')
C3c = put(I, 'C_calc', 20 ** 2 / ((2 * pi * fs) ** 2 * L1c), 'F', 'analitico',
          'p. 8, fo = fs/20 = 1 kHz (a linha intermediaria com fs/40 daria 87 uF)')
Lf = put(I, 'L2', 1.163e-3, 'H', 'psim', 'Fig. A.1 (L2, filtro do inversor)')
Cf = put(I, 'C1f', 20e-6, 'F', 'psim', 'Fig. A.1 (C1, filtro do inversor; p. 8 adota 20 uF)')
put(I, 'R5f', 0.005, 'Ohm', 'psim', 'Fig. A.1 (R5 em serie com C1)')
put(I, 'f0_LC', 1 / (2 * pi * sqrt(Lf * Cf)), 'Hz', 'analitico', 'L2 = 1,163 mH e C1 = 20 uF')
for vin in (176, 220, 264):
    vcomp = Voef - vin * Ns / Np
    vbus = sqrt(2) * vin * Nt / Np
    put(I, f'M_necessario_{vin}', sqrt(2) * vcomp / vbus, '-', 'analitico',
        'sqrt(2)*(220 - 0,81*Vin)/(sqrt(2)*0,57*Vin), a vazio, sem ondulacao nem quedas')

# ---------------------------------------------------------------------------------------------
# 5. Malha de tensao e compensador Tipo 3 (pp. 9-15)
# ---------------------------------------------------------------------------------------------
Cn = 'controle'
Vref = put(Cn, 'Vref_pk', 4.0, 'V', 'especificacao', 'p. 9')
Hv = put(Cn, 'Hv', Vref / (sqrt(2) * Voef), 'V/V', 'analitico', 'p. 9')
Vd = put(Cn, 'Vtri_pk', 5.0, 'V', 'especificacao', 'p. 9 (Fm = 1/5)')
R6, R7 = 1e6, 13.03e3
put(Cn, 'R6', R6, 'Ohm', 'psim', 'Fig. A.1')
put(Cn, 'R7', R7, 'Ohm', 'psim', 'Fig. A.1')
Hv_psim = put(Cn, 'Hv_psim', R7 / (R6 + R7), 'V/V', 'analitico', 'divisor R6-R7 da Fig. A.1 + seguidor OP_AMP1')
put(Cn, 'Vsat', 5.0, 'V', 'psim', 'Fig. A.1 (limites de OP_AMP1 e OP_AMP14)')
fcv = put(Cn, 'fcv', 2 * fs / 8, 'Hz', 'analitico', 'p. 11')


def Gp(s, Vdc=Vdc_max, L=Lf, C=Cf, R=Ro):
    return Vdc / (L * C * s ** 2 + (L / R) * s + 1)


def FTLAsc(s):
    return Gp(s) * (1 / Vd) * Hv


s0 = 2j * pi * fcv
Pfase = put(Cn, 'fase_planta_fcv', math.degrees(np.angle(FTLAsc(s0))), 'graus', 'analitico', 'p. 11 (-177,244)')
AvdB = put(Cn, 'ganho_planta_fcv_dB', 20 * math.log10(abs(FTLAsc(s0))), 'dB', 'analitico',
           'p. 11 (-32,072 dB; o texto cita -33,23 dB)')
MF = put(Cn, 'MF_desejada', 60.0, 'graus', 'especificacao', 'p. 11')
alfa = put(Cn, 'avanco', MF - Pfase - 90, 'graus', 'analitico', 'p. 11 (147,244)')
K = put(Cn, 'K', 50.0, '-', 'especificacao', 'p. 12 (lido na Fig. 6)')
put(Cn, 'avanco_K50', math.degrees(4 * math.atan(sqrt(K))) - 180, 'graus', 'analitico', 'alfa(K) = 4 atan(sqrt K) - 180')
put(Cn, 'fz', fcv / sqrt(K), 'Hz', 'analitico', 'p. 12 (707,1 Hz, dois zeros)')
put(Cn, 'fp', fcv * sqrt(K), 'Hz', 'analitico', 'p. 12 (35,36 kHz, dois polos)')
Gv = put(Cn, 'Gv_comp', 10 ** (-AvdB / 20), 'V/V', 'analitico', 'p. 12 (40,14)')
R1c = 1e4
calc = dict(R1=R1c, R2=sqrt(K) / (K - 1) * Gv * R1c, R3=R1c / (K - 1), C1=(K - 1) / (2 * pi * fcv * Gv * R1c),
            C2=1 / (2 * pi * fcv * Gv * R1c), C3=(K - 1) / sqrt(K) / (2 * pi * fcv * R1c))
psim = dict(R1=10e3, R2=56e3, R3=180.0, C1=3.9e-9, C2=100e-12, C3=22e-9)
nomes_psim = dict(R1='RIZ', R2='RF', R3='RIP', C1='CFV2', C2='C7', C3='CI')
for k in calc:
    put(Cn, f'{k}_calc', calc[k], 'Ohm' if k[0] == 'R' else 'F', 'analitico', 'p. 13 (Fig. 7)')
    put(Cn, f'{k}_psim', psim[k], 'Ohm' if k[0] == 'R' else 'F', 'psim', f'Fig. A.1 ({nomes_psim[k]})')


def Cv(s, R1, R2, R3, C1, C2, C3):
    return ((R1 + R3) * (s + 1 / (R2 * C1)) * (s + 1 / ((R1 + R3) * C3))
            / (R1 * R3 * C2 * s * (s + 1 / (R3 * C3)) * (s + (C1 + C2) / (R2 * C1 * C2))))


f = np.logspace(0, 5.5, 40000)
s = 2j * pi * f


def margens(L):
    mag = np.abs(L)
    fase = np.degrees(np.unwrap(np.angle(L)))
    k = np.where(np.diff(np.sign(20 * np.log10(mag))) != 0)[0]
    cruz = []
    for i in k:
        a, b = 20 * math.log10(mag[i]), 20 * math.log10(mag[i + 1])
        fx = f[i] * (f[i + 1] / f[i]) ** (a / (a - b))
        ph = np.interp(np.log10(fx), np.log10(f), fase)
        cruz.append((fx, ph))
    j = np.where(np.diff(np.sign(fase + 180)) != 0)[0]
    mg = [(f[i], -20 * math.log10(mag[i])) for i in j]
    return cruz, mg, fase


res_bode = {}
for nome, cc in (('calc', calc), ('psim', psim)):
    Lc = FTLAsc(s) * Cv(s, **cc)
    cruz, mg, fase = margens(Lc)
    fc_, ph_ = cruz[-1]
    res_bode[nome] = dict(fc=fc_, MF=180 + ph_, MG=mg)
    put(Cn, f'fc_{nome}', fc_, 'Hz', 'analitico', f'cruzamento da FTLAccv com o conjunto {nome}')
    put(Cn, f'MF_{nome}', 180 + ph_, 'graus', 'analitico', f'margem de fase com o conjunto {nome}')
    put(Cn, f'MF_em_fcv_{nome}', 180 + math.degrees(np.angle(FTLAsc(s0) * Cv(s0, **cc))), 'graus', 'analitico',
        'p. 15: 180 + arg FTLAccv(fcv) (60,558 graus no PDF)')
    put(Cn, f'ganho_malha_60Hz_{nome}_dB', 20 * math.log10(abs(FTLAsc(2j * pi * 60) * Cv(2j * pi * 60, **cc))), 'dB',
        'analitico', 'ganho de malha em 60 Hz')
    put(Cn, f'MG_{nome}', 'infinita' if not mg else min(m[1] for m in mg), 'dB', 'analitico',
        'fase nao cruza -180 graus na planta analitica de 2a ordem' if not mg else 'cruzamento de -180 graus')
    if mg:
        put(Cn, f'f_MG_{nome}', min(mg, key=lambda m: m[1])[0], 'Hz', 'analitico', 'frequencia em que a fase cruza -180 graus')

# ---------------------------------------------------------------------------------------------
# 6. Carga nao linear (Anexo 02, p. 18, e Fig. A.1)
# ---------------------------------------------------------------------------------------------
N = 'carga_nao_linear'
Vc = put(N, 'Vc', 1.22 * Voef, 'V', 'analitico', 'Anexo 02, eq. (1)')
put(N, 'Rs_eq', 0.04 * Voef ** 2 / So, 'Ohm', 'analitico', 'Anexo 02, eq. (2)')
R1n = put(N, 'Rcc_eq', Vc ** 2 / (0.66 * So), 'Ohm', 'analitico', 'Anexo 02, eq. (3)')
put(N, 'Ccc_eq', 7.5 / (fr * R1n), 'F', 'analitico', 'Anexo 02, eq. (4)')
put(N, 'Rs', 1.065, 'Ohm', 'psim', 'Fig. A.1 (R14) e Fig. A.3')
put(N, 'Rcc', 65.0, 'Ohm', 'psim', 'Fig. A.1 (R10) e Fig. A.3')
put(N, 'Ccc', 2200e-6, 'F', 'psim', 'Fig. A.1 (C3) e Fig. A.3')
put(N, 'Resr', 0.1, 'Ohm', 'psim', 'Fig. A.1 (R12 em serie com C3)')
put(N, 'Vfonte_figA3_pk', 311.0, 'V', 'psim', 'Fig. A.3 (fonte de 311 V e 50 Hz; aqui 60 Hz)')

# ---------------------------------------------------------------------------------------------
# 7. Hipoteses do modelo PLECS
# ---------------------------------------------------------------------------------------------
H = 'simulacao'
put(H, 'Ron_mos', 1e-3, 'Ohm', 'hipotese', 'MOSFET com diodo antiparalelo ideal; Ron adotado (PSIM ideal)')
put(H, 'Ron_diodo', 1e-3, 'Ohm', 'hipotese', 'diodos de BD11 e da carga: Vf = 0 e Ron adotado (PSIM ideal)')
put(H, 'Vf_diodo', 0.0, 'V', 'hipotese', 'idem')
put(H, 'tempo_morto', 0.0, 's', 'hipotese', 'sem tempo morto, como na Fig. A.1')
put(H, 'f_filtro', 500e3, 'Hz', 'hipotese', 'polo do amostrador do C-Script (evita laco algebrico); acima de fp')
put(H, 'TimeSpan', 0.5, 's', 'hipotese', 'duracao de cada ensaio')
put(H, 'janela', [0.4, 0.5], 's', 'hipotese', 'seis ciclos de 60 Hz em regime')
put(H, 'solver', dict(Solver='radau', MaxStep=2e-6, RelTol=1e-5, AbsTol=1e-7), '-', 'hipotese',
    'solver de passo variavel; MaxStep = fs/25')

obs = [
    'A p. 3 especifica ondulacao de 10 % e a p. 5 dimensiona com 12 % (16,97 Vpp); o C4 da Fig. A.1 (1880 uF) e maior que o calculado (1,687 mF).',
    'A p. 11 cita -33,23 dB e o calculo fornece -32,07 dB em 5 kHz; o projeto da planilha usa -32,07 dB.',
    'Na p. 8 a linha intermediaria fo = fs/40 diverge da expressao final (fo = fs/20 = 1 kHz), que fornece 21,78 uF.',
    'A frase da p. 8 sobre 700 W conflita com Ro = 220^2/1400 = 34,57 Ohm.',
    'A sequencia da p. 16 termina em 1000 W; adota-se 1400 W (100 %).',
    'Fig. 1 usa relacoes 0,8144 e 0,5682; T_31 da Fig. A.1 usa 81 e 57 espiras para 100 no primario.',
    'A p. 15 indica margem de ganho infinita; com os dois polos em 35 kHz a fase da FTLAccv cruza -180 graus perto de 34 kHz e a margem de ganho e de cerca de 23 dB.',
    'Anexo 02 fornece 0,968 Ohm, 54,575 Ohm e 2,29 mF; a Fig. A.1 usa 1,065 Ohm, 65 Ohm e 2200 uF com ESR de 0,1 Ohm.',
]
P['observacoes'] = obs
(OUT / 'parametros.json').write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding='utf-8')

# ---------------------------------------------------------------------------------------------
# 8. Bodes analiticos (Figs. 5, 8 e 9)
# ---------------------------------------------------------------------------------------------
if __name__ == '__main__':
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 12, 'axes.grid': True, 'grid.alpha': 0.35})
    curvas = [('FTLAscv (sem compensador)', FTLAsc(s), '#1f4e9c', '-'),
              ('Cv calculado', Cv(s, **calc), '#d35400', '--'), ('Cv da Fig. A.1', Cv(s, **psim), '#d35400', '-'),
              ('FTLAccv calculado', FTLAsc(s) * Cv(s, **calc), '#1e8449', '--'),
              ('FTLAccv da Fig. A.1', FTLAsc(s) * Cv(s, **psim), '#1e8449', '-')]
    fig, ax = plt.subplots(2, 1, figsize=(8, 6.4), sharex=True)
    for nome, H_, cor, ls in curvas:
        ax[0].semilogx(f, 20 * np.log10(np.abs(H_)), color=cor, ls=ls, label=nome)
        ax[1].semilogx(f, np.degrees(np.unwrap(np.angle(H_))), color=cor, ls=ls)
    ax[0].axvline(fcv, color='k', lw=0.8, ls=':')
    ax[1].axvline(fcv, color='k', lw=0.8, ls=':')
    ax[0].set_ylabel('Ganho (dB)')
    ax[1].set_ylabel('Fase (graus)')
    ax[1].set_xlabel('Frequencia (Hz)')
    ax[0].set_ylim(-60, 90)
    ax[1].set_ylim(-200, 100)
    ax[0].legend(fontsize=9, loc='lower left')
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(OUT / f'bode_malha_tensao.{ext}', dpi=200)
    for k in ('fase_planta_fcv', 'ganho_planta_fcv_dB', 'avanco', 'avanco_K50', 'Gv_comp', 'fc_calc', 'MF_calc',
              'MF_em_fcv_calc', 'fc_psim', 'MF_psim', 'MF_em_fcv_psim', 'MG_calc', 'MG_psim',
              'ganho_malha_60Hz_calc_dB', 'ganho_malha_60Hz_psim_dB'):
        print(f'{k:28s} {P["controle"][k]["v"]}')
    for k in calc:
        print(f'{k}: calc {calc[k]:.5g}  psim {psim[k]:.5g}')
    for sec, ks in (('retificador', ('dV_12pct', 'VC_min', 'theta_c', 'C_bus_calc', 't_cond', 'I_chg', 'IC_ef', 'ID_med', 'ID_ef', 'ID_pk')),
                    ('inversor', ('L_calc', 'C_calc', 'f0_LC', 'M_necessario_176', 'M_necessario_220', 'M_necessario_264')),
                    ('carga_nao_linear', ('Vc', 'Rs_eq', 'Rcc_eq', 'Ccc_eq')), ('controle', ('Hv', 'Hv_psim'))):
        for k in ks:
            print(f'{sec}.{k:22s} {P[sec][k]["v"]:.6g}')
