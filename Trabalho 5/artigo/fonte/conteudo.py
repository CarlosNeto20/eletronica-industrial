"""Conteudo autoral do artigo do Trabalho 5. Todo numero vem de parametros.json (P) ou de metricas.json (M).

As funcoes de formatacao usam virgula decimal. A secao de resultados exige metricas.json com os ensaios
citados; sem eles o script para, em vez de apresentar resultados inexistentes.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
MJ = json.loads((ROOT / 'resultados PLECS' / 'metricas.json').read_text(encoding='utf-8'))
M = MJ['ensaios']
ENS = json.loads((ROOT / 'simulação PLECS' / 'ensaios.json').read_text(encoding='utf-8'))
FIG = ROOT / 'artigo' / 'figuras'
CIRCUITO_PLECS = ROOT / 'simulação PLECS' / 'circuito.png'   # captura do modelo aberto no PLECS, se os autores a fizerem
VINS = (176, 220, 264)
for n in [f'sec5_{v}_{c}' for v in VINS for c in ('vazio', 'res', 'nl')] + [f'reg_{v}_{140 * k:04d}' for v in VINS for k in range(1, 10)]:
    assert n in M, f'metricas de {n} ausentes: rode as simulacoes e analisar_resultados.py'


def f(x, n=2):
    """Numero com virgula decimal, n casas e sinal de menos tipografico."""
    return f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


def v(sec, k):
    return P[sec][k]['v']


ES, TR, RE, IN, CO, NL, SI = (P[k] for k in ('especificacao', 'transformador', 'retificador', 'inversor', 'controle',
                                              'carga_nao_linear', 'simulacao'))
RV = MJ['RV']
S = {(vin, c): M[f'sec5_{vin}_{c}'] for vin in VINS for c in ('vazio', 'res', 'nl')}
REG = {vin: [M[f'sec5_{vin}_vazio']] + [M[f'reg_{vin}_{140 * k:04d}'] for k in range(1, 10)] + [M[f'sec5_{vin}_res']] for vin in VINS}
ISO = M.get('cnl_isolada_220')
CONV = MJ.get('convergencia')
vo_todos = [m['Vo_ef'] for vin in VINS for m in REG[vin]] + [S[(vin, 'nl')]['Vo_ef'] for vin in VINS]
erro_max = max(abs(x - 220) / 220 * 100 for x in vo_todos)
nl = [S[(vin, 'nl')] for vin in VINS]
sat = {vin: max(S[(vin, c)]['saturacao_pct'] for c in ('vazio', 'res', 'nl')) for vin in VINS}
VC = {vin: S[(vin, 'vazio')]['vc_1'] for vin in VINS}
EV = {vin: S[(vin, 'vazio')]['erro_v_1'] for vin in VINS}

ARQUIVO = 'Trabalho5_Condicionador_Serie_2kVA'
TITULO = 'Projeto e Simulação de um Condicionador de Tensão Alternada de 2 kVA com Compensação Série Aditiva'
AUTORES = ['Jonatas Manoel Assunção Felix (539729)', 'Jose Carlos Moreira de Brito Neto (536962)']
AFILIACAO = ['Departamento de Engenharia Elétrica, Universidade Federal do Ceará, Fortaleza, Brasil',
             'Eletrônica Industrial (TH0263), Prof. Dr. René Pastor Torrico-Bascopé, dezembro de 2026']
PALAVRAS = 'condicionador de tensão; compensação série; inversor PWM unipolar; compensador Tipo 3; carga não linear; PLECS.'
RESUMO = (
    'Este trabalho verifica o projeto de um condicionador monofásico de tensão alternada de 2 kVA, 220 V e 60 Hz, no qual um '
    'transformador de três enrolamentos fornece a maior parte da tensão de saída e um inversor em ponte completa, alimentado por '
    'um retificador a diodos a partir do terceiro enrolamento, soma em série a parcela que falta. Os cálculos do barramento, do filtro '
    'LC e do compensador Tipo 3 da malha de tensão foram refeitos, e o circuito de simulação de referência foi reproduzido no PLECS '
    'por edição direta do arquivo de modelo e executado por interface remota. Com a rede em 176, 220 e 264 V, a tensão eficaz da '
    f'carga ficou entre {f(min(vo_todos), 2)} e {f(max(vo_todos), 2)} V, a vazio, com carga resistiva de 0 a 1400 W e com a carga '
    f'não linear, com erro máximo de {f(erro_max, 2)} % e coeficiente de regulação abaixo de '
    f'{f(max(abs(r["RV_pct"]) for r in RV.values()) + 0.005, 2)} % em módulo. A carga não linear do circuito de referência absorveu '
    f'{f(min(m["Po"] for m in nl), 0)} a {f(max(m["Po"] for m in nl), 0)} W e {f(min(m["So"] for m in nl), 0)} a '
    f'{f(max(m["So"] for m in nl), 0)} VA, com fator de crista de {f(min(m["FC_iout"] for m in nl), 2)} a '
    f'{f(max(m["FC_iout"] for m in nl), 2)}.')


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
    p('Variações lentas da tensão da rede, como subtensões e sobretensões de longa duração, prejudicam equipamentos sensíveis e são '
      'tratadas por estabilizadores ou condicionadores de tensão alternada. As soluções clássicas, com transformadores de múltiplas '
      'derivações comutadas ou ferrorressonantes, regulam em degraus ou têm resposta lenta e distorcem a tensão com cargas não '
      'lineares [1]. Os condicionadores eletrônicos com compensação série processam apenas a diferença entre a tensão desejada e a '
      'tensão da rede: um transformador entrega a maior parte da potência diretamente à carga e um conversor estático gera somente a '
      'tensão de compensação, o que reduz a potência processada e as perdas [1]-[3].')
    p('Na literatura, a tensão de compensação é gerada por choppers CA com transformador série [4], por estruturas retificador-inversor '
      'que também corrigem o fator de potência da entrada [5] ou por conversores indiretos CA-CA com alimentação a jusante, nos quais '
      'o barramento CC é carregado a partir da própria saída [2], [3]. A variante estudada aqui, proposta no material da disciplina '
      '[6], é a mais simples: o barramento do inversor é alimentado por um retificador a diodos ligado a um terceiro enrolamento do '
      'transformador, de modo que o inversor só consegue somar tensão (compensação aditiva). Para também subtrair seria preciso um '
      'retificador controlado, capaz de devolver energia ao barramento [6].')
    p('O artigo refaz o dimensionamento de [6], aponta as divergências encontradas, reproduz o circuito de simulação de referência no '
      'PLECS e apresenta os ensaios pedidos: formas de onda de entrada e de saída para as três tensões de rede, a vazio, com carga '
      'resistiva e com carga não linear, e as curvas de regulação da tensão de saída.')

    h('II. Especificações e Topologia')
    p(f'O condicionador deve fornecer {f(ES["Vo"]["v"], 0)} V eficazes a {f(ES["fr"]["v"], 0)} Hz para tensões de rede entre '
      f'{f(ES["Vin_min"]["v"], 0)} e {f(ES["Vin_max"]["v"], 0)} V, com {f(ES["So"]["v"], 0)} VA e {f(ES["Po"]["v"], 0)} W, e '
      'alimentar carga não linear com fator de crista 3 [6]. A Fig. 1 mostra a topologia. O secundário direto (*N*_{s}) fica em série '
      'com o capacitor *C*_{1} do filtro do inversor, de modo que, com as polaridades indicadas, a tensão da carga é a soma')
    eq('v_{out} = v_{sec} + v_{comp}')
    p(f'O inversor só soma: com a rede mínima, o secundário direto fornece cerca de {f(TR["Vsec_direto_fig1_176"]["v"], 2)} V e o '
      f'inversor deve acrescentar {f(TR["Vinv_ideal_fig1_176"]["v"], 2)} V eficazes em fase; com a rede máxima, apenas '
      f'{f(TR["Vinv_ideal_fig1_264"]["v"], 0)} V. O circuito de simulação de [6] usa espiras 100:81:57, arredondamento das relações '
      f'{f(TR["relacao_direto_fig1"]["v"], 4)} e {f(TR["relacao_ret_fig1"]["v"], 4)} da Fig. 1 de [6]. Com 81 espiras, a parcela do '
      f'inversor a vazio passa a {f(TR["Vinv_ideal_A1_176"]["v"], 2)}, {f(TR["Vinv_ideal_A1_220"]["v"], 2)} e '
      f'{f(TR["Vinv_ideal_A1_264"]["v"], 2)} V para 176, 220 e 264 V. O retificador recebe 0,57 *v*_{{in}}, de 100 a 150 V.')
    figlarga(FIG / 'circuito.png', 'Topologia do condicionador com compensação série aditiva (redesenhada de [6]). O ponto médio '
             'da perna S3-S4 é o terminal Vout2; *v*_{sec} é medida entre Vout1 e o nó X e *v*_{comp} entre X e Vout2.')
    tab('Especificações e valores adotados', [
        ['Grandeza', 'Valor', 'Origem'],
        ['Tensão de entrada', '176 / 220 / 264 V', 'especificação'],
        ['Saída', f'220 V, 60 Hz, 2000 VA, 1400 W', 'especificação'],
        ['Carga resistiva plena', f'{f(ES["Ro"]["v"], 3)} Ω', '220²/1400'],
        ['Espiras T_31', '100 : 81 : 57', 'Fig. A.1 de [6]'],
        ['Dispersão e resistência', '0,1 mH e 1 mΩ por enrolamento', 'Fig. A.1 de [6]'],
        ['Magnetização', f'{f(TR["Lm"]["v"], 0)} H (primário)', 'Fig. A.1 de [6]'],
        ['Barramento C4 e R2', f'1880 µF e 75 mΩ', 'Fig. A.1 de [6]'],
        ['Filtro L2, C1, R5', '1,163 mH, 20 µF, 5 mΩ', 'Fig. A.1 de [6]'],
        ['Comutação', '20 kHz, PWM unipolar', 'especificação'],
        ['Carga não linear', '1,065 Ω; 2200 µF + 0,1 Ω; 65 Ω', 'Fig. A.1 de [6]'],
    ], [0.36, 0.38, 0.26])

    h('III. Dimensionamento dos Estágios de Potência')
    sub('A. Retificador e barramento')
    p(f'Com a rede mínima, o inversor entrega {f(RE["Po_inv"]["v"], 1)} W (76,67 V e 6,364 A) e, com rendimento de 0,9, o retificador '
      f'deve fornecer {f(RE["Pret"]["v"], 2)} W [6]. A planilha especifica ondulação de 10 % (p. 3), mas dimensiona com 12 % de '
      f'√2·100 V, isto é {f(RE["dV_12pct"]["v"], 3)} V, de modo que *V*_{{Cmax}} = {f(RE["VC_max"]["v"], 3)} V e *V*_{{Cmin}} = '
      f'{f(RE["VC_min"]["v"], 3)} V. O ângulo de condução e a capacitância são')
    eq('θ_{c} = \\frac{π}{2} − asen\\frac{V_{Cmin}}{V_{Cmax}}')
    eq('C = \\frac{P_{ret}(π − θ_{c})}{π f_{r} (V_{Cmax}^{2} − V_{Cmin}^{2})}')
    p(f'o que dá θ_{{c}} = {f(RE["theta_c"]["v"], 3)} rad, {f(RE["t_cond"]["v"] * 1e3, 3)} ms de condução e '
      f'*C* = {f(RE["C_bus_calc"]["v"] * 1e3, 3)} mF. Com pulso retangular, a corrente de carga equivalente é '
      f'{f(RE["Io_eq"]["v"], 3)} A, a de pico {f(RE["I_chg"]["v"], 2)} A, a eficaz no capacitor {f(RE["IC_ef"]["v"], 2)} A e, nos '
      f'diodos, {f(RE["ID_med"]["v"], 3)} A médios e {f(RE["ID_ef"]["v"], 3)} A eficazes; a tensão reversa máxima é '
      f'{f(RE["VD_rev_pk"]["v"], 1)} V. Esses esforços dependem da aproximação de pulso retangular. O circuito de [6] usa '
      f'C4 = 1880 µF, acima do calculado. O barramento varia, portanto, de cerca de {f(RE["Vbus_min"]["v"], 1)} a '
      f'{f(RE["Vbus_max"]["v"], 1)} V.')
    sub('B. Inversor e filtro LC')
    p('O indutor é dimensionado para ondulação de 30 % do pico da corrente (2,7 A), com o barramento máximo de 213 V e o índice de '
      'modulação mínimo adotado como hipótese, *M*_{min} = 0,22 [6]:')
    eq('L = \\frac{(V_{dcmax} − √2 V_{oinvmin}) 0,5 (1 + M_{min})}{2 f_{s} ΔI_{L}}')
    p(f'resultando em {f(IN["L_calc"]["v"] * 1e3, 3)} mH. O capacitor é escolhido para frequência de corte de *f*_{{s}}/20 = 1 kHz, '
      f'um décimo da frequência efetiva da modulação unipolar dividida por quatro, o que dá {f(IN["C_calc"]["v"] * 1e6, 2)} µF; '
      'a planilha adota 20 µF. Uma linha intermediária da p. 8 escreve *f*_{s}/40, que levaria a 87 µF e diverge da expressão final. '
      f'Com o par usado (1,163 mH e 20 µF), a ressonância fica em {f(IN["f0_LC"]["v"], 0)} Hz. O índice de modulação necessário a '
      f'vazio, sem quedas, é {f(IN["M_necessario_176"]["v"], 3)}, {f(IN["M_necessario_220"]["v"], 3)} e '
      f'{f(IN["M_necessario_264"]["v"], 3)} para 176, 220 e 264 V; com a rede máxima o inversor injeta só cerca de 6 V, abaixo do '
      '*M*_{min} usado no cálculo de *L*. A frase da p. 8 que associa a carga resistiva a 700 W conflita com a equação, '
      f'que dá {f(ES["Ro"]["v"], 3)} Ω para 1400 W.')
    sub('C. Carga não linear')
    p(f'O Anexo 02 de [6] define a carga não linear como uma ponte de diodos com resistor série no lado CA e capacitor em paralelo com '
      f'um resistor no lado CC, atribuindo as equações à NBR 15204: *V*_{{C}} = 1,22 *V*_{{o}} = {f(NL["Vc"]["v"], 1)} V, '
      f'*R*_{{s}} = 0,04 *V*_{{o}}²/*S*_{{o}} = {f(NL["Rs_eq"]["v"], 3)} Ω, *R*_{{1}} = *V*_{{C}}²/(0,66 *S*_{{o}}) = '
      f'{f(NL["Rcc_eq"]["v"], 3)} Ω e *C*_{{1}} = 7,5/(*f*_{{r}} *R*_{{1}}) = {f(NL["Ccc_eq"]["v"] * 1e3, 2)} mF. O circuito '
      'desenhado em [6] usa 1,065 Ω, 65 Ω e 2200 µF com ESR de 0,1 Ω; esta é a configuração simulada.')

    h('IV. Malha de Tensão com Compensador Tipo 3')
    p(f'A malha única mede a tensão instantânea total da carga com o divisor R6-R7 (1 MΩ e 13,03 kΩ), cujo ganho '
      f'{f(CO["Hv_psim"]["v"] * 1e3, 4)}·10^{{−3}} é próximo do valor de projeto *H*_{{v}} = 4/(√2·220) = '
      f'{f(CO["Hv"]["v"] * 1e3, 4)}·10^{{−3}}, e a compara com uma referência senoidal de 4 V de pico em fase com a rede. A Fig. 2 '
      'mostra o diagrama de blocos. A planta da planilha é o filtro LC com a carga resistiva plena e o barramento máximo, e o '
      'modulador tem ganho 1/5:')
    eq('G_{v}(s) = \\frac{V_{dcmax}}{L C s^{2} + \\frac{L}{R_{o}} s + 1}')
    p('Essa planta ignora a impedância do secundário em série, a carga não linear, a ondulação e a variação do barramento (que vai de '
      'cerca de 130 a 213 V) e o atraso do PWM. O compensador Tipo 3 da Fig. 7 de [6] tem a função')
    eq('C_{v}(s) = \\frac{(R_{1} + R_{3})(s + \\frac{1}{R_{2}C_{1}})(s + \\frac{1}{(R_{1}+R_{3})C_{3}})}{R_{1}R_{3}C_{2} s (s + \\frac{1}{R_{3}C_{3}})(s + \\frac{C_{1}+C_{2}}{R_{2}C_{1}C_{2}})}')
    fig(FIG / 'controle.png', 'Malha de tensão. O amplificador OP_AMP14 recebe *v*_{ref} na entrada não inversora, o que soma a '
        'própria referência à saída do compensador.')
    p(f'Com cruzamento em *f*_{{cv}} = 2*f*_{{s}}/8 = {f(CO["fcv"]["v"] / 1e3, 0)} kHz, a planta com modulador e sensor tem fase de '
      f'{f(CO["fase_planta_fcv"]["v"], 3)}° e ganho de {f(CO["ganho_planta_fcv_dB"]["v"], 3)} dB; o texto de [6] cita −33,23 dB em '
      f'outro trecho, mas o recálculo confirma {f(CO["ganho_planta_fcv_dB"]["v"], 2)} dB. Para 60° de margem é preciso um avanço de '
      f'{f(CO["avanco"]["v"], 2)}°, e *K* = 50 fornece {f(CO["avanco_K50"]["v"], 2)}°, com dois zeros em '
      f'{f(CO["fz"]["v"], 1)} Hz, polo na origem e dois polos em {f(CO["fp"]["v"] / 1e3, 2)} kHz. A Tabela II compara os '
      'componentes calculados com os da Fig. A.1 de [6], usados na simulação.')
    tab('Compensador Tipo 3: calculado e circuito de referência', [
        ['Componente', 'Calculado', 'Fig. A.1'],
        ['R1 (RIZ)', '10 kΩ', '10 kΩ'],
        ['R2 (RF)', f'{f(CO["R2_calc"]["v"] / 1e3, 2)} kΩ', '56 kΩ'],
        ['R3 (RIP)', f'{f(CO["R3_calc"]["v"], 1)} Ω', '180 Ω'],
        ['C1 (CFV2)', f'{f(CO["C1_calc"]["v"] * 1e9, 3)} nF', '3,9 nF'],
        ['C2 (C7)', f'{f(CO["C2_calc"]["v"] * 1e12, 1)} pF', '100 pF'],
        ['C3 (CI)', f'{f(CO["C3_calc"]["v"] * 1e9, 2)} nF', '22 nF'],
        ['Cruzamento', f'{f(CO["fc_calc"]["v"] / 1e3, 2)} kHz', f'{f(CO["fc_psim"]["v"] / 1e3, 2)} kHz'],
        ['Margem de fase', f'{f(CO["MF_calc"]["v"], 2)}°', f'{f(CO["MF_psim"]["v"], 2)}°'],
        ['Margem de ganho', f'{f(CO["MG_calc"]["v"], 1)} dB', f'{f(CO["MG_psim"]["v"], 1)} dB'],
        ['Ganho de malha em 60 Hz', f'{f(CO["ganho_malha_60Hz_calc_dB"]["v"], 1)} dB', f'{f(CO["ganho_malha_60Hz_psim_dB"]["v"], 1)} dB'],
    ], [0.4, 0.3, 0.3])
    p(f'A margem de fase de {f(CO["MF_calc"]["v"], 3)}° confere com os 60,558° de [6]. A planilha declara margem de ganho infinita, '
      f'mas a fase da malha compensada cruza −180° perto de {f(CO["f_MG_calc"]["v"] / 1e3, 1)} kHz, logo acima dos polos do '
      f'compensador, com margem de {f(CO["MG_calc"]["v"], 1)} dB (Fig. 3). Em 60 Hz o ganho de malha é de cerca de 31 dB. '
      'Como o OP_AMP14 soma *v*_{ref} ao comando, o compensador precisa cancelar a diferença entre essa parcela e o comando '
      'realmente necessário, o que deixa um pequeno erro que cresce com a tensão da rede (Seção VI-B). O divisor R6-R7 da '
      f'Fig. A.1 fixa o alvo em 4/(√2·{f(CO["Hv_psim"]["v"] * 1e3, 4)}·10^{{−3}}) = {f(4 / (2 ** 0.5 * CO["Hv_psim"]["v"]), 2)} V.')
    fig(FIG / 'bode.png', 'Diagramas de Bode da malha sem compensador, do compensador e da malha compensada (calculado e Fig. A.1).')

    h('V. Modelo no PLECS')
    p('O circuito da Fig. A.1 de [6] foi descrito por um gerador em Python que escreve diretamente o arquivo .plecs (formato 5.0), '
      'a partir de um arquivo de parâmetros comum aos cálculos, com roteamento ortogonal dos fios e conferência da netlist. O '
      'transformador é o bloco ideal de três enrolamentos com indutância de magnetização de 6 H, mais indutores de dispersão e '
      'resistores por enrolamento. A corrente inicial de magnetização é a de regime para a rede ligada em fase zero, o que evita '
      'nível CC persistente na corrente de entrada. As chaves e diodos são ideais (1 mΩ, sem queda direta nem tempo morto). Os '
      'amplificadores OP_AMP1 e OP_AMP14 estão num bloco C-Script com a função *C*_{v}(s) da Seção IV, saída limitada a ±5 V e '
      'integrador congelado durante a saturação (anti-windup), recurso ausente em [6]. A medição passa por um filtro de primeira '
      'ordem de 500 kHz, que evita o laço algébrico do bloco e fica muito acima do cruzamento de 5 kHz. As portadoras vão de −5 a 5 V em 20 kHz, defasadas de '
      '180°, e comandam as pernas pela mesma lógica de [6], o que produz a tensão de três níveis da Fig. 10. As cargas são '
      'escolhidas por chaves ideais mantidas abertas ou fechadas em cada ensaio, e a vazio ambas ficam abertas.')
    p(f'Cada ensaio dura {f(SI["TimeSpan"]["v"], 1)} s com o solver Radau de passo variável, passo máximo de 2 µs e tolerância '
      f'relativa de 10^{{−5}}. O barramento e o capacitor da carga não linear partem de tensões próximas às de regime, e as '
      f'métricas usam a janela de 0,4 a 0,5 s (seis ciclos inteiros). Em todos os casos o valor eficaz de *v*_{{out}} em cada '
      'ciclo da janela difere da média em menos de 0,1 % e a potência de entrada em menos de 0,5 %. Os 38 casos foram executados '
      'pela interface XML-RPC do PLECS, cada um com CSV, retorno nativo e registro de execução com hashes do modelo e do resultado.'
      + (f' Repetido com passo máximo de 0,5 µs e tolerância de 10^{{−6}}, o caso de 176 V com carga não linear mudou '
         f'{f(abs(CONV["Vo_ef"]["passo_menor"] - CONV["Vo_ef"]["padrao"]), 3)} V em *V*_{{o}} e '
         f'{f(abs(CONV["Po"]["passo_menor"] - CONV["Po"]["padrao"]), 1)} W em *P*_{{o}}.' if CONV else ''))

    p('As Figs. 4 e 5 mostram os esquemas como o PLECS os carrega. No modelo completo, as saídas numeradas à direita são as '
      'colunas gravadas em cada CSV. O modelo auxiliar liga a carga não linear a uma fonte senoidal ideal de 220 V, para medir '
      'sua potência sem o condicionador.')
    figlarga(FIG / 'plecs_estabilizador.png', 'Modelo completo no PLECS (estabilizador_serie.plecs), gerado por script a partir da '
             'Fig. A.1 de [6]: rede e transformador T31 à esquerda, retificador e barramento C4, ponte de MOSFETs com L2, R5 e C1, '
             'cargas selecionáveis por Sw_R e Sw_NL à direita, moduladores e bloco C-Script de controle embaixo e as 14 saídas '
             'gravadas nos CSVs.')
    fig(FIG / 'plecs_carga_nao_linear.png', 'Modelo auxiliar com a carga não linear da Fig. A.1 de [6] (Rs, ponte de diodos, '
        'R12 com C3 e R10) alimentada por fonte senoidal ideal de 220 V.')

    h('VI. Resultados de Simulação')
    sub('A. Formas de onda de entrada e de saída (Seções 5.1 a 5.3)')
    p('As Figs. 6 a 8 mostram, para cada tensão de rede, a tensão e a corrente no primário e na carga a vazio, com carga resistiva '
      'plena e com a carga não linear, nos dois últimos ciclos simulados. A Tabela III reúne os valores medidos.')
    linhas = [['Rede, carga', 'Iin (A)', 'Pin (W)', 'Vo (V)', 'Io (A)', 'Po (W)', 'So (VA)', 'FC']]
    rot = dict(vazio='vazio', res='resistiva', nl='não linear')
    for vin in VINS:
        for c in ('vazio', 'res', 'nl'):
            m = S[(vin, c)]
            assert abs(m['Vin_ef'] - vin) < 0.05, (vin, c, m['Vin_ef'])
            linhas.append([f'{vin} V, {rot[c]}', f(m['Iin_ef'], 2), f(m['Pin'], 0), f(m['Vo_ef'], 2),
                           f(m['Io_ef'], 2), f(m['Po'], 0), f(m['So'], 0), '-' if m['FC_iout'] is None else f(m['FC_iout'], 2)])
    tab('Valores eficazes e potências medidos no PLECS (janela de 0,4 a 0,5 s)', linhas,
        [0.25, 0.1, 0.1, 0.125, 0.1, 0.1, 0.115, 0.085])
    a176, a264 = S[(176, 'res')], S[(264, 'res')]
    p(f'A vazio, a corrente de entrada é só a de magnetização mais a corrente reativa do filtro refletida, cerca de '
      f'{f(S[(176, "vazio")]["Iin_ef"], 2)} a {f(S[(264, "vazio")]["Iin_ef"], 2)} A. Com carga resistiva plena, a tensão da carga '
      f'fica em {f(a176["Vo_ef"], 2)}, {f(S[(220, "res")]["Vo_ef"], 2)} e {f(a264["Vo_ef"], 2)} V e a corrente de entrada acompanha a '
      f'potência: {f(a176["Iin_ef"], 2)} A com 176 V e {f(a264["Iin_ef"], 2)} A com 264 V. A distorção harmônica de *v*_{{out}} '
      f'ficou abaixo de {f(max(S[k]["THD_vout_pct"] for k in S) + 0.005, 2)} % em todos os casos.')
    p(f'A corrente de entrada soma a corrente da carga refletida pelo secundário direto e os pulsos de carga do capacitor C4, '
      'refletidos pelo enrolamento do retificador; esses pulsos aparecem perto do pico de *v*_{in}. Quanto menor a rede, maior a '
      f'parcela processada pelo inversor e mais pronunciados os pulsos: o fator de potência da entrada com carga resistiva plena '
      f'vale {f(a176["FP_in"], 3)}, {f(S[(220, "res")]["FP_in"], 3)} e {f(a264["FP_in"], 3)} para 176, 220 e 264 V. O rendimento '
      f'do modelo idealizado fica acima de {f(100 * min(S[(vin, "res")]["rendimento"] for vin in VINS), 1)} %.')
    p(f'A Fig. 9 mostra a soma das tensões com carga resistiva: a componente fundamental de *v*_{{comp}} vale '
      f'{f(a176["Vcomp_1"], 1)}, {f(S[(220, "res")]["Vcomp_1"], 1)} e {f(a264["Vcomp_1"], 1)} V para 176, 220 e 264 V, defasada '
      f'de {f(a176["fase_vcomp_vin"], 1)}°, {f(S[(220, "res")]["fase_vcomp_vin"], 1)}° e {f(a264["fase_vcomp_vin"], 1)}° da rede, '
      f'enquanto *v*_{{sec}} cai com a carga pelas quedas na dispersão e nas resistências do transformador. O barramento médio vale '
      f'{f(a176["Vdc_med"], 1)}, {f(S[(220, "res")]["Vdc_med"], 1)} e {f(a264["Vdc_med"], 1)} V, com ondulação de '
      f'{f(a176["Vdc_pp"], 1)}, {f(S[(220, "res")]["Vdc_pp"], 1)} e {f(a264["Vdc_pp"], 1)} V de pico a pico. Com 176 V, o índice de '
      f'modulação de pico chega a {f(a176["M_pk"], 3)} e o comando sem limite ultrapassa ±5 V em {f(a176["saturacao_pct"], 1)} % '
      'do tempo, pela ondulação de comutação somada ao sinal de 60 Hz; a tensão da carga não é afetada.')
    for vin, sec in ((176, '51'), (220, '52'), (264, '53')):
        figlarga(FIG / f'secao{sec}.png', f'Seção 5.{sec[1]}: entrada de {vin} V eficazes. Em cima, *v*_{{in}} e *i*_{{in}} '
                 '(primário); embaixo, *v*_{out} e *i*_{out} (carga). Colunas: a vazio, carga resistiva plena e carga não linear.')
    figlarga(FIG / 'soma_tensoes.png', 'Soma das tensões com carga resistiva plena: secundário direto *v*_{sec}, tensão do inversor '
             '*v*_{comp} e tensão da carga *v*_{out} = *v*_{sec} + *v*_{comp}.')
    n176, n220, n264 = nl
    p(f'Com a carga não linear, a corrente da carga é pulsada, com pico de {f(n176["Io_pk"], 1)} a {f(n264["Io_pk"], 1)} A e fator '
      f'de crista entre {f(min(m["FC_iout"] for m in nl), 2)} e {f(max(m["FC_iout"] for m in nl), 2)}, abaixo do valor 3 da '
      f'especificação. A potência ativa medida na entrada CA da carga foi de {f(n176["Po"], 0)}, {f(n220["Po"], 0)} e '
      f'{f(n264["Po"], 0)} W e a aparente de {f(n176["So"], 0)}, {f(n220["So"], 0)} e {f(n264["So"], 0)} VA, com fator de potência '
      f'de {f(n220["FP_out"], 3)}. A diferença em relação a 1400 W vem dos componentes da Fig. A.1, mais conservadores que os das '
      'equações do Anexo 02: com 65 Ω no lado CC em vez de 54,6 Ω, a potência dissipada é menor.'
      + (f' A mesma carga alimentada por fonte senoidal ideal de 311 V de pico e 60 Hz absorveu {f(ISO["P"], 0)} W e '
         f'{f(ISO["S"], 0)} VA, com fator de crista de {f(ISO["FC"], 2)} e {f(ISO["Vdc_nl"], 1)} V no barramento CC. Com o '
         f'condicionador, a tensão CC da carga sobe para {f(min(m["Vdc_nl_med"] for m in nl), 1)} a '
         f'{f(max(m["Vdc_nl_med"] for m in nl), 1)} V, porque a malha reforça o pico da tensão durante os pulsos de corrente, '
         'e a potência aumenta na mesma proporção.' if ISO else '')
      + f' A tensão da carga manteve {f(n176["Vo_ef"], 2)}, {f(n220["Vo_ef"], 2)} e {f(n264["Vo_ef"], 2)} V, com distorção de '
      f'{f(n176["THD_vout_pct"], 2)}, {f(n220["THD_vout_pct"], 2)} e {f(n264["THD_vout_pct"], 2)} %.')
    fig(FIG / 'pwm.png', 'Detalhe em torno do pico, com 220 V e carga resistiva plena: tensão de três níveis entre as pernas '
        '(*v*_{ab}), tensão filtrada *v*_{comp}, corrente no indutor e corrente da carga.')
    sub('B. Curvas de regulação (Seção 5.4)')
    p('As curvas foram levantadas com carga resistiva *R* = 220²/*P* para *P* de 0 a 1400 W em passos de 140 W, totalizando 33 '
      'pontos. Os pontos de 0 e 1400 W são os ensaios das Seções 5.1 a 5.3. A sequência da p. 16 de [6] termina em 1000 W, '
      'valor que quebra a progressão; usou-se 1400 W. O eixo horizontal é a potência ativa medida na carga. A Fig. 11 mostra '
      'as três curvas e o erro estático, definido como 100 (*V*_{o} − 220)/220.')
    eq('RV = \\frac{V_{o,vazio} − V_{o,plena}}{V_{o,plena}} 100 %')
    fig(FIG / 'regulacao.png', 'Curvas de regulação *V*_{o} = *f*(*P*_{o}) com carga resistiva para as três tensões de rede '
        '(acima) e erro estático em relação a 220 V (abaixo).')
    linhas = [['Vin (V)', 'Vo vazio (V)', 'Vo plena (V)', 'RV (%)', 'erro máx. (%)']]
    for vin in VINS:
        r = RV[str(vin)]
        em = max(abs(m['erro_pct']) for m in REG[vin])
        linhas.append([str(vin), f(r['Vo_vazio'], 3), f(r['Vo_plena'], 3), f(r['RV_pct'], 3), f(em, 3)])
    tab('Regulação com carga resistiva', linhas, [0.16, 0.22, 0.22, 0.18, 0.22])
    p(f'Em toda a faixa, a tensão eficaz da carga se afasta de 220 V em no máximo {f(erro_max, 2)} %, e o coeficiente de regulação '
      f'vale {f(RV["176"]["RV_pct"], 3)}, {f(RV["220"]["RV_pct"], 3)} e {f(RV["264"]["RV_pct"], 3)} % para 176, 220 e 264 V. O '
      'sinal negativo indica que a tensão sobe ligeiramente com a carga. A malha compensa a variação da rede, que muda a parcela '
      'do secundário direto, e a queda no transformador. O erro que resta cresce com a tensão de entrada: com 176 V o comando '
      f'necessário tem amplitude de cerca de {f(VC[176], 2)} V, próxima dos 4 V de *v*_{{ref}} somados pelo OP_AMP14, e o erro '
      f'é quase nulo; com 264 V o comando necessário cai para {f(VC[264], 2)} V, o compensador precisa cancelar quase toda a '
      f'parcela de *v*_{{ref}} e, como sua fase em 60 Hz não é exatamente −90°, o erro *v*_{{ref}} − *v*_{{m}} '
      f'({f(EV[264] * 1e3, 0)} mV de pico) tem uma componente em fase que eleva *v*_{{m}} em cerca de 0,3 %. Mesmo assim o desvio '
      'fica muito abaixo das faixas usuais de regulação de estabilizadores.')

    h('VII. Conclusões')
    p('O projeto do condicionador de [6] foi verificado e o circuito de referência foi reproduzido no PLECS. Os valores de *C*, '
      '*L*, do capacitor do filtro e do compensador Tipo 3 conferem com o recálculo. As divergências encontradas foram a '
      'ondulação de 10 % ou 12 %, o ganho de −33,23 dB citado no texto, a expressão intermediária com *f*_{s}/40, a menção a 700 W, '
      'a sequência de potências terminada em 1000 W e a margem de ganho infinita, que na verdade é de cerca de 23 dB. Nenhuma '
      'delas altera o circuito simulado.')
    p(f'Nas simulações, o inversor somou a parcela necessária em fase com a rede e manteve a tensão da carga a menos de '
      f'{f(erro_max, 2)} % de 220 V para rede de 176 a 264 V, a vazio, com carga resistiva de até 1400 W e com a carga não linear, '
      'com distorção de tensão baixa. Com a rede mínima o comando opera perto do limite de ±5 V, o que deixa pouca margem para '
      'subtensões mais profundas ou para um barramento menor. A carga não linear do circuito de referência absorve cerca de '
      f'{f(n220["Po"], 0)} W e {f(n220["So"], 0)} VA, com fator de crista de {f(n220["FC_iout"], 2)}, abaixo dos 1400 W e do fator '
      '3 especificados.')
    p('Os resultados valem para o modelo idealizado e não foram confirmados em bancada. Chaves e diodos têm 1 mΩ, sem queda '
      'direta, sem perdas de comutação e sem tempo morto; o transformador é linear, sem saturação e sem perdas no núcleo; a rede '
      'não tem impedância; os amplificadores operacionais são representados só pela função de transferência com saída limitada, '
      'sem taxa de subida nem tensão de offset. Por isso o rendimento acima de 99,7 % conta apenas as perdas nas resistências do '
      'modelo. O anti-windup e o filtro de medição foram acrescentados ao circuito de [6], e a detecção de cruzamento por zero do '
      'bloco de controle foi desligada para que o solver não parasse na ondulação de comutação junto ao limite de ±5 V; os '
      'instantes de comutação continuam detectados pelos comparadores. O compensador e a carga não linear usam os componentes da '
      'Fig. A.1, e o último patamar da Seção 5.4 foi 1400 W, não 1000 W.')
    p('Como continuação, sugerem-se ensaios com afundamentos e degraus de carga, um modelo do transformador com núcleo saturável '
      'e a versão com retificador controlado, capaz de também subtrair tensão.')
    return B


REFERENCIAS = [
    'C. A. Petry, "Estabilizadores de tensão alternada para alimentação de cargas não-lineares: estudo de variações topológicas e '
    'métodos de controle," tese de doutorado, Universidade Federal de Santa Catarina, Florianópolis, 2005.',
    'T. B. Soeiro, "Estudo de um condicionador de tensão alternada com compensação série, utilizando um conversor indireto CA-CA '
    'com alimentação a jusante," dissertação de mestrado, Universidade Federal de Santa Catarina, Florianópolis, 2007.',
    'T. B. Soeiro, C. A. Petry, L. A. C. Lopes e A. J. Perin, "High-efficiency line conditioners with enhanced performance for '
    'operation with non-linear loads," IEEE Trans. Ind. Electron., vol. 59, no. 1, pp. 412-421, jan. 2012.',
    'B.-D. Min e B.-H. Kwon, "Novel PWM line conditioner with fast output voltage control," IEE Proc. Electr. Power Appl., '
    'vol. 145, no. 2, pp. 85-91, mar. 1998.',
    'T. W. Kim, J. H. Choi e B. H. Kwon, "High-performance line conditioner with output voltage regulation and power factor '
    'correction," IEE Proc. Electr. Power Appl., vol. 151, no. 1, pp. 91-97, jan. 2004.',
    'R. P. Torrico-Bascopé, "Projeto de um condicionador de tensão alternada de 2 kVA e 60 Hz com compensação série aditiva," '
    'material didático da disciplina Eletrônica Industrial, Universidade Federal do Ceará, Fortaleza, 2026.',
]
