"""Analise dos ensaios do Trabalho 8 a partir dos CSVs exportados pelo PLECS (nada e simulado aqui).

Confere o hash de cada CSV contra o registro <ensaio>_execucao.json, calcula as metricas por
integracao trapezoidal em janelas com numero inteiro de ciclos de 60 Hz (reamostradas na grade
uniforme exportada pelo PLECS), grava metricas.json e metricas.md e desenha os graficos (PNG e PDF)
em resultados PLECS/graficos. Uso: python "resultados PLECS/analisar_resultados.py"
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
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
GRAF = OUT / 'graficos'
GRAF.mkdir(exist_ok=True)
E_ = P['especificacoes']
F0, FS, VO, LB = E_['fr'], E_['fs'], E_['Vo'], P['potencia']['Lb']
TS = 1 / FS
plt.rcParams.update({'font.size': 13, 'axes.grid': True, 'grid.alpha': 0.35, 'lines.linewidth': 1.3,
                     'axes.titlesize': 13, 'legend.fontsize': 11})
TRAP = getattr(np, 'trapezoid', None) or np.trapz
COR = dict(vrede='#2e8b2e', irede='#e67e22', vo='#c0392b', io='#8e1b1b', il='#1f4e9c', ref='k', vci='#7d3c98',
           tri='#7f8c8d', pwm='#16a085', v176='#c0392b', v220='#e67e22', v264='#1e8449')


def fmt(x, n):
    return '-' if x is None else f'{x:.{n}f}'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def carregar(nome):
    rec = json.loads((OUT / f'{nome}_execucao.json').read_text(encoding='utf-8'))
    arq = OUT / f'{nome}.csv'
    if rec.get('status') != 'executado' or not arq.exists():
        return None, rec
    assert sha(arq) == rec['sha256_csv'], f'{nome}: hash do CSV difere do registro'
    d = np.loadtxt(arq, delimiter=',', skiprows=1)
    with open(arq, encoding='utf-8') as f:
        cab = next(csv.reader(f))
    return {c: d[:, k] for k, c in enumerate(cab)}, rec


def uniforme(d, a, b, passo):
    """Reamostra [a, b) na grade uniforme de passo dado (os pontos dessa grade foram exportados pelo PLECS)."""
    n = int(round((b - a) / passo))
    t = a + passo * np.arange(n)
    return {c: (t if c == 'tempo_s' else np.interp(t, d['tempo_s'], v)) for c, v in d.items()}


def media(t, x):
    return float(TRAP(x, t) / (t[-1] - t[0]))


def eficaz(t, x):
    return math.sqrt(media(t, x * x))


def harmonicos(x, ciclos, nmax=40):
    """Fasores de pico das harmonicas 1..nmax por DFT em janela de 'ciclos' periodos com passo uniforme."""
    X = np.fft.rfft(x) * 2 / len(x)
    return X[np.arange(1, nmax + 1) * ciclos]


def media_movel(x, n):
    return np.convolve(x, np.ones(n) / n, mode='same')


def ondulacao_af(t, il, a):
    """Ondulacao pico a pico de iL em cada periodo de comutacao (iL menos a media movel de um periodo)."""
    dt = t[1] - t[0]
    n = int(round(TS / dt))
    res = il - media_movel(il, n)
    k0 = int(math.ceil((t[0] - a) / TS - 1e-9))
    out = []
    while True:
        i0 = int(round((a + k0 * TS - t[0]) / dt))
        i1 = i0 + n
        if i0 < n or i1 + n > len(t):
            if i1 + n > len(t):
                break
            k0 += 1
            continue
        out.append((t[i0] + TS / 2, float(res[i0:i1 + 1].max() - res[i0:i1 + 1].min())))
        k0 += 1
    return np.array(out)


def teoria_ondulacao(vin):
    return vin * (1 - vin / VO) / (FS * LB)


def metricas_regime(d, a, b, Vrms):
    w = uniforme(d, a, b, 2.5e-6)
    t = w['tempo_s']
    ciclos = int(round((b - a) * F0))
    vo, vg, ig, io, ic = w['v_o_V'], w['v_rede_V'], w['i_rede_A'], w['i_o_A'], w['i_C_A']
    Hi = harmonicos(ig, ciclos)
    Hv = harmonicos(vg, ciclos)
    thd = float(np.sqrt(np.sum(np.abs(Hi[1:]) ** 2)) / np.abs(Hi[0]))
    desloc = (float(np.degrees(np.angle(Hi[0]) - np.angle(Hv[0]))) + 180) % 360 - 180
    Pin = media(t, vg * ig)
    Pout = media(t, vo * io)
    Ief, Vef = eficaz(t, ig), eficaz(t, vg)
    vof = media_movel(vo, int(round(TS / 2.5e-6)))[20:-20]
    return dict(janela_s=[a, b], Vrms_nominal=Vrms, Vo_medio_V=media(t, vo), Vo_ondulacao_120Hz_pp_V=float(vof.max() - vof.min()),
                Vo_min_V=float(vo.min()), Vo_max_V=float(vo.max()), Io_medio_A=media(t, io),
                Iin_eficaz_A=Ief, Iin_pico_A=float(np.abs(ig).max()), Iin_fund_eficaz_A=float(abs(Hi[0]) / math.sqrt(2)),
                Vrede_eficaz_V=Vef, DHT_Iin_pct=100 * thd,
                harmonicas_Iin_pct_fund={int(k + 1): float(100 * abs(Hi[k]) / abs(Hi[0])) for k in range(1, 40)},
                harmonicas_Iin_ef_A={int(k + 1): float(abs(Hi[k]) / math.sqrt(2)) for k in range(0, 40)},
                deslocamento_graus=desloc, cos_deslocamento=math.cos(math.radians(desloc)), FP=Pin / (Vef * Ief),
                P_entrada_W=Pin, P_saida_W=Pout, rendimento_modelo_pct=100 * Pout / Pin,
                IC_eficaz_A=eficaz(t, ic), IC_120Hz_eficaz_A=float(abs(harmonicos(ic, ciclos, 2)[1]) / math.sqrt(2)),
                vcv_medio_V=media(t, w['vcv_V']), vcv_120Hz_pp_V=float(w['vcv_V'].max() - w['vcv_V'].min()),
                vci_max_V=float(w['vci_V'].max()), vci_min_V=float(w['vci_V'].min()))


def metricas_meio_ciclo(d, a, b, Vrms):
    """Grade de 0,5 us em meio ciclo de rede com plena carga: ondulacao de AF de iL e corrente eficaz em C4."""
    w = uniforme(d, a, b, 5e-7)
    t = w['tempo_s']
    rip = ondulacao_af(t, w['i_L_A'], 0.0)
    vpk = math.sqrt(2) * Vrms
    th = 2 * math.pi * F0 * (rip[:, 0] - a)
    teo = teoria_ondulacao(vpk * np.abs(np.sin(th)))
    k_max = int(np.argmax(rip[:, 1]))
    k_pk = int(np.argmin(np.abs(th - math.pi / 2)))
    r = dict(janela_s=[a, b], dIL_max_A=float(rip[k_max, 1]), t_dIL_max_s=float(rip[k_max, 0]),
             vin_no_dIL_max_V=float(vpk * abs(math.sin(th[k_max]))), dIL_pico_rede_A=float(rip[k_pk, 1]),
             dIL_teorico_max_A=P['potencia']['dIL_vo2'] if vpk > VO / 2 else float(teoria_ondulacao(vpk)),
             dIL_teorico_pico_A=float(teoria_ondulacao(vpk)), dILbmax_projeto_A=P['potencia']['dILbmax'],
             IC_eficaz_meio_ciclo_A=eficaz(t[: int(round(1 / (2 * F0) / 5e-7))], w['i_C_A'][: int(round(1 / (2 * F0) / 5e-7))]))
    k200 = np.where(vpk * np.abs(np.sin(th)) >= VO / 2)[0]
    if len(k200):
        r['dIL_vin_200V_A'] = float(rip[k200[0], 1])
    return r, rip, teo


def metricas_degrau(d, a, b, sobe):
    """Extremo de Vo apos o degrau e tempo para a media movel de 1/120 s voltar a 400 V +-2 % e +-1 %."""
    w = uniforme(d, a, b, 5e-5)
    t, v = w['tempo_s'], w['v_o_V']
    n = int(round(1 / 120 / 5e-5))
    vm = np.convolve(v, np.ones(n) / n, mode='valid')
    tm = t[n - 1:]
    r = dict(janela_s=[a, b], tipo='aumento de carga (50 para 100 %)' if sobe else 'reducao de carga (100 para 50 %)')
    ext = float(v.min() if sobe else v.max())
    r.update(Vo_extremo_V=ext, desvio_V=ext - VO, Vo_media_extremo_V=float(vm.min() if sobe else vm.max()))
    for faixa in (2, 1):
        fora = np.where(np.abs(vm - VO) > VO * faixa / 100)[0]
        r[f't_acomodacao_{faixa}pct_s'] = float(tm[fora[-1]] - a) if len(fora) else 0.0
    r['criterio'] = 'media movel de 1/120 s dentro de 400 V +- 2 % (e +- 1 %), medida a partir do degrau'
    return r


def salvar(fig, nome):
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(GRAF / f'{nome}.{ext}', dpi=200)
    plt.close(fig)


def figura_professor(d, a, b, nome, titulo, Vrms):
    """Tres paineis como nas Figs. 15 a 17: VP2 e 3*Iin, Vo, Io."""
    d = uniforme(d, a, b + 2.5e-5, 5e-5)       # so a grade grossa (5e-5 s), para o traco nao mudar nas janelas finas
    k = np.ones(len(d['tempo_s']), bool)
    t = d['tempo_s']
    fig, ax = plt.subplots(3, 1, figsize=(10, 8.5), sharex=True)
    ax[0].plot(t, d['v_rede_V'][k], color=COR['vrede'], label='VP2, rede (V)', lw=1.0)
    ax[0].plot(t, 3 * d['i_rede_A'][k], color=COR['irede'], label='3 x Iin (A)', lw=1.0)
    ax[0].set_ylim(-420, 420)
    ax[0].set_ylabel('VP2 (V), 3 Iin (A)')
    ax[0].legend(loc='upper right', ncol=2)
    ax[1].plot(t, d['v_o_V'][k], color=COR['vo'])
    ax[1].set_ylabel('Vo (V)')
    lo, hi = min(370, d['v_o_V'][k].min() - 3), max(430, d['v_o_V'][k].max() + 3)
    ax[1].set_ylim(lo, hi)
    ax[2].plot(t, d['i_o_A'][k], color=COR['io'])
    ax[2].set_ylabel('Io (A)')
    ax[2].set_ylim(0, 20)
    ax[2].set_xlabel('Tempo (s)')
    ax[2].set_xlim(a, b)
    ax[0].set_title(titulo)
    salvar(fig, nome)


def figura_regime(d, a, b, nome, titulo):
    w = uniforme(d, a, b, 2.5e-6)
    t = (w['tempo_s'] - a) * 1e3
    fig, ax = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)
    ax[0].plot(t, w['v_rede_V'], color=COR['vrede'], label='VP2, rede (V)')
    ax0b = ax[0].twinx()
    ax0b.plot(t, w['i_rede_A'], color=COR['irede'], label='Iin (A)', lw=1.0)
    lim = 1.15 * max(np.abs(w['i_rede_A']).max(), 1)
    ax0b.set_ylim(-lim, lim)
    ax[0].set_ylim(-420, 420)
    ax[0].set_ylabel('VP2 (V)')
    ax0b.set_ylabel('Iin (A)')
    ax0b.grid(False)
    h1, l1 = ax[0].get_legend_handles_labels()
    h2, l2 = ax0b.get_legend_handles_labels()
    ax[0].legend(h1 + h2, l1 + l2, loc='upper right', ncol=2)
    ax[1].plot(t, w['v_o_V'], color=COR['vo'])
    ax[1].set_ylabel('Vo (V)')
    ax[1].set_xlabel(f'Tempo a partir de {a:.3f} s (ms)')
    ax[0].set_title(titulo)
    salvar(fig, nome)


def figura_espectro(ms, nome, titulo):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    larg = 0.8 / len(ms)
    h = np.arange(2, 41)
    for k, (rot, m, cor) in enumerate(ms):
        ax.bar(h + (k - (len(ms) - 1) / 2) * larg, [m['harmonicas_Iin_pct_fund'][int(i)] for i in h], larg,
               label=f"{rot} (DHT {m['DHT_Iin_pct']:.2f} %)", color=cor)
    ax.set_xlabel('Ordem harmônica')
    ax.set_ylabel('% da fundamental')
    ax.set_xlim(1.3, 40.7)
    ax.set_title(titulo)
    ax.legend()
    salvar(fig, nome)


def figura_hf(d, j, rip, teo, nome):
    a, b = j['meio_ciclo_100']
    w = uniforme(d, a, a + 1 / (2 * F0), 5e-7)
    t = (w['tempo_s'] - a) * 1e3
    fig, ax = plt.subplots(2, 1, figsize=(10, 7))
    ax[0].plot(t, w['i_L_A'], color=COR['il'], lw=0.6, label='iL (Lb)')
    ax[0].plot(t, w['vref_i_V'] / ENS[nome.split('_hf')[0]]['ModelVars']['Hi'], color=COR['ref'], lw=1.2, label='vref_i / Hi')
    ax[0].set_ylabel('Corrente (A)')
    ax[0].set_xlabel(f'Tempo a partir de {a:.3f} s (ms)')
    ax[0].legend(loc='upper right')
    ax[0].set_title('Corrente no indutor em meio ciclo de rede, 176 V e plena carga')
    ax[1].plot((rip[:, 0] - a) * 1e3, rip[:, 1], 'o', ms=3, color=COR['il'], label='PLECS, pico a pico por período')
    ax[1].plot((rip[:, 0] - a) * 1e3, teo, color='k', lw=1.2, label='vin (1 - vin/Vo)/(fs Lb)')
    ax[1].axhline(P['potencia']['dILbmax'], color='gray', ls='--', lw=1, label='ΔILbmax de projeto')
    ax[1].set_ylabel('ΔiL (A)')
    ax[1].set_xlabel(f'Tempo a partir de {a:.3f} s (ms)')
    ax[1].legend(loc='lower center', ncol=3, fontsize=10)
    ax[1].set_ylim(0, 12)
    salvar(fig, nome)


def figura_comutacao(d, a, b, nome, titulo, Hi):
    w = uniforme(d, a, b, 1e-7)
    t = (w['tempo_s'] - a) * 1e6
    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    ax[0].plot(t, w['i_L_A'], color=COR['il'], label='iL')
    ax[0].plot(t, w['vref_i_V'] / Hi, color=COR['ref'], ls='--', label='vref_i / Hi')
    ax[0].set_ylabel('iL (A)')
    ax[0].legend(loc='upper right', ncol=2)
    ax[1].plot(t, w['portadora_V'], color=COR['tri'], label='VTRI3')
    ax[1].plot(t, w['vci_V'], color=COR['vci'], label='vci (OP_AMP14)')
    ax[1].set_ylabel('Tensão (V)')
    ax[1].legend(loc='upper right', ncol=2)
    ax[2].plot(t, w['pwm'], color=COR['pwm'], drawstyle='steps-post')
    ax[2].set_ylabel('PWM MOS3')
    ax[2].set_ylim(-0.1, 1.1)
    ax[2].set_xlabel(f'Tempo a partir de {a:.6f} s (µs)')
    ax[0].set_title(titulo)
    salvar(fig, nome)


def figura_comparacao(dados, nome):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for rot, d, cor in dados:
        w = uniforme(d, 0.2, 1.0, 5e-5)
        n = int(round(1 / 120 / 5e-5))
        vm = np.convolve(w['v_o_V'], np.ones(n) / n, mode='valid')
        ax.plot(w['tempo_s'][n - 1:], vm, color=cor, label=rot)
    ax.axhspan(VO * 0.98, VO * 1.02, color='gray', alpha=0.15, label='400 V ± 2 %')
    ax.set_xlabel('Tempo (s)')
    ax.set_ylabel('Vo, média de 1/120 s (V)')
    ax.set_title('Resposta aos degraus de carga em 220 V: compensadores do PSIM e calculados')
    ax.legend(loc='upper right', fontsize=10)
    salvar(fig, nome)


if __name__ == '__main__':
    M, dados = {}, {}
    for nome, e in ENS.items():
        d, rec = carregar(nome)
        if d is None:
            M[nome] = dict(status=rec.get('status'), erro=rec.get('erro'))
            print(nome, 'sem resultado executado; ignorado')
            continue
        dados[nome] = d
        j, Vr = e['janelas'], e['ModelVars']['Vrms']
        m = dict(descricao=e['descricao'], sha256_csv=rec['sha256_csv'], sha256_modelo=rec['sha256_modelo'],
                 duracao_real_s=rec.get('duracao_real_s'), amostras=rec.get('amostras'), ModelVars=e['ModelVars'],
                 regime={}, degraus={})
        for rot in ('regime_100', 'regime_50'):
            m['regime'][rot] = metricas_regime(d, *j[rot], Vr)
        for rot, sobe in (('degrau_desce', False), ('degrau_sobe', True), ('degrau_desce_2', False)):
            m['degraus'][rot] = metricas_degrau(d, *j[rot], sobe)
        mc, rip, teo = metricas_meio_ciclo(d, *j['meio_ciclo_100'], Vr)
        m['alta_frequencia'] = mc
        M[nome] = m
        rot_v = f'{Vr:.0f} V'
        extra = ', compensadores calculados' if 'projeto' in nome else ''
        figura_professor(d, 0.0, 1.0, f'{nome}_a_completo', f'Rede de {rot_v}{extra}: degraus de carga 100/50 % (2 Hz)', Vr)
        figura_professor(d, *j['visao_professor'], f'{nome}_b_janela_professor', f'Rede de {rot_v}{extra}: janela de 0,1 a 0,7 s (Figs. 15 a 17)', Vr)
        figura_regime(d, *j['regime_100'], f'{nome}_c_regime_100', f'Rede de {rot_v}{extra}, plena carga (7 kW)')
        figura_regime(d, *j['regime_50'], f'{nome}_d_regime_50', f'Rede de {rot_v}{extra}, 50 % da carga')
        if 'hf_pico' in j:
            figura_hf(d, j, rip, teo, f'{nome}_hf_meio_ciclo')
            Hi = e['ModelVars']['Hi']
            figura_comutacao(d, *j['hf_pico'], f'{nome}_hf_pico', f'Comutação perto do pico da rede ({rot_v}, plena carga)', Hi)
            figura_comutacao(d, *j['hf_200V'], f'{nome}_hf_200V', f'Comutação perto de vin = 200 V ({rot_v}, plena carga)', Hi)
        print(nome, 'analisado')
    cores = {'degrau_176': COR['v176'], 'degrau_220': COR['v220'], 'degrau_264': COR['v264']}
    for carga in ('100', '50'):
        esp = [(f"{n.split('_')[1]} V", M[n]['regime'][f'regime_{carga}'], c) for n, c in cores.items() if n in dados]
        if esp:
            figura_espectro(esp, f'espectro_Iin_{carga}', f'Harmônicas da corrente de entrada, {carga} % da carga (componentes do PSIM)')
    if 'degrau_220' in dados and 'degrau_220_projeto' in dados:
        figura_comparacao([('PSIM (Fig. 14)', dados['degrau_220'], COR['v220']),
                           ('calculados na planilha', dados['degrau_220_projeto'], COR['il'])], 'comparacao_220_psim_projeto')
    (OUT / 'metricas.json').write_text(json.dumps(M, indent=1, ensure_ascii=False), encoding='utf-8')

    # tabela automatica (saida de dados, nao memorial)
    L = ['# Métricas dos ensaios no PLECS (gerado por analisar_resultados.py)', '',
         'Janelas de regime com três ciclos de 60 Hz (0,20 a 0,25 s com plena carga e 0,45 a 0,50 s com 50 %), '
         'reamostradas na grade de 2,5 µs exportada pelo PLECS; integração trapezoidal. Hash de cada CSV conferido com o '
         'registro de execução. Ondulação de alta frequência de iL e corrente eficaz em C4 também em meio ciclo com grade '
         'de 0,5 µs. FP = P/(Vef Ief) na rede; deslocamento = fase da fundamental de Iin menos a de VP2.', '',
         '| Ensaio | Carga | Vo médio (V) | Ondulação 120 Hz (Vpp) | Iin ef. (A) | Iin pico (A) | DHT Iin (%) | 3ª harm. (%) | FP | Desloc. (°) | P entrada (W) | P saída (W) | IC ef. (A) | vcv médio (V) |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for nome, m in M.items():
        for rot, r in m.get('regime', {}).items():
            L.append(f"| {nome} | {rot.split('_')[1]} % | {r['Vo_medio_V']:.2f} | {r['Vo_ondulacao_120Hz_pp_V']:.1f} | {r['Iin_eficaz_A']:.2f} | "
                     f"{r['Iin_pico_A']:.1f} | {r['DHT_Iin_pct']:.2f} | {r['harmonicas_Iin_pct_fund'][3]:.2f} | {r['FP']:.4f} | "
                     f"{r['deslocamento_graus']:.2f} | {r['P_entrada_W']:.0f} | {r['P_saida_W']:.0f} | {r['IC_eficaz_A']:.1f} | {r['vcv_medio_V']:.3f} |")
    L += ['', '| Ensaio | Degrau | Vo extremo (V) | Desvio (V) | Acomodação ±2 % (ms) | Acomodação ±1 % (ms) |', '|---|---|---|---|---|---|']
    for nome, m in M.items():
        for rot, r in m.get('degraus', {}).items():
            L.append(f"| {nome} | {r['tipo']} em {r['janela_s'][0]:.2f} s | {r['Vo_extremo_V']:.1f} | {r['desvio_V']:+.1f} | "
                     f"{1e3 * r['t_acomodacao_2pct_s']:.0f} | {1e3 * r['t_acomodacao_1pct_s']:.0f} |")
    L += ['', '| Ensaio | ΔiL máx. (A) | vin no ΔiL máx. (V) | ΔiL no pico da rede (A) | ΔiL perto de 200 V (A) | Teoria máx. (A) | IC ef. meio ciclo (A) |',
          '|---|---|---|---|---|---|---|']
    for nome, m in M.items():
        if 'alta_frequencia' in m:
            r = m['alta_frequencia']
            L.append(f"| {nome} | {r['dIL_max_A']:.2f} | {r['vin_no_dIL_max_V']:.0f} | {r['dIL_pico_rede_A']:.2f} | {fmt(r.get('dIL_vin_200V_A'), 2)} | "
                     f"{r['dIL_teorico_max_A']:.2f} | {r['IC_eficaz_meio_ciclo_A']:.1f} |")
    L += ['', '| Ensaio | SHA-256 do CSV | Duração da simulação (s) | Amostras |', '|---|---|---|---|']
    for nome, m in M.items():
        if 'sha256_csv' in m:
            L.append(f"| {nome} | `{m['sha256_csv'][:16]}...` | {m['duracao_real_s']} | {m['amostras']} |")
    (OUT / 'metricas.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('metricas.json e metricas.md gravados')
