"""Analise dos ensaios do Trabalho 5 a partir dos CSVs exportados pelo PLECS (nada e simulado aqui).

Confere o hash e as colunas de cada CSV contra o registro <ensaio>_execucao.json e contra modelos.json,
calcula as metricas por integracao trapezoidal numa janela comum de ciclos inteiros de 60 Hz em regime
(janela 'regime' de ensaios.json, 0,4 a 0,5 s = 6 ciclos) e grava metricas.json, metricas.md e os
graficos (PNG e PDF) em resultados PLECS/graficos.

Criterio de regime: o valor eficaz de vout em cada um dos 6 ciclos da janela difere da media da janela
em menos de 0,1 % e a potencia de entrada por ciclo varia menos de 0,5 % (ou de 0,5 W, a vazio, quando
Pin e de centesimos de watt); o resultado do teste fica
gravado por ensaio (campo 'regime_ok').
Convencoes: erro(%) = 100*(Vo_ef - 220)/220; RV(%) = 100*(Vo_vazio - Vo_plena)/Vo_plena, com Vo_vazio
o ensaio a vazio (NL = no load no PDF) e Vo_plena o ensaio resistivo de 1400 W nominais.
Uso: python "resultados PLECS/analisar_resultados.py"   (numpy e matplotlib)
"""
from pathlib import Path
import csv, hashlib, json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
SIM = ROOT / 'simulação PLECS'
ENS = json.loads((SIM / 'ensaios.json').read_text(encoding='utf-8'))
MOD = json.loads((SIM / 'modelos.json').read_text(encoding='utf-8'))
PJ = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
GRAF = OUT / 'graficos'
GRAF.mkdir(exist_ok=True)
F0 = 60.0
T0 = 1 / F0
VO_NOM = PJ['especificacao']['Vo']['v']
VSAT = PJ['controle']['Vsat']['v']
TRAP = getattr(np, 'trapezoid', None) or np.trapz
plt.rcParams.update({'font.size': 12, 'axes.grid': True, 'grid.alpha': 0.35, 'lines.linewidth': 1.3,
                     'axes.titlesize': 12, 'legend.fontsize': 10})
COR = dict(vin='#1f4e9c', iin='#d35400', vout='#1e8449', iout='#c0392b', vsec='#7d3c98', vcomp='#d35400',
           vdc='#5d6d7e')
CORV = {176: '#c0392b', 220: '#1f4e9c', 264: '#1e8449'}
CARGA = dict(vazio='a vazio', res='carga resistiva plena', nl='carga não linear plena')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ler(nome):
    """Le o CSV de um ensaio depois de conferir registro, hash e colunas. Devolve dict coluna -> array."""
    e = ENS[nome]
    rec_p, csv_p = OUT / f'{nome}_execucao.json', OUT / f'{nome}.csv'
    if not rec_p.exists() or not csv_p.exists():
        return None, 'sem CSV ou registro'
    rec = json.loads(rec_p.read_text(encoding='utf-8'))
    if rec.get('status') != 'executado':
        return None, f"status {rec.get('status')}"
    if rec.get('sha256_csv') != sha(csv_p):
        return None, 'hash do CSV difere do registro'
    if rec.get('sha256_modelo') != sha(SIM / f"{e['modelo']}.plecs"):
        return None, 'modelo alterado depois da execucao'
    with open(csv_p, newline='', encoding='utf-8') as f:
        r = csv.reader(f)
        cab = next(r)
        d = np.array([[float(x) for x in linha] for linha in r])
    if cab != MOD['modelos'][e['modelo']]['colunas'] or cab != rec['colunas']:
        return None, 'colunas diferentes de modelos.json'
    if not np.all(np.isfinite(d)) or np.any(np.diff(d[:, 0]) <= 0):
        return None, 'valores nao finitos ou tempo nao crescente'
    return {c: d[:, i] for i, c in enumerate(cab)}, rec


def janela(c, a, b):
    m = (c['tempo_s'] >= a - 1e-12) & (c['tempo_s'] <= b + 1e-12)
    return {k: v[m] for k, v in c.items()}


def med(t, x):
    return TRAP(x, t) / (t[-1] - t[0])


def ef(t, x):
    return math.sqrt(max(med(t, x * x), 0.0))


def fourier(t, x, h=1):
    w = 2 * math.pi * F0 * h
    a = 2 * med(t, x * np.cos(w * t))
    b = 2 * med(t, x * np.sin(w * t))
    return math.hypot(a, b) / math.sqrt(2), math.degrees(math.atan2(a, b))   # eficaz, fase de seno


def thd(t, x, n=40):
    f1 = fourier(t, x, 1)[0]
    return 100 * math.sqrt(sum(fourier(t, x, h)[0] ** 2 for h in range(2, n + 1))) / f1 if f1 > 1e-9 else None


def metricas(nome, c):
    e = ENS[nome]
    a, b = e['janelas']['regime']
    w = janela(c, a, b)
    t = w['tempo_s']
    if e['modelo'] == 'carga_nao_linear_isolada':
        V, I = ef(t, w['vf_V']), ef(t, w['if_A'])
        P = med(t, w['vf_V'] * w['if_A'])
        return dict(V_ef=V, I_ef=I, P=P, S=V * I, FP=P / (V * I), I_pk=float(np.abs(w['if_A']).max()),
                    FC=float(np.abs(w['if_A']).max()) / I, Vdc_nl=med(t, w['vdc_nl_V']),
                    THD_i=thd(t, w['if_A']), janela=[a, b])
    m = dict(janela=[a, b])
    m['Vin_ef'], m['Iin_ef'] = ef(t, w['vin_V']), ef(t, w['iin_A'])
    m['Vo_ef'], m['Io_ef'] = ef(t, w['vout_V']), ef(t, w['iout_A'])
    m['Pin'], m['Po'] = med(t, w['vin_V'] * w['iin_A']), med(t, w['vout_V'] * w['iout_A'])
    m['Sin'], m['So'] = m['Vin_ef'] * m['Iin_ef'], m['Vo_ef'] * m['Io_ef']
    m['FP_in'] = m['Pin'] / m['Sin'] if m['Sin'] > 1e-6 else None
    vazio = m['Io_ef'] < 1e-3
    m['FP_out'] = None if vazio else m['Po'] / m['So']
    m['Io_pk'] = float(np.abs(w['iout_A']).max())
    m['FC_iout'] = None if vazio else m['Io_pk'] / m['Io_ef']
    m['Iin_pk'] = float(np.abs(w['iin_A']).max())
    m['FC_iin'] = m['Iin_pk'] / m['Iin_ef'] if m['Iin_ef'] > 1e-6 else None
    m['rendimento'] = None if vazio or m['Pin'] <= 0 else m['Po'] / m['Pin']
    m['erro_pct'] = 100 * (m['Vo_ef'] - VO_NOM) / VO_NOM
    m['THD_vout_pct'] = thd(t, w['vout_V'])
    m['THD_iout_pct'] = None if vazio else thd(t, w['iout_A'])
    m['Vsec_ef'], m['Vcomp_ef'] = ef(t, w['vsec_direto_V']), ef(t, w['vcomp_V'])
    m['Vsec_1'], fs_ = fourier(t, w['vsec_direto_V'])
    m['Vcomp_1'], fc_ = fourier(t, w['vcomp_V'])
    m['Vo_1'], fo_ = fourier(t, w['vout_V'])
    _, fi_ = fourier(t, w['vin_V'])
    m['fase_vcomp_vin'] = (fc_ - fi_ + 180) % 360 - 180
    m['fase_vsec_vin'] = (fs_ - fi_ + 180) % 360 - 180
    m['fase_vout_vin'] = (fo_ - fi_ + 180) % 360 - 180
    m['erro_soma_max_V'] = float(np.abs(w['vout_V'] - w['vsec_direto_V'] - w['vcomp_V']).max())
    m['Vdc_med'] = med(t, w['vdc_V'])
    m['Vdc_min'], m['Vdc_max'] = float(w['vdc_V'].min()), float(w['vdc_V'].max())
    m['Vdc_pp'] = m['Vdc_max'] - m['Vdc_min']
    m['IL_ef'] = ef(t, w['iL_A'])
    m['vc_pk'] = float(np.abs(w['vc_V']).max())
    m['vc_livre_pk'] = float(np.abs(w['vc_livre_V']).max())
    m['saturacao_pct'] = 100 * float(np.mean(np.abs(w['vc_livre_V']) > VSAT))
    m['M_pk'] = math.sqrt(2) * m['Vcomp_1'] / m['Vdc_med']
    m['Vdc_nl_med'] = med(t, w['vdc_nl_V']) if e['carga'] == 'nl' else None
    m['erro_vm_vref_ef'] = ef(t, w['vm_V'] - w['vref_V'])
    # amplitudes fundamentais (pico) do comando e do erro da malha, e desvio de vm em relacao a vref
    m['vc_1'] = math.sqrt(2) * fourier(t, w['vc_V'])[0]
    m['erro_v_1'], m['fase_erro_v'] = fourier(t, w['vref_V'] - w['vm_V'])
    m['erro_v_1'] *= math.sqrt(2)
    m['vm_sobre_vref_pct'] = 100 * (fourier(t, w['vm_V'])[0] / fourier(t, w['vref_V'])[0] - 1)
    # regime: ciclo a ciclo dentro da janela
    vo_c, pin_c = [], []
    k = 0
    while a + (k + 1) * T0 <= b + 1e-9:
        wc = janela(c, a + k * T0, a + (k + 1) * T0)
        vo_c.append(ef(wc['tempo_s'], wc['vout_V']))
        pin_c.append(med(wc['tempo_s'], wc['vin_V'] * wc['iin_A']))
        k += 1
    m['ciclos'] = k
    m['Vo_ciclos'] = vo_c
    dv = max(abs(v - m['Vo_ef']) for v in vo_c) / m['Vo_ef']
    dp_abs = max(pin_c) - min(pin_c)
    m['regime_ok'] = bool(dv < 1e-3 and dp_abs < max(5e-3 * abs(m['Pin']), 0.5))
    m['regime_dVo_pct'], m['regime_dPin_W'] = 100 * dv, dp_abs
    return m


def salvar(fig, nome):
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(GRAF / f'{nome}.{ext}', dpi=200)
    plt.close(fig)


def par_eixos(ax, t, v, i, cv, ci, lv, li, ylv, yli):
    ax.plot(t, v, color=cv, label=lv)
    ax.set_ylabel(ylv, color=cv)
    ax2 = ax.twinx()
    ax2.plot(t, i, color=ci, label=li, lw=1.1)
    ax2.set_ylabel(yli, color=ci)
    ax2.grid(False)
    lim_v = max(1.0, np.abs(v).max()) * 1.15
    lim_i = max(0.5, np.abs(i).max()) * 1.15
    ax.set_ylim(-lim_v, lim_v)
    ax2.set_ylim(-lim_i, lim_i)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc='upper right', fontsize=9, framealpha=0.85)
    return ax2


def fig_secao(dados, M):
    """Uma figura por tensao de entrada (5.1 a 5.3): colunas = vazio, resistiva, nao linear;
    linha 1 = vin e iin, linha 2 = vout e iout, nos dois ultimos ciclos."""
    for vin, sec in ((176, '5.1'), (220, '5.2'), (264, '5.3')):
        fig, axs = plt.subplots(2, 3, figsize=(15, 6.6), sharex=True)
        for j, carga in enumerate(('vazio', 'res', 'nl')):
            nome = f'sec5_{vin}_{carga}'
            if nome not in dados:
                continue
            c = janela(dados[nome], 0.5 - 2 * T0, 0.5)
            t = (c['tempo_s'] - c['tempo_s'][0]) * 1e3
            m = M[nome]
            par_eixos(axs[0, j], t, c['vin_V'], c['iin_A'], COR['vin'], COR['iin'], 'vin', 'iin', 'vin (V)', 'iin (A)')
            par_eixos(axs[1, j], t, c['vout_V'], c['iout_A'], COR['vout'], COR['iout'], 'vout', 'iout', 'vout (V)', 'iout (A)')
            tit = f"{CARGA[carga]}\nVin = {m['Vin_ef']:.1f} V, Iin = {m['Iin_ef']:.2f} A, Pin = {m['Pin']:.0f} W"
            axs[0, j].set_title(tit, fontsize=10.5)
            txt = f"Vo = {m['Vo_ef']:.2f} V, Io = {m['Io_ef']:.2f} A, Po = {m['Po']:.0f} W"
            if carga == 'nl':
                txt += f"\nIo,pk = {m['Io_pk']:.1f} A, FC = {m['FC_iout']:.2f}"
            axs[1, j].set_title(txt, fontsize=10.5)
            axs[1, j].set_xlabel('t - t0 (ms), t0 = 0,4667 s')
        fig.suptitle(f'Seção {sec}: entrada de {vin} V eficazes', fontsize=13)
        salvar(fig, f'secao{sec.replace(".", "")}_{vin}V')


def fig_individuais(dados, M):
    for nome in [n for n in ENS if ENS[n]['grupo'] == 'secao_5' and n in dados]:
        c = janela(dados[nome], 0.5 - 2 * T0, 0.5)
        t = (c['tempo_s'] - c['tempo_s'][0]) * 1e3
        e, m = ENS[nome], M[nome]
        fig, axs = plt.subplots(2, 1, figsize=(8.5, 6.2), sharex=True)
        par_eixos(axs[0], t, c['vin_V'], c['iin_A'], COR['vin'], COR['iin'], 'vin', 'iin', 'vin (V)', 'iin (A)')
        par_eixos(axs[1], t, c['vout_V'], c['iout_A'], COR['vout'], COR['iout'], 'vout', 'iout', 'vout (V)', 'iout (A)')
        axs[0].set_title(f"Entrada {e['vin']} V, {CARGA[e['carga']]}: Vin = {m['Vin_ef']:.1f} V, Iin = {m['Iin_ef']:.2f} A", fontsize=11)
        axs[1].set_title(f"Vo = {m['Vo_ef']:.2f} V, Io = {m['Io_ef']:.2f} A, Po = {m['Po']:.0f} W", fontsize=11)
        axs[1].set_xlabel('t - t0 (ms), t0 = 0,4667 s')
        salvar(fig, f'formas_{nome}')


def fig_soma(dados, M):
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for j, vin in enumerate((176, 220, 264)):
        nome = f'sec5_{vin}_res'
        if nome not in dados:
            continue
        c = janela(dados[nome], 0.5 - T0, 0.5)
        t = (c['tempo_s'] - c['tempo_s'][0]) * 1e3
        m = M[nome]
        axs[j].plot(t, c['vsec_direto_V'], color=COR['vsec'], label=f"vsec direto ({m['Vsec_ef']:.1f} V)")
        axs[j].plot(t, c['vcomp_V'], color=COR['vcomp'], label=f"vcomp ({m['Vcomp_ef']:.1f} V)")
        axs[j].plot(t, c['vout_V'], color=COR['vout'], label=f"vout ({m['Vo_ef']:.1f} V)")
        axs[j].set_title(f'Entrada {vin} V, carga resistiva plena')
        axs[j].set_xlabel('t - t0 (ms)')
        axs[j].legend(loc='lower left', fontsize=9)
    axs[0].set_ylabel('Tensão (V)')
    salvar(fig, 'soma_tensoes')


def fig_regulacao(M):
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
    for vin in (176, 220, 264):
        pts = sorted((M[n]['Po'], M[n]['Vo_ef']) for n in M if ENS[n].get('vin') == vin and ENS[n]['carga'] in ('res', 'vazio')
                     and ENS[n]['grupo'] in ('secao_5', 'regulacao'))
        if not pts:
            continue
        p, v = zip(*pts)
        axs[0].plot(p, v, 'o-', color=CORV[vin], label=f'Vin = {vin} V')
        axs[1].plot(p, [100 * (x - VO_NOM) / VO_NOM for x in v], 'o-', color=CORV[vin], label=f'Vin = {vin} V')
    axs[0].axhline(VO_NOM, color='k', ls='--', lw=0.9, label='220 V')
    axs[0].set_xlabel('Po medida (W)')
    axs[0].set_ylabel('Vo eficaz (V)')
    axs[0].set_title('Curvas de regulação Vo = f(Po), carga resistiva')
    lo = min(l.get_ydata().min() for l in axs[0].lines[:-1]) if len(axs[0].lines) > 1 else 219
    hi = max(l.get_ydata().max() for l in axs[0].lines[:-1]) if len(axs[0].lines) > 1 else 221
    axs[0].set_ylim(min(lo, 220) - 0.5, max(hi, 220) + 0.5)
    axs[1].axhline(0, color='k', ls='--', lw=0.9)
    axs[1].set_xlabel('Po medida (W)')
    axs[1].set_ylabel('erro = 100 (Vo - 220)/220 (%)')
    axs[1].set_title('Erro estático')
    for ax in axs:
        ax.legend()
        ax.set_xlim(-30, 1450)
    salvar(fig, 'regulacao')


def fig_pwm(dados, M):
    nome = 'sec5_220_res'
    if nome not in dados:
        return
    a = ENS[nome]['janelas']['detalhe_pwm'][0]
    tc = a + 0.25 * T0          # pico positivo de vin
    c = janela(dados[nome], tc - 0.25e-3, tc + 0.25e-3)
    t = (c['tempo_s'] - tc) * 1e6
    fig, axs = plt.subplots(3, 1, figsize=(9, 7.2), sharex=True)
    axs[0].plot(t, c['vab_V'], color=COR['vdc'], lw=0.9, label='vab')
    axs[0].plot(t, c['vcomp_V'], color=COR['vcomp'], label='vcomp')
    axs[0].set_ylabel('V')
    axs[0].legend(loc='upper right')
    axs[1].plot(t, c['iL_A'], color='#7d3c98', label='iL (L2)')
    axs[1].plot(t, c['iout_A'], color=COR['iout'], label='iout')
    axs[1].set_ylabel('A')
    axs[1].legend(loc='upper right')
    axs[2].plot(t, c['vc_V'], color=COR['vin'], label='vc')
    axs[2].plot(t, c['vref_V'], color='k', ls='--', label='vref')
    axs[2].plot(t, c['vm_V'], color=COR['vout'], lw=0.9, label='vm = Hv vout')
    axs[2].set_ylabel('V')
    axs[2].set_xlabel('t em torno do pico positivo de vin (µs)')
    axs[2].legend(loc='lower right')
    axs[0].set_title('Entrada 220 V, carga resistiva plena: PWM unipolar de três níveis (20 kHz por perna)')
    salvar(fig, 'detalhe_pwm_220_res')


def fig_barramento(dados, M):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for vin in (176, 220, 264):
        for carga, ls in (('res', '-'), ('nl', '--')):
            nome = f'sec5_{vin}_{carga}'
            if nome in dados:
                c = janela(dados[nome], 0.5 - 2 * T0, 0.5)
                ax.plot((c['tempo_s'] - c['tempo_s'][0]) * 1e3, c['vdc_V'], color=CORV[vin], ls=ls,
                        label=f"{vin} V, {'resistiva' if carga == 'res' else 'não linear'}")
    ax.set_xlabel('t - t0 (ms)')
    ax.set_ylabel('vdc (V)')
    ax.set_title('Barramento CC do inversor (C4 = 1880 µF)')
    ax.legend(ncol=3, fontsize=9)
    salvar(fig, 'barramento')


def fig_carga_isolada(dados, M):
    nome = 'cnl_isolada_220'
    if nome not in dados:
        return
    c = janela(dados[nome], 0.5 - 2 * T0, 0.5)
    t = (c['tempo_s'] - c['tempo_s'][0]) * 1e3
    m = M[nome]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax2 = par_eixos(ax, t, c['vf_V'], c['if_A'], COR['vout'], COR['iout'], 'v fonte', 'i fonte', 'v (V)', 'i (A)')
    ax.plot(t, c['vdc_nl_V'], color=COR['vdc'], label='vdc carga')
    ax.set_title(f"Carga não linear com fonte ideal de 311 V de pico, 60 Hz: P = {m['P']:.0f} W, "
                 f"S = {m['S']:.0f} VA, FC = {m['FC']:.2f}", fontsize=11)
    ax.set_xlabel('t - t0 (ms)')
    salvar(fig, 'carga_nao_linear_isolada')


def fmt(x, n=2):
    return '-' if x is None else f'{x:.{n}f}'


def main():
    dados, M, ausentes = {}, {}, {}
    for nome in ENS:
        c, rec = ler(nome)
        if c is None:
            ausentes[nome] = rec
            continue
        dados[nome] = c
        M[nome] = metricas(nome, c)
        M[nome]['registro'] = dict(inicio=rec['inicio'], duracao_real_s=rec.get('duracao_real_s'), amostras=rec['amostras'],
                                   sha256_csv=rec['sha256_csv'], opcoes=rec['opcoes']['SolverOpts'])
    RV = {}
    for vin in (176, 220, 264):
        a, b = M.get(f'sec5_{vin}_vazio'), M.get(f'sec5_{vin}_res')
        if a and b:
            RV[vin] = dict(Vo_vazio=a['Vo_ef'], Vo_plena=b['Vo_ef'], RV_pct=100 * (a['Vo_ef'] - b['Vo_ef']) / b['Vo_ef'])
    conv = None
    if 'conv_176_nl' in M and 'sec5_176_nl' in M:
        conv = {k: dict(padrao=M['sec5_176_nl'][k], passo_menor=M['conv_176_nl'][k])
                for k in ('Vo_ef', 'Io_ef', 'Po', 'Pin', 'Io_pk', 'FC_iout', 'Vdc_med', 'Vdc_nl_med')}
    res = dict(janela_regime_s=ENS['sec5_220_res']['janelas']['regime'], ensaios=M, RV=RV, convergencia=conv,
               ausentes=ausentes, convencoes=dict(erro='100*(Vo_ef - 220)/220', RV='100*(Vo_vazio - Vo_plena)/Vo_plena'))
    (OUT / 'metricas.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')

    L = ['# Métricas dos ensaios do Trabalho 5 (geradas por analisar_resultados.py)', '',
         f"Janela de regime: {res['janela_regime_s'][0]} a {res['janela_regime_s'][1]} s (6 ciclos de 60 Hz). "
         'Valores eficazes e médios por integração trapezoidal dos CSVs do PLECS.', '',
         '## Seções 5.1 a 5.3', '',
         '| Ensaio | Vin (V) | Iin (A) | Pin (W) | FP in | Vo (V) | Io (A) | Po (W) | So (VA) | FP out | Io pk (A) | FC | erro (%) | THD vo (%) | Vcomp1 (V) | Vdc méd (V) | Vdc pp (V) | sat. (%) | regime |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for n in [n for n in ENS if ENS[n]['grupo'] == 'secao_5']:
        if n not in M:
            L.append(f'| {n} | ausente: {ausentes.get(n)} |')
            continue
        m = M[n]
        L.append(f"| {n} | {m['Vin_ef']:.2f} | {m['Iin_ef']:.3f} | {m['Pin']:.1f} | {fmt(m['FP_in'], 3)} | {m['Vo_ef']:.2f} | "
                 f"{m['Io_ef']:.3f} | {m['Po']:.1f} | {m['So']:.1f} | {fmt(m['FP_out'], 3)} | {m['Io_pk']:.2f} | {fmt(m['FC_iout'])} | "
                 f"{m['erro_pct']:+.3f} | {fmt(m['THD_vout_pct'])} | {m['Vcomp_1']:.2f} | {m['Vdc_med']:.1f} | {m['Vdc_pp']:.1f} | "
                 f"{m['saturacao_pct']:.1f} | {'sim' if m['regime_ok'] else 'não'} |")
    L += ['', '## Coeficiente de regulação RV = 100 (Vo_vazio - Vo_plena)/Vo_plena', '',
          '| Vin (V) | Vo a vazio (V) | Vo plena resistiva (V) | RV (%) |', '|---|---|---|---|']
    for vin, r in RV.items():
        L.append(f"| {vin} | {r['Vo_vazio']:.3f} | {r['Vo_plena']:.3f} | {r['RV_pct']:+.4f} |")
    L += ['', '## Seção 5.4: curvas de regulação (carga resistiva)', '',
          '| Vin (V) | P alvo (W) | R (Ohm) | Po medida (W) | Vo (V) | erro (%) | ensaio |', '|---|---|---|---|---|---|---|']
    for vin in (176, 220, 264):
        nomes = [f'sec5_{vin}_vazio'] + [f'reg_{vin}_{int(140 * k):04d}' for k in range(1, 10)] + [f'sec5_{vin}_res']
        for n in nomes:
            if n not in M:
                L.append(f'| {vin} | {ENS[n]["P_alvo"]:.0f} | - | ausente | - | - | {n} |')
                continue
            R = ENS[n]['ModelVars']['R_carga'] if ENS[n]['carga'] == 'res' else None
            L.append(f"| {vin} | {ENS[n]['P_alvo']:.0f} | {fmt(R, 3) if R else 'aberto'} | {M[n]['Po']:.1f} | "
                     f"{M[n]['Vo_ef']:.3f} | {M[n]['erro_pct']:+.3f} | {n} |")
    if 'cnl_isolada_220' in M:
        m = M['cnl_isolada_220']
        L += ['', '## Carga não linear isolada (fonte ideal de 311 V de pico, 60 Hz)', '',
              f"V = {m['V_ef']:.2f} V, I = {m['I_ef']:.3f} A, P = {m['P']:.1f} W, S = {m['S']:.1f} VA, FP = {m['FP']:.3f}, "
              f"I pico = {m['I_pk']:.2f} A, FC = {m['FC']:.3f}, Vdc = {m['Vdc_nl']:.1f} V, THD i = {m['THD_i']:.1f} %."]
    if conv:
        L += ['', '## Convergência (176 V, carga não linear)', '', '| Grandeza | MaxStep 2 us | MaxStep 0,5 us |', '|---|---|---|']
        for k, v in conv.items():
            L.append(f"| {k} | {fmt(v['padrao'], 3)} | {fmt(v['passo_menor'], 3)} |")
    L += ['', '## Ausentes ou rejeitados', ''] + ([f'- {n}: {r}' for n, r in ausentes.items()] or ['- nenhum'])
    (OUT / 'metricas.md').write_text('\n'.join(L) + '\n', encoding='utf-8')

    fig_secao(dados, M)
    fig_individuais(dados, M)
    fig_soma(dados, M)
    fig_regulacao(M)
    fig_pwm(dados, M)
    fig_barramento(dados, M)
    fig_carga_isolada(dados, M)
    print(f'{len(M)} ensaios analisados, {len(ausentes)} ausentes: {sorted(ausentes)}')


if __name__ == '__main__':
    main()
