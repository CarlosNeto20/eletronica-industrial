"""Analise dos ensaios do Trabalho 7 a partir dos CSVs exportados pelo PLECS (nada e simulado aqui).

Confere o hash de cada CSV contra o registro <ensaio>_execucao.json, calcula as metricas por
integracao trapezoidal em janelas com numero inteiro de ciclos de 60 Hz, grava metricas.json e
metricas.md e desenha os graficos (PNG e PDF) em resultados PLECS/graficos.
Uso: python "resultados PLECS/analisar_resultados.py"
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
F0, FS = 60.0, P['inversor']['fs']
plt.rcParams.update({'font.size': 13, 'axes.grid': True, 'grid.alpha': 0.35, 'lines.linewidth': 1.4,
                     'axes.titlesize': 13, 'legend.fontsize': 11})
TRAP = getattr(np, 'trapezoid', None) or np.trapz
COR = dict(i4='#c0392b', vrede='#1f4e9c', irede='#d35400', vbus='#1e8449', il2='#7d3c98')


def fmt(x, n):
    return '-' if x is None else f'{x:.{n}f}'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def carregar(nome):
    rec = json.loads((OUT / f'{nome}_execucao.json').read_text(encoding='utf-8'))
    arq = OUT / f'{nome}.csv'
    if rec.get('status') != 'executado' or not arq.exists():
        return None, rec
    h = sha(arq)
    assert h == rec['sha256_csv'], f'{nome}: hash do CSV difere do registro'
    with open(arq, encoding='utf-8') as f:
        r = csv.reader(f)
        cab = next(r)
        d = np.array([[float(x) for x in linha] for linha in r])
    return {c: d[:, k] for k, c in enumerate(cab)}, rec


def janela(d, a, b):
    t = d['tempo_s']
    k = (t >= a - 1e-9) & (t < b - 1e-9)
    return {c: v[k] for c, v in d.items()}


def media(t, x):
    return float(TRAP(x, t) / (t[-1] - t[0]))


def eficaz(t, x):
    return math.sqrt(media(t, x * x))


def harmonicos(t, x, nmax=40):
    """Amplitudes (pico) e fases das harmonicas por DFT em janela com numero inteiro de ciclos e passo uniforme."""
    dt = np.diff(t)
    assert np.allclose(dt, dt[0], rtol=1e-6, atol=1e-12), 'grade nao uniforme na janela'
    n = len(x)
    ciclos = int(round(n * dt[0] * F0))
    X = np.fft.rfft(x) * 2 / n
    h = np.arange(1, nmax + 1)
    return X[h * ciclos]


def metricas_regime(d, a, b):
    w = janela(d, a, b)
    t = w['tempo_s']
    v8, i8, vg, i4, il2 = w['V8_v_barramento_V'], w['I8_i_rede_A'], w['VP1_v_rede_V'], w['I4_i_entrada_A'], w['I1_i_L2_A']
    Hi = harmonicos(t, i8)
    Hv = harmonicos(t, vg)
    thd = float(np.sqrt(np.sum(np.abs(Hi[1:]) ** 2)) / np.abs(Hi[0]))
    desloc = float(np.degrees(np.angle(Hi[0]) - np.angle(Hv[0])))
    desloc = (desloc + 180) % 360 - 180
    Pin = media(t, v8 * i4)
    Pout = media(t, vg * i8)
    Ief, Vef = eficaz(t, i8), eficaz(t, vg)
    # ondulacao de 120 Hz: V8 filtrado por media movel de um periodo de comutacao
    fina = (t[1] - t[0]) < 1e-5   # grade fina: grandezas de alta frequencia so nela
    npc = max(1, int(round(1 / FS / (t[1] - t[0]))))
    v8f = np.convolve(v8, np.ones(npc) / npc, mode='valid')
    # ondulacao de alta frequencia em L2: diferenca para a media movel de um periodo de comutacao
    il2f = np.convolve(il2, np.ones(npc) / npc, mode='same')
    rip = (il2 - il2f)[npc:-npc]
    return dict(janela_s=[a, b], V8_medio_V=media(t, v8), V8_ondulacao_120Hz_pp_V=float(v8f.max() - v8f.min()),
                V8_min_V=float(v8.min()), V8_max_V=float(v8.max()), I4_medio_A=media(t, i4),
                I8_eficaz_A=Ief, I8_pico_A=float(np.abs(i8).max()), I8_fundamental_pico_A=float(abs(Hi[0])),
                VP1_eficaz_V=Vef, DHT_I8_pct=100 * thd,
                harmonicas_I8_pct_fund={int(k + 1): float(100 * abs(Hi[k]) / abs(Hi[0])) for k in range(1, 40)},
                defasagem_fund_graus=desloc, FP=Pout / (Vef * Ief), P_entrada_W=Pin, P_injetada_W=Pout,
                balanco_pct=100 * Pout / Pin if Pin else None,
                ondulacao_AF_iL2_pp_A=float(rip.max() - rip.min()) if fina else None,
                indice_modulacao_max=float(np.abs(w['vci_V']).max() / P['corrente']['Vd']) if fina else None,
                Ic4_reativa_estimada_ef_A=Vef * 2 * math.pi * F0 * P['filtro_apendice']['C4'],
                vcv_medio_V=media(t, w['vcv_V']))


def metricas_degrau(d, a, b, sobe):
    """Extremo de V8 apos o degrau e tempo para a media movel de 1/120 s voltar a +-2 % de 400 V."""
    w = janela(d, a, b)
    t, v = w['tempo_s'], w['V8_v_barramento_V']
    dt = np.median(np.diff(t))
    n = max(1, int(round(1 / 120 / dt)))
    vm = np.convolve(v, np.ones(n) / n, mode='valid')
    tm = t[n - 1:]
    fora = np.where(np.abs(vm - 400) > 8)[0]
    ts = float(tm[fora[-1]] - a) if len(fora) else 0.0
    ext = float(v.max() if sobe else v.min())
    return dict(janela_s=[a, b], tipo='aumento de potencia' if sobe else 'reducao de potencia',
                V8_extremo_V=ext, desvio_V=ext - 400, V8_max_V=float(v.max()), V8_min_V=float(v.min()),
                t_acomodacao_2pct_s=ts, criterio='media movel de 1/120 s dentro de 400 V +- 2 %')


def figura(d, a, b, nome, titulo):
    w = janela(d, a, b)
    t = w['tempo_s']
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    ax[0].plot(t, w['I4_i_entrada_A'], color=COR['i4'])
    ax[0].set_ylabel('I4 (A)')
    ax[0].set_ylim(-1, 21)
    ax[1].plot(t, w['VP1_v_rede_V'], color=COR['vrede'], label='VP1, rede (V)')
    ax[1].plot(t, 5 * w['I8_i_rede_A'], color=COR['irede'], label='5 x I8, injetada (A)')
    ax[1].set_ylabel('VP1 (V), 5 I8 (A)')
    ax[1].legend(loc='upper right', ncol=2)
    ax[1].set_ylim(-420, 420)
    ax[2].plot(t, w['V8_v_barramento_V'], color=COR['vbus'])
    ax[2].set_ylabel('V8 (V)')
    ax[2].set_ylim(330, 470)
    ax[2].set_xlabel('Tempo (s)')
    ax[0].set_title(titulo)
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(GRAF / f'{nome}.{ext}', dpi=200)
    plt.close(fig)


def figura_espectro(ms, nome):
    fig, ax = plt.subplots(figsize=(9, 4))
    larg = 0.8 / len(ms)
    for k, (rot, m) in enumerate(ms):
        h = np.arange(2, 41)
        ax.bar(h + (k - (len(ms) - 1) / 2) * larg, [m['harmonicas_I8_pct_fund'][int(i)] for i in h], larg,
               label=f"{rot} (DHT {m['DHT_I8_pct']:.2f} %)")
    ax.set_xlabel('Ordem harmônica')
    ax.set_ylabel('% da fundamental')
    ax.legend()
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(GRAF / f'{nome}.{ext}', dpi=200)
    plt.close(fig)


def figura_ondulacao(d, a, nome):
    w = janela(d, a, a + 0.6e-3)
    fig, ax = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
    t = (w['tempo_s'] - a) * 1e3
    ax[0].plot(t, w['I1_i_L2_A'], color=COR['il2'], label='I1, corrente em L2')
    ax[0].plot(t, w['I8_i_rede_A'], color=COR['irede'], label='I8, corrente injetada')
    ax[0].set_ylabel('Corrente (A)')
    ax[0].legend(loc='lower right')
    ax[1].plot(t, w['VP2_v_ponte_V'], color='k', lw=1)
    ax[1].set_ylabel('VP2 (V)')
    ax[1].set_xlabel(f'Tempo a partir de {a:.4f} s (ms)')
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(GRAF / f'{nome}.{ext}', dpi=200)
    plt.close(fig)


if __name__ == '__main__':
    M = {}
    espectros = []
    for nome, e in ENS.items():
        d, rec = carregar(nome)
        if d is None:
            M[nome] = dict(status=rec.get('status'), erro=rec.get('erro'))
            print(nome, 'sem resultado executado; ignorado')
            continue
        j = e['janelas']
        m = dict(descricao=e['descricao'], sha256_csv=rec['sha256_csv'], sha256_modelo=rec['sha256_modelo'],
                 duracao_real_s=rec.get('duracao_real_s'), amostras=rec.get('amostras'), regime={}, degraus={})
        for rot in ('regime_20', 'regime_100', 'regime_100_inicial'):
            if rot in j:
                m['regime'][rot] = metricas_regime(d, *j[rot])
        for rot, sobe in (('degrau_desce', False), ('degrau_sobe', True), ('degrau_desce_2', False), ('degrau_sobe_2', True)):
            if rot in j:
                m['degraus'][rot] = metricas_degrau(d, *j[rot], sobe)
        M[nome] = m
        if nome.startswith('ensaio61'):
            figura(d, 0.0, 1.2, f'{nome}_a_completo', 'Degrau de potência na entrada, 0 a 1,2 s')
            figura(d, *j['detalhe_20'], f'{nome}_b_detalhe_20', 'Detalhe com 20 % da potência de entrada')
            figura(d, *j['detalhe_100'], f'{nome}_c_detalhe_100', 'Detalhe com 100 % da potência de entrada')
            figura_ondulacao(d, j['regime_100'][0] + 0.25 / F0 - 0.3e-3, f'{nome}_ondulacao_pico')
        else:
            figura(d, *j['detalhe_100'], f'{nome}_regime', 'Gerador fotovoltaico em regime')
        for rot in ('regime_100', 'regime_20'):
            if rot in m['regime']:
                espectros.append((f"{nome.replace('ensaio', '')} {rot.replace('regime_', '')} %", m['regime'][rot]))
        print(nome, 'analisado')
    if espectros:
        figura_espectro(espectros, 'espectro_I8')
    (OUT / 'metricas.json').write_text(json.dumps(M, indent=1, ensure_ascii=False), encoding='utf-8')
    # tabela automatica
    L = ['# Métricas dos ensaios no PLECS (gerado por analisar_resultados.py)', '',
         'Janelas de regime com três ciclos de 60 Hz; integração trapezoidal. Hash de cada CSV conferido com o registro de execução. I8 é a corrente injetada na rede, depois de C4; a corrente reativa de C4 (cerca de 3,3 A eficazes) explica a defasagem e o FP menores com 20 %. Ondulação AF e M máx só nas janelas de grade fina (2,5 µs); M máx inclui a ondulação de vci.', '',
         '| Ensaio | Janela | V8 médio (V) | Ondulação 120 Hz (Vpp) | I8 ef. (A) | I8 pico (A) | DHT I8 (%) | FP | Defasagem (°) | P entrada (W) | P injetada (W) | Ondulação AF L2 (App) | M máx |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for nome, m in M.items():
        for rot, r in m.get('regime', {}).items():
            L.append(f"| {nome} | {rot} | {r['V8_medio_V']:.1f} | {r['V8_ondulacao_120Hz_pp_V']:.1f} | {r['I8_eficaz_A']:.2f} | "
                     f"{r['I8_pico_A']:.1f} | {r['DHT_I8_pct']:.2f} | {r['FP']:.4f} | {r['defasagem_fund_graus']:.2f} | "
                     f"{r['P_entrada_W']:.0f} | {r['P_injetada_W']:.0f} | {fmt(r['ondulacao_AF_iL2_pp_A'], 1)} | {fmt(r['indice_modulacao_max'], 3)} |")
    L += ['', '| Ensaio | Degrau | V8 extremo (V) | Desvio (V) | Acomodação ±2 % (ms) |', '|---|---|---|---|---|']
    for nome, m in M.items():
        for rot, r in m.get('degraus', {}).items():
            L.append(f"| {nome} | {r['tipo']} em {r['janela_s'][0]:.2f} s | {r['V8_extremo_V']:.1f} | {r['desvio_V']:+.1f} | {1e3 * r['t_acomodacao_2pct_s']:.0f} |")
    L += ['', '| Ensaio | SHA-256 do CSV | Duração da simulação (s) | Amostras |', '|---|---|---|---|']
    for nome, m in M.items():
        if 'sha256_csv' in m:
            L.append(f"| {nome} | `{m['sha256_csv'][:16]}...` | {m['duracao_real_s']} | {m['amostras']} |")
    (OUT / 'metricas.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('metricas.json e metricas.md gravados')
