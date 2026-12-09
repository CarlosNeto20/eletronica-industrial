"""Conteudo autoral do artigo do Trabalho 7. Todo numero vem de parametros.json (P) ou de metricas.json (M).

As funcoes de formatacao usam virgula decimal. A secao de resultados exige metricas.json com os
ensaios citados; sem eles o script para, em vez de apresentar resultados inexistentes.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
M = json.loads((ROOT / 'resultados PLECS' / 'metricas.json').read_text(encoding='utf-8'))
ENS = json.loads((ROOT / 'simulação PLECS' / 'ensaios.json').read_text(encoding='utf-8'))
FIG = ROOT / 'artigo' / 'figuras'
# captura do modelo aberto no PLECS feita pelos autores (simulação PLECS/circuito.png), com o fundo amarelo
# trocado por branco por artigo/fonte/clarear_circuito_plecs.py
CIRCUITO_PLECS = FIG / 'circuito_plecs.png'
CAL = ROOT / 'desenvolvimento' / 'calculos'
for n in ('ensaio61_psim', 'ensaio61_projeto', 'ensaio62_fv'):
    assert 'regime' in M.get(n, {}), f'metricas de {n} ausentes: rode as simulacoes e analisar_resultados.py'


def f(x, n=2):
    """Numero com virgula decimal, n casas e sinal de menos tipografico."""
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


EN, INV, FL, C, T, FV, S = (P[k] for k in ('entrada', 'inversor', 'filtro_apendice', 'corrente', 'tensao', 'fv', 'simulacao'))
VI, VV = C['verificacao'], T['verificacao']
R20 = M['ensaio61_psim']['regime']['regime_20']
R100 = M['ensaio61_psim']['regime']['regime_100']
D = M['ensaio61_psim']['degraus']
DP = M['ensaio61_projeto']['degraus']
RP100 = M['ensaio61_projeto']['regime']['regime_100']
RP20 = M['ensaio61_projeto']['regime']['regime_20']
RFV = M['ensaio62_fv']['regime']['regime_100']
ts = [D[k]['t_acomodacao_2pct_s'] * 1e3 for k in D]

ARQUIVO = 'Trabalho7_Inversor_Grid_6kW'
TITULO = 'Projeto e Simulação de um Inversor Monofásico de 6 kW Conectado à Rede com Controle por Corrente Média'
AUTORES = ['Jonatas Manoel Assunção Felix (539729)', 'Jose Carlos Moreira de Brito Neto (536962)']
AFILIACAO = ['Departamento de Engenharia Elétrica, Universidade Federal do Ceará, Fortaleza, Brasil',
             'Eletrônica Industrial (TH0263), Prof. Dr. René Pastor Torrico-Bascopé, dezembro de 2026']
PALAVRAS = 'inversor conectado à rede; controle por corrente média; compensador Tipo 2; filtro LCL; sistema fotovoltaico; PLECS.'
RESUMO = (
    f'Este trabalho completa e verifica o projeto de um inversor monofásico em ponte completa que injeta na rede de 220 V e 60 Hz '
    f'a energia de um gerador fotovoltaico conectado a um barramento CC de 350 a 400 V. O inversor opera com modulação unipolar a '
    f'{f(INV["fs"] / 1e3, 0)} kHz e controle por corrente média, com uma malha interna de corrente e uma malha externa que regula a '
    f'tensão do barramento. Os cálculos do capacitor de entrada, do filtro e dos dois compensadores Tipo 2 foram refeitos e '
    f'verificados, e o circuito de referência foi reproduzido no PLECS por edição direta do arquivo de modelo e simulado por '
    f'interface remota. Com degraus de potência de entrada entre 1300 e 6500 W, o barramento permaneceu em '
    f'{f(R100["V8_medio_V"], 1)} V em regime, com afundamento até {f(D["degrau_desce"]["V8_extremo_V"], 1)} V e sobretensão até '
    f'{f(D["degrau_sobe"]["V8_extremo_V"], 1)} V, valores próximos aos do material de referência. Com potência nominal, a corrente '
    f'injetada apresentou {f(R100["I8_eficaz_A"], 1)} A eficazes, distorção harmônica total de {f(R100["DHT_I8_pct"], 1)} % e fator '
    f'de potência de {f(R100["FP"], 3)}; o mesmo desempenho foi obtido com um modelo de gerador fotovoltaico.')


def pot_media_fv(vpp, v0=400.0, n=20000):
    """Potencia media do modelo FV com tensao v0 + (vpp/2) sen(wt), para conferir o efeito da ondulacao."""
    import math
    s = 0.0
    for k in range(n):
        v = v0 + vpp / 2 * math.sin(2 * math.pi * k / n)
        s += v * FV['Isc'] * (1 - FV['C1'] * (math.exp(v / (FV['C2'] * FV['Voc'])) - 1))
    return s / n


def blocos():
    B = []
    h = lambda x: B.append(('h', x))
    sub = lambda x: B.append(('sub', x))
    p = lambda x: B.append(('p', x))
    eq = lambda x: B.append(('eq', x))
    fig = lambda arq, leg: B.append(('fig', arq, leg))
    figlarga = lambda arq, leg: B.append(('figlarga', arq, leg))
    tab = lambda leg, lin, larg: B.append(('tab', leg, lin, larg))

    h('I. Introdução')
    p('Sistemas fotovoltaicos conectados à rede entregam energia por meio de um inversor que deve impor à rede uma corrente '
      'senoidal, em fase com a tensão e com baixo conteúdo harmônico, enquanto mantém o barramento CC no ponto de operação dos '
      'painéis [4], [5], [7]. Uma solução clássica é o controle por corrente média (ACMC), originalmente difundido em retificadores '
      'com correção do fator de potência [1], [3]: uma malha rápida controla a corrente do indutor e uma malha lenta ajusta a '
      'amplitude da referência de corrente para equilibrar a potência que chega ao barramento.')
    p('O ponto de partida é o material didático da disciplina [8], que dimensiona um inversor de 6 kW, projeta os dois '
      'compensadores e apresenta o circuito de simulação em PSIM e as formas de onda esperadas, mas deixa a reprodução das '
      'formas de onda, a simulação com módulo fotovoltaico e as conclusões em aberto. Este artigo refaz os cálculos, aponta as '
      'divergências que afetam a simulação, reproduz o circuito no PLECS e analisa quantitativamente os resultados.')

    h('II. Topologia e Especificações')
    p(f'A Fig. 1 mostra o circuito de potência adotado, redesenhado a partir do circuito de simulação de [8]. A fonte de corrente '
      f'*I*_{{in}} representa os painéis (ou um estágio CC-CC), *C*_{{1}} com a resistência série *R*_{{5}} forma o barramento, '
      f'e a ponte de quatro MOSFETs alimenta um filtro LCL formado por *L*_{{2}} = {f(FL["L2"] * 1e6, 0)} µH, *C*_{{4}} = '
      f'{f(FL["C4"] * 1e6, 0)} µF com *R*_{{8}} = {f(FL["R8"] * 1e3, 0)} mΩ e *L*_{{1}} = {f(FL["L1"] * 1e6, 1)} µH. A corrente '
      f'realimentada é a de *L*_{{2}}, do lado do inversor. As especificações estão na Tabela I.')
    fig(FIG / 'circuito.png', 'Circuito de potência do inversor conectado à rede (I1 e I8 indicam os medidores do circuito de referência).')
    tab('Especificações e valores principais', [
        ['Grandeza', 'Valor'],
        ['Potência de entrada / de saída', f'{f(EN["Pi"], 0)} W / {f(INV["Po"], 0)} W'],
        ['Barramento CC', f'{f(EN["Vimin"], 0)} a {f(EN["Vimax"], 0)} V'],
        ['Rede', f'{f(INV["Voef"], 0)} V, {f(INV["fr"], 0)} Hz'],
        ['Corrente de saída (eficaz / pico)', f'{f(INV["Ioef"], 2)} A / {f(INV["Iopk"], 2)} A'],
        ['Frequência de comutação', f'{f(INV["fs"] / 1e3, 0)} kHz (40 kHz aparentes)'],
        ['Índice de modulação', f'{f(INV["Mmin"], 3)} a {f(INV["Mmax"], 3)}'],
        ['Capacitor de entrada', f'{f(EN["Ci"] * 1e6, 0)} µF, {f(EN["Rci"] * 1e3, 0)} mΩ'],
        ['Filtro (L2, C4, L1)', f'{f(FL["L2"] * 1e6, 0)} µH, {f(FL["C4"] * 1e6, 0)} µF, {f(FL["L1"] * 1e6, 1)} µH'],
    ], [0.55, 0.45])

    h('III. Capacitor de Entrada')
    p(f'O capacitor do barramento é dimensionado pela energia que fornece enquanto a tensão cai do valor nominal ao mínimo que '
      f'ainda permite injetar, durante o tempo de manutenção *t*_{{hold}} = {f(EN["thold"] * 1e3, 2)} ms:')
    eq('C_{i} = \\frac{2 P_{i} t_{hold}}{V_{imax}^{2} - V_{imin}^{2}}')
    p(f'O resultado é {f(EN["Ci_calc"] * 1e3, 3)} mF. Foram adotados seis capacitores de 470 µF/450 V em paralelo, '
      f'{f(EN["Ci"] * 1e6, 0)} µF, {f(100 * (1 - EN["Ci"] / EN["Ci_calc"]), 1)} % abaixo do calculado, o que reduz o tempo de '
      f'manutenção para {f(EN["thold_adotado"] * 1e3, 2)} ms. Como a potência instantânea injetada em rede monofásica pulsa em '
      f'120 Hz, o barramento apresenta uma ondulação estimada por')
    eq('ΔV_{120} ≈ \\frac{P_{i}}{2π f_{r} C_{i} V_{imax}}')
    p(f'que vale {f(EN["dV120_pp_estimado"], 1)} V pico a pico, com {f(EN["Ici_120Hz_ef"], 1)} A eficazes de corrente de 120 Hz no capacitor.')

    h('IV. Projeto do Inversor e do Filtro')
    p(f'Com saída senoidal de {f(INV["Voef"], 0)} V, a tensão de pico é {f(INV["Vopk"], 2)} V e a corrente de pico para '
      f'{f(INV["Po"], 0)} W é {f(INV["Iopk"], 2)} A. Os índices de modulação no pico ficam entre {f(INV["Mmin"], 3)} (400 V) e '
      f'{f(INV["Mmax"], 3)} (350 V); o segundo supera o limite de 0,85 recomendado em [8], o que deixa pouca margem para a malha '
      f'de corrente no barramento mínimo. Com ondulação de 20 % de *I*_{{opk}} no pico, o indutor é')
    eq('L_{f} = \\frac{(V_{imax} - V_{opk}) 0,5 (1 + M_{min})}{2 f_{s} ΔI_{Lf}}')
    p(f'resultando em {f(INV["Lf"] * 1e6, 0)} µH. O capacitor do filtro é calculado para frequência de corte *f*_{{s}}/12, '
      f'isto é, um sexto da frequência de cruzamento da malha de corrente:')
    eq('C_{f} = \\frac{1}{L_{f}} (\\frac{12}{2π f_{s}})^{2}')
    p(f'o que dá {f(INV["Cf_calc"] * 1e6, 1)} µF; foi adotado 40 µF em polipropileno, com corte do LC em '
      f'{f(INV["fo_LC"] / 1e3, 2)} kHz. O circuito de [8] acrescenta *L*_{{1}} do lado da rede, de modo que o filtro real é um '
      f'LCL com ressonância em')
    eq('f_{res} = \\frac{1}{2π} \\sqrt{\\frac{L_{1} + L_{2}}{L_{1} L_{2} C_{4}}}')
    p(f'igual a {f(FL["f_res_LCL"] / 1e3, 2)} kHz, abaixo do cruzamento de 10 kHz da malha de corrente. A planta usada no projeto '
      f'não inclui *C*_{{4}} nem *L*_{{1}}; esse efeito é verificado na Seção V e na simulação.')

    h('V. Projeto do Controle')
    p('A Fig. 2 resume o controle. O compensador de tensão compara a amostra do barramento com 2,5 V; sua saída '
      '*v*_{cv} multiplica a amostra da rede (ganho 0,003215, cerca de 1 V de pico) e forma a referência senoidal de corrente '
      '*v*_{ri}. O compensador de corrente compara essa referência com *H*_{i}*i*_{L2} e gera o sinal modulante *v*_{ci}, comparado '
      'com duas portadoras triangulares de ±5 V e 20 kHz defasadas de 180°.')
    fig(FIG / 'controle.png', 'Diagrama de blocos do controle por corrente média.')
    sub('A. Malha de corrente')
    p(f'O sensor Hall de 50 A (0,04 V/A) e o amplificador diferencial (ganho 1,94) dão *H*_{{i}} = {f(C["Hi_proj"], 4)}, e o modulador '
      f'tem ganho 1/*V*_{{D}} com *V*_{{D}} = 5 V. A planta corrente/razão cíclica, avaliada no pico da senoide (*D* = *M*_{{min}}), é')
    eq('G_{i}(s) = \\frac{s C_{i} V_{imax} - I_{opk} D (R_{ci} C_{i} s + 1)}{s^{2} L_{f} C_{i} + D^{2} (R_{ci} C_{i} s + 1)}')
    p(f'Com cruzamento em *f*_{{ci}} = 2*f*_{{s}}/4 = 10 kHz, o laço sem compensador tem {f(C["Ai_dB"], 3)} dB e fase de '
      f'{f(C["P_graus"], 1)}°. Para margem de fase de 60°, o avanço necessário é {f(C["alfa_graus"], 1)}°, atendido pelo compensador '
      f'Tipo 2 com fator *K* = {f(C["K"], 1)}. O compensador e as relações de projeto são')
    eq('C(s) = \\frac{1 + s R_{2} C_{1}}{s R_{1} (C_{1} + C_{2} + s R_{2} C_{1} C_{2})}')
    eq('C_{2} = \\frac{1}{2π f_{c} G K R_{1}},  C_{1} = C_{2} (K^{2} - 1)')
    eq('R_{2} = \\frac{K}{2π f_{c} C_{1}}')
    cc, cp = C['comp_calc'], C['comp_psim']
    p(f'em que *G* é o ganho que leva o laço a 0 dB em *f*_{{c}}. Com *R*_{{1}} = 10 kΩ obtêm-se os valores da Tabela II. A Fig. 3 '
      f'mostra o laço com os valores calculados e com os do circuito PSIM de [8], que usa *H*_{{i}} = {f(C["Hi_psim"], 6)} '
      f'(2,5 V para *I*_{{opk}}) e componentes comerciais. Neste caso o cruzamento cai para {f(VI["psim"]["fc_Hz"] / 1e3, 2)} kHz, '
      f'com margem de {f(VI["psim"]["MF_graus"], 1)}°. Substituindo a planta pelo LCL com a corrente de *L*_{{2}} realimentada, o '
      f'cruzamento e a margem praticamente não mudam ({f(VI["psim"]["fc_LCL_Hz"] / 1e3, 2)} kHz e {f(VI["psim"]["MF_LCL_graus"], 1)}°). '
      f'Vista do lado do inversor, a ressonância de {f(FL["f_res_LCL"] / 1e3, 2)} kHz vem acompanhada de uma antirressonância muito '
      f'próxima, em 1/(2π√(*L*_{{1}}*C*_{{4}})) = {f(1 / (2 * 3.141592653589793 * (FL["L1"] * FL["C4"]) ** 0.5) / 1e3, 2)} kHz, e o par quase se '
      f'cancela no laço; a fase só se afasta de −180° no sentido favorável nessa região. Com controle analógico, sem atraso de '
      f'amostragem, isso é coerente com a estabilidade observada na simulação.')
    fig(CAL / 'bode_malha_corrente.png', 'Bode do laço de corrente: planta, laço com os valores calculados, com os do PSIM e com o filtro LCL.')
    sub('B. Malha de tensão')
    p('Como a malha de tensão é muito mais lenta, a malha de corrente é representada por 1/*H*_{i} [6]. A planta tensão do '
      'barramento/corrente do indutor apresentada em [8] é')
    eq('Z(s) = \\frac{(s C_{i} R_{ci} + 1)(s I_{opk} L_{f} + V_{imax} D)}{V_{imax} C_{i} s - D I_{opk} (s C_{i} R_{ci} + 1)}')
    p(f'em que um "j" impresso a mais no denominador foi interpretado como erro de digitação. *Z*(*s*) tem ganho CC negativo e '
      f'um polo no semiplano direito em {f(T["polo_SPD_rad_s"], 1)} rad/s, característico de um barramento alimentado por fonte '
      f'de corrente e descarregado por uma carga de potência constante. Com *H*_{{v}} = 2,5/400 e cruzamento em 20 Hz, um sexto de '
      f'120 Hz, o laço tem {f(T["Av_dB"], 3)} dB e fase de {f(T["P_graus"], 1)}°, e o compensador Tipo 2 com *K* = {f(T["K"], 0)} '
      f'garante 60°. Como há um polo instável em malha aberta, a margem de fase não basta: os polos de malha fechada foram '
      f'calculados e estão todos no semiplano esquerdo, tanto com os valores calculados quanto com os do PSIM.')
    vp = VV['psim']['fisico_0_5']
    p(f'No circuito PSIM a amostra do barramento entra na entrada não inversora do amplificador do compensador, ou seja, o erro é '
      f'*H*_{{v}}*V*_{{8}} − 2,5 V: mais tensão no barramento pede mais corrente injetada. Um balanço de potência médio mostra que '
      f'o ganho real da planta em média frequência é metade do de *Z*(*s*), pois a potência média é metade do produto dos picos. '
      f'Com essa correção, o laço do PSIM cruza em {f(vp["fc_Hz"], 1)} Hz com margem de {f(vp["MF_graus"], 1)}° e continua '
      f'estável (Fig. 4). Essa diferença explica parte do amortecimento observado nos degraus.')
    fig(CAL / 'bode_malha_tensao.png', 'Bode do laço de tensão: planta, laço da planilha e laço com o ganho físico da planta (0,5×).')
    tab('Compensadores Tipo 2 (R1 = 10 kΩ)', [
        ['Malha', 'R2', 'C1', 'C2', 'fc; MF'],
        ['Corrente, calculado', f'{f(cc["R2"] / 1e3, 2)} kΩ', f'{f(cc["C1"] * 1e9, 3)} nF', f'{f(cc["C2"] * 1e12, 1)} pF',
         f'{f(VI["projeto"]["fc_Hz"] / 1e3, 1)} kHz; {f(VI["projeto"]["MF_graus"], 1)}°'],
        ['Corrente, PSIM', f'{f(cp["R2"] / 1e3, 0)} kΩ', f'{f(cp["C1"] * 1e9, 1)} nF', f'{f(cp["C2"] * 1e12, 0)} pF',
         f'{f(VI["psim"]["fc_Hz"] / 1e3, 1)} kHz; {f(VI["psim"]["MF_graus"], 1)}°'],
        ['Tensão, calculado', f'{f(T["comp_calc"]["R2"] / 1e3, 2)} kΩ', f'{f(T["comp_calc"]["C1"] * 1e9, 1)} nF',
         f'{f(T["comp_calc"]["C2"] * 1e9, 2)} nF', f'{f(VV["projeto"]["planilha"]["fc_Hz"], 1)} Hz; {f(VV["projeto"]["planilha"]["MF_graus"], 1)}°'],
        ['Tensão, PSIM', f'{f(T["comp_psim"]["R2"] / 1e3, 0)} kΩ', f'{f(T["comp_psim"]["C1"] * 1e9, 0)} nF',
         f'{f(T["comp_psim"]["C2"] * 1e9, 0)} nF', f'{f(VV["psim"]["planilha"]["fc_Hz"], 1)} Hz; {f(VV["psim"]["planilha"]["MF_graus"], 1)}°'],
    ], [0.27, 0.16, 0.15, 0.14, 0.28])
    sub('C. Sincronismo com a rede')
    p('O diagrama de [8] prevê um PLL, mas o circuito de simulação usa diretamente a tensão da rede amostrada como forma da '
      'referência. Essa solução foi mantida como caso base: é simples e adequada a uma rede ideal, mas copia para a corrente '
      'qualquer distorção da tensão da rede, e por isso um PLL fica como melhoria para redes reais.')

    h('VI. Simulação no PLECS')
    g61 = ENS['ensaio61_psim']['grade']
    p(f'O circuito de [8] foi reproduzido no PLECS 5.0 (Fig. 5). O modelo foi escrito como texto a partir do arquivo-base fornecido, '
      f'por um script que lê os parâmetros calculados, e simulado pela interface XML-RPC do programa, com exportação dos sinais '
      f'em CSV e registro do hash do modelo, das opções e dos dados. Os amplificadores dos dois compensadores, o multiplicador e a '
      f'fonte de entrada foram implementados em um bloco C-Script com as mesmas funções de transferência do circuito, saturação '
      f'em ±5 V e anti-windup. As quatro amostras que entram no C-Script passam por um filtro de primeira ordem de '
      f'{f(S["f_filtro"] / 1e3, 0)} kHz, cinquenta vezes acima do cruzamento de 10 kHz da malha de corrente, que evita um laço algébrico '
      f'entre o C-Script e as chaves sem alterar a dinâmica dos compensadores. O solver foi o Radau, com passo máximo de '
      f'{f(S["solver"]["MaxStep"] * 1e6, 1)} µs e tolerância relativa de 10^{{−6}}; os sinais foram exportados a cada '
      f'{f(g61[0][2] * 1e6, 0)} µs em toda a simulação e a cada {f(g61[1][2] * 1e6, 1)} µs nas janelas de regime. As chaves têm '
      f'{f(S["Ron"] * 1e3, 0)} mΩ de resistência em condução, sem tempo morto nem perdas de comutação, os indutores são lineares e '
      f'a rede é ideal. A simulação de 1,2 s levou cerca de {f(M["ensaio61_psim"]["duracao_real_s"], 0)} s.')
    figlarga(CIRCUITO_PLECS, 'Circuito de simulação montado no PLECS 5.0. Acima, o estágio de potência com os medidores; abaixo, '
             'o controle ACMC em C-Script, o modulador PWM unipolar e as saídas exportadas para o script. Os rótulos ligam '
             'medidores, controle e comandos das chaves sem fios cruzando o desenho.')
    p('Na parte superior da Fig. 5 está o estágio de potência, com os nomes do circuito de referência sempre que possível: a fonte controlada '
      'Iin, o barramento formado por R5 e C1, a ponte MOS1 a MOS4, o filtro L2, R8, C4 e L1 e a rede Vrede. Os medidores I4, '
      'V8, VC1, VP2, I1, I8 e VP1 enviam seus sinais por rótulos (blocos Goto e From). Na parte inferior, o bloco C-Script '
      '"Controle" recebe a corrente de *L*_{2}, a tensão do barramento, a tensão da rede e a tensão de *C*_{1}, usada no modelo do '
      'gerador fotovoltaico, e devolve o sinal modulante *v*_{ci}, a corrente comandada da fonte de entrada, a saída *v*_{cv} do '
      'compensador de tensão e a referência de corrente. Os quatro comparadores formam os comandos g1 a g4 a partir de *v*_{ci} e '
      'das portadoras tri1 e tri2, e a coluna da direita reúne as dez saídas lidas pelo script. A seta da fonte Iin aponta para '
      'baixo porque o C-Script a comanda com sinal negativo: a corrente que de fato entra no barramento é a medida por I4, '
      'positiva no sentido do trilho positivo.')
    p('Alguns pontos do circuito de referência precisaram de interpretação e foram confirmados na simulação. Em [8] o sensor '
      'de corrente fica no retorno da ponte, antes do ramo de *C*_{4}; no PLECS o medidor I1 foi colocado em série com *L*_{2}, '
      'posição equivalente, pois os dois pontos são percorridos pela mesma corrente. O amplificador de saída do '
      'divisor do barramento é um seguidor, e a amostra entra na entrada não inversora do compensador de tensão; o compensador '
      'de corrente recebe a referência na entrada não inversora e a corrente medida na inversora, de modo que cada saída vale '
      'a entrada não inversora somada a *Z*_{f}/*R*_{1} vezes o erro. As duas portadoras são iguais, com a segunda atrasada de '
      'meio período, e cada perna recebe o sinal de um comparador e o seu complemento, o que produz a tensão de três níveis da '
      'modulação unipolar. O sentido da fonte de entrada foi conferido por um ensaio curto de 2 ms antes das simulações longas.')
    tab('Execuções no PLECS', [
        ['Ensaio', 'Simulado', 'Duração', 'Amostras'],
        ['6.1, valores do PSIM', '1,2 s', f'{f(M["ensaio61_psim"]["duracao_real_s"], 0)} s', str(M['ensaio61_psim']['amostras'])],
        ['6.1, valores calculados', '1,2 s', f'{f(M["ensaio61_projeto"]["duracao_real_s"], 0)} s', str(M['ensaio61_projeto']['amostras'])],
        ['6.2, gerador FV', '0,4 s', f'{f(M["ensaio62_fv"]["duracao_real_s"], 0)} s', str(M['ensaio62_fv']['amostras'])],
    ], [0.4, 0.18, 0.2, 0.22])
    sub('A. Degrau de potência na entrada')
    p(f'A corrente de entrada alterna entre 16,25 A (6500 W em 400 V) e 3,25 A (1300 W) em onda quadrada de 2 Hz, como no '
      f'circuito de referência. A Fig. 6 mostra a resposta com os componentes e ganhos do PSIM. Na redução de potência, a malha '
      f'de tensão demora a diminuir a corrente injetada e o barramento cai até {f(D["degrau_desce"]["V8_extremo_V"], 1)} V; no '
      f'aumento, sobe até {f(D["degrau_sobe"]["V8_extremo_V"], 1)} V. O material de referência mostra cerca de 355 V e 450 V. A '
      f'média móvel de 1/120 s volta à faixa de ±2 % de 400 V entre {f(min(ts), 0)} e {f(max(ts), 0)} ms após cada degrau.')
    p('As grandezas de regime foram medidas em janelas de três ciclos da rede: a DHT pela DFT até a 40ª harmônica, o fator de '
      'potência como a potência ativa injetada dividida pelo produto dos valores eficazes de tensão e corrente da rede, e a '
      'ondulação de 120 Hz como o valor pico a pico de V8 depois de uma média móvel de um período de comutação.')
    fig(FIG / 'ensaio61_completo.png', 'Degrau de potência na entrada (PLECS, valores do PSIM): corrente de entrada I4, tensão da rede VP1 e corrente injetada I8 (×5), e tensão do barramento V8.')
    p(f'As Figs. 7 e 8 detalham o regime com 20 % e 100 % da potência. Com 100 %, o barramento tem média de '
      f'{f(R100["V8_medio_V"], 1)} V e ondulação de 120 Hz de {f(R100["V8_ondulacao_120Hz_pp_V"], 1)} V pico a pico, próxima da '
      f'estimativa da Seção III. A corrente injetada tem {f(R100["I8_eficaz_A"], 2)} A eficazes, {f(R100["I8_pico_A"], 1)} A de pico, '
      f'DHT de {f(R100["DHT_I8_pct"], 2)} % e fator de potência {f(R100["FP"], 4)}, com atraso de {f(-R100["defasagem_fund_graus"], 1)}° '
      f'em relação à rede. Entram {f(R100["P_entrada_W"], 0)} W e são injetados {f(R100["P_injetada_W"], 0)} W; a diferença é a '
      f'perda nas resistências do modelo.')
    fig(FIG / 'ensaio61_detalhe_20.png', 'Detalhe em regime com 20 % da potência de entrada.')
    fig(FIG / 'ensaio61_detalhe_100.png', 'Detalhe em regime com 100 % da potência de entrada.')
    p(f'A corrente eficaz é maior que os {f(INV["Ioef"], 2)} A da Seção IV porque o ensaio injeta a potência de entrada, 6500 W '
      f'e não 6000 W, praticamente sem perdas: a parcela ativa vale {f(R100["P_injetada_W"], 0)} W/{f(INV["Voef"], 0)} V = '
      f'{f(R100["P_injetada_W"] / INV["Voef"], 1)} A. Somam-se a ela, em quadratura, cerca de {f(R100["Ic4_reativa_estimada_ef_A"], 1)} A '
      f'reativos absorvidos por *C*_{{4}}: como a malha controla a corrente de *L*_{{2}}, essa parcela aparece integralmente na '
      f'corrente injetada. '
      f'Com 20 % da potência ela pesa mais: a corrente injetada tem {f(R20["I8_eficaz_A"], 2)} A eficazes, atraso de '
      f'{f(-R20["defasagem_fund_graus"], 1)}° e fator de potência de apenas {f(R20["FP"], 3)}, com DHT de {f(R20["DHT_I8_pct"], 2)} %. '
      f'No material de referência a corrente I8 aparece em oposição de fase à tensão porque o medidor está orientado no sentido '
      f'contrário; aqui I8 é positiva no sentido de injeção.')
    p(f'O espectro (Fig. 10) é dominado pela terceira harmônica, efeito da ondulação de 120 Hz do barramento que passa pelo '
      f'compensador de tensão para a amplitude da referência. A ondulação de alta frequência em *L*_{{2}} ficou em '
      f'{f(R100["ondulacao_AF_iL2_pp_A"], 1)} A pico a pico no máximo da janela, contra os {f(INV["dIL"], 2)} A de projeto. A '
      f'diferença é esperada: o critério de [8] fixa a ondulação no pico da senoide, mas na modulação unipolar ela é máxima '
      f'quando a tensão da rede passa por metade da tensão do barramento, onde vale *V*_{{imax}}/(8*f*_{{s}}*L*_{{2}}) = '
      f'{f(EN["Vimax"] / (8 * INV["fs"] * FL["L2"]), 2)} A, valor que a simulação reproduz. O '
      f'índice de modulação máximo, que inclui a ondulação do sinal modulante, chegou a {f(R100["indice_modulacao_max"], 3)}. A Fig. 9 '
      f'mostra a tensão de três níveis entre as pernas e a filtragem da ondulação por *C*_{{4}} e *L*_{{1}}.')
    fig(FIG / 'ondulacao.png', f'Ondulação de alta frequência perto do pico da corrente com 100 % da potência: corrente em L2 e corrente injetada, e tensão VP2 entre as pernas da ponte.')
    fig(FIG / 'espectro.png', 'Harmônicas da corrente injetada em regime (porcentagem da fundamental).')
    p(f'Com os componentes e ganhos calculados (*H*_{{i}} = {f(C["Hi_proj"], 4)}) o comportamento é praticamente o mesmo: DHT de '
      f'{f(RP100["DHT_I8_pct"], 2)} % e FP de {f(RP100["FP"], 4)} com 100 %, e degraus um pouco maiores, até '
      f'{f(DP["degrau_desce"]["V8_extremo_V"], 1)} V e {f(DP["degrau_sobe"]["V8_extremo_V"], 1)} V, porque o compensador de tensão '
      f'calculado tem menor ganho em média frequência que o do PSIM.')
    p(f'A Fig. 11 mostra a saída do compensador de tensão, que define a amplitude da corrente injetada. Ela passa de cerca de '
      f'{f(R100["vcv_medio_V"], 2)} V com 100 % para {f(R20["vcv_medio_V"], 2)} V com 20 %, sem atingir a saturação de ±5 V, de modo que '
      f'o anti-windup não chega a atuar nesses ensaios. A ondulação de 120 Hz sobre *v*_{{cv}} é a origem da terceira harmônica.')
    fig(FIG / 'sinais_controle.png', 'Saída do compensador de tensão durante os degraus de potência, com os dois conjuntos de valores.')
    fig(FIG / 'comparacao_v8.png', 'Tensão do barramento nos degraus com os componentes e ganhos do PSIM e com os calculados.')
    sub('B. Comparação com as formas de onda de referência')
    p(f'A Tabela IV compara os resultados com uma leitura visual aproximada das formas de onda do material de referência, '
      f'que são figuras e não dados numéricos. A forma dos transitórios, os extremos do barramento, a amplitude da corrente '
      f'injetada e a ondulação de 120 Hz coincidem. A Fig. 12 sobrepõe a tensão do barramento obtida com os dois conjuntos de '
      f'compensadores: a diferença se limita a alguns volts nos extremos, o que indica que o arredondamento para valores '
      f'comerciais e a troca de *H*_{{i}} não alteram o comportamento de forma relevante.')
    tab('Comparação com o material de referência (degraus de potência)', [
        ['Grandeza', 'Referência (leitura aprox.)', 'PLECS, PSIM', 'PLECS, calculado'],
        ['Afundamento de V8 (V)', '≈ 355', f(D['degrau_desce']['V8_extremo_V'], 1), f(DP['degrau_desce']['V8_extremo_V'], 1)],
        ['Sobretensão de V8 (V)', '≈ 450', f(D['degrau_sobe']['V8_extremo_V'], 1), f(DP['degrau_sobe']['V8_extremo_V'], 1)],
        ['V8 com 100 % (V)', '≈ 390 a 410', f'{f(R100["V8_min_V"], 0)} a {f(R100["V8_max_V"], 0)}', f'{f(RP100["V8_min_V"], 0)} a {f(RP100["V8_max_V"], 0)}'],
        ['Pico de I8 com 100 % (A)', '≈ 40', f(R100['I8_pico_A'], 1), f(RP100['I8_pico_A'], 1)],
        ['Pico de I8 com 20 % (A)', '≈ 9', f(R20['I8_pico_A'], 1), f(RP20['I8_pico_A'], 1)],
    ], [0.34, 0.24, 0.2, 0.22])
    sub('C. Gerador fotovoltaico')
    p(f'As fontes de corrente foram substituídas por um modelo explícito de um diodo, sem resistências, ajustado aos quatro valores '
      f'do módulo de [8] (*V*_{{oc}} = {f(FV["Voc"], 0)} V, *I*_{{sc}} = {f(FV["Isc"], 1)} A, *V*_{{mp}} = {f(FV["Vmp"], 0)} V e '
      f'*I*_{{mp}} = {f(FV["Imp"], 2)} A):')
    eq('I = I_{sc} [1 - C_{a} (e^{V/(C_{b} V_{oc})} - 1)]')
    ca_m, ca_e = f'{FV["C1"]:.3e}'.split('e')
    p(f'com *C*_{{a}} = {f(float(ca_m), 3)}·10^{{{f(int(ca_e), 0)}}} e *C*_{{b}} = {f(FV["C2"], 5)} (Fig. 13). O modelo passa pelos quatro pontos, mas seu máximo de potência fica em '
      f'{f(FV["V_mpp_modelo"], 0)} V e {f(FV["P_mpp_modelo"], 0)} W, porque a curva informada é muito retangular para um diodo '
      f'sem resistência série. Como o barramento é regulado em 400 V e não há rastreamento de máxima potência, o gerador opera no '
      f'ponto informado. A Fig. 14 mostra o regime: barramento em {f(RFV["V8_medio_V"], 1)} V com {f(RFV["V8_ondulacao_120Hz_pp_V"], 1)} V '
      f'de ondulação, {f(RFV["P_injetada_W"], 0)} W injetados, DHT de {f(RFV["DHT_I8_pct"], 2)} % e FP de {f(RFV["FP"], 4)}. A '
      f'potência é um pouco menor que 6500 W porque a ondulação de tensão desloca o ponto de operação sobre a curva, que é côncava '
      f'perto de 400 V: a média da potência do próprio modelo com uma ondulação senoidal de {f(RFV["V8_ondulacao_120Hz_pp_V"], 1)} V '
      f'pico a pico em torno de 400 V dá {f(pot_media_fv(RFV["V8_ondulacao_120Hz_pp_V"]), 0)} W, próxima dos '
      f'{f(RFV["P_entrada_W"], 0)} W medidos na entrada.')
    fig(CAL / 'curva_fv.png', 'Curva corrente e potência do modelo do gerador fotovoltaico; o ponto marca (400 V; 16,25 A).')
    fig(FIG / 'ensaio62_fv.png', 'Regime com o gerador fotovoltaico (PLECS): corrente do gerador, tensão da rede e corrente injetada (×5), e tensão do barramento.')
    tab('Resultados do PLECS em regime (janelas de três ciclos)', [
        ['Grandeza', '6.1, 20 %', '6.1, 100 %', '6.2, FV'],
        ['V8 médio (V)', f(R20['V8_medio_V'], 1), f(R100['V8_medio_V'], 1), f(RFV['V8_medio_V'], 1)],
        ['Ondulação de V8 (Vpp)', f(R20['V8_ondulacao_120Hz_pp_V'], 1), f(R100['V8_ondulacao_120Hz_pp_V'], 1), f(RFV['V8_ondulacao_120Hz_pp_V'], 1)],
        ['I8 eficaz (A)', f(R20['I8_eficaz_A'], 2), f(R100['I8_eficaz_A'], 2), f(RFV['I8_eficaz_A'], 2)],
        ['DHT de I8 (%)', f(R20['DHT_I8_pct'], 2), f(R100['DHT_I8_pct'], 2), f(RFV['DHT_I8_pct'], 2)],
        ['Fator de potência', f(R20['FP'], 3), f(R100['FP'], 3), f(RFV['FP'], 3)],
        ['P entrada (W)', f(R20['P_entrada_W'], 0), f(R100['P_entrada_W'], 0), f(RFV['P_entrada_W'], 0)],
        ['P injetada (W)', f(R20['P_injetada_W'], 0), f(R100['P_injetada_W'], 0), f(RFV['P_injetada_W'], 0)],
    ], [0.4, 0.2, 0.2, 0.2])

    h('VII. Considerações Finais')
    p(f'O projeto do material de referência foi verificado e reproduzido: os valores de *C*_{{i}}, *L*_{{f}}, *C*_{{f}} e dos dois '
      f'compensadores conferem com o recálculo, e o circuito simulado no PLECS reproduziu as formas de onda de referência, com '
      f'barramento regulado em 400 V, afundamento e sobretensão nos degraus próximos dos mostrados ({f(D["degrau_desce"]["V8_extremo_V"], 0)} V '
      f'e {f(D["degrau_sobe"]["V8_extremo_V"], 0)} V) e corrente injetada com DHT abaixo de 5 % em potência nominal.')
    p('A verificação também mostrou pontos que o projeto não evidencia. O filtro real é um LCL com ressonância abaixo do '
      'cruzamento da malha de corrente, estável aqui porque a corrente do lado do inversor é realimentada e o controle é analógico; '
      'em uma implementação digital, o atraso de amostragem exigiria amortecimento ativo ou passivo. A corrente reativa do '
      'capacitor do filtro reduz o fator de potência em cargas leves (0,85 com 20 % da potência), o que pode ser corrigido '
      'realimentando a corrente da rede ou compensando essa corrente na referência. A malha de tensão tem planta instável em '
      'malha aberta e precisa ser verificada pelos polos de malha fechada, e seu ganho efetivo é metade do previsto por *Z*(*s*). '
      'O índice de modulação de 0,889 em 350 V deixa pouca margem no barramento mínimo.')
    p('As limitações dos resultados são as do modelo: chaves ideais sem tempo morto nem perdas de comutação, indutores lineares, '
      'rede ideal e gerador fotovoltaico sem rastreamento de máxima potência. Como continuação, sugerem-se um PLL no sincronismo, '
      'um algoritmo de MPPT no lugar da referência fixa de 400 V, o amortecimento do LCL e ensaios com rede distorcida.')
    return B


REFERENCIAS = [
    'L. Dixon, "Average current mode control of switching power supplies," Unitrode Application Note U-140, Texas Instruments, 1999.',
    'R. B. Ridley, "A new small-signal model for current-mode control," tese de doutorado, Virginia Polytechnic Institute and State University, Blacksburg, EUA, 1990.',
    'P. C. Todd, "UC3854 controlled power factor correction circuit design," Unitrode Application Note U-134, Texas Instruments, 1999.',
    'R. Teodorescu, M. Liserre e P. Rodríguez, Grid Converters for Photovoltaic and Wind Power Systems. Chichester: John Wiley and Sons, 2011.',
    'S. Bacha, I. Munteanu e A. I. Bratcu, Power Electronic Converters Modeling and Control: with Case Studies. Londres: Springer, 2014.',
    'N. X. Melo, "Conversor boost para mitigação de afundamentos de tensão em acionamentos de velocidade variável," dissertação de mestrado, Universidade Federal do Ceará, Fortaleza, 2007.',
    'E. M. M. Terán, "Sistema fotovoltaico de pequeno porte interligado à rede elétrica," dissertação de mestrado, Universidade Federal do Ceará, Fortaleza, 2012.',
    'R. P. Torrico-Bascopé, "Projeto de um inversor monofásico para injetar energia na rede elétrica," material didático da disciplina Eletrônica Industrial, Universidade Federal do Ceará, Fortaleza, 2026.',
]
