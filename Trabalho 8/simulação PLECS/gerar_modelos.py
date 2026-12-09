"""Gera o modelo PLECS 5.0 do Trabalho 8 por edicao direta do texto .plecs (adaptado do Trabalho 7).

Nao simula nada em Python. Le desenvolvimento/calculos/parametros.json, copia o cabecalho de
exemplo.plecs (que permanece intacto) e grava boost_pfc_completo.plecs, modelos.json (colunas
exportadas) e ensaios.json (matriz lida por resultados PLECS/executar_ensaios.py). ASCII e CRLF.
Uso: python "simulação PLECS/gerar_modelos.py"

Netlist adotada a partir da Fig. 14 (PSIM):
  Rede: Vin senoidal de 60 Hz com amplitude sqrt(2)*Vrms (248 V de pico no caso de 176 V); VP2 mede a rede e
    Iin (Am_Iin) a corrente de entrada (na Fig. 15 o professor exibe IV1*3, a corrente vezes 3).
  Ponte: D4 e D7 formam a perna ligada ao terminal positivo da rede (via Iin); D8 e D9 a perna ligada ao outro
    terminal. Catodos de D4 e D8 no trilho positivo, anodos de D7 e D9 no trilho negativo (terra). Diodos ideais.
  Boost: trilho positivo -> IL1 (Am_IL) -> L1 = Lb -> ISEN2 (o sensor 0,039 e o ganho ISEN2 sobre a leitura de
    Am_IL) -> no da chave. MOS3 (Ron = 15 mOhm, como no PSIM) do no da chave ao trilho negativo, com Id em serie
    no PSIM (aqui a corrente da chave nao e exportada). I4 (Am_ID) -> D10 (Vf = 0,7 V) -> barramento Vo.
  Saida: R8 = 25 mOhm em serie com C4 = 3760 uF (Am_IC mede a corrente desse ramo) do barramento ao trilho
    negativo; Vo (Vm_Vo) mede o barramento; Io (Am_Io) mede a corrente da carga; R9 = 45,7 ohm fixa e
    R10 = 45,7 ohm em serie com MOS6, comandada por VSQ3 (onda quadrada 0/1, 2 Hz, razao 0,5): carga plena de
    0 a 0,25 s, 50 % de 0,25 a 0,5 s e assim por diante. VSEN2 (0,00625) amostra a tensao da carga (= Vo).
  Controle (sentidos confirmados na imagem da Fig. 14, amplificadores ideais com saturacao em +-15 V):
    - OP_AMP1 (compensador de tensao): R13 = 10 k de VSEN2 ate a entrada inversora, VDC2 = 2,5 V na nao inversora,
      R14 + C5 em paralelo com C6 na realimentacao; R15 e apenas carga da saida. vcv = Vref + Zf/R1*(Vref - Hv*Vo).
    - Vsample (1 V, 60 Hz, fase da rede) -> ABS1 -> multiplicador: vref_i = vcv*|vsample|. A amostra tem amplitude
      fixa, sem compensacao da tensao eficaz da rede.
    - OP_AMP14 (compensador de corrente): R16 = 10 k de ISEN2 ate a entrada inversora (R17 = 100 k e so carga do
      sensor), vref_i na nao inversora, R18 + C7 em paralelo com C8. vci = vref_i + Zf/R1*(vref_i - Hi*iL);
      R19 e carga da saida.
    - COMP3: vci na entrada + e a portadora VTRI3 (0 a 5 V, 20 kHz, triangular simetrica) na entrada -; a saida
      Vpwm1 comanda MOS3 (R21 e carga). Mais corrente pedida -> vci maior -> razao ciclica maior.
    - Os dois amplificadores sao C-Scripts identicos: entradas 1 = inversora e 2 = nao inversora, saida
      y = v+ + Zf/R1*(v+ - v-), Zf/R1 = (s + wz)/(R1*C2*s*(s + wp)), wz = 1/(R2*C1), wp = (C1 + C2)/(R2*C1*C2),
      limitada a +-Vsat com integrador congelado na saturacao (anti-windup). As duas entradas passam por um filtro
      numerico de primeira ordem em 500 kHz (25 vezes fs), para que a saida dependa so de estados e nao haja laco
      algebrico com o multiplicador e o comparador.
"""
from pathlib import Path
import json, math, re

ROOT = Path(__file__).resolve().parents[1]
SIM = Path(__file__).resolve().parent
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
S = P['simulacao']
BASE = SIM / 'exemplo.plecs'


def q(s):
    t = json.dumps(str(s), ensure_ascii=True)
    assert t.isascii()
    return t


def par(k, v):
    return f'Parameter {{ Variable {q(k)} Value {q(v)} Show off }}'


def D(comp, term, *pts):
    """Destino de um fio: pino (comp, term), opcionalmente precedido de pontos de dobra."""
    return dict(p=list(pts), d=(comp, term))


def trilho(y, paradas, pre=()):
    """Barra horizontal na altura y. paradas = [(x, [destinos]), ...]; em cada x os destinos saem da barra na
    vertical (ou seguem reto, se estiverem na mesma altura)."""
    x, dests = paradas[0]
    pts = list(pre) + [(x, y)]
    filhos = [D(*d) if isinstance(d, tuple) else d for d in dests]
    if len(paradas) > 1:
        filhos.append(trilho(y, paradas[1:]))
    if len(filhos) == 1:
        f = filhos[0]
        return dict(f, p=pts + f['p'])
    return dict(p=pts, b=filhos)


def pinos_arvore(no):
    if 'd' in no:
        return [no['d']]
    return [p for f in no['b'] for p in pinos_arvore(f)]


def texto_arvore(no):
    s = ('Points [' + '; '.join(f'{x}, {y}' for x, y in no['p']) + '] ') if no['p'] else ''
    if 'd' in no:
        return s + f'DstComponent {q(no["d"][0])} DstTerminal {no["d"][1]}'
    return s + ' '.join('Branch { ' + texto_arvore(f) + ' }' for f in no['b'])


class Modelo:
    """Modelo PLECS montado como texto. A topologia (nos eletricos e ligacoes de sinal) e declarada com no() e
    sinal(); o desenho (posicoes, fios com pontos de dobra e rotulos Goto/From) com fio(), para() e de().
    verificar() confere que o desenho realiza exatamente a topologia declarada."""

    def __init__(self, nome, init):
        self.nome, self.init = nome, init
        self.pos, self.comp, self.tipos, self.nets, self.sigs, self.saidas = {}, [], {}, {}, {}, []
        self.rotas, self.notas, self.tags = [], [], {}

    def add(self, tipo, nome, x, y, params=None, direcao='right', virado=False, mostrar=True, rotulo='south'):
        assert nome not in self.tipos, nome
        self.tipos[nome] = (tipo, params or {})
        self.pos[nome] = (int(x), int(y))
        self.comp.append(f'Component {{ Type {tipo} Name {q(nome)} Show {"on" if mostrar else "off"} '
                         f'Position [{int(x)}, {int(y)}] Direction {direcao} Flipped {"on" if virado else "off"} '
                         f'LabelPosition {rotulo} ' + ' '.join(par(k, v) for k, v in (params or {}).items()) + ' }')

    def nota(self, x, y, *linhas):
        html = '<html><body>' + ''.join(f'<p align="center">{l}</p>' for l in linhas) + '</body></html>'
        self.notas.append(f'Annotation {{ Name {q(html)} Position [{int(x)}, {int(y)}] }}')

    def no(self, nome, *pinos):
        self.nets.setdefault(nome, []).extend(pinos)

    def sinal(self, origem, *destinos):
        self.sigs.setdefault(origem, []).extend(destinos)

    def saida(self, nome, origem, tag, x, y):
        idx = len(self.saidas) + 1
        self.saidas.append((idx, nome))
        self.add('Output', nome, x, y, dict(Index=idx, Width=-1), rotulo='east')
        self.sinal(origem, (nome, 1))
        self.de(tag, x - 55, y, (nome, 1))

    def fio(self, tipo, origem, arvore):
        self.rotas.append((tipo, origem, arvore))

    def para(self, tag, x, y, origem, *pts):
        """Goto: leva o sinal do pino origem ao rotulo tag (bloco em x, y; entrada a esquerda)."""
        nome = f'Goto_{tag}'
        self.add('Goto', nome, x, y, dict(Tag=tag, Visibility=2), mostrar=False)
        self.tags.setdefault(tag, [None, []])[0] = nome
        self.fio('Signal', origem, D(nome, 1, *pts))

    def de(self, tag, x, y, destino, *pts):
        """From: le o rotulo tag (bloco em x, y; saida a direita) e liga ao pino destino."""
        k = sum(1 for n in self.tipos if n.startswith(f'From_{tag}_')) + 1
        nome = f'From_{tag}_{k}'
        self.add('From', nome, x, y, dict(Tag=tag, Visibility=2), mostrar=False)
        self.tags.setdefault(tag, [None, []])[1].append(nome)
        self.fio('Signal', (nome, 1), D(*destino, *pts))

    def terminais(self, nome):
        tipo, p = self.tipos[nome]
        if tipo in ('ACVoltageSource', 'Resistor', 'Inductor', 'Capacitor', 'Diode', 'Gain', 'Abs'):
            return [1, 2]
        if tipo in ('Voltmeter', 'Ammeter', 'MosfetWithDiode', 'Comparator', 'Product'):
            return [1, 2, 3]
        if tipo in ('Ground', 'TriangleGenerator', 'Output', 'Goto', 'From', 'Constant', 'SineGenerator', 'PulseGenerator'):
            return [1]
        if tipo == 'CScript':
            n = len(str(p['NumInputs']).strip('[]').split()) + len(str(p['NumOutputs']).strip('[]').split())
            return list(range(1, n + 1))
        raise KeyError(tipo)

    def verificar(self):
        # 1) o desenho dos fios realiza exatamente os nos declarados
        desenhados = [frozenset([o, *pinos_arvore(a)]) for t, o, a in self.rotas if t == 'Wire']
        todos = [p for s in desenhados for p in s]
        assert len(todos) == len(set(todos)), (self.nome, 'pino eletrico em dois fios')
        declarados = {frozenset(p) for p in self.nets.values()}
        assert set(desenhados) == declarados and len(desenhados) == len(declarados), (
            self.nome, 'desenho difere da netlist', set(desenhados) ^ declarados)
        # 2) os sinais desenhados (resolvendo Goto/From) realizam exatamente as ligacoes declaradas
        arestas = {}
        for t, o, a in self.rotas:
            if t == 'Signal':
                arestas.setdefault(o, []).extend(pinos_arvore(a))
        for tag, (g, fs) in self.tags.items():
            assert g and fs, (self.nome, 'rotulo sem par', tag)
        efetivo = {}
        for o, ds in arestas.items():
            if self.tipos[o[0]][0] == 'From':
                continue
            alvo = []
            for d in ds:
                if self.tipos[d[0]][0] == 'Goto':
                    tag = self.tipos[d[0]][1]['Tag']
                    alvo += [dd for f in self.tags[tag][1] for dd in arestas[(f, 1)]]
                else:
                    alvo.append(d)
            efetivo[o] = sorted(alvo)
        esperado = {o: sorted(d) for o, d in self.sigs.items()}
        assert efetivo == esperado, (self.nome, 'sinais diferem', efetivo, esperado)
        # 3) nenhum terminal solto e nenhum bloco sobreposto
        usados = set(todos) | {o for _, o, _ in self.rotas} | {p for _, _, a in self.rotas for p in pinos_arvore(a)}
        soltos = [(c, t) for c in self.tipos for t in self.terminais(c) if (c, t) not in usados]
        assert not soltos, (self.nome, 'terminais sem ligacao', soltos)
        nomes = list(self.pos)
        for i, a in enumerate(nomes):
            for b in nomes[i + 1:]:
                (xa, ya), (xb, yb) = self.pos[a], self.pos[b]
                assert abs(xa - xb) >= 25 or abs(ya - yb) >= 25, (self.nome, 'blocos sobrepostos', a, b)

    def texto(self, opcoes):
        self.verificar()
        con = [f'Connection {{ Type {t} SrcComponent {q(o[0])} SrcTerminal {o[1]} {texto_arvore(a)} }}'
               for t, o, a in self.rotas]
        cab = BASE.read_text(encoding='utf-8').replace('\r\n', '\n').split('  Schematic {')[0]
        for chave, valor in dict(Name=self.nome, TimeSpan='Tstop', InitializationCommands=self.init, **opcoes).items():
            cab, n = re.subn(r'(?m)^  ' + chave + r'\s+"[^"\n]*"', lambda m: '  ' + chave + ' ' + q(valor), cab)
            assert n == 1, chave
        cab += ''.join(f'  Terminal {{ Type Output Index "{i}" }}\n' for i, _ in self.saidas)
        corpo = ('  Schematic { Location [20, 40; 1420, 960] ZoomFactor 0.85 SliderPosition [0, 0] ShowBrowser off BrowserWidth 100\n'
                 + '\n'.join('    ' + c for c in self.comp + con + self.notas) + '\n  }\n}\n')
        txt = cab + corpo
        assert txt.isascii() and txt.count('{') == txt.count('}'), self.nome
        return txt

    def gravar(self, opcoes):
        caminho = SIM / f'{self.nome}.plecs'
        caminho.write_bytes(self.texto(opcoes).replace('\n', '\r\n').encode('ascii'))
        return caminho


# ---------------------------------------------------------------------------
# C-Script dos amplificadores operacionais (OP_AMP1 e OP_AMP14 da Fig. 14)
# ---------------------------------------------------------------------------
DECL = r'''#include <math.h>
#define R1   ParamRealData(0,0)
#define R2   ParamRealData(1,0)
#define C1   ParamRealData(2,0)
#define C2   ParamRealData(3,0)
#define VSAT ParamRealData(4,0)
#define WF   ParamRealData(5,0)
#define VN0  ParamRealData(6,0)
#define VP0  ParamRealData(7,0)
#define Y0   ParamRealData(8,0)
/* estados: 0 entrada inversora filtrada, 1 entrada nao inversora filtrada,
   2 integrador de Zf/R1 e 3 filtro do par zero/polo */
#define FN ContState(0)
#define FP ContState(1)
#define WZ (1.0/(R2*C1))
#define WP ((C1+C2)/(R2*C1*C2))
#define ZOUT (ContState(2) + (WZ/WP - 1.0)*ContState(3))
#define YLIVRE (FP + ZOUT)
static double limita(double u, double l) { return u > l ? l : (u < -l ? -l : u); }
'''
START = r'''ContState(0) = VN0;
ContState(1) = VP0;
ContState(2) = (Y0 - VP0)*WP/WZ;
ContState(3) = ContState(2);'''
OUTPUT = r'''OutputSignal(0,0) = limita(YLIVRE, VSAT);
ZCSignal(0) = YLIVRE - VSAT;
ZCSignal(1) = YLIVRE + VSAT;'''
DERIV = r'''double e = FP - FN;
double y = YLIVRE;
ContDeriv(0) = WF*(InputSignal(0,0) - FN);
ContDeriv(1) = WF*(InputSignal(1,0) - FP);
ContDeriv(2) = ((y > VSAT && e > 0.0) || (y < -VSAT && e < 0.0)) ? 0.0 : e/(R1*C2);
ContDeriv(3) = WP*(ContState(2) - ContState(3));'''


def cscript(params):
    return dict(NumInputs='[1 1]', NumOutputs='1', NumContStates=4, NumDiscStates=0, NumZCSignals=2,
                DirectFeedthrough=0, Ts=0, Parameters=params, LangStandard=2, GnuExtensions=2, RuntimeCheck=2,
                Declarations=DECL, StartFcn=START, OutputFcn=OUTPUT, DerivativeFcn=DERIV, UpdateFcn='', TerminateFcn='')


def fmt(v, n=4):
    return f'{v:.{n}g}'.replace('.', ',')


def montar():
    m = Modelo('boost_pfc_completo', INIT)
    YT, YB = 80, 400                        # trilhos positivo e negativo
    # ---------------- topologia (Fig. 14) ----------------
    m.no('rede_p', ('Vin', 1), ('Vm_VP2', 1), ('Am_Iin', 1))
    m.no('rede_n', ('Vin', 2), ('Vm_VP2', 2), ('D8', 1), ('D9', 2))
    m.no('ca_a', ('Am_Iin', 2), ('D4', 1), ('D7', 2))
    m.no('ret_p', ('D4', 2), ('D8', 2), ('Vm_Vret', 1), ('Am_IL', 1))
    m.no('lb_a', ('Am_IL', 2), ('Lb', 1))
    m.no('chave', ('Lb', 2), ('MOS3', 1), ('Am_ID', 1))
    m.no('d10_a', ('Am_ID', 2), ('D10', 1))
    m.no('vo', ('D10', 2), ('Am_IC', 1), ('Vm_Vo', 1), ('Am_Io', 1))
    m.no('r8_a', ('Am_IC', 2), ('R8', 1))
    m.no('c4_a', ('R8', 2), ('C4', 1))
    m.no('carga', ('Am_Io', 2), ('R9', 1), ('R10', 1))
    m.no('mos6_d', ('R10', 2), ('MOS6', 1))
    m.no('terra', ('D7', 1), ('D9', 1), ('Vm_Vret', 2), ('GND', 1), ('MOS3', 2), ('C4', 2), ('Vm_Vo', 2),
         ('R9', 2), ('MOS6', 2))
    m.sinal(('Am_IL', 3), ('ISEN2', 1))
    m.sinal(('Vm_Vo', 3), ('VSEN2', 1))
    m.sinal(('ISEN2', 2), ('OP_AMP14', 1))
    m.sinal(('VSEN2', 2), ('OP_AMP1', 1))
    m.sinal(('VDC2', 1), ('OP_AMP1', 2))
    m.sinal(('Vsample', 1), ('ABS1', 1))
    m.sinal(('ABS1', 2), ('MULT', 2))
    m.sinal(('OP_AMP1', 3), ('MULT', 3))
    m.sinal(('MULT', 1), ('OP_AMP14', 2))
    m.sinal(('OP_AMP14', 3), ('COMP3', 1))
    m.sinal(('VTRI3', 1), ('COMP3', 2))
    m.sinal(('COMP3', 3), ('MOS3', 3))
    m.sinal(('VSQ3', 1), ('MOS6', 3))

    # ---------------- estagio de potencia ----------------
    m.add('ACVoltageSource', 'Vin', 80, 220, dict(V='sqrt(2)*Vrms', w='2*pi*fr', phi=0), 'up', rotulo='west')
    m.add('Voltmeter', 'Vm_VP2', 130, 220, direcao='up', mostrar=False)
    m.para('VP2', 175, 220, ('Vm_VP2', 3))
    m.add('Ammeter', 'Am_Iin', 190, 180, direcao='left', mostrar=False)
    m.para('Iin', 240, 140, ('Am_Iin', 3), (190, 140))
    for nome, x, y in (('D4', 300, 130), ('D7', 300, 330), ('D8', 380, 170), ('D9', 380, 330)):
        m.add('Diode', nome, x, y, dict(Vf=0, Ron=0), 'down', rotulo='east')
    m.add('Voltmeter', 'Vm_Vret', 440, 240, direcao='up', mostrar=False)
    m.para('Vret', 485, 240, ('Vm_Vret', 3))
    m.add('Ammeter', 'Am_IL', 520, YT, direcao='left', mostrar=False)
    m.para('IL', 565, 40, ('Am_IL', 3), (520, 40))
    m.add('Inductor', 'Lb', 600, YT, dict(L='Lb', i_init=0), 'left', rotulo='north')
    m.add('MosfetWithDiode', 'MOS3', 700, 240, dict(Ron='Ron3', s_init=0), 'up', rotulo='east')
    m.de('pwm', 645, 240, ('MOS3', 3))
    m.add('Ammeter', 'Am_ID', 760, YT, direcao='left', mostrar=False)
    m.para('ID', 805, 40, ('Am_ID', 3), (760, 40))
    m.add('Diode', 'D10', 840, YT, dict(Vf='Vf_D10', Ron=0), 'left', rotulo='north')
    m.add('Ammeter', 'Am_IC', 920, 140, direcao='up', mostrar=False)
    m.para('IC', 965, 140, ('Am_IC', 3))
    m.add('Resistor', 'R8', 920, 210, dict(R='Rse'), 'up', rotulo='west')
    m.add('Capacitor', 'C4', 920, 300, dict(C='Co', v_init='Vbus0'), 'up', rotulo='west')
    m.add('Voltmeter', 'Vm_Vo', 1010, 240, direcao='up', mostrar=False)
    m.para('Vo', 1055, 240, ('Vm_Vo', 3))
    m.add('Ammeter', 'Am_Io', 1080, YT, direcao='left', mostrar=False)
    m.para('Io', 1125, 40, ('Am_Io', 3), (1080, 40))
    m.add('Resistor', 'R9', 1160, 240, dict(R='Rcarga'), 'up', rotulo='west')
    m.add('Resistor', 'R10', 1240, 160, dict(R='Rcarga'), 'up', rotulo='east')
    m.add('MosfetWithDiode', 'MOS6', 1240, 300, dict(Ron=0, s_init=1), 'up', rotulo='east')
    m.de('carga', 1185, 300, ('MOS6', 3))
    m.add('Ground', 'GND', 600, 430, direcao='up', mostrar=False)
    W = lambda o, a: m.fio('Wire', o, a)
    W(('Vin', 1), dict(p=[(80, 180), (130, 180)], b=[D('Vm_VP2', 1), D('Am_Iin', 1)]))
    W(('Vin', 2), dict(p=[(80, 260), (130, 260)], b=[D('Vm_VP2', 2), dict(p=[(380, 260)], b=[D('D8', 1), D('D9', 2)])]))
    W(('Am_Iin', 2), dict(p=[(300, 180)], b=[D('D4', 1), D('D7', 2)]))
    W(('D4', 2), trilho(YT, [(380, [('D8', 2)]), (440, [('Vm_Vret', 1)]), (500, [('Am_IL', 1)])], pre=[(300, YT)]))
    W(('Am_IL', 2), D('Lb', 1))
    W(('Lb', 2), dict(p=[(700, YT)], b=[D('MOS3', 1), D('Am_ID', 1)]))
    W(('Am_ID', 2), D('D10', 1))
    W(('D10', 2), dict(p=[(920, YT)], b=[D('Am_IC', 1), trilho(YT, [(1010, [('Vm_Vo', 1)]), (1060, [('Am_Io', 1)])])]))
    W(('Am_IC', 2), D('R8', 1))
    W(('R8', 2), D('C4', 1))
    W(('Am_Io', 2), trilho(YT, [(1160, [('R9', 1)]), (1240, [('R10', 1)])]))
    W(('R10', 2), D('MOS6', 1))
    W(('D7', 1), trilho(YB, [(380, [('D9', 1)]), (440, [('Vm_Vret', 2)]), (600, [('GND', 1)]), (700, [('MOS3', 2)]),
                             (920, [('C4', 2)]), (1010, [('Vm_Vo', 2)]), (1160, [('R9', 2)]), (1240, [('MOS6', 2)])],
                        pre=[(300, YB)]))

    # ---------------- malha de corrente (linha de cima) ----------------
    m.de('IL', 90, 520, ('ISEN2', 1))
    m.add('Gain', 'ISEN2', 160, 520, dict(K='Hi', Multiplication=1, DataType=11), rotulo='north')
    m.fio('Signal', ('ISEN2', 2), D('OP_AMP14', 1, (380, 520), (380, 550)))
    m.add('SineGenerator', 'Vsample', 90, 565, dict(Amplitude='Vam', Bias=0, Frequency='fr', Phase=0, Units=2))
    m.add('Abs', 'ABS1', 170, 565, rotulo='north')
    m.fio('Signal', ('Vsample', 1), D('ABS1', 1))
    m.fio('Signal', ('ABS1', 2), D('MULT', 2))
    m.add('Product', 'MULT', 300, 570, dict(IconShape=2, Inputs=2, DataType=11), 'up', rotulo='north')
    m.de('vcv', 225, 610, ('MULT', 3), (260, 610), (260, 575))
    m.fio('Signal', ('MULT', 1), dict(p=[(340, 570)], b=[D('OP_AMP14', 2), D('Goto_vref', 1, (340, 610))]))
    m.add('Goto', 'Goto_vref', 370, 610, dict(Tag='vref', Visibility=2), mostrar=False)
    m.tags.setdefault('vref', [None, []])[0] = 'Goto_vref'
    m.add('CScript', 'OP_AMP14', 420, 560, cscript('R1i, R2i, C1i, C2i, Vsat, 2*pi*f_filtro, 0, 0, vci0'), 'up')
    m.para('vci', 490, 560, ('OP_AMP14', 3))

    # ---------------- malha de tensao (linha de baixo) ----------------
    m.de('Vo', 90, 700, ('VSEN2', 1))
    m.add('Gain', 'VSEN2', 160, 700, dict(K='Hv', Multiplication=1, DataType=11), rotulo='north')
    m.fio('Signal', ('VSEN2', 2), D('OP_AMP1', 1, (380, 700), (380, 710)))
    m.add('Constant', 'VDC2', 300, 730, dict(Value='Vref', DataType=10), rotulo='south')
    m.fio('Signal', ('VDC2', 1), D('OP_AMP1', 2))
    m.add('CScript', 'OP_AMP1', 420, 720, cscript('R1v, R2v, C1v, C2v, Vsat, 2*pi*f_filtro, Hv*Vbus0, Vref, vcv0'), 'up')
    m.para('vcv', 490, 720, ('OP_AMP1', 3))

    # ---------------- modulador e comando da carga ----------------
    xk, yk = 700, 580
    m.add('Comparator', 'COMP3', xk, yk, rotulo='north')
    m.de('vci', xk - 90, yk - 15, ('COMP3', 1), (xk - 55, yk - 15), (xk - 55, yk - 5))
    m.de('tri', xk - 90, yk + 15, ('COMP3', 2), (xk - 55, yk + 15), (xk - 55, yk + 5))
    m.para('pwm', xk + 65, yk, ('COMP3', 3))
    m.add('TriangleGenerator', 'VTRI3', 600, 660, dict(Min=0, Max='Vtri', f='fs', DutyCycle=0.5, Delay=0))
    m.para('tri', 660, 660, ('VTRI3', 1))
    m.add('PulseGenerator', 'VSQ3', 600, 740, dict(Hi=1, Lo=0, f='f_degrau', DutyCycle='duty_degrau', Delay=0, DataType=10))
    m.para('carga', 660, 740, ('VSQ3', 1))

    # ---------------- saidas exportadas ao script (RPC) ----------------
    for i, (nome, o, tag) in enumerate((
            ('v_rede_V', ('Vm_VP2', 3), 'VP2'), ('i_rede_A', ('Am_Iin', 3), 'Iin'), ('v_ret_V', ('Vm_Vret', 3), 'Vret'),
            ('i_L_A', ('Am_IL', 3), 'IL'), ('v_o_V', ('Vm_Vo', 3), 'Vo'), ('i_o_A', ('Am_Io', 3), 'Io'),
            ('i_D_A', ('Am_ID', 3), 'ID'), ('i_C_A', ('Am_IC', 3), 'IC'), ('vcv_V', ('OP_AMP1', 3), 'vcv'),
            ('vref_i_V', ('MULT', 1), 'vref'), ('vci_V', ('OP_AMP14', 3), 'vci'), ('portadora_V', ('VTRI3', 1), 'tri'),
            ('pwm', ('COMP3', 3), 'pwm'), ('carga', ('VSQ3', 1), 'carga'))):
        m.saida(nome, o, tag, 1000, 500 + 30 * i)

    # ---------------- anotacoes ----------------
    mu = '&mu;'
    Pp, Pt = P['potencia'], P['tensao']
    m.nota(80, 300, 'Rede: Vrms', '(176, 220 ou 264 V), 60 Hz')
    m.nota(340, 30, 'Ponte D4, D7, D8, D9')
    m.nota(600, 125, f'Lb = {fmt(Pp["Lb"] * 1e6)} {mu}H')
    m.nota(700, 300, 'MOS3', 'Ron = 15 m&Omega;')
    m.nota(840, 125, 'D10', 'Vf = 0,7 V')
    m.nota(860, 345, f'C4 = {fmt(Pp["Co"] * 1e6)} {mu}F', 'R8 = 25 m&Omega;')
    m.nota(1200, 360, 'Carga: R9 = R10 = 45,7 &Omega;', 'MOS6 comandada por VSQ3')
    m.nota(250, 470, 'Malha de corrente: ISEN2 (Hi), multiplicador (vcv x |Vsample|) e OP_AMP14 (Tipo 2)')
    m.nota(250, 770, 'Malha de tensao: VSEN2 (Hv), VDC2 = 2,5 V e OP_AMP1 (Tipo 2), saturacao +-15 V')
    m.nota(650, 470, 'Modulador PWM: COMP3 e VTRI3 (0 a Vtri, fs)')
    m.nota(630, 800, 'VSQ3: degrau de carga 50/100 %, 2 Hz')
    m.nota(1000, 470, 'Saidas lidas pelo script (RPC)')
    return m


Pp, Pt, Pc, Ps, Pe = P['potencia'], P['tensao'], P['corrente'], P['sensor'], P['especificacoes']
cip, cvp = Pc['comp_psim'], Pt['comp_psim']
INIT = ('% Trabalho 8 - conversor CA-CC Boost PFC de 7 kW (ACMC). Gerado por gerar_modelos.py; unidades SI.\n'
        f"fs={Pe['fs']:.10g}; fr={Pe['fr']:.10g}; Lb={Pp['Lb']:.10g}; Co={Pp['Co']:.10g}; Rse={Pp['Rse']:.10g};\n"
        f"Rcarga={Pp['R_carga_psim']:.10g}; Ron3={S['Ron_MOS3']:.10g}; Vf_D10={S['Vf_D10']:.10g}; Vsat={S['Vsat']:.10g};\n"
        f"f_filtro={S['f_filtro']:.10g}; Vref={Pt['Vref']:.10g}; Vam={Pt['Vamost']:.10g};\n"
        '% Variaveis de cenario (sobrescritas por ModelVars); padrao = circuito PSIM da Fig. 14 em 176 V:\n'
        f"Vrms=176; Hi={Ps['Hi_psim']:.10g}; Hv={Ps['Hv_psim']:.10g}; Vtri={S['Vtri']:.10g};\n"
        f"R1i={cip['R1']:.10g}; R2i={cip['R2']:.10g}; C1i={cip['C1']:.10g}; C2i={cip['C2']:.10g};\n"
        f"R1v={cvp['R1']:.10g}; R2v={cvp['R2']:.10g}; C1v={cvp['C1']:.10g}; C2v={cvp['C2']:.10g};\n"
        f"f_degrau={S['f_degrau']:.10g}; duty_degrau={S['duty_degrau']:.10g}; Vbus0={S['Vbus0']:.10g}; vcv0=2.2; vci0=5; Tstop=1;\n")
OPC = dict(Solver=S['solver']['Solver'], MaxStep=f"{S['solver']['MaxStep']:g}", RelTol=f"{S['solver']['RelTol']:g}",
           AbsTol=f"{S['solver']['AbsTol']:g}")

# ---------------------------------------------------------------------------
# Matriz de ensaios
# ---------------------------------------------------------------------------


def grade(*faixas):
    return [[round(a, 9), round(b, 9), p] for a, b, p in faixas]


def vcv_regime(Vrms, Hi, Po=Pe['Po']):
    """vcv que pede a corrente de pico de Po sem perdas: Ipk = 2 Po/Vpk e vref_i = Hi*Ipk = vcv*Vam."""
    return round(Hi * 2 * Po / (math.sqrt(2) * Vrms) / Pt['Vamost'], 4)


PSIM = dict(Hi=Ps['Hi_psim'], Hv=Ps['Hv_psim'], Vtri=S['Vtri'], R1i=cip['R1'], R2i=cip['R2'], C1i=cip['C1'], C2i=cip['C2'],
            R1v=cvp['R1'], R2v=cvp['R2'], C1v=cvp['C1'], C2v=cvp['C2'])
CALC = dict(Hi=round(Ps['Hi'], 6), Hv=Ps['Hv'], Vtri=Pc['Vs_calc'],
            **{k + 'i': float('%.6g' % Pc['comp_calc'][k]) for k in ('R1', 'R2', 'C1', 'C2')},
            **{k + 'v': float('%.6g' % Pt['comp_calc'][k]) for k in ('R1', 'R2', 'C1', 'C2')})
fr = Pe['fr']
T100, T50 = [0.2, 0.25], [0.45, 0.5]        # tres ciclos de 60 Hz em regime em cada patamar
MEIO = [0.2, 0.20834]                       # meio ciclo de rede em plena carga, grade de 0,5 us
FAIXAS = [(0.0, 1.0, 5e-5), (T100[0], T100[1], 2.5e-6), (T50[0], T50[1], 2.5e-6), (MEIO[0], MEIO[1], 5e-7)]
JAN = dict(regime_100=T100, regime_50=T50, meio_ciclo_100=MEIO, degrau_desce=[0.25, 0.5], degrau_sobe=[0.5, 0.75],
           degrau_desce_2=[0.75, 1.0], visao_professor=[0.1, 0.7])


def janelas_hf(Vrms):
    """Cinco periodos de comutacao em torno do pico da rede e em torno de vin = Vo/2 (200 V)."""
    tpk = 0.2 + 1 / (4 * fr)
    t200 = 0.2 + math.asin(Pe['Vo'] / 2 / (math.sqrt(2) * Vrms)) / (2 * math.pi * fr)
    return {'hf_pico': [round(tpk - 125e-6, 6), round(tpk + 125e-6, 6)],
            'hf_200V': [round(t200 - 125e-6, 6), round(t200 + 125e-6, 6)]}


E = {}
for Vr in (176, 220, 264):
    jan = dict(JAN)
    faixas = list(FAIXAS)
    if Vr == 176:                           # detalhe de alta frequencia (secao 5 do roteiro)
        hf = janelas_hf(Vr)
        jan.update(hf)
        faixas += [(a, b, 1e-7) for a, b in hf.values()]
    E[f'degrau_{Vr}'] = dict(modelo='boost_pfc_completo',
                             descricao=f'Secao 7.2: rede de {Vr} V, carga 100/50 % por VSQ3 (2 Hz) por 1 s, componentes e ganhos do PSIM (Fig. 14)',
                             ModelVars=dict(PSIM, Vrms=float(Vr), vcv0=vcv_regime(Vr, PSIM['Hi']), vci0=PSIM['Vtri'], Vbus0=400.0, Tstop=1.0),
                             TimeSpan=1.0, grade=grade(*faixas), janelas=jan, grupo='degraus', Timeout=3600)
E['degrau_220_projeto'] = dict(modelo='boost_pfc_completo',
                               descricao='Secao 7.2 em 220 V com os compensadores calculados na planilha, Hi = Khall*Kdif e portadora de 5,2 V',
                               ModelVars=dict(CALC, Vrms=220.0, vcv0=vcv_regime(220, CALC['Hi']), vci0=CALC['Vtri'], Vbus0=400.0, Tstop=1.0),
                               TimeSpan=1.0, grade=grade(*FAIXAS), janelas=dict(JAN), grupo='projeto', Timeout=3600)

if __name__ == '__main__':
    m = montar()
    caminho = m.gravar(OPC)
    info = {m.nome: dict(arquivo=caminho.name, colunas=['tempo_s'] + [n for _, n in m.saidas],
                         componentes=len(m.comp), nos=len(m.nets), sinais=len(m.sigs))}
    print(f'{caminho.name}: {len(m.comp)} componentes, {len(m.nets)} nos, {len(m.saidas)} saidas')
    (SIM / 'modelos.json').write_text(json.dumps(dict(solver=OPC, modelos=info), indent=1, ensure_ascii=False), encoding='utf-8')
    (SIM / 'ensaios.json').write_text(json.dumps(E, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(E), 'ensaios gravados em ensaios.json')
