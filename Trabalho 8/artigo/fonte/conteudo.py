"""Conteudo autoral do artigo do Trabalho 8. Todo numero vem de parametros.json (P) ou de metricas.json (M).

As funcoes de formatacao usam virgula decimal. A secao de resultados exige metricas.json com os
ensaios citados; sem eles o script para, em vez de apresentar resultados inexistentes.
As unicas leituras que nao saem desses arquivos sao as leituras visuais aproximadas das Figs. 15 a 17
do material de referencia, marcadas como tal no texto e na tabela.
"""
from pathlib import Path
import json, math

ROOT = Path(__file__).resolve().parents[2]
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
M = json.loads((ROOT / 'resultados PLECS' / 'metricas.json').read_text(encoding='utf-8'))
ENS = json.loads((ROOT / 'simulação PLECS' / 'ensaios.json').read_text(encoding='utf-8'))
FIG = ROOT / 'artigo' / 'figuras'
CAL = ROOT / 'desenvolvimento' / 'calculos'
# captura do modelo aberto no PLECS feita pelos autores (simulação PLECS/circuito.png), com o fundo amarelo
# trocado por branco por artigo/fonte/clarear_circuito_plecs.py; sem ela o artigo sai sem essa figura
CIRCUITO_PLECS = FIG / 'circuito_plecs.png'
TEM_CAPTURA = CIRCUITO_PLECS.exists()
TENSOES = (176, 220, 264)
for n in [f'degrau_{v}' for v in TENSOES] + ['degrau_220_projeto']:
    assert 'regime' in M.get(n, {}), f'metricas de {n} ausentes: rode as simulacoes e analisar_resultados.py'


def f(x, n=2):
    """Numero com virgula decimal, n casas e sinal de menos tipografico."""
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


EP, PO, SE, C, T, S = (P[k] for k in ('especificacoes', 'potencia', 'sensor', 'corrente', 'tensao', 'simulacao'))
VI, VV = C['verificacao'], T['verificacao']
R = {v: M[f'degrau_{v}']['regime']['regime_100'] for v in TENSOES}
R50 = {v: M[f'degrau_{v}']['regime']['regime_50'] for v in TENSOES}
D = {v: M[f'degrau_{v}']['degraus'] for v in TENSOES}
HF = {v: M[f'degrau_{v}']['alta_frequencia'] for v in TENSOES}
MP = M['degrau_220_projeto']
RP, RP50, DP = MP['regime']['regime_100'], MP['regime']['regime_50'], MP['degraus']
G176 = ENS['degrau_176']['grade']
H3 = T['terceira_harmonica']
ts = {v: [D[v][k]['t_acomodacao_2pct_s'] * 1e3 for k in ('degrau_desce', 'degrau_sobe')] for v in TENSOES}
ts_todos = [x for v in TENSOES for x in ts[v]]
# leitura visual aproximada das Figs. 15 a 17 de [8] (figuras, nao dados): Vo maximo e minimo nos degraus
LEITURA_REF = {176: (427, 371), 220: (421, 376), 264: (417, 381)}


def faixa(a, b, n=0, un=''):
    """'a a b' ou so 'a' quando os dois arredondam igual."""
    return (f(a, n) if f(a, n) == f(b, n) else f'{f(a, n)} a {f(b, n)}') + un


def lista(xs, n=1, un=''):
    """'a, b e c' com virgula decimal."""
    s = [f(x, n) for x in xs]
    return ', '.join(s[:-1]) + ' e ' + s[-1] + un


def adiantamento(nome, carga):
    """Estimativa de primeira ordem do adiantamento da corrente: o integrador do compensador de corrente
    so varia vci = Vs (1 - |vin|/Vo) se houver um erro em quadratura de amplitude R1 (C1 + C2) Vs w Vpk/(Vo Hi)."""
    mv = M[nome]['ModelVars']
    Vpk = math.sqrt(2) * mv['Vrms']
    di = mv['R1i'] * (mv['C1i'] + mv['C2i']) * mv['Vtri'] * 2 * math.pi * EP['fr'] * Vpk / (EP['Vo'] * mv['Hi'])
    ipk = math.sqrt(2) * M[nome]['regime'][carga]['Iin_fund_eficaz_A']
    return di, math.degrees(math.atan(di / ipk))


ADI = {v: adiantamento(f'degrau_{v}', 'regime_100') for v in TENSOES}
ADI50 = {v: adiantamento(f'degrau_{v}', 'regime_50') for v in TENSOES}

ARQUIVO = 'Trabalho8_Boost_PFC_7kW'
TITULO = 'Projeto e Simulação de um Retificador Boost de 7 kW com Correção do Fator de Potência por Controle de Corrente Média'
AUTORES = ['Jonatas Manoel Assunção Felix (539729)', 'Jose Carlos Moreira de Brito Neto (536962)']
AFILIACAO = ['Departamento de Engenharia Elétrica, Universidade Federal do Ceará, Fortaleza, Brasil',
             'Eletrônica Industrial (TH0263), Prof. Dr. René Pastor Torrico-Bascopé, dezembro de 2026']
PALAVRAS = 'correção do fator de potência; conversor Boost; controle por corrente média; compensador Tipo 2; distorção harmônica; PLECS.'
RESUMO = (
    f'Este trabalho verifica o projeto de um retificador monofásico de {f(EP["Po"] / 1e3, 0)} kW com correção ativa do fator de '
    f'potência, formado por uma ponte de diodos e um conversor Boost em condução contínua, que regula um barramento de '
    f'{f(EP["Vo"], 0)} V a partir de uma rede de {f(EP["Viefmin"], 0)} a {f(EP["Viefmax"], 0)} V e 60 Hz. O controle por corrente '
    f'média usa uma malha interna rápida de corrente e uma malha externa lenta de tensão, ambas com compensadores Tipo 2 '
    f'projetados pelo método do fator K. Os cálculos do estágio de potência e dos compensadores foram refeitos, e o circuito de '
    f'referência foi reproduzido no PLECS por edição direta do arquivo de modelo e simulado por interface remota. Com plena carga, '
    f'a corrente drenada da rede apresentou distorção harmônica total de {f(R[176]["DHT_Iin_pct"], 1)} %, '
    f'{f(R[220]["DHT_Iin_pct"], 1)} % e {f(R[264]["DHT_Iin_pct"], 1)} % e fator de potência de {f(R[176]["FP"], 3)}, '
    f'{f(R[220]["FP"], 3)} e {f(R[264]["FP"], 3)} em 176, 220 e 264 V. Nos degraus de carga entre 50 % e 100 %, a tensão de '
    f'saída se afastou no máximo {f(max(abs(D[v][k]["desvio_V"]) for v in TENSOES for k in D[v]), 1)} V de 400 V e voltou à faixa '
    f'de ±2 % em até {f(max(ts_todos), 0)} ms.')


def blocos():
    B = []
    h = lambda x: B.append(('h', x))
    sub = lambda x: B.append(('sub', x))
    p = lambda x: B.append(('p', x))
    eq = lambda x: B.append(('eq', x))
    fig = lambda arq, leg: B.append(('fig', arq, leg))
    figlarga = lambda arq, leg: B.append(('figlarga', arq, leg))
    tab = lambda leg, lin, larg: B.append(('tab', leg, lin, larg))
    nf = {}
    ordem = ['topologia', 'controle', 'bode_i', 'bode_v'] + (['plecs'] if TEM_CAPTURA else []) + \
            ['degraus', 'regime_176', 'regime_264', 'espectro', 'af', 'comp']
    nf = {k: i + 1 for i, k in enumerate(ordem)}

    h('I. Introdução')
    p('Retificadores a diodo com filtro capacitivo, presentes na entrada da maioria dos equipamentos eletrônicos, drenam da rede '
      'pulsos estreitos de corrente próximos do pico da tensão. Essa corrente tem conteúdo harmônico elevado e fator de potência '
      'bem abaixo da unidade: para a mesma potência ativa, a corrente eficaz cresce, o que sobrecarrega condutores e '
      'transformadores, e as harmônicas, ao circularem pela impedância da rede, distorcem a tensão entregue às demais cargas '
      '[3], [4]. Por isso as normas limitam as harmônicas de corrente dos equipamentos ligados à rede pública de baixa tensão. '
      'A IEC 61000-3-2 trata de equipamentos com até 16 A por fase [6], e a IEC 61000-3-12, de equipamentos acima de 16 A e até '
      f'75 A por fase [7], faixa em que se enquadra o conversor deste trabalho, com cerca de {f(R[220]["Iin_eficaz_A"], 0)} A '
      f'eficazes em 220 V.')
    p('A solução mais usada nessa faixa de potência é o pré-regulador Boost em condução contínua, que coloca o indutor em série '
      'com a rede retificada e permite moldar a corrente de entrada como uma senoide em fase com a tensão [3], [4]. O controle por '
      'corrente média (ACMC) faz isso com uma malha interna que impõe ao valor médio da corrente do indutor uma referência '
      'senoidal retificada e uma malha externa, lenta, que ajusta a amplitude dessa referência para regular o barramento [1].')
    p('O ponto de partida é o material didático da disciplina [8], que dimensiona um conversor de 7 kW, projeta os dois '
      'compensadores e apresenta o circuito de simulação em PSIM e as formas de onda esperadas. Este artigo refaz os cálculos, '
      'aponta as divergências que afetam a simulação, reproduz o circuito no PLECS e analisa quantitativamente as formas de onda, '
      'comparando-as com as do material de referência.')

    h('II. Topologia e Estratégia de Controle')
    p(f'A Fig. {nf["topologia"]} mostra o estágio de potência, redesenhado a partir do circuito de simulação de [8]. A ponte '
      '*D*_{1} a *D*_{4}, de baixa frequência, retifica a tensão da rede, e o conversor Boost formado por *L*_{b}, pela chave *S* '
      'e pelo diodo rápido *D*_{o} carrega o capacitor *C*_{o}, cuja resistência série é *R*_{se}. A carga é formada por *R*_{9}, '
      'sempre conectada, e por *R*_{10}, inserida pela chave *S*_{c}; as duas resistências iguais permitem degraus entre 50 % e '
      '100 % da potência nominal. A corrente *i*_{L} do indutor é uma senoide retificada de 120 Hz com ondulação de alta '
      'frequência, e por isso a ponte de entrada pode usar diodos comuns.')
    fig(FIG / 'topologia.png', 'Estágio de potência do retificador Boost com correção do fator de potência.')
    p(f'A Fig. {nf["controle"]} resume o controle. O compensador de tensão *C*_{{v}}(*s*) compara a amostra *H*_{{v}}*v*_{{o}} com '
      f'a referência de {f(T["Vref"], 1)} V, e sua saída *v*_{{cv}} multiplica uma amostra retificada da rede de amplitude fixa '
      f'({f(T["Vamost"], 0)} V de pico). O produto *v*_{{ri}} é a referência de corrente, comparada com *H*_{{i}}*i*_{{L}} pelo '
      f'compensador de corrente *C*_{{i}}(*s*), cuja saída *v*_{{ci}} é comparada com uma portadora triangular de {f(S["Vtri"], 0)} V '
      f'e {f(EP["fs"] / 1e3, 0)} kHz para gerar o comando de *S*. As frequências de cruzamento das duas malhas são muito '
      f'diferentes. A de corrente fica em *f*_{{s}}/6, para acompanhar a referência de 120 Hz com folga, e a de tensão em '
      f'{f(T["fcv"], 0)} Hz, um sexto de 120 Hz, para que pouca ondulação do barramento chegue à referência de corrente [1], [3].')
    fig(FIG / 'controle.png', 'Diagrama de blocos do controle por corrente média; Z(s) é a planta tensão de saída/corrente do indutor.')

    h('III. Especificações')
    p(f'As especificações de [8] estão na Tabela I. O rendimento de {f(100 * EP["eta"], 0)} % é usado apenas para estimar a '
      f'potência de entrada no dimensionamento das correntes; o modelo simulado tem perdas muito menores.')
    tab('Especificações do conversor', [
        ['Grandeza', 'Valor'],
        ['Potência de saída', f'{f(EP["Po"], 0)} W'],
        ['Tensão de saída', f'{f(EP["Vo"], 0)} V'],
        ['Tensão da rede (eficaz)', f'{f(EP["Viefmin"], 0)}, {f(EP["Viefnom"], 0)} e {f(EP["Viefmax"], 0)} V, {f(EP["fr"], 0)} Hz'],
        ['Frequência de comutação', f'{f(EP["fs"] / 1e3, 0)} kHz'],
        ['Rendimento assumido', f'{f(EP["eta"], 2)}'],
        ['Ondulação de corrente', '15 % do pico em 176 V'],
        ['Tempo de manutenção', f'{f(PO["dt_hold"] * 1e3, 2)} ms até {f(PO["Vodesc"], 0)} V'],
    ], [0.5, 0.5])

    h('IV. Projeto do Circuito de Potência')
    p(f'Com potência de entrada *P*_{{in}} = *P*_{{o}}/η = {f(EP["Pin"], 0)} W e corrente senoidal, o pico da corrente no indutor é '
      f'máximo na menor tensão da rede')
    eq('I_{Lbpk} = \\frac{\\sqrt{2} P_{in}}{V_{iefmin}}')
    p(f'e vale {f(PO["ILbpk"]["176"], 2)} A ({f(PO["ILbpk"]["220"], 2)} A em 220 V e {f(PO["ILbpk"]["264"], 2)} A em 264 V). No '
      f'pico da senoide, a razão cíclica varia de *D*_{{min}} = {f(PO["Dmin"], 3)} em 264 V a *D*_{{max}} = {f(PO["Dmax"], 3)} em '
      f'176 V. Com ondulação Δ*I*_{{Lbmax}} = {f(PO["dILbmax"], 3)} A, 15 % do pico em 176 V, a indutância é')
    eq('L_{b} = \\frac{\\sqrt{2} V_{iefmin} D_{max}}{f_{s} ΔI_{Lbmax}}')
    p(f'igual a {f(PO["Lb"] * 1e6, 1)} µH. Esse critério fixa a ondulação no pico da senoide em 176 V. Ao longo do semiciclo, '
      f'a ondulação pico a pico é')
    eq('Δi_{L} = \\frac{v_{in} (V_{o} - v_{in})}{f_{s} L_{b} V_{o}}')
    p(f'e atinge o máximo *V*_{{o}}/(4*f*_{{s}}*L*_{{b}}) = {f(PO["dIL_vo2"], 2)} A quando *v*_{{in}} = *V*_{{o}}/2 = 200 V, '
      f'instante que existe nas três tensões de rede. No pico ela vale {f(PO["dIL_pico"]["176"], 2)}, '
      f'{f(PO["dIL_pico"]["220"], 2)} e {f(PO["dIL_pico"]["264"], 2)} A em 176, 220 e 264 V. O capacitor de saída é dimensionado '
      f'pelo tempo de manutenção Δ*t* em que a tensão pode cair até *V*_{{odesc}}')
    eq('C_{o} = \\frac{2 P_{o} Δt}{V_{o}^{2} - V_{odesc}^{2}}')
    p(f'o que dá {f(PO["Co_calc"] * 1e3, 3)} mF. Foram adotados oito capacitores de 470 µF/450 V em paralelo, '
      f'{f(PO["Co"] * 1e6, 0)} µF com {f(PO["Rse"] * 1e3, 0)} mΩ, {f(100 * (1 - PO["Co"] / PO["Co_calc"]), 1)} % abaixo do '
      f'calculado, o que reduz o tempo de manutenção para {f(PO["thold_adotado"] * 1e3, 2)} ms. A potência instantânea da rede '
      f'monofásica pulsa em 120 Hz e produz no barramento a ondulação')
    eq('ΔV_{o} = \\frac{P_{o}}{2π f_{r} C_{o} V_{o}}')
    p(f'de {f(PO["dVo120_pp"], 2)} V pico a pico com plena carga. Para a corrente eficaz no capacitor, [8] usa uma expressão '
      f'aproximada que fornece {f(PO["iCobef_pdf"], 2)} A. Integrando o quadrado da corrente do diodo, *i*_{{L}}(1 − *d*), ao '
      f'longo do semiciclo e descontando a corrente de carga *I*_{{o}}, obtém-se')
    eq('I_{Cef} = \\sqrt{\\frac{16 P_{o}^{2}}{3π V_{pk} V_{o}} - I_{o}^{2}}')
    p(f'em que *V*_{{pk}} é o pico da tensão da rede. Essa expressão resulta em {lista([PO["iC_ef_deducao"][str(v)] for v in TENSOES], 1)} A '
      f'em 176, 220 e 264 V; a simulação da Seção VI confirma esses valores. A carga nominal é *R*_{{o}} = '
      f'{f(PO["Ro"], 3)} Ω, realizada no circuito de [8] por *R*_{{9}} = *R*_{{10}} = {f(PO["R_carga_psim"], 1)} Ω.')

    h('V. Projeto do Circuito de Controle')
    sub('A. Sensores')
    p(f'A corrente é medida por um sensor Hall de {f(SE["Khall"] * 1e3, 0)} mV/A seguido de um amplificador diferencial de ganho '
      f'{f(SE["Kdif"], 3)}, que leva a {f(SE["Vref"], 1)} V a corrente de {f(SE["ILb1pkmax"], 2)} A, pico da corrente somado à metade '
      f'da ondulação. O ganho do sensor é *H*_{{i}} = {f(SE["Hi"], 5)}; o circuito de [8] usa {f(SE["Hi_psim"], 3)}. A tensão de '
      f'saída é medida por um divisor de 1 MΩ e {f(SE["R3_divisor"] / 1e3, 2)} kΩ, com *H*_{{v}} = {f(SE["Vref"], 1)}/{f(EP["Vo"], 0)} = '
      f'{f(SE["Hv"], 5)}.')
    sub('B. Malha de corrente')
    p('A planta corrente do indutor/razão cíclica do Boost em condução contínua, o ganho do modulador PWM e o modelo de '
      'amostragem de Ridley [2], que representa o efeito da comutação perto de *f*_{s}/2, são')
    eq('G_{i}(s) = \\frac{V_{o}}{s L_{b}},  F_{m} = \\frac{1}{V_{s}}')
    eq('H_{e}(s) = 1 + \\frac{s}{ω_{z} Q_{z}} + \\frac{s^{2}}{ω_{z}^{2}}')
    p(f'com ω_{{z}} = π*f*_{{s}} e *Q*_{{z}} = −2/π. Em [8] *V*_{{s}} = {f(C["Vs_calc"], 1)} V, a amplitude da rampa do '
      f'UC3854B. O laço sem compensador é *G*_{{i}}*F*_{{m}}*H*_{{i}}*H*_{{e}}, e o compensador Tipo 2, com o ganho *Z*_{{f}}/*R*_{{1}} '
      f'do amplificador, é')
    eq('C(s) = \\frac{1 + s R_{2} C_{1}}{s R_{1} (C_{1} + C_{2} + s R_{2} C_{1} C_{2})}')
    p('Pelo método do fator K [5], para a frequência de cruzamento *f*_{c} e a margem de fase *MF* desejadas, mede-se a fase *P* '
      'e o ganho *A* (em dB) do laço sem compensador em *f*_{c} e calcula-se o avanço de fase α e o fator *K*')
    eq('α = MF - P - 90°,  K = tg(\\frac{α}{2} + 45°)')
    p('Com *G* = 10^{−A/20}, o ganho que leva o laço a 0 dB em *f*_{c}, e *R*_{1} = 10 kΩ, os componentes são')
    eq('C_{2} = \\frac{1}{2π f_{c} G K R_{1}},  C_{1} = C_{2} (K^{2} - 1),  R_{2} = \\frac{K}{2π f_{c} C_{1}}')
    cc, cp = C['comp_calc'], C['comp_psim']
    p(f'Com *f*_{{c}} = *f*_{{s}}/6 = {f(C["fci"] / 1e3, 3)} kHz e margem de {f(C["MF"], 0)}°, o laço sem compensador tem '
      f'{f(C["Ai_dB"], 3)} dB e fase de {f(C["P_graus"], 1)}°, o que pede α = {f(C["alfa_graus"], 1)}° e *K* = {f(C["K_exato"], 3)}, '
      f'arredondado para {f(C["K"], 1)}. O zero fica em *f*_{{c}}/*K* = {f(C["Fz"], 0)} Hz e o polo em *K**f*_{{c}} = '
      f'{f(C["Fp"] / 1e3, 2)} kHz. A margem de {f(C["MF"], 0)}° já inclui *H*_{{e}}(*s*), que tira cerca de 30° em *f*_{{s}}/6: '
      f'sem ele a margem seria de {f(VI["planilha_sem_He"]["MF_graus"], 1)}°. O laço com os valores calculados cruza em '
      f'{f(VI["planilha_com_He"]["fc_Hz"] / 1e3, 3)} kHz com margem de {f(VI["planilha_com_He"]["MF_graus"], 1)}°, conferindo o '
      f'projeto. O circuito de [8] usa componentes comerciais, portadora de {f(C["Vs_psim"], 0)} V e *H*_{{i}} = '
      f'{f(SE["Hi_psim"], 3)}; com eles o cruzamento cai para {f(VI["psim_com_He"]["fc_Hz"] / 1e3, 2)} kHz e a margem sobe para '
      f'{f(VI["psim_com_He"]["MF_graus"], 1)}° (Fig. {nf["bode_i"]}).')
    fig(CAL / 'bode_malha_corrente.png', 'Bode da malha de corrente com *H*_{e}(*s*): planta, laço com os valores calculados e laço com os do circuito de [8].')
    sub('C. Malha de tensão')
    p(f'Como a malha de tensão é muito mais lenta, a malha de corrente é representada por 1/*H*_{{i}}. A planta tensão de '
      f'saída/corrente do indutor usada em [8] considera *D* = {f(T["Dboost"], 1)} e a carga nominal')
    eq('Z(s) = (1 - D) \\frac{R_{o} R_{se}}{R_{o} + R_{se}} \\frac{s + 1/(R_{se} C_{o})}{s + 1/(C_{o} (R_{o} + R_{se}))}')
    p(f'e o laço sem compensador é *Z*(*s*)*H*_{{v}}*V*_{{am}}/*H*_{{i}}, com *V*_{{am}} = {f(T["Vamost"], 0)} V. Em '
      f'{f(T["fcv"], 0)} Hz ele tem {f(T["Av_dB"], 2)} dB e fase de {f(T["P_graus"], 2)}°; para {f(T["MF"], 0)}° de margem, '
      f'α = {f(T["alfa_graus"], 2)}° e *K* = {f(T["K_exato"], 3)}, arredondado para {f(T["K"], 1)}, com zero em '
      f'{f(T["Fz"], 2)} Hz e polo em {f(T["Fp"], 0)} Hz. O laço resultante cruza em {f(VV["planilha"]["fc_Hz"], 1)} Hz com '
      f'margem de {f(VV["planilha"]["MF_graus"], 1)}°.')
    pv = {v: VV[f'psim_{v}V_100'] for v in TENSOES}
    p(f'No circuito de [8], porém, a amostra da rede tem amplitude fixa de {f(T["Vamost"], 0)} V em qualquer tensão eficaz, sem a '
      f'compensação por 1/*V*^{{2}} do UC3854 [3]. A potência entregue vale *V*_{{pk}}*v*_{{cv}}/(2*H*_{{i}}), e a linearização do '
      f'balanço de potência no capacitor dá a planta efetiva')
    eq('\\frac{v_{o}}{v_{cv}} = \\frac{V_{pk}}{2 V_{o} H_{i}} \\frac{R_{o}}{2} \\frac{1 + s R_{se} C_{o}}{1 + s C_{o} (R_{o}/2 + R_{se})}')
    p(f'que, acima de poucos hertz, tem o mesmo formato de *Z*(*s*)/*H*_{{i}}, mas com ganho proporcional a *V*_{{pk}}. Com os '
      f'componentes de [8] e plena carga, o laço cruza em {lista([pv[v]["fc_Hz"] for v in TENSOES], 1, " Hz")}, abaixo dos '
      f'{f(T["fcv"], 0)} Hz de projeto, com margem de {faixa(min(pv[v]["MF_graus"] for v in TENSOES), max(pv[v]["MF_graus"] for v in TENSOES), 0, "°")} '
      f'(Fig. {nf["bode_v"]}). A malha é estável em toda a faixa, porém mais lenta em 176 V. A Tabela II reúne os compensadores.')
    fig(CAL / 'bode_malha_tensao.png', 'Bode da malha de tensão: planta e laço de [8] (planilha) e laço efetivo com a amostra de rede de 1 V nas três tensões.')
    tab('Compensadores Tipo 2 (R1 = 10 kΩ)', [
        ['Malha', 'R2', 'C1', 'C2', 'fc; MF'],
        ['Corrente, calculado', f'{f(cc["R2"] / 1e3, 2)} kΩ', f'{f(cc["C1"] * 1e9, 2)} nF', f'{f(cc["C2"] * 1e12, 0)} pF',
         f'{f(VI["planilha_com_He"]["fc_Hz"] / 1e3, 2)} kHz; {f(VI["planilha_com_He"]["MF_graus"], 1)}°'],
        ['Corrente, [8]', f'{f(cp["R2"] / 1e3, 0)} kΩ', f'{f(cp["C1"] * 1e9, 1)} nF', f'{f(cp["C2"] * 1e12, 0)} pF',
         f'{f(VI["psim_com_He"]["fc_Hz"] / 1e3, 2)} kHz; {f(VI["psim_com_He"]["MF_graus"], 1)}°'],
        ['Tensão, calculado', f'{f(T["comp_calc"]["R2"] / 1e3, 2)} kΩ', f'{f(T["comp_calc"]["C1"] * 1e9, 0)} nF',
         f'{f(T["comp_calc"]["C2"] * 1e9, 1)} nF', f'{f(VV["planilha"]["fc_Hz"], 1)} Hz; {f(VV["planilha"]["MF_graus"], 1)}°'],
        ['Tensão, [8]', f'{f(T["comp_psim"]["R2"] / 1e3, 0)} kΩ', f'{f(T["comp_psim"]["C1"] * 1e9, 0)} nF',
         f'{f(T["comp_psim"]["C2"] * 1e9, 0)} nF', f'{f(pv[220]["fc_Hz"], 1)} Hz; {f(pv[220]["MF_graus"], 1)}° (220 V)'],
    ], [0.27, 0.16, 0.15, 0.14, 0.28])

    h('VI. Simulação no PLECS')
    p(f'O circuito de [8] foi reproduzido no PLECS 5.0. O modelo foi escrito como texto, por um script que lê os parâmetros '
      f'calculados, e simulado pela interface XML-RPC do programa, com exportação dos sinais em CSV e registro do hash do modelo, '
      f'das opções e dos dados. Cada amplificador operacional dos compensadores foi implementado em um bloco C-Script que reproduz '
      f'o circuito de [8], em que a saída vale a tensão da entrada não inversora somada a *Z*_{{f}}/*R*_{{1}} vezes a diferença '
      f'entre essa tensão e o sinal aplicado por *R*_{{1}}, com saturação em ±{f(S["Vsat"], 0)} V e anti-windup. As entradas de cada C-Script passam por um filtro de '
      f'primeira ordem de {f(S["f_filtro"] / 1e3, 0)} kHz, muito acima da dinâmica das malhas, que evita um laço algébrico com '
      f'as chaves. O multiplicador, o módulo da amostra senoidal, o comparador PWM e a chave de carga usam blocos da biblioteca.')
    p(f'O solver foi o Radau, com passo máximo de {f(S["solver"]["MaxStep"] * 1e6, 1)} µs, tolerância relativa de 10^{{−6}} e '
      f'tolerância absoluta automática; com uma tolerância absoluta fixa de 10^{{−8}} o PLECS interrompe a simulação quando a '
      f'ponte bloqueia na passagem por zero e a corrente residual de *L*_{{b}} precisa ser zerada. Os sinais foram exportados a '
      f'cada {f(G176[0][2] * 1e6, 0)} µs em toda a simulação, a cada {f(G176[1][2] * 1e6, 1)} µs nas janelas de regime e a cada '
      f'{f(G176[4][2] * 1e6, 1)} µs nos detalhes de comutação. *S* tem {f(S["Ron_MOS3"] * 1e3, 0)} mΩ em condução e *D*_{{o}} '
      f'tem queda de {f(S["Vf_D10"], 1)} V, como em [8]; os diodos da ponte são ideais, não há perdas de comutação, o indutor é '
      f'linear e a rede é ideal. Cada simulação de 1 s levou cerca de {f(M["degrau_176"]["duracao_real_s"], 0)} s, com as quatro '
      f'executadas em paralelo.')
    if TEM_CAPTURA:
        figlarga(CIRCUITO_PLECS, 'Circuito de simulação montado no PLECS 5.0. Acima, o estágio de potência com os medidores; abaixo, '
                 'o controle, com os compensadores em C-Script, o multiplicador, o modulador PWM e as saídas exportadas.')
        p(f'Na Fig. {nf["plecs"]} os blocos levam os nomes do circuito de [8] sempre que possível, e os medidores e comandos são '
          f'ligados por rótulos (blocos Goto e From), sem fios cruzando o desenho. Abaixo do estágio de potência estão a malha de '
          f'corrente (ISEN2, ABS1, MULT e OP_AMP14), a malha de tensão (VSEN2, VDC2 e OP_AMP1), o modulador (COMP3 e VTRI3), a '
          f'fonte VSQ3 que comanda o degrau de carga e, à direita, as {len(json.loads((ROOT / "simulação PLECS" / "modelos.json").read_text(encoding="utf-8"))["modelos"]["boost_pfc_completo"]["colunas"]) - 1} '
          f'saídas lidas pelo script.')
    sub('A. Degraus de carga')
    p(f'Como em [8], uma onda quadrada de {f(S["f_degrau"], 0)} Hz comanda *S*_{{c}}, de modo que a carga alterna entre 100 % '
      f'(0 a 0,25 s e 0,5 a 0,75 s) e 50 % (0,25 a 0,5 s e 0,75 a 1 s). A Fig. {nf["degraus"]} mostra a tensão e a corrente da rede, '
      f'a tensão e a corrente de saída nas três tensões de rede, com os componentes de [8]. A Tabela III resume os degraus. O tempo '
      f'de acomodação foi medido na média móvel de 1/120 s da tensão de saída, até ela voltar à faixa de ±2 % de 400 V.')
    tab('Degraus de carga e comparação com as Figs. 15 a 17 de [8]', [
        ['Rede', 'vo máx. (V)', 'vo mín. (V)', 'Acomod. ±2 %', '[8], leitura aprox.'],
    ] + [[f'{v} V', f(D[v]['degrau_desce']['Vo_extremo_V'], 1), f(D[v]['degrau_sobe']['Vo_extremo_V'], 1),
          faixa(min(ts[v]), max(ts[v]), 0, ' ms'), f'≈ {LEITURA_REF[v][0]} e {LEITURA_REF[v][1]} V'] for v in TENSOES],
        [0.13, 0.18, 0.18, 0.22, 0.29])
    p(f'Na redução de carga, a corrente de entrada demora alguns ciclos para diminuir e a tensão de saída sobe até '
      f'{f(D[176]["degrau_desce"]["Vo_extremo_V"], 1)} V em 176 V; no aumento, cai até {f(D[176]["degrau_sobe"]["Vo_extremo_V"], 1)} V. '
      f'Os desvios diminuem com a tensão da rede porque o ganho efetivo da malha de tensão cresce com *V*_{{pk}}, como previsto na '
      f'Seção V. Os extremos coincidem em poucos volts com a leitura visual das Figs. 15 a 17 de [8], mas há duas diferenças. '
      f'A corrente de saída dessas figuras é de cerca de 12,4 A e 6,2 A, o que corresponde a 5 kW em 400 V, enquanto a simulação '
      f'de 7 kW dá {f(R[176]["Io_medio_A"], 1)} A e {f(R50[176]["Io_medio_A"], 2)} A; as figuras parecem vir de uma versão anterior '
      f'do projeto. Além disso, [8] cita acomodação de cerca de 150 ms, e a simulação volta à faixa de ±2 % em '
      f'{faixa(min(ts_todos), max(ts_todos), 0, " ms")}, sem sobressinal relevante no retorno.')
    sub('B. Regime permanente e qualidade da corrente')
    p(f'As grandezas de regime foram medidas em janelas de três ciclos da rede, com integração trapezoidal: a distorção '
      f'harmônica total (DHT) pela DFT até a 40ª harmônica, o fator de potência (FP) como a potência ativa dividida pelo produto '
      f'dos valores eficazes de tensão e corrente da rede e o deslocamento como a diferença de fase entre as fundamentais. As '
      f'Figs. {nf["regime_176"]} e {nf["regime_264"]} mostram as tensões extremas e a Tabela IV reúne os resultados.')
    lin = lambda rot, chave, n, k=1.0: [rot] + [f(R[v][chave] * k, n) for v in TENSOES] + [f(R50[220][chave] * k, n)]
    tab('Resultados em regime (PLECS, componentes de [8])', [
        ['Grandeza', '176 V', '220 V', '264 V', '220 V, 50 %'],
        lin('vo médio (V)', 'Vo_medio_V', 1),
        lin('Ondulação de vo (Vpp)', 'Vo_ondulacao_120Hz_pp_V', 1),
        lin('Iin eficaz (A)', 'Iin_eficaz_A', 2),
        lin('DHT de Iin (%)', 'DHT_Iin_pct', 2),
        ['3ª harmônica (%)'] + [f(R[v]['harmonicas_Iin_pct_fund']['3'], 2) for v in TENSOES] + [f(R50[220]['harmonicas_Iin_pct_fund']['3'], 2)],
        lin('Deslocamento (°)', 'deslocamento_graus', 1),
        lin('Fator de potência', 'FP', 4),
        lin('IC eficaz (A)', 'IC_eficaz_A', 1),
        lin('P entrada (W)', 'P_entrada_W', 0),
    ], [0.34, 0.15, 0.15, 0.15, 0.21])
    # figura larga depois da Tabela IV, para o trecho em duas colunas (discussao dos degraus, inicio da secao B e tabela) preencher a pagina da captura do PLECS
    figlarga(FIG / 'degraus_tres_tensoes.png', 'Degraus de carga entre 100 % e 50 % (PLECS, componentes de [8]) em 176, 220 e 264 V. '
             'De cima para baixo, tensão da rede e corrente de entrada multiplicada por 3, tensão de saída e corrente de saída.')
    fig(FIG / 'regime_176.png', 'Tensão (verde) e corrente da rede (laranja; em traço escuro, a média em um período de comutação) em 176 V, com 100 % e 50 % da carga.')
    fig(FIG / 'regime_264.png', 'Tensão e corrente da rede em 264 V, com 100 % e 50 % da carga.')
    p(f'A tensão de saída fica em {f(R[220]["Vo_medio_V"], 1)} V com ondulação de {f(min(R[v]["Vo_ondulacao_120Hz_pp_V"] for v in TENSOES), 1)} '
      f'a {f(max(R[v]["Vo_ondulacao_120Hz_pp_V"] for v in TENSOES), 1)} V pico a pico, próxima dos {f(PO["dVo120_pp"], 1)} V '
      f'previstos. A corrente eficaz da rede, {lista([R[v]["Iin_eficaz_A"] for v in TENSOES], 2)} A, é próxima da de um '
      f'conversor sem perdas ({lista([PO["Iin_ef_sem_perdas"][str(v)] for v in TENSOES], 2)} A), pois o modelo tem apenas as '
      f'perdas de condução de *S* e *D*_{{o}} e rendimento de {f(R[220]["rendimento_modelo_pct"], 1)} %. Com plena carga, a DHT '
      f'fica entre {f(R[176]["DHT_Iin_pct"], 1)} % e {f(R[264]["DHT_Iin_pct"], 1)} % e o FP acima de {f(min(R[v]["FP"] for v in TENSOES), 3)}; '
      f'com 50 % da carga a DHT sobe para {lista([R50[v]["DHT_Iin_pct"] for v in TENSOES], 1)} % e o FP cai para '
      f'{f(R50[264]["FP"], 3)} em 264 V.')
    p(f'O espectro (Fig. {nf["espectro"]}) é dominado pela terceira harmônica. Parte dela vem da ondulação de 120 Hz da tensão '
      f'de saída que atravessa o compensador de tensão e modula a amplitude da referência; essa parcela, estimada pelo ganho de '
      f'*C*_{{v}} em 120 Hz, vale {lista([H3[str(v)]["h3_estimada_pct"] for v in TENSOES], 1)} %, contra '
      f'{lista([R[v]["harmonicas_Iin_pct_fund"]["3"] for v in TENSOES], 1)} % medidos. O restante deve vir principalmente da distorção perto da '
      f'passagem por zero, visível nas Figs. {nf["regime_176"]} e {nf["regime_264"]}: com a tensão da rede pequena, o indutor não '
      f'consegue acompanhar a referência mesmo com *v*_{{ci}} acima da portadora (razão cíclica unitária), e a corrente fica '
      f'presa em zero por um intervalo curto. A distorção cresce com a tensão da rede e com a redução da carga, porque a '
      f'referência fica menor e o erro absoluto da malha de corrente pesa mais.')
    fig(FIG / 'espectro.png', 'Harmônicas da corrente de entrada com plena carga, em porcentagem da fundamental (PLECS, componentes de [8]).')
    p(f'A corrente também ficou adiantada em relação à tensão, {lista([R[v]["deslocamento_graus"] for v in TENSOES], 1, "°")} com '
      f'plena carga. A razão cíclica em regime acompanha *d* = 1 − |*v*_{{in}}|/*V*_{{o}}, de modo que *v*_{{ci}} precisa variar '
      f'ao longo do semiciclo. Com o integrador de *C*_{{i}}(*s*), essa variação só ocorre com um erro de corrente proporcional à '
      f'derivada de *v*_{{ci}}, que corresponde a uma componente em quadratura com amplitude aproximada de')
    eq('Δi_{q} ≈ \\frac{R_{1} (C_{1} + C_{2}) V_{s} ω V_{pk}}{V_{o} H_{i}}')
    p(f'ou seja, {lista([ADI[v][0] for v in TENSOES], 2)} A em 176, 220 e 264 V. Ela prevê adiantamentos de '
      f'{lista([ADI[v][1] for v in TENSOES], 1, "°")} com plena carga e de {lista([ADI50[v][1] for v in TENSOES], 1, "°")} com 50 %, '
      f'com a mesma tendência dos valores simulados, que crescem com a tensão e com a redução da carga. A diferença restante, de '
      f'cerca de {f(R[220]["deslocamento_graus"] - ADI[220][1], 1)}° com plena carga, não foi isolada e deve vir da distorção na '
      f'passagem por zero. O efeito sobre o FP é pequeno, pois o cosseno do deslocamento fica acima de '
      f'{f(min(R[v]["cos_deslocamento"] for v in TENSOES), 3)} com plena carga. A conformidade com a IEC 61000-3-12 exigiria '
      f'comparar cada harmônica com os limites da norma, o que não foi feito neste trabalho.')
    sub('C. Alta frequência e capacitor de saída')
    a176 = HF[176]
    p(f'A Fig. {nf["af"]} mostra a corrente do indutor em um semiciclo de 176 V com plena carga e dois detalhes de comutação. A '
      f'ondulação medida em cada período chega a {f(a176["dIL_max_A"], 2)} A com *v*_{{in}} ≈ {f(a176["vin_no_dIL_max_V"], 0)} V, '
      f'contra {f(PO["dIL_vo2"], 2)} A da teoria, e vale {f(a176["dIL_pico_rede_A"], 2)} A no pico da rede, contra os '
      f'{f(PO["dILbmax"], 2)} A de projeto. Em 220 e 264 V o máximo é o mesmo ({f(HF[220]["dIL_max_A"], 2)} e '
      f'{f(HF[264]["dIL_max_A"], 2)} A), e no pico cai para {f(HF[220]["dIL_pico_rede_A"], 2)} e {f(HF[264]["dIL_pico_rede_A"], 2)} A. '
      f'Nos dois detalhes, a saída *v*_{{ci}} do compensador de corrente tem pequena ondulação na frequência de comutação, com '
      f'inclinação bem menor que a da portadora, e há uma única comutação por período.')
    fig(FIG / 'alta_frequencia.png', 'Corrente no indutor em um semiciclo de 176 V com plena carga e referência *v*_{ri}/*H*_{i}; abaixo, '
        'detalhes perto do pico e perto de *v*_{in} = 200 V, com a portadora, a saída *v*_{ci} e o comando da chave (faixas sombreadas).')
    p(f'A corrente eficaz no capacitor foi de {lista([R[v]["IC_eficaz_A"] for v in TENSOES], 1)} A, de acordo com a expressão '
      f'da Seção IV ({lista([PO["iC_ef_deducao"][str(v)] for v in TENSOES], 1)} A) e acima dos {f(PO["iCobef_pdf"], 2)} A de [8] '
      f'em 176 V. A componente de 120 Hz isolada vale {f(R[176]["IC_120Hz_eficaz_A"], 1)} A; o restante é de alta frequência. '
      f'Essa corrente é a que deve ser usada para escolher os capacitores e estimar o aquecimento.')
    sub('D. Compensadores calculados')
    p(f'O ensaio de 220 V foi repetido com os componentes calculados, *H*_{{i}} = {f(MP["ModelVars"]["Hi"], 5)} e portadora de '
      f'{f(MP["ModelVars"]["Vtri"], 1)} V. O comportamento é praticamente o mesmo (Fig. {nf["comp"]}): DHT de '
      f'{f(RP["DHT_Iin_pct"], 2)} % e FP de {f(RP["FP"], 4)} com plena carga, contra {f(R[220]["DHT_Iin_pct"], 2)} % e '
      f'{f(R[220]["FP"], 4)}, e extremos de {f(DP["degrau_desce"]["Vo_extremo_V"], 1)} V e {f(DP["degrau_sobe"]["Vo_extremo_V"], 1)} V, '
      f'com acomodação em {f(DP["degrau_desce"]["t_acomodacao_2pct_s"] * 1e3, 0)} ms. O arredondamento para valores comerciais em [8] '
      f'não altera o desempenho de forma relevante.')
    fig(FIG / 'comparacao_220.png', 'Média móvel de 1/120 s da tensão de saída nos degraus em 220 V, com os componentes de [8] e com os calculados.')

    h('VII. Conclusões')
    p(f'O projeto de [8] foi verificado e reproduzido. Os valores de *L*_{{b}}, *C*_{{o}}, *H*_{{i}} e dos dois compensadores '
      f'conferem com o recálculo, e o circuito simulado no PLECS manteve a saída em 400 V com corrente de entrada praticamente '
      f'senoidal, DHT de {f(R[176]["DHT_Iin_pct"], 1)} a {f(R[264]["DHT_Iin_pct"], 1)} % e FP acima de '
      f'{f(min(R[v]["FP"] for v in TENSOES), 2)} com plena carga em toda a faixa de tensão da rede. Os degraus de carga '
      f'reproduzem a forma e os extremos das Figs. 15 a 17 de [8], com acomodação mais rápida que a citada.')
    p('A verificação também mostrou pontos que o projeto não evidencia. As formas de onda de [8] correspondem a 5 kW e não a '
      '7 kW. A corrente eficaz no capacitor é maior que a calculada em [8] e segue a expressão deduzida na Seção IV. A ondulação '
      'máxima do indutor ocorre em *v*_{in} = *V*_{o}/2, ligeiramente acima do valor de projeto. Como a amostra da rede tem '
      'amplitude fixa, o ganho da malha de tensão varia com a tensão da rede; uma compensação por 1/*V*^{2}, como no UC3854, '
      'tornaria a resposta independente dela. O erro de seguimento da malha de corrente adianta a corrente e aumenta a distorção '
      'em carga leve, o que poderia ser reduzido com mais ganho em baixa frequência no compensador de corrente ou com uma '
      'antecipação da razão cíclica.')
    p('As limitações dos resultados são as do modelo: diodos e chave quase ideais, sem perdas de comutação nem recuperação reversa, '
      'indutor linear, sensores ideais e rede ideal sem impedância. Como continuação, sugerem-se a inclusão das perdas e da '
      'impedância da rede, o ensaio de manutenção com interrupção da rede e a comparação de cada harmônica com os limites da '
      'IEC 61000-3-12.')
    return B


REFERENCIAS = [
    'L. Dixon, "Average current mode control of switching power supplies," Unitrode Application Note U-140, Texas Instruments, 1999.',
    'R. B. Ridley, "A new small-signal model for current-mode control," tese de doutorado, Virginia Polytechnic Institute and State University, Blacksburg, EUA, 1990.',
    'P. C. Todd, "UC3854 controlled power factor correction circuit design," Unitrode Application Note U-134, Texas Instruments, 1999.',
    'ON Semiconductor, "Power factor correction (PFC) handbook," HBD853/D, rev. 5, abr. 2014.',
    'W. H. Lei e T. K. Man, "A general approach for optimizing dynamic response for buck converter," ON Semiconductor, Application Note AND8143/D, rev. 1, 2011.',
    'IEC 61000-3-2:2018, Electromagnetic compatibility (EMC), Part 3-2: Limits, Limits for harmonic current emissions (equipment input current ≤ 16 A per phase). Genebra: IEC, 2018.',
    'IEC 61000-3-12:2011, Electromagnetic compatibility (EMC), Part 3-12: Limits, Limits for harmonic currents produced by equipment connected to public low-voltage systems with input current > 16 A and ≤ 75 A per phase. Genebra: IEC, 2011.',
    'R. P. Torrico-Bascopé, "Conversor CA-CC Boost usando a técnica de controle por modo corrente média," material didático da disciplina Eletrônica Industrial, Universidade Federal do Ceará, Fortaleza, 2026.',
]
