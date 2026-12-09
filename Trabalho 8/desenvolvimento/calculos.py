"""Calculos do Trabalho 8 (Boost PFC de 7 kW, controle por corrente media).

Recalcula os valores da planilha do professor (secoes 5 e 6), confere os numeros impressos,
avalia as malhas com os componentes do circuito PSIM (Fig. 14) e grava
desenvolvimento/calculos/parametros.json (fonte numerica unica dos modelos e do artigo)
e os Bodes analiticos em PNG e PDF. Uso: python desenvolvimento/calculos.py
"""
from pathlib import Path
import json, math
import numpy as np

OUT = Path(__file__).resolve().parent / 'calculos'
OUT.mkdir(exist_ok=True)
pi = math.pi
sq2 = math.sqrt(2)
db = lambda h: 20 * np.log10(np.abs(h))

# --- especificacoes (secao 4) e parametros assumidos (5.1) -------------------------------
Po, Vo, Viefnom, Viefmin, Viefmax, fr = 7000.0, 400.0, 220.0, 176.0, 264.0, 60.0
fs, eta = 20e3, 0.95
Pin = Po / eta
VRMS = (176.0, 220.0, 264.0)

# --- grandezas gerais (5.2) -------------------------------------------------------------
dILbmax = 0.15 * Pin * sq2 / Viefmin           # 15 % do pico da corrente em 176 V
beta = Vo / (Viefmax * sq2)
ILbef = {v: Pin / v for v in VRMS}              # a planilha usa Pin = Po/eta nas correntes
ILbpk = {v: sq2 * Pin / v for v in VRMS}

# --- indutor (5.3) ----------------------------------------------------------------------
Dmin = 1 - sq2 * Viefmax / Vo
Dmax = 1 - sq2 * Viefmin / Vo
Lb = sq2 * Viefmin * Dmax / (fs * dILbmax)
dIL_vo2 = Vo / (4 * fs * Lb)                     # maxima ondulacao no ciclo de rede (vin = Vo/2)
dIL_pico = {v: sq2 * v * (1 - sq2 * v / Vo) / (fs * Lb) for v in VRMS}

# --- capacitor (5.4) --------------------------------------------------------------------
dt_hold, Vodesc = 8.3333e-3, 360.0
Co_calc = 2 * Po * dt_hold / (Vo ** 2 - Vodesc ** 2)
Co, Rse = 3760e-6, 25e-3
thold_adot = Co * (Vo ** 2 - Vodesc ** 2) / (2 * Po)
iCobef_pdf = ILbef[Viefmin] / (2 * beta)       # expressao impressa (19,54 A)
Io = Po / Vo
# deducao: id = iL*(1-d) com d de regime; Id_ef^2 = 16 Pin^2/(3 pi Vpk Vo); IC_ef^2 = Id_ef^2 - Io^2
iC_ef = {v: math.sqrt(16 * Po ** 2 / (3 * pi * sq2 * v * Vo) - Io ** 2) for v in VRMS}
iC_120 = Io / sq2
dVo120_pp = Po / (2 * pi * fr * Co * Vo)

# --- carga (5.5) ------------------------------------------------------------------------
Ro = Vo ** 2 / Po
R_psim = 45.7                                    # R9 e R10 da Fig. 14

# --- sensor de corrente (6.1) -----------------------------------------------------------
Khall, Vref = 0.02, 2.5
ILb1pk = sq2 * Pin / Viefmin
ILb1pkmax = ILb1pk + dILbmax / 2
Vout_sensor = Khall * ILb1pkmax
Kdif = Vref / Vout_sensor
Hi = Khall * Kdif
Hi_psim, Hv_psim = 0.039, 0.00625                # ISEN2 e VSEN2 da Fig. 14
Hv = Vref / Vo
R2div = 1e6
R3div = Vref * R2div / (Vo - Vref)


def tipo2(R1, R2, C1, C2):
    return lambda s: (1 + s * C1 * R2) / (R1 * s * (C1 + C2 + s * R2 * C1 * C2))


def projeto_k(L, fc, MF):
    """Passos 3 a 9 do metodo do fator K para um laco L(s) sem compensador."""
    h = L(2j * pi * fc)
    P = math.degrees(math.atan2(h.imag, h.real))
    A_dB = 20 * math.log10(abs(h))
    alfa = MF - P - 90
    K_exato = math.tan(math.radians((alfa + 90) / 2))
    return P, A_dB, alfa, K_exato


def comp_k(fc, A_dB, K, R1=10e3):
    G = 10 ** (-A_dB / 20)
    C2 = 1 / (2 * pi * fc * G * K * R1)
    C1 = C2 * (K ** 2 - 1)
    R2 = K / (2 * pi * fc * C1)
    return dict(R1=R1, R2=R2, C1=C1, C2=C2), G


def cruzamento(L, fmin, fmax):
    """Frequencia de cruzamento (primeiro |L| = 1 de baixo para cima) e margem de fase."""
    f = np.logspace(math.log10(fmin), math.log10(fmax), 200001)
    h = L(2j * pi * f)
    k = int(np.argmax(np.abs(h) < 1))
    fc = float(np.interp(0, -db(h[k - 1:k + 1]), f[k - 1:k + 1]))
    hc = L(2j * pi * fc)
    ph = math.degrees(math.atan2(hc.imag, hc.real))
    ph = ph - 360 if ph > 0 else ph
    return fc, 180 + ph


# --- malha de corrente (6.2) ------------------------------------------------------------
Vs_calc, Vs_psim = 5.2, 5.0                      # dente de serra do UC3854B e VTRI3 do PSIM
wz, Qz = pi * fs, -2 / pi
He = lambda s: 1 + s / (wz * Qz) + (s / wz) ** 2
Gi = lambda s: Vo / (s * Lb)
FTLAsci = lambda s, Vs=Vs_calc, H=Hi, he=True: Gi(s) / Vs * H * (He(s) if he else 1)
fci, MFi, Ki = fs / 6, 30.0, 3.8
Pi_f, Ai_dB, alfa_i, Ki_exato = projeto_k(FTLAsci, fci, MFi)
ci_calc, Gci = comp_k(fci, Ai_dB, Ki)
ci_psim = dict(R1=10e3, R2=33e3, C1=5.6e-9, C2=390e-12)
Cic, Cip = tipo2(**ci_calc), tipo2(**ci_psim)
ver_i = {}
for nome, C_, Vs, H in (('planilha', Cic, Vs_calc, Hi), ('projeto_Vs5', Cic, Vs_psim, Hi_psim), ('psim', Cip, Vs_psim, Hi_psim)):
    for he in (True, False):
        fc, mf = cruzamento(lambda s: FTLAsci(s, Vs, H, he) * C_(s), 10, 1e6)
        ver_i[nome + ('_com_He' if he else '_sem_He')] = dict(fc_Hz=fc, MF_graus=mf)
fz_ci_psim = 1 / (2 * pi * ci_psim['R2'] * ci_psim['C1'])
fp_ci_psim = (ci_psim['C1'] + ci_psim['C2']) / (2 * pi * ci_psim['R2'] * ci_psim['C1'] * ci_psim['C2'])

# --- malha de tensao (6.3) --------------------------------------------------------------
Dboost, Vamost = 0.5, 1.0


def Z(s, R=Ro):
    return (1 - Dboost) * (R * Rse / (R + Rse)) * (s + 1 / (Rse * Co)) / (s + 1 / (Co * (R + Rse)))


FTLAscv = lambda s, H=Hi, hv=Hv: (1 / H) * Z(s) * hv * Vamost
fcv, MFv, Kv = 20.0, 60.0, 3.1
Pv_f, Av_dB, alfa_v, Kv_exato = projeto_k(FTLAscv, fcv, MFv)
cv_calc, Gcv = comp_k(fcv, Av_dB, Kv)
cv_psim = dict(R1=10e3, R2=56e3, C1=390e-9, C2=47e-9)
Cvc, Cvp = tipo2(**cv_calc), tipo2(**cv_psim)


def planta_v_efetiva(s, Vrms, R, H):
    """Laco de tensao do circuito da Fig. 14: amostra de rede de 1 V fixa, Ipk = vcv/Hi, potencia
    Pin = Vpk*vcv/(2*Hi) entregue ao barramento. Linearizando Co dv/dt = Pin/v - v/R em torno de Vo:
    v/vcv = Vpk/(2 Vo Hi) * (R/2)(1 + s Rse Co)/(1 + s Co (R/2 + Rse))."""
    Vpk = sq2 * Vrms
    return Vpk / (2 * Vo * H) * (R / 2) * (1 + s * Rse * Co) / (1 + s * Co * (R / 2 + Rse))


ver_v = {'planilha': dict(zip(('fc_Hz', 'MF_graus'), cruzamento(lambda s: FTLAscv(s) * Cvc(s), 0.1, 1e4)))}
for Vr in VRMS:
    for carga, R in (('100', Ro), ('50', 2 * Ro)):
        for nome, C_, H, hv in (('psim', Cvp, Hi_psim, Hv_psim), ('projeto', Cvc, Hi, Hv)):
            fc, mf = cruzamento(lambda s: planta_v_efetiva(s, Vr, R, H) * hv * Vamost * C_(s), 0.1, 1e4)
            ver_v[f'{nome}_{Vr:.0f}V_{carga}'] = dict(fc_Hz=fc, MF_graus=mf)
# ondulacao de 120 Hz levada a referencia (terceira harmonica estimada = m/2)
th3 = {}
for Vr in VRMS:
    vcv_reg = Hi_psim * sq2 * Po / Vr            # Ipk*Hi para 7 kW sem perdas
    m = abs(Cvp(2j * pi * 2 * fr)) * Hv_psim * (dVo120_pp / 2) / vcv_reg
    th3[f'{Vr:.0f}'] = dict(vcv_regime_V=vcv_reg, modulacao_120Hz=m, h3_estimada_pct=50 * m)

# --- constantes da simulacao ------------------------------------------------------------
SIMUL = dict(Vsat=15.0, f_filtro=500e3, Ron_MOS3=15e-3, Vf_D10=0.7, Vtri=Vs_psim, f_degrau=2.0, duty_degrau=0.5,
             Vbus0=Vo, solver=dict(Solver='radau', MaxStep=2.5e-6, RelTol=1e-6, AbsTol=-1))   # AbsTol automatica: com 1e-8 o PLECS recusa o salto de ~1e-8 A em Lb quando a ponte bloqueia no cruzamento por zero

P = dict(
    observacoes=[
        'Valores-base da planilha do professor (secoes 4 a 6) e do circuito PSIM da Fig. 14, recalculados aqui.',
        'Modulador: a planilha usa Vs = 5,2 V (UC3854B); a portadora VTRI3 do PSIM tem 5 V de pico a pico (0 a 5 V). A simulacao usa 5 V, o que sobe o ganho da malha de corrente em %.2f dB.' % (20 * math.log10(5.2 / 5)),
        'Compensadores do PSIM diferentes dos calculados: corrente 10k/33k/5,6n/390p contra 10k/%.2fk/%.3fn/%.1fp; tensao 10k/56k/390n/47n contra 10k/%.2fk/%.1fn/%.1fn.' % (
            ci_calc['R2'] / 1e3, ci_calc['C1'] * 1e9, ci_calc['C2'] * 1e12, cv_calc['R2'] / 1e3, cv_calc['C1'] * 1e9, cv_calc['C2'] * 1e9),
        'Malha de corrente com os valores do PSIM (Vs = 5 V, Hi = 0,039, com He): cruzamento em %.0f Hz e margem de %.1f graus, contra %.0f Hz e %.1f graus na planilha.' % (
            ver_i['psim_com_He']['fc_Hz'], ver_i['psim_com_He']['MF_graus'], ver_i['planilha_com_He']['fc_Hz'], ver_i['planilha_com_He']['MF_graus']),
        'Amostra de rede de amplitude fixa (Vsample = 1 V, ABS1), sem compensacao da tensao eficaz: o ganho real da malha de tensao e Vpk/(2 Vo Hi), e nao (1 - Dboost)/Hi com Dboost = 0,5; fica %.1f, %.1f e %.1f dB abaixo do previsto em 176, 220 e 264 V.' % tuple(
            20 * math.log10(sq2 * v / Vo) for v in VRMS),
        'Dboost = 0,5 fixo na planta de tensao; a planta linearizada com carga resistiva e potencia controlada tem polo em 2/(Ro Co), mas acima de poucos hertz as duas coincidem (|Z| ~ 1/(w Co)).',
        'Ondulacao do indutor: o projeto usa o pico de 176 V (%.3f A); a maior ondulacao no ciclo de rede ocorre em vin = Vo/2 = 200 V e vale Vo/(4 fs Lb) = %.2f A, presente nas tres tensoes.' % (dILbmax, dIL_vo2),
        'Corrente eficaz no capacitor: a expressao impressa ILbefmax/(2 beta) da %.2f A; a deducao com id = iL(1-d) da sqrt(16 Po^2/(3 pi Vpk Vo) - Io^2) = %.1f, %.1f e %.1f A em 176, 220 e 264 V (o valor de cerca de 31,7 A citado no readme nao foi reproduzido); a componente de 120 Hz isolada e Io/sqrt(2) = %.1f A. O PLECS decide.' % (
            iCobef_pdf, iC_ef[176.0], iC_ef[220.0], iC_ef[264.0], iC_120),
        'Co adotado (3760 uF) e %.1f%% menor que o calculado; tempo de manutencao ate 360 V de %.2f ms; ondulacao de 120 Hz prevista de %.1f Vpp em plena carga.' % (100 * (1 - Co / Co_calc), thold_adot * 1e3, dVo120_pp),
        'As Figs. 15 a 17 do PDF mostram Io de cerca de 12,4 A e 6,2 A, isto e, cerca de 5 kW e 2,5 kW em 400 V, e a corrente IV1*3 com picos compativeis com 5 kW: as formas de onda parecem ser da versao anterior de 5 kW (o PDF ainda se chama Boost_PFC_5kW nos metadados). Com 7 kW e R9 = R10 = 45,7 ohm, Io vale cerca de 17,5 A e 8,75 A.',
        'VSQ3 (1 V, 2 Hz, razao 0,5) comanda MOS6: carga plena (R9 // R10 = 22,85 ohm) de 0 a 0,25 s e de 0,5 a 0,75 s, e 50%% (R9 = 45,7 ohm) de 0,25 a 0,5 s e de 0,75 a 1 s.',
        'MOS3 com Ron = 15 mOhm e D10 com Vf = 0,7 V como no PSIM; diodos da ponte ideais.',
        'Hi da planilha = Khall*Kdif = %.5f; o PSIM usa 0,039. Hv = 2,5/400 = 0,00625 nos dois.' % Hi,
        'Terceira harmonica estimada pela ondulacao de 120 Hz na saida do compensador de tensao do PSIM: %.1f, %.1f e %.1f %% em 176, 220 e 264 V (estimativa de primeira ordem; o PLECS decide).' % tuple(th3[f'{v:.0f}']['h3_estimada_pct'] for v in VRMS),
    ],
    especificacoes=dict(Po=Po, Vo=Vo, Viefnom=Viefnom, Viefmin=Viefmin, Viefmax=Viefmax, fr=fr, fs=fs, eta=eta, Pin=Pin),
    potencia=dict(beta=beta, ILbef={f'{v:.0f}': ILbef[v] for v in VRMS}, ILbpk={f'{v:.0f}': ILbpk[v] for v in VRMS},
                  dILbmax=dILbmax, Dmin=Dmin, Dmax=Dmax, Lb=Lb, dIL_vo2=dIL_vo2, dIL_pico={f'{v:.0f}': dIL_pico[v] for v in VRMS},
                  dt_hold=dt_hold, Vodesc=Vodesc, Co_calc=Co_calc, Co=Co, Rse=Rse, thold_adotado=thold_adot,
                  iCobef_pdf=iCobef_pdf, iC_ef_deducao={f'{v:.0f}': iC_ef[v] for v in VRMS}, iC_120Hz=iC_120,
                  dVo120_pp=dVo120_pp, Ro=Ro, R_carga_psim=R_psim, Io_100=Io, Io_50=Io / 2,
                  Iin_ef_sem_perdas={f'{v:.0f}': Po / v for v in VRMS}),
    sensor=dict(Khall=Khall, Vref=Vref, ILb1pk=ILb1pk, ILb1pkmax=ILb1pkmax, Vout_sensor=Vout_sensor, Kdif=Kdif,
                Hi=Hi, Hi_psim=Hi_psim, Hv=Hv, Hv_psim=Hv_psim, R2_divisor=R2div, R3_divisor=R3div),
    corrente=dict(Vs_calc=Vs_calc, Vs_psim=Vs_psim, wz=wz, Qz=Qz, fci=fci, P_graus=Pi_f, Ai_dB=Ai_dB, MF=MFi, alfa_graus=alfa_i,
                  K_exato=Ki_exato, K=Ki, Fz=fci / Ki, Fp=fci * Ki, G=Gci, comp_calc=ci_calc, comp_psim=ci_psim,
                  fz_psim=fz_ci_psim, fp_psim=fp_ci_psim, verificacao=ver_i),
    tensao=dict(Vref=Vref, Vamost=Vamost, Dboost=Dboost, fcv=fcv, P_graus=Pv_f, Av_dB=Av_dB, MF=MFv, alfa_graus=alfa_v,
                K_exato=Kv_exato, K=Kv, Fz=fcv / Kv, Fp=fcv * Kv, G=Gcv, comp_calc=cv_calc, comp_psim=cv_psim,
                fz_psim=1 / (2 * pi * cv_psim['R2'] * cv_psim['C1']),
                fp_psim=(cv_psim['C1'] + cv_psim['C2']) / (2 * pi * cv_psim['R2'] * cv_psim['C1'] * cv_psim['C2']),
                verificacao=ver_v, terceira_harmonica=th3),
    simulacao=SIMUL,
)
# conferencias pedidas (valores impressos na planilha)
for nome, v, ref, tol in (('dILbmax', dILbmax, 8.881, 1e-3), ('Lb', Lb, 529.3e-6, 1e-3), ('Co', Co_calc, 3.838e-3, 1e-3),
                          ('Ro', Ro, 22.857, 1e-4), ('Hi', Hi, 0.039, 1e-2), ('beta', beta, 1.071, 1e-3),
                          ('Dmin', Dmin, 0.067, 1e-2), ('Dmax', Dmax, 0.378, 2e-3), ('iCobef', iCobef_pdf, 19.538, 1e-3),
                          ('P_i', Pi_f, -120.5, 1e-3), ('Ai_dB', Ai_dB, -11.021, 1e-3), ('R2i', ci_calc['R2'], 38.21e3, 1e-3),
                          ('C1i', ci_calc['C1'], 4.748e-9, 1e-3), ('C2i', ci_calc['C2'], 353.3e-12, 1e-3),
                          ('MFi', ver_i['planilha_com_He']['MF_graus'], 30.0, 2e-3),
                          ('P_v', Pv_f, -84.04, 1e-3), ('Av_dB', Av_dB, -15.52, 1e-3), ('R2v', cv_calc['R2'], 66.64e3, 1e-3),
                          ('C1v', cv_calc['C1'], 370.2e-9, 1e-3), ('C2v', cv_calc['C2'], 43.0e-9, 2e-3),
                          ('MFv', ver_v['planilha']['MF_graus'], 60.2, 2e-3), ('R3', R3div, 6.289e3, 1e-3)):
    assert abs(v / ref - 1) < tol, (nome, v, ref)
assert abs(ver_i['planilha_com_He']['fc_Hz'] / fci - 1) < 1e-3 and abs(ver_v['planilha']['fc_Hz'] / fcv - 1) < 1e-3
(OUT / 'parametros.json').write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding='utf-8')

# --- Bodes ------------------------------------------------------------------------------
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 8, 'font.family': 'serif', 'axes.grid': True, 'grid.alpha': 0.4, 'lines.linewidth': 1.2})


def bode(nome, curvas, fmin, fmax, marca):
    ff = np.logspace(np.log10(fmin), np.log10(fmax), 3000)
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 3.4), sharex=True)
    for rot, H, cor, ls in curvas:
        h = H(2j * pi * ff)
        ax[0].semilogx(ff, db(h), color=cor, ls=ls, label=rot)
        ph = np.degrees(np.unwrap(np.angle(h)))
        ph -= 360 * np.ceil(np.interp(marca, ff, ph) / 360)    # fase no cruzamento entre -360 e 0 graus
        ax[1].semilogx(ff, ph, color=cor, ls=ls)
    ax[0].axhline(0, color='k', lw=0.8)
    ax[1].axhline(-180, color='k', lw=0.8)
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


bode('bode_malha_corrente', [
    ('Planta FTLAsci (Vs = 5,2 V)', lambda s: FTLAsci(s), 'tab:gray', '--'),
    ('Laço, projeto (Vs = 5,2 V)', lambda s: FTLAsci(s) * Cic(s), 'tab:blue', '-'),
    ('Laço, PSIM (Vs = 5 V)', lambda s: FTLAsci(s, Vs_psim, Hi_psim) * Cip(s), 'tab:orange', '-'),
], 10, 1e6, fci)
cores = {176.0: 'tab:red', 220.0: 'tab:orange', 264.0: 'tab:green'}
bode('bode_malha_tensao', [('Planta FTLAscv (planilha)', lambda s: FTLAscv(s), 'tab:gray', '--'),
                           ('Laço, projeto (planilha)', lambda s: FTLAscv(s) * Cvc(s), 'tab:blue', '-')] +
     [(f'Laço efetivo PSIM, {v:.0f} V', (lambda vv: lambda s: planta_v_efetiva(s, vv, Ro, Hi_psim) * Hv_psim * Cvp(s))(v),
       cores[v], ':') for v in VRMS], 0.1, 1e4, fcv)
print(json.dumps(dict(corrente=ver_i, tensao=ver_v, th3=th3, iC=iC_ef, dIL_vo2=dIL_vo2), indent=1))
