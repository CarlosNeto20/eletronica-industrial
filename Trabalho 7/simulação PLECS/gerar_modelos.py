"""Gera os modelos PLECS 5.0 do Trabalho 7 por edicao direta do texto .plecs.

Nao simula nada em Python. Le desenvolvimento/calculos/parametros.json, copia o cabecalho
de exemplo.plecs (que permanece intacto) e grava inversor_grid_completo.plecs, modelos.json
(colunas exportadas) e ensaios.json (matriz lida por resultados PLECS/executar_ensaios.py).
ASCII e CRLF. Uso: python "simulação PLECS/gerar_modelos.py"

Netlist adotada a partir do Apendice 1 (PSIM):
  Entrada: ISQU2 (onda quadrada de 13 A, 2 Hz, razao 0,5) em paralelo com IDC1 (3,25 A), isto e,
    corrente de 16,25 A no primeiro meio periodo e 3,25 A no segundo; ou o modulo SCN1 (420 V, 17,5 A,
    400 V, 16,25 A). Aqui: uma fonte de corrente controlada (Iin) comandada pelo C-Script, modo 0 = degrau
    quadrado, modo 1 = gerador FV (modelo explicito de um diodo avaliado na tensao de C1).
  I4 (Am_I4) mede a corrente de entrada; V8 (Vm_V8) a tensao do barramento; R5 = 30 mOhm em serie com
    C1 = 2820 uF entre os trilhos.
  Ponte: MOS2 (superior) e MOS1 (inferior) formam a perna direita, ligada a L2; MOS3 e MOS4 formam a perna
    esquerda, que e o retorno da rede. VP2 mede a tensao entre as pernas.
  Saida: L2 = 256 uH, I1/ISEN1 (corrente em L2, realimentada), R8 = 5 mOhm em serie com C4 = 40 uF ate o
    retorno, I8 (corrente injetada), L1 = 25,6 uH e a rede V1 (311 V de pico, 60 Hz). VP1 mede a rede.
  Controle (C-Script "Controle", equivalente aos amplificadores do Apendice 1):
    - VSEN1: amostra da rede = 0,003215*v_rede (~1 V de pico).
    - R11 = 1000 kOhm e R12 = 6,29 kOhm com OP_AMP3 seguidor: Hv*V8.
    - OP_AMP1 (compensador de tensao, R13 = 10 k ate VDC2 = 2,5 V na entrada inversora, Hv*V8 na nao
      inversora, R14+C5 em paralelo com C6): vcv = Hv*V8 + Zf/R1*(Hv*V8 - 2,5), limitado a +-5 V.
    - Multiplicador: vref_i = vcv * amostra da rede.
    - OP_AMP14 (compensador de corrente, R16 = 10 k a partir de ISEN1 na entrada inversora, vref_i na nao
      inversora, R18+C7 em paralelo com C8): vci = vref_i + Zf/R1*(vref_i - Hi*iL2), limitado a +-5 V.
    - Zf/R1 = (s + wz)/(R1*C2*s*(s + wp)), wz = 1/(R2*C1), wp = (C1 + C2)/(R2*C1*C2); integrador congelado
      quando a saida satura (anti-windup).
    - As quatro amostras passam por um filtro numerico de primeira ordem em 500 kHz, para que as saidas do
      C-Script dependam so de estados (sem laco algebrico com as chaves).
  Modulador: COMP3 compara vci com VTRI1 (+-5 V, 20 kHz): saida -> MOS2 e, invertida, -> MOS1.
    COMP1 compara vci com VTRI2 (a mesma portadora atrasada de 180 graus): saida -> MOS4 e, invertida, -> MOS3.
    Os inversores logicos sao comparadores com as entradas trocadas. Modulacao unipolar: v_AB = (vci/5)*V8.
"""
from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
SIM = Path(__file__).resolve().parent
P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
S = P['simulacao']
BASE = SIM / 'exemplo.plecs'
SINAL_FONTE = -1     # orientacao da fonte de corrente controlada: com +1 o teste de 2 ms mostrou o barramento descarregando (I4 = -16,25 A)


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
    """Barra horizontal na altura y. paradas = [(x, [destinos]), ...] da esquerda para a direita (ou o inverso);
    em cada x os destinos saem da barra na vertical (ou seguem reto, se estiverem na mesma altura)."""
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
    sinal(); o desenho (posicoes, fios com pontos de dobra e rotulos Goto/From) e declarado com fio() e rotulo().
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

    # topologia declarada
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

    # desenho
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
        if tipo in ('ACVoltageSource', 'Resistor', 'Inductor', 'Capacitor'):
            return [1, 2]
        if tipo in ('Voltmeter', 'Ammeter', 'MosfetWithDiode', 'Comparator', 'CurrentSource'):
            return [1, 2, 3]
        if tipo in ('Ground', 'TriangleGenerator', 'Output', 'Goto', 'From'):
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
        corpo = ('  Schematic { Location [20, 40; 1500, 940] ZoomFactor 0.85 SliderPosition [0, 0] ShowBrowser off BrowserWidth 100\n'
                 + '\n'.join('    ' + c for c in self.comp + con + self.notas) + '\n  }\n}\n')
        txt = cab + corpo
        assert txt.isascii() and txt.count('{') == txt.count('}'), self.nome
        return txt

    def gravar(self, opcoes):
        caminho = SIM / f'{self.nome}.plecs'
        caminho.write_bytes(self.texto(opcoes).replace('\n', '\r\n').encode('ascii'))
        return caminho


# ---------------------------------------------------------------------------
# C-Script do controle (amplificadores do Apendice 1) e da fonte de entrada
# ---------------------------------------------------------------------------
DECL = r'''#include <math.h>
#define HI     ParamRealData(0,0)
#define HV     ParamRealData(1,0)
#define KR     ParamRealData(2,0)
#define VREF   ParamRealData(3,0)
#define R1V    ParamRealData(4,0)
#define R2V    ParamRealData(5,0)
#define C1V    ParamRealData(6,0)
#define C2V    ParamRealData(7,0)
#define R1I    ParamRealData(8,0)
#define R2I    ParamRealData(9,0)
#define C1I    ParamRealData(10,0)
#define C2I    ParamRealData(11,0)
#define VSAT   ParamRealData(12,0)
#define WF     ParamRealData(13,0)
#define MODO   ParamRealData(14,0)
#define IBAIXA ParamRealData(15,0)
#define IALTA  ParamRealData(16,0)
#define FDEG   ParamRealData(17,0)
#define PVISC  ParamRealData(18,0)
#define PVC1   ParamRealData(19,0)
#define PVA    ParamRealData(20,0)
#define VCV0   ParamRealData(21,0)
#define VBUS0  ParamRealData(22,0)
#define SFONTE ParamRealData(23,0)
/* estados: 0 Hi*iL2 filtrado, 1 Hv*V8 filtrado, 2 amostra da rede filtrada, 3 tensao de C1 filtrada,
   4 e 5 compensador de tensao (integrador e filtro do avanco), 6 e 7 compensador de corrente */
#define FI  ContState(0)
#define FV  ContState(1)
#define FG  ContState(2)
#define FC1 ContState(3)
#define WZV (1.0/(R2V*C1V))
#define WPV ((C1V+C2V)/(R2V*C1V*C2V))
#define WZI (1.0/(R2I*C1I))
#define WPI ((C1I+C2I)/(R2I*C1I*C2I))
#define HVOUT (ContState(4) + (WZV/WPV - 1.0)*ContState(5))
#define HIOUT (ContState(6) + (WZI/WPI - 1.0)*ContState(7))
#define VCV_LIVRE (FV + HVOUT)
#define VCV (limita(VCV_LIVRE, VSAT))
#define VREFI (VCV*FG)
#define VCI_LIVRE (VREFI + HIOUT)
static double limita(double u, double l) { return u > l ? l : (u < -l ? -l : u); }
'''
START = r'''ContState(0) = 0.0;
ContState(1) = HV*VBUS0;
ContState(2) = 0.0;
ContState(3) = VBUS0;
ContState(4) = (VCV0 - HV*VBUS0)*WPV/WZV;
ContState(5) = ContState(4);
ContState(6) = 0.0;
ContState(7) = 0.0;'''
OUTPUT = r'''double iin = (MODO > 0.5) ? PVISC*(1.0 - PVC1*(exp(FC1/PVA) - 1.0)) : ((fmod(CurrentTime*FDEG, 1.0) < 0.5) ? IALTA : IBAIXA);
OutputSignal(0,0) = limita(VCI_LIVRE, VSAT);
OutputSignal(1,0) = SFONTE*(iin > 0.0 ? iin : 0.0);
OutputSignal(2,0) = VCV;
OutputSignal(3,0) = VREFI;
ZCSignal(0) = sin(6.283185307179586*FDEG*CurrentTime);
ZCSignal(1) = VCI_LIVRE - VSAT;
ZCSignal(2) = VCI_LIVRE + VSAT;
ZCSignal(3) = VCV_LIVRE - VSAT;
ZCSignal(4) = VCV_LIVRE + VSAT;'''
DERIV = r'''double ev = FV - VREF;
double ei = VREFI - FI;
double uv = VCV_LIVRE, ui = VCI_LIVRE;
ContDeriv(0) = WF*(HI*InputSignal(0,0) - FI);
ContDeriv(1) = WF*(HV*InputSignal(1,0) - FV);
ContDeriv(2) = WF*(KR*InputSignal(2,0) - FG);
ContDeriv(3) = WF*(InputSignal(3,0) - FC1);
ContDeriv(4) = ((uv > VSAT && ev > 0.0) || (uv < -VSAT && ev < 0.0)) ? 0.0 : ev/(R1V*C2V);
ContDeriv(5) = WPV*(ContState(4) - ContState(5));
ContDeriv(6) = ((ui > VSAT && ei > 0.0) || (ui < -VSAT && ei < 0.0)) ? 0.0 : ei/(R1I*C2I);
ContDeriv(7) = WPI*(ContState(6) - ContState(7));'''
CS_PARAMS = ('Hi,Hv,Kr,Vref,R1v,R2v,C1v,C2v,R1i,R2i,C1i,C2i,Vsat,2*pi*f_filtro,modo_fonte,I_baixa,I_alta,f_degrau,'
             'pv_Isc,pv_C1,pv_A,vcv0,Vbus0,sinal_fonte')


def fmt(v):
    return f'{v:.4g}'.replace('.', ',')


def montar():
    m = Modelo('inversor_grid_completo', INIT)
    Ent, Fl, Inv = P['entrada'], P['filtro_apendice'], P['inversor']
    YT, YB, YR = 100, 300, 400          # trilho positivo, trilho negativo e retorno da rede
    # ---------------- topologia (identica a versao anterior) ----------------
    m.no('in_a', ('Iin', 1), ('Am_I4', 1))
    m.no('bus_p', ('Am_I4', 2), ('Vm_V8', 1), ('R5', 1))
    m.no('c1_a', ('R5', 2), ('C1', 1), ('Vm_C1', 1))
    m.no('bus_n', ('Iin', 2), ('Vm_V8', 2), ('C1', 2), ('Vm_C1', 2), ('GND', 1))
    m.no('bus_p', ('MOS3', 1), ('MOS2', 1))
    m.no('bus_n', ('MOS4', 2), ('MOS1', 2))
    m.no('perna_dir', ('MOS2', 2), ('MOS1', 1), ('Vm_VP2', 1), ('L2', 1))
    m.no('perna_esq', ('MOS3', 2), ('MOS4', 1), ('Vm_VP2', 2), ('C4', 2), ('Vrede', 2), ('Vm_VP1', 2))
    m.no('l2_b', ('L2', 2), ('Am_I1', 1))
    m.no('no_c', ('Am_I1', 2), ('R8', 1), ('Am_I8', 1))
    m.no('c4_a', ('R8', 2), ('C4', 1))
    m.no('l1_a', ('Am_I8', 2), ('L1', 1))
    m.no('rede_p', ('L1', 2), ('Vrede', 1), ('Vm_VP1', 1))
    m.sinal(('Am_I1', 3), ('Controle', 1))
    m.sinal(('Vm_V8', 3), ('Controle', 2))
    m.sinal(('Vm_VP1', 3), ('Controle', 3))
    m.sinal(('Vm_C1', 3), ('Controle', 4))
    m.sinal(('Controle', 6), ('Iin', 3))
    m.sinal(('Controle', 5), ('COMP3', 1), ('COMP3_inv', 2), ('COMP1', 1), ('COMP1_inv', 2))
    m.sinal(('VTRI1', 1), ('COMP3', 2), ('COMP3_inv', 1))
    m.sinal(('VTRI2', 1), ('COMP1', 2), ('COMP1_inv', 1))
    m.sinal(('COMP3', 3), ('MOS2', 3))
    m.sinal(('COMP3_inv', 3), ('MOS1', 3))
    m.sinal(('COMP1', 3), ('MOS4', 3))
    m.sinal(('COMP1_inv', 3), ('MOS3', 3))

    # ---------------- estagio de potencia ----------------
    m.add('CurrentSource', 'Iin', 100, 200, direcao='down', rotulo='east')
    m.de('i_in', 45, 200, ('Iin', 3))
    m.add('Ammeter', 'Am_I4', 170, YT, direcao='left', mostrar=False)
    m.para('I4', 215, 55, ('Am_I4', 3), (170, 55))
    m.add('Voltmeter', 'Vm_V8', 250, 200, direcao='up', mostrar=False)
    m.para('V8', 295, 200, ('Vm_V8', 3))
    m.add('Resistor', 'R5', 340, 160, dict(R='R5'), 'up', rotulo='east')
    m.add('Capacitor', 'C1', 340, 250, dict(C='C1', v_init='Vbus0'), 'up', rotulo='east')
    m.add('Voltmeter', 'Vm_C1', 420, 250, direcao='up', mostrar=False)
    m.para('VC1', 465, 250, ('Vm_C1', 3))
    m.add('Ground', 'GND', 250, 345, direcao='up', mostrar=False)
    xe, xd = 600, 780                    # pernas esquerda (retorno da rede) e direita (saida para L2)
    for nome, x, y, tag in (('MOS3', xe, 150, 'g3'), ('MOS4', xe, 250, 'g4'), ('MOS2', xd, 150, 'g2'), ('MOS1', xd, 250, 'g1')):
        m.add('MosfetWithDiode', nome, x, y, dict(Ron='Ron', s_init=0), 'up', rotulo='east')
        m.de(tag, x - 55, y, (nome, 3))
    m.add('Voltmeter', 'Vm_VP2', 840, 300, direcao='up', mostrar=False)
    m.para('VP2', 885, 300, ('Vm_VP2', 3))
    m.add('Inductor', 'L2', 900, 200, dict(L='L2', i_init=0), 'left', rotulo='north')
    m.add('Ammeter', 'Am_I1', 960, 200, direcao='left', mostrar=False)
    m.para('I1', 1000, 150, ('Am_I1', 3), (960, 150))
    m.add('Resistor', 'R8', 1010, 255, dict(R='R8'), 'up', rotulo='east')
    m.add('Capacitor', 'C4', 1010, 335, dict(C='C4', v_init=0), 'up', rotulo='east')
    m.add('Ammeter', 'Am_I8', 1060, 200, direcao='left', mostrar=False)
    m.para('I8', 1100, 150, ('Am_I8', 3), (1060, 150))
    m.add('Inductor', 'L1', 1125, 200, dict(L='L1', i_init=0), 'left', rotulo='south')
    m.add('ACVoltageSource', 'Vrede', 1180, 300, dict(V='Vg_pk', w='2*pi*fr', phi=0), 'down', virado=True, rotulo='west')
    m.add('Voltmeter', 'Vm_VP1', 1250, 300, direcao='up', mostrar=False)
    m.para('VP1', 1295, 300, ('Vm_VP1', 3))
    # fios
    W = lambda o, a: m.fio('Wire', o, a)
    W(('Iin', 1), D('Am_I4', 1, (100, YT)))
    W(('Am_I4', 2), trilho(YT, [(250, [('Vm_V8', 1)]), (340, [('R5', 1)]), (xe, [('MOS3', 1)]), (xd, [('MOS2', 1)])]))
    W(('R5', 2), dict(p=[(340, 205)], b=[D('C1', 1), D('Vm_C1', 1, (420, 205))]))
    W(('Iin', 2), trilho(YB, [(250, [('Vm_V8', 2), ('GND', 1)]), (340, [('C1', 2)]), (420, [('Vm_C1', 2)]),
                              (xe, [('MOS4', 2)]), (xd, [('MOS1', 2)])], pre=[(100, YB)]))
    W(('MOS3', 2), dict(p=[(xe, 200)], b=[D('MOS4', 1), trilho(YR, [(840, [('Vm_VP2', 2)]), (1010, [('C4', 2)]),
                                                                    (1180, [('Vrede', 2)]), (1250, [('Vm_VP1', 2)])],
                                                               pre=[(660, 200), (660, YR)])]))
    W(('MOS2', 2), dict(p=[(xd, 200)], b=[D('MOS1', 1), dict(p=[(840, 200)], b=[D('Vm_VP2', 1), D('L2', 1)])]))
    W(('L2', 2), D('Am_I1', 1))
    W(('Am_I1', 2), dict(p=[(1010, 200)], b=[D('R8', 1), D('Am_I8', 1)]))
    W(('R8', 2), D('C4', 1))
    W(('Am_I8', 2), D('L1', 1))
    W(('L1', 2), dict(p=[(1180, 200)], b=[D('Vrede', 1), D('Vm_VP1', 1, (1250, 200))]))

    # ---------------- controle ACMC (C-Script) ----------------
    xc, yc = 430, 590
    m.add('CScript', 'Controle', xc, yc, dict(
        NumInputs='[1 1 1 1]', NumOutputs='[1 1 1 1]', NumContStates=8, NumDiscStates=0, NumZCSignals=5,
        DirectFeedthrough=0, Ts=0, Parameters=CS_PARAMS, LangStandard=2, GnuExtensions=2, RuntimeCheck=2,
        Declarations=DECL, StartFcn=START, OutputFcn=OUTPUT, DerivativeFcn=DERIV, UpdateFcn='', TerminateFcn=''),
        'up')
    for k, (tag, yf, xv) in enumerate((('I1', 530, xc - 85), ('V8', 570, xc - 100), ('VP1', 610, xc - 100), ('VC1', 650, xc - 85))):
        m.de(tag, 250, yf, ('Controle', k + 1), (xv, yf), (xv, yc - 15 + 10 * k))
    for k, (tag, yg, xv) in enumerate((('vci', 530, xc + 85), ('i_in', 570, xc + 100), ('vcv', 610, xc + 100), ('vref_i', 650, xc + 85))):
        m.para(tag, 610, yg, ('Controle', k + 5), (xv, yc - 15 + 10 * k), (xv, yg))

    # ---------------- modulador PWM unipolar ----------------
    m.add('TriangleGenerator', 'VTRI1', 730, 560, dict(Min='-Vd', Max='Vd', f='fs', DutyCycle=0.5, Delay=0))
    m.para('tri1', 790, 560, ('VTRI1', 1))
    m.add('TriangleGenerator', 'VTRI2', 730, 660, dict(Min='-Vd', Max='Vd', f='fs', DutyCycle=0.5, Delay='0.5/fs'))
    m.para('tri2', 790, 660, ('VTRI2', 1))
    xk = 960
    for nome, y, a, b, g in (('COMP3', 530, 'vci', 'tri1', 'g2'), ('COMP3_inv', 610, 'tri1', 'vci', 'g1'),
                             ('COMP1', 690, 'vci', 'tri2', 'g4'), ('COMP1_inv', 770, 'tri2', 'vci', 'g3')):
        m.add('Comparator', nome, xk, y, rotulo='north')
        m.de(a, xk - 90, y - 15, (nome, 1), (xk - 55, y - 15), (xk - 55, y - 5))
        m.de(b, xk - 90, y + 15, (nome, 2), (xk - 55, y + 15), (xk - 55, y + 5))
        m.para(g, xk + 65, y, (nome, 3))

    # ---------------- saidas exportadas ao script (RPC) ----------------
    for i, (nome, o, tag) in enumerate((('I4_i_entrada_A', ('Am_I4', 3), 'I4'), ('VP1_v_rede_V', ('Vm_VP1', 3), 'VP1'),
                                        ('I8_i_rede_A', ('Am_I8', 3), 'I8'), ('V8_v_barramento_V', ('Vm_V8', 3), 'V8'),
                                        ('I1_i_L2_A', ('Am_I1', 3), 'I1'), ('VP2_v_ponte_V', ('Vm_VP2', 3), 'VP2'),
                                        ('vci_V', ('Controle', 5), 'vci'), ('vcv_V', ('Controle', 7), 'vcv'),
                                        ('vref_i_V', ('Controle', 8), 'vref_i'), ('v_C1_V', ('Vm_C1', 3), 'VC1'))):
        m.saida(nome, o, tag, 1210, 530 + 30 * i)

    # ---------------- anotacoes ----------------
    mu = '&mu;'
    m.nota(100, 25, 'Fonte de entrada:', 'degrau 16,25/3,25 A ou FV')
    m.nota(340, 25, 'Barramento CC:', f'C1 = {fmt(Ent["Ci"] * 1e6)} {mu}F, R5 = {fmt(Ent["Rci"] * 1e3)} m&Omega;')
    m.nota(690, 25, 'Ponte completa (MOSFET),', f'fs = {fmt(Inv["fs"] / 1e3)} kHz')
    m.nota(1010, 25, 'Filtro LCL:', f'L2 = {fmt(Fl["L2"] * 1e6)} {mu}H, C4 = {fmt(Fl["C4"] * 1e6)} {mu}F,',
           f'R8 = {fmt(Fl["R8"] * 1e3)} m&Omega;, L1 = {fmt(Fl["L1"] * 1e6)} {mu}H')
    m.nota(1250, 400 + 45, f'Rede {fmt(Inv["Voef"])} V, {fmt(Inv["fr"])} Hz')
    m.nota(xc, 480, 'Controle ACMC (C-Script): malha de tensao do barramento,',
           'multiplicador e malha de corrente em L2')
    m.nota(880, 480, 'Modulador PWM unipolar (portadoras defasadas de 180 graus)')
    m.nota(1240, 480, 'Saidas lidas pelo script (RPC)')
    return m


E_ = P['entrada']; F = P['filtro_apendice']; C = P['corrente']; T = P['tensao']; FV = P['fv']; INV = P['inversor']
cip, cvp = C['comp_psim'], T['comp_psim']
INIT = ('% Trabalho 7 - inversor monofasico de 6 kW conectado a rede. Gerado por gerar_modelos.py; unidades SI.\n'
        f"fs={INV['fs']:.10g}; fr={INV['fr']:.10g}; Vd={C['Vd']:.10g}; Vg_pk={S['Vg_pk']:.10g}; Ron={S['Ron']:.10g};\n"
        f"R5={E_['Rci']:.10g}; C1={E_['Ci']:.10g}; L2={F['L2']:.10g}; R8={F['R8']:.10g}; C4={F['C4']:.10g}; L1={F['L1']:.10g};\n"
        f"Kr={T['K_rede']:.10g}; Vref={T['Vrefv']:.10g}; Vsat={S['Vsat']:.10g}; f_filtro={S['f_filtro']:.10g};\n"
        f"pv_Isc={FV['Isc']:.10g}; pv_C1={FV['C1']:.12g}; pv_A={FV['C2'] * FV['Voc']:.12g}; sinal_fonte={SINAL_FONTE};\n"
        '% Variaveis de cenario (sobrescritas por ModelVars); padrao = componentes e ganhos do PSIM:\n'
        f"Hi={C['Hi_psim']:.10g}; Hv={T['Hv_psim']:.12g};\n"
        f"R1i={cip['R1']:.10g}; R2i={cip['R2']:.10g}; C1i={cip['C1']:.10g}; C2i={cip['C2']:.10g};\n"
        f"R1v={cvp['R1']:.10g}; R2v={cvp['R2']:.10g}; C1v={cvp['C1']:.10g}; C2v={cvp['C2']:.10g};\n"
        f"modo_fonte=0; I_baixa={S['I_baixa']:.10g}; I_alta={S['I_alta']:.10g}; f_degrau={S['f_degrau']:.10g};\n"
        "Vbus0=400; vcv0=2.71; Tstop=1.2;\n")
OPC = dict(Solver=S['solver']['Solver'], MaxStep=f"{S['solver']['MaxStep']:g}", RelTol=f"{S['solver']['RelTol']:g}",
           AbsTol=f"{S['solver']['AbsTol']:g}")

# ---------------------------------------------------------------------------
# Matriz de ensaios
# ---------------------------------------------------------------------------


def grade(*faixas):
    return [[round(a, 9), round(b, 9), p] for a, b, p in faixas]


def vcv_regime(Pin, Hi):
    """vcv para injetar Pin sem perdas: Ipk = 2*Pin/Vg_pk, vref_i = Hi*Ipk = vcv*Kr*Vg_pk."""
    return round(Hi * 2 * Pin / S['Vg_pk'] / (T['K_rede'] * S['Vg_pk']), 4)


CALC = dict(Hi=round(C['Hi_proj'], 6), Hv=round(T['Hv_proj'], 8),
            **{k + 'i': float('%.6g' % C['comp_calc'][k]) for k in ('R1', 'R2', 'C1', 'C2')},
            **{k + 'v': float('%.6g' % T['comp_calc'][k]) for k in ('R1', 'R2', 'C1', 'C2')})
PSIM = dict(Hi=C['Hi_psim'], Hv=round(T['Hv_psim'], 10), R1i=cip['R1'], R2i=cip['R2'], C1i=cip['C1'], C2i=cip['C2'],
            R1v=cvp['R1'], R2v=cvp['R2'], C1v=cvp['C1'], C2v=cvp['C2'])
Pin = E_['Pi']
J20, J100 = [0.4, 0.45], [0.7, 0.75]          # tres ciclos de 60 Hz em regime em cada patamar
FAIXAS_61 = [(0.0, 1.2, 5e-5), (J20[0], J20[1], 2.5e-6), (J100[0], J100[1], 2.5e-6)]
JAN_61 = dict(regime_20=J20, regime_100=J100, regime_100_inicial=[0.2, 0.25], degrau_desce=[0.25, 0.5],
              degrau_sobe=[0.5, 0.75], degrau_desce_2=[0.75, 1.0], degrau_sobe_2=[1.0, 1.2],
              detalhe_20=[0.42, 0.46], detalhe_100=[0.70, 0.74])
E = {}
for nome, conj, desc in (('ensaio61_psim', PSIM, 'componentes e ganhos do PSIM (Apendice 1)'),
                         ('ensaio61_projeto', CALC, 'componentes e ganhos calculados na planilha')):
    E[nome] = dict(modelo='inversor_grid_completo',
                   descricao=f'Ensaio 6.1: corrente de entrada quadrada 16,25/3,25 A em 2 Hz por 1,2 s, {desc}',
                   ModelVars=dict(conj, modo_fonte=0, vcv0=vcv_regime(Pin, conj['Hi']), Vbus0=400.0, Tstop=1.2),
                   TimeSpan=1.2, grade=grade(*FAIXAS_61), janelas=JAN_61, grupo='secao_6', Timeout=5400)
E['ensaio62_fv'] = dict(modelo='inversor_grid_completo',
                        descricao='Ensaio 6.2: gerador FV (420 V, 17,5 A, 400 V, 16,25 A) no lugar das fontes de corrente, PSIM',
                        ModelVars=dict(PSIM, modo_fonte=1, vcv0=vcv_regime(Pin, PSIM['Hi']), Vbus0=400.0, Tstop=0.4),
                        TimeSpan=0.4, grade=grade((0.0, 0.4, 5e-5), (0.3, 0.35, 2.5e-6)),
                        janelas=dict(regime_100=[0.3, 0.35], detalhe_100=[0.3, 0.34]), grupo='secao_6', Timeout=3600)

if __name__ == '__main__':
    m = montar()
    caminho = m.gravar(OPC)
    info = {m.nome: dict(arquivo=caminho.name, colunas=['tempo_s'] + [n for _, n in m.saidas],
                         componentes=len(m.comp), fios=len(m.nets), sinais=len(m.sigs))}
    print(f'{caminho.name}: {len(m.comp)} componentes, {len(m.nets)} nos, {len(m.saidas)} saidas')
    (SIM / 'modelos.json').write_text(json.dumps(dict(solver=OPC, modelos=info), indent=1, ensure_ascii=False), encoding='utf-8')
    (SIM / 'ensaios.json').write_text(json.dumps(E, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(E), 'ensaios gravados em ensaios.json')
