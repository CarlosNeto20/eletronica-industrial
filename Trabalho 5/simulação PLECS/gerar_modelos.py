"""Gera os modelos PLECS 5.0 do Trabalho 5 por edicao direta do texto .plecs.

Nao simula nada em Python. Le desenvolvimento/calculos/parametros.json, copia o cabecalho de
exemplo.plecs (que permanece intacto) e grava:
  - estabilizador_serie.plecs        condicionador completo da Fig. A.1 (carga selecionavel)
  - carga_nao_linear_isolada.plecs   carga nao linear da Fig. A.3 alimentada por fonte ideal de 60 Hz
  - modelos.json  (colunas exportadas, unidades e sentidos de referencia)
  - ensaios.json  (matriz de ensaios lida por resultados PLECS/executar_ensaios.py)
ASCII e CRLF. Os fios sao desenhados por roteador.py (copiado do Trabalho 6): todo fio e todo
sinal sao ortogonais e nenhum passa sobre um bloco. Uso: python "simulação PLECS/gerar_modelos.py"

Netlist adotada a partir da Fig. A.1 (PSIM):
  Rede: Vin (V eficaz*sqrt 2, 60 Hz, fase 0) -> Iin (amperimetro) -> R_p e L_p (resistencia e dispersao do
    primario de T_31) -> primario de T31 (terminal 1 = ponto). Lm = 6 H no primario, im0 = -Vpk/(w*Lm).
  T31 (100:81:57): secundario direto (terminal 3 = ponto) -> L_s, R_s -> Vout1; terminal 4 -> no X.
    Secundario do retificador (terminal 5 = ponto) -> L_t, R_t -> ponte BD11 (Db1..Db4); terminal 6 -> ponte.
  Barramento: R2 = 75 mOhm em serie com C4 = 1880 uF entre bus_p e bus_n (VP5 = vdc).
  Ponte: MOS3 (alto) e MOS4 (baixo) formam a perna esquerda, cujo ponto medio e Vout2 = terra;
    MOS2 (alto) e MOS1 (baixo) formam a perna direita, ligada a L2 = 1,163 mH; I1 mede iL.
  Filtro: no X = L2/I1 = R5 (5 mOhm) + C1 (20 uF) ate Vout2. vcomp = v(X) - v(Vout2) (VP3).
  Saida: vout = v(Vout1) - v(Vout2) = vsec_direto + vcomp, com vsec_direto = v(Vout1) - v(X) (VP2).
  Carga: Vout1 -> Iout -> no L; L -> Sw_R -> R_carga -> Vout2 (resistiva) e L -> Sw_NL -> R14 (1,065 Ohm)
    -> ponte Dn1..Dn4 -> R12 (0,1 Ohm) + C3 (2200 uF) // R10 (65 Ohm); a outra entrada CA da ponte e Vout2.
    As chaves ideais Sw_R e Sw_NL ficam abertas ou fechadas durante todo o ensaio (k_res e k_nl).
  Controle (C-Script "Controle", equivalente a OP_AMP1 e OP_AMP14 da Fig. A.1):
    vm = Hv*vout (divisor R6-R7 e seguidor OP_AMP1, limitado a +-5 V), filtrado em 500 kHz para que as
    saidas dependam so de estados; vref = 4 sen(wt), em fase com Vin (V1 da Fig. A.1).
    OP_AMP14 recebe vref na entrada nao inversora e vm por RIZ // (RIP + CI) na inversora, com
    C7 // (RF + CFV2) na realimentacao: vc = vref + Cv(s)*(vref - vm), limitado a +-5 V, com
    Cv(s) = Ki/s * (1 + s/wz1)/(1 + s/wp1) * (1 + s/wz2)/(1 + s/wp2) (p. 13). Integrador congelado
    durante a saturacao (anti-windup, ausente no PSIM).
  Modulador: COMP3 compara vc com VTRI1 (-5..5 V, 20 kHz) -> MOS2 e, invertida, -> MOS1.
    COMP1 compara vc com VTRI2 (a mesma portadora atrasada de 180 graus) -> MOS4 e, invertida, -> MOS3.
    Os inversores logicos sao comparadores com as entradas trocadas. Unipolar: vab = (vc/5)*vdc.
"""
from pathlib import Path
import json, re, math, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import roteador

ROOT = Path(__file__).resolve().parents[1]
SIM = Path(__file__).resolve().parent
PJ = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
BASE = SIM / 'exemplo.plecs'


def V(sec, k):
    return PJ[sec][k]['v']


# ---------------------------------------------------------------------------
# Geometria dos blocos no referencial proprio (Direction right, Flipped off).
# Para cada terminal: (deslocamento x, deslocamento y, sentido de saida).
# O deslocamento transversal e exato (define a coordenada do segmento de chegada);
# o deslocamento ao longo do eixo e conservador, pois alongar ou encurtar o primeiro
# segmento nao tira a ortogonalidade. Flipped espelha ao longo do eixo do bloco,
# trocando as duas pontas; Direction gira o bloco.
# ---------------------------------------------------------------------------
BIPOLO = [(20, 0, (1, 0)), (-20, 0, (-1, 0))]
TERMINAIS = {
    'Resistor': BIPOLO,
    'Inductor': BIPOLO,
    'Capacitor': BIPOLO,
    'Diode': BIPOLO,
    'ACVoltageSource': BIPOLO,
    'DCVoltageSource': BIPOLO,
    'Ammeter': BIPOLO + [(0, 15, (0, 1))],
    'Voltmeter': BIPOLO + [(0, 15, (0, 1))],
    'Switch': BIPOLO + [(0, 20, (0, 1))],
    'MosfetWithDiode': BIPOLO + [(0, -35, (0, -1))],
    'Ground': [(20, 0, (1, 0))],
    'Constant': [(15, 0, (1, 0))],
    'TriangleGenerator': [(20, 0, (1, 0))],
    'Comparator': [(-25, -5, (-1, 0)), (-25, 5, (-1, 0)), (25, 0, (1, 0))],
    'Output': [(-10, 0, (-1, 0))],
}
# meia caixa ocupada pelo bloco (ao longo do eixo, transversal), sem a folga do roteador
CAIXA = {'Ground': (12, 12), 'Constant': (14, 14), 'TriangleGenerator': (16, 16),
         'Comparator': (18, 14), 'Output': (9, 9), 'Transformer': (18, 0), 'CScript': (40, 0)}
CAIXA_PADRAO = (17, 13)
GIRO = dict(right=lambda x, y: (x, y), down=lambda x, y: (-y, x),
            left=lambda x, y: (-x, -y), up=lambda x, y: (y, -x))


def enrolamentos(valor):
    return [int(v) for v in str(valor).strip('[]').replace(',', ' ').split()]


def term_transformador(windings):
    """Lado 1 em x = +10 e lado 2 em x = -10; o enrolamento k de um lado com n
    enrolamentos tem centro em y = (k - (n+1)/2)*40 e terminais em centro -+15."""
    lados = enrolamentos(windings)
    n1 = lados[0]
    saida = []
    for lado, (n, x, s) in enumerate(((n1, 10, (1, 0)), (sum(lados) - n1, -10, (-1, 0)))):
        for k in range(1, n + 1):
            c = (k - (n + 1) / 2) * 40
            for dy in (-15, 15):
                saida.append((x, int(c + dy), s))
    return saida


def term_cscript(n_in, n_out):
    """Entradas a esquerda e saidas a direita, passo de 20 e centradas."""
    saida = []
    for n, x, s in ((n_in, -40, (-1, 0)), (n_out, 40, (1, 0))):
        for k in range(1, n + 1):
            saida.append((x, int((k - (n + 1) / 2) * 20), s))
    return saida


def q(s):
    t = json.dumps(str(s), ensure_ascii=True)
    assert t.isascii()
    return t


def par(k, v):
    return f'Parameter {{ Variable {q(k)} Value {q(v)} Show off }}'


class Modelo:
    def __init__(self, nome, init, x_saida=2200, y_saida=200, passo_saida=40):
        self.nome = nome
        self.init = init
        self.x_saida, self.y_saida, self.passo_saida = x_saida, y_saida, passo_saida
        self.pos = {}
        self.geo = {}           # nome -> (direcao, flip)
        self.comp = []          # nome, na ordem de insercao
        self.extras = {}
        self.tipos = {}
        self.nets = {}
        self.sigs = {}
        self.saidas = []

    # --- montagem ----------------------------------------------------------
    def add(self, tipo, nome, x, y, params=None, direcao='right', flip='off', extra=''):
        assert nome not in self.tipos, nome
        assert int(x) % 10 == 0 and int(y) % 10 == 0, (self.nome, nome, x, y)
        self.tipos[nome] = (tipo, params or {})
        self.pos[nome] = (int(x), int(y))
        self.geo[nome] = (direcao, flip)
        self.extras[nome] = extra
        self.comp.append(nome)

    def deslocar(self, dx, dy):
        self.pos = {n: (x + dx, y + dy) for n, (x, y) in self.pos.items()}

    def texto_componente(self, nome):
        tipo, params = self.tipos[nome]
        d, flip = self.geo[nome]
        x, y = self.pos[nome]
        return (f'Component {{ Type {tipo} Name {q(nome)} Show on Position [{x}, {y}] '
                f'Direction {d} Flipped {flip} LabelPosition south '
                + ' '.join(par(k, v) for k, v in params.items()) + self.extras[nome] + ' }')

    def no(self, nome, *pinos):
        self.nets.setdefault(nome, []).extend(pinos)

    def sinal(self, origem, *destinos):
        self.sigs.setdefault(origem, []).extend(destinos)

    def saida(self, nome, origem):
        idx = len(self.saidas) + 1
        self.saidas.append((idx, nome))
        self.add('Output', nome, self.x_saida, self.y_saida + self.passo_saida * idx,
                 dict(Index=idx, Width=-1))
        self.sinal(origem, (nome, 1))

    # --- geometria ---------------------------------------------------------
    def tabela(self, nome):
        tipo, p = self.tipos[nome]
        if tipo == 'Transformer':
            return term_transformador(p['Windings'])
        if tipo == 'CScript':
            return term_cscript(int(p['NumInputs']), len(enrolamentos(p['NumOutputs'])))
        return TERMINAIS[tipo]

    def terminais(self, nome):
        return list(range(1, len(self.tabela(nome)) + 1))

    def terminal(self, nome, t):
        """(ponto absoluto, sentido de saida) do terminal t do bloco nome."""
        d, flip = self.geo[nome]
        x0, y0 = self.pos[nome]
        dx, dy, s = self.tabela(nome)[t - 1]
        if flip == 'on':
            dx, dy, s = -dx, dy, (-s[0], s[1])
        g = GIRO[d]
        ox, oy = g(dx, dy)
        sx, sy = g(*s)
        return (x0 + ox, y0 + oy), (sx, sy)

    def caixa(self, nome):
        tipo, p = self.tipos[nome]
        ao_longo, transversal = CAIXA.get(tipo, CAIXA_PADRAO)
        if tipo == 'Transformer':
            transversal = max(abs(y) for _, y, _ in self.tabela(nome)) + 12
        elif tipo == 'CScript':
            transversal = max(abs(y) for _, y, _ in self.tabela(nome)) + 15
        d, _ = self.geo[nome]
        x0, y0 = self.pos[nome]
        a, b = (ao_longo, transversal) if d in ('right', 'left') else (transversal, ao_longo)
        return (x0 - a, y0 - b, x0 + a, y0 + b)

    def verificar(self):
        """Todo terminal ligado (o PLECS recusa terminal solto) e nenhuma caixa sobre outra."""
        usados = set()
        for pinos in self.nets.values():
            usados.update(pinos)
        for o, d in self.sigs.items():
            usados.add(o)
            usados.update(d)
        soltos = [(c, t) for c in self.tipos for t in self.terminais(c) if (c, t) not in usados]
        assert not soltos, (self.nome, 'terminais sem ligacao', soltos)
        nomes = list(self.pos)
        for i, a in enumerate(nomes):
            xa, ya, xb, yb = self.caixa(a)
            for b in nomes[i + 1:]:
                xc, yc, xd, yd = self.caixa(b)
                assert xb + 10 < xc or xd + 10 < xa or yb + 10 < yc or yd + 10 < ya, \
                    (self.nome, 'blocos proximos', a, self.pos[a], b, self.pos[b])

    # --- roteamento --------------------------------------------------------
    def conexoes(self):
        xs = [p[0] for p in self.pos.values()]
        ys = [p[1] for p in self.pos.values()]
        tela = roteador.Tela(min(xs) - 160, min(ys) - 160, max(xs) + 160, max(ys) + 160)
        for nome in self.pos:
            tela.obstaculo(self.caixa(nome), nome)
        saida = []
        grupos = [('Wire', nome, pinos) for nome, pinos in self.nets.items()]
        grupos += [('Signal', f'sinal:{o[0]}:{o[1]}', [o, *d]) for o, d in self.sigs.items()]
        for tipo, rede, pinos in grupos:
            assert len(pinos) >= 2, (self.nome, rede, pinos)
            terms = []
            for c, t in pinos:
                p, s = self.terminal(c, t)
                terms.append((c, t, p, s))
            caminhos = roteador.rotear(tela, rede, terms)
            corpo = (f'Type {tipo} SrcComponent {q(pinos[0][0])} SrcTerminal {pinos[0][1]} '
                     + roteador.arvore(caminhos, q))
            saida.append('Connection { ' + corpo + ' }')
        return saida

    def texto(self, opcoes):
        self.verificar()
        xs = [p[0] for p in self.pos.values()]
        ys = [p[1] for p in self.pos.values()]
        self.deslocar(60 - min(xs), 60 - min(ys))      # origem perto do canto da janela
        con = self.conexoes()
        cab = BASE.read_text(encoding='utf-8').replace('\r\n', '\n').split('  Schematic {')[0]
        for chave, valor in dict(Name=self.nome, TimeSpan='Tstop', InitializationCommands=self.init, **opcoes).items():
            cab, n = re.subn(r'(?m)^  ' + chave + r'\s+"[^"\n]*"', lambda m: '  ' + chave + ' ' + q(valor), cab)
            assert n == 1, chave
        cab += ''.join(f'  Terminal {{ Type Output Index "{i}" }}\n' for i, _ in self.saidas)
        larg = max(p[0] for p in self.pos.values()) + 120
        alt = max(p[1] for p in self.pos.values()) + 120
        zoom = round(min(0.9, 1500 / larg, 820 / alt), 3)
        corpo = (f'  Schematic {{ Location [40, 40; 1600, 900] ZoomFactor {zoom} SliderPosition [0, 0] '
                 f'ShowBrowser off BrowserWidth 100\n'
                 + '\n'.join('    ' + self.texto_componente(c) for c in self.comp)
                 + '\n' + '\n'.join('    ' + c for c in con) + '\n  }\n}\n')
        txt = cab + corpo
        assert txt.isascii(), self.nome
        assert txt.count('{') == txt.count('}'), self.nome
        self.extensao = (larg, alt, zoom)
        return txt

    def gravar(self, opcoes):
        caminho = SIM / f'{self.nome}.plecs'
        caminho.write_bytes(self.texto(opcoes).replace('\n', '\r\n').encode('ascii'))
        return caminho


# ---------------------------------------------------------------------------
# C-Script do controle (OP_AMP1 e OP_AMP14 da Fig. A.1)
# ---------------------------------------------------------------------------
DECL = r'''#include <math.h>
#define HV    ParamRealData(0,0)
#define VREF  ParamRealData(1,0)
#define W0    ParamRealData(2,0)
#define R1    ParamRealData(3,0)
#define R2    ParamRealData(4,0)
#define R3    ParamRealData(5,0)
#define C1    ParamRealData(6,0)
#define C2    ParamRealData(7,0)
#define C3    ParamRealData(8,0)
#define VSAT  ParamRealData(9,0)
#define WF    ParamRealData(10,0)
#define X0    ParamRealData(11,0)
#define AW    ParamRealData(12,0)
/* Cv(s) = KI/s * (1 + s/WZ1)/(1 + s/WP1) * (1 + s/WZ2)/(1 + s/WP2), p. 13 */
#define KI    (1.0/(R1*(C1 + C2)))
#define WZ1   (1.0/(R2*C1))
#define WP1   ((C1 + C2)/(R2*C1*C2))
#define WZ2   (1.0/((R1 + R3)*C3))
#define WP2   (1.0/(R3*C3))
/* estados: 0 amostra Hv*vout filtrada, 1 integrador, 2 e 3 atrasos dos dois pares zero-polo */
#define VR    (VREF*sin(W0*CurrentTime))
#define VM    (limita(ContState(0), VSAT))
#define Y1    ((WP1/WZ1)*ContState(1) + (1.0 - WP1/WZ1)*ContState(2))
#define Y2    ((WP2/WZ2)*Y1 + (1.0 - WP2/WZ2)*ContState(3))
#define VC_LIVRE (VR + Y2)
static double limita(double u, double l) { return u > l ? l : (u < -l ? -l : u); }
'''
START = r'''ContState(0) = 0.0;
ContState(1) = X0;
ContState(2) = X0;
ContState(3) = X0;'''
OUTPUT = r'''OutputSignal(0,0) = limita(VC_LIVRE, VSAT);
OutputSignal(1,0) = VR;
OutputSignal(2,0) = VM;
OutputSignal(3,0) = VC_LIVRE;'''
# Sem ZCSignal no limitador: a ondulacao de chaveamento em vc_livre perto de +-5 V gerava mais de 1000
# cruzamentos consecutivos (erro do PLECS no diagnostico de 0,15 s a 176 V); o passo maximo resolve a quina.
DERIV = r'''double e = VR - VM;
double u = VC_LIVRE;
int trava = (AW > 0.5) && ((u > VSAT && e > 0.0) || (u < -VSAT && e < 0.0));
ContDeriv(0) = WF*(HV*InputSignal(0,0) - ContState(0));
ContDeriv(1) = trava ? 0.0 : KI*e;
ContDeriv(2) = WP1*(ContState(1) - ContState(2));
ContDeriv(3) = WP2*(Y1 - ContState(3));'''
CS_PARAMS = 'Hv,Vref_pk,2*pi*fr,cR1,cR2,cR3,cC1,cC2,cC3,Vsat,2*pi*f_filtro,x0,anti_windup'


def estabilizador():
    m = Modelo('estabilizador_serie', INIT, x_saida=2350, y_saida=380, passo_saida=30)
    # ---------------- rede e transformador T_31 ----------------
    m.add('Voltmeter', 'Vm_Vin', 60, 300, direcao='up')
    m.add('ACVoltageSource', 'Vin', 140, 300, dict(V='Vin_pk', w='2*pi*fr', phi=0), 'up')
    m.add('Ground', 'GND_rede', 140, 420, direcao='up')
    m.add('Ammeter', 'Am_Iin', 200, 200, direcao='left')
    m.add('Resistor', 'R_p', 270, 200, dict(R='Rw'), 'right')
    m.add('Inductor', 'L_p', 340, 200, dict(L='Llk', i_init='im0'), 'left')
    m.add('Transformer', 'T31', 430, 300,
          dict(Windings='[1 2]', n='[Np Ns Nt]', Polarity='+', Lm='Lm', im0='im0'), 'right', 'on')
    m.no('rede_p', ('Vin', 1), ('Vm_Vin', 1), ('Am_Iin', 1))
    m.no('rede_n', ('Vin', 2), ('Vm_Vin', 2), ('GND_rede', 1), ('T31', 2))
    m.no('pri_a', ('Am_Iin', 2), ('R_p', 2))
    m.no('pri_b', ('R_p', 1), ('L_p', 1))
    m.no('pri_c', ('L_p', 2), ('T31', 1))
    # secundario direto (81 espiras): ponto -> Vout1, outro terminal -> no X do filtro
    m.add('Inductor', 'L_s', 530, 100, dict(L='Llk', i_init=0), 'left')
    m.add('Resistor', 'R_s', 600, 100, dict(R='Rw'), 'left')
    m.no('sd_a', ('T31', 3), ('L_s', 1))
    m.no('sd_b', ('L_s', 2), ('R_s', 1))
    # secundario do retificador (57 espiras) e ponte BD11
    m.add('Inductor', 'L_t', 520, 390, dict(L='Llk', i_init=0), 'left')
    m.add('Resistor', 'R_t', 590, 390, dict(R='Rw'), 'left')
    for nome, x, y in (('Db1', 660, 330), ('Db2', 660, 450), ('Db3', 740, 330), ('Db4', 740, 450)):
        m.add('Diode', nome, x, y, dict(Vf='Vf_d', Ron='Ron_d'), 'down')
    m.no('st_a', ('T31', 5), ('L_t', 1))
    m.no('st_b', ('L_t', 2), ('R_t', 1))
    m.no('ret_a', ('R_t', 2), ('Db1', 1), ('Db2', 2))
    m.no('ret_b', ('T31', 6), ('Db3', 1), ('Db4', 2))
    # barramento CC: R2 + C4 (Fig. A.1) e VP5
    m.add('Resistor', 'R2_bus', 820, 360, dict(R='R2_bus'), 'up')
    m.add('Capacitor', 'C4', 820, 440, dict(C='C4', v_init='Vbus0'), 'up')
    m.add('Voltmeter', 'Vm_Vdc', 880, 400, direcao='up')
    # ponte completa: perna esquerda MOS3/MOS4 (ponto medio = Vout2), perna direita MOS2/MOS1 (para L2)
    for nome, x, y in (('MOS3', 980, 340), ('MOS4', 980, 460), ('MOS2', 1100, 340), ('MOS1', 1100, 460)):
        m.add('MosfetWithDiode', nome, x, y, dict(Ron='Ron_m', s_init=0), 'up')
    m.add('Voltmeter', 'Vm_vab', 1040, 560, direcao='right')
    m.no('bus_p', ('Db1', 2), ('Db3', 2), ('R2_bus', 1), ('Vm_Vdc', 1), ('MOS3', 1), ('MOS2', 1))
    m.no('c4_a', ('R2_bus', 2), ('C4', 1))
    m.no('bus_n', ('Db2', 1), ('Db4', 1), ('C4', 2), ('Vm_Vdc', 2), ('MOS4', 2), ('MOS1', 2))
    # filtro L2-C1 e ligacao serie
    m.add('Inductor', 'L2', 1180, 400, dict(L='L2', i_init=0), 'left')
    m.add('Ammeter', 'Am_IL', 1250, 400, direcao='left')
    m.add('Resistor', 'R5', 1310, 460, dict(R='R5'), 'up')
    m.add('Capacitor', 'C1', 1310, 530, dict(C='C1f', v_init=0), 'up')
    m.add('Voltmeter', 'Vm_vcomp', 1370, 490, direcao='up')
    m.add('Voltmeter', 'Vm_vsec', 1370, 250, direcao='up')
    m.add('Voltmeter', 'Vm_Vout', 1450, 300, direcao='up')
    m.add('Ground', 'GND', 1310, 640, direcao='up')
    m.no('perna_dir', ('MOS2', 2), ('MOS1', 1), ('Vm_vab', 1), ('L2', 1))
    m.no('l2_b', ('L2', 2), ('Am_IL', 1))
    m.no('X', ('Am_IL', 2), ('R5', 1), ('Vm_vcomp', 1), ('Vm_vsec', 2), ('T31', 4))
    m.no('c1_a', ('R5', 2), ('C1', 1))
    # cargas
    m.add('Ammeter', 'Am_Iout', 1530, 100, direcao='left')
    m.add('Switch', 'Sw_R', 1600, 220, dict(s_init='k_res'), 'up')
    m.add('Resistor', 'R_carga', 1600, 320, dict(R='R_carga'), 'up')
    m.add('Constant', 'K_res', 1690, 220, dict(Value='k_res', DataType=10), 'left')
    m.add('Switch', 'Sw_NL', 1700, 100, dict(s_init='k_nl'), 'left')
    m.add('Constant', 'K_nl', 1700, 20, dict(Value='k_nl', DataType=10), 'down')
    m.add('Resistor', 'R14', 1780, 100, dict(R='Rs_nl'), 'left')
    for nome, x, y in (('Dn1', 1860, 180), ('Dn2', 1860, 300), ('Dn3', 1940, 180), ('Dn4', 1940, 300)):
        m.add('Diode', nome, x, y, dict(Vf='Vf_d', Ron='Ron_d'), 'down')
    m.add('Resistor', 'R12', 2020, 210, dict(R='Resr_nl'), 'up')
    m.add('Capacitor', 'C3', 2020, 280, dict(C='C_nl', v_init='Vnl0'), 'up')
    m.add('Resistor', 'R10', 2090, 240, dict(R='R_nl'), 'up')
    m.add('Voltmeter', 'Vm_Vnl', 2160, 240, direcao='up')
    m.no('Vout1', ('R_s', 2), ('Vm_vsec', 1), ('Vm_Vout', 1), ('Am_Iout', 1))
    m.no('carga', ('Am_Iout', 2), ('Sw_R', 1), ('Sw_NL', 1))
    m.no('r_a', ('Sw_R', 2), ('R_carga', 1))
    m.no('nl_a', ('Sw_NL', 2), ('R14', 1))
    m.no('nl_ca', ('R14', 2), ('Dn1', 1), ('Dn2', 2))
    m.no('nl_p', ('Dn1', 2), ('Dn3', 2), ('R12', 1), ('R10', 1), ('Vm_Vnl', 1))
    m.no('nl_c3', ('R12', 2), ('C3', 1))
    m.no('nl_n', ('Dn2', 1), ('Dn4', 1), ('C3', 2), ('R10', 2), ('Vm_Vnl', 2))
    m.no('Vout2', ('MOS3', 2), ('MOS4', 1), ('Vm_vab', 2), ('C1', 2), ('Vm_vcomp', 2), ('Vm_Vout', 2),
         ('R_carga', 2), ('Dn3', 1), ('Dn4', 2), ('GND', 1))
    m.sinal(('K_res', 1), ('Sw_R', 3))
    m.sinal(('K_nl', 1), ('Sw_NL', 3))

    # ---------------- controle e modulador ----------------
    m.add('CScript', 'Controle', 800, 830, dict(
        NumInputs=1, NumOutputs='[1 1 1 1]', NumContStates=4, NumDiscStates=0, NumZCSignals=0,
        DirectFeedthrough=0, Ts=0, Parameters=CS_PARAMS, LangStandard=2, GnuExtensions=2, RuntimeCheck=2,
        Declarations=DECL, StartFcn=START, OutputFcn=OUTPUT, DerivativeFcn=DERIV, UpdateFcn='', TerminateFcn=''))
    m.add('TriangleGenerator', 'VTRI1', 960, 760, dict(Min='-Vd', Max='Vd', f='fs', DutyCycle=0.5, Delay=0))
    m.add('TriangleGenerator', 'VTRI2', 960, 920, dict(Min='-Vd', Max='Vd', f='fs', DutyCycle=0.5, Delay='0.5/fs'))
    for nome, y in (('COMP3', 740), ('COMP3_inv', 810), ('COMP1', 880), ('COMP1_inv', 950)):
        m.add('Comparator', nome, 1100, y)
    m.sinal(('Vm_Vout', 3), ('Controle', 1))
    m.sinal(('Controle', 2), ('COMP3', 1), ('COMP3_inv', 2), ('COMP1', 1), ('COMP1_inv', 2))
    m.sinal(('VTRI1', 1), ('COMP3', 2), ('COMP3_inv', 1))
    m.sinal(('VTRI2', 1), ('COMP1', 2), ('COMP1_inv', 1))
    m.sinal(('COMP3', 3), ('MOS2', 3))       # Vpwm1
    m.sinal(('COMP3_inv', 3), ('MOS1', 3))   # Vpwm2
    m.sinal(('COMP1', 3), ('MOS4', 3))       # Vpwm22
    m.sinal(('COMP1_inv', 3), ('MOS3', 3))   # Vpwm11
    # terminais do C-Script: 1 entrada vout; 2 vc, 3 vref, 4 vm, 5 vc sem limite
    for nome, o in SAIDAS_EST:
        m.saida(nome, o)
    return m


SAIDAS_EST = [('vin_V', ('Vm_Vin', 3)), ('iin_A', ('Am_Iin', 3)), ('vout_V', ('Vm_Vout', 3)), ('iout_A', ('Am_Iout', 3)),
              ('vsec_direto_V', ('Vm_vsec', 3)), ('vcomp_V', ('Vm_vcomp', 3)), ('vdc_V', ('Vm_Vdc', 3)),
              ('iL_A', ('Am_IL', 3)), ('vc_V', ('Controle', 2)), ('vref_V', ('Controle', 3)), ('vm_V', ('Controle', 4)),
              ('vc_livre_V', ('Controle', 5)), ('vdc_nl_V', ('Vm_Vnl', 3)), ('vab_V', ('Vm_vab', 3))]
SENTIDOS = dict(
    vin_V='tensao da rede, terminal + de Vin menos terminal - (fase 0, seno)',
    iin_A='corrente no primario, da fonte para o terminal com ponto de T31 (inclui magnetizacao)',
    vout_V='v(Vout1) - v(Vout2), tensao total nos terminais da carga',
    iout_A='corrente que sai de Vout1 e entra na carga (zero a vazio)',
    vsec_direto_V='v(Vout1) - v(X): secundario direto de 81 espiras, inclui as quedas internas (VP2)',
    vcomp_V='v(X) - v(Vout2): tensao no capacitor C1 do filtro do inversor (VP3)',
    vdc_V='barramento CC, v(bus_p) - v(bus_n) (VP5)',
    iL_A='corrente em L2, da perna direita da ponte para o no X (I1)',
    vc_V='saida de OP_AMP14 (comando), limitada a +-5 V',
    vref_V='referencia 4 sen(2 pi 60 t) (V1)',
    vm_V='tensao medida Hv*vout na saida de OP_AMP1 (filtrada em 500 kHz)',
    vc_livre_V='comando antes do limite de +-5 V (diagnostico de saturacao)',
    vdc_nl_V='tensao CC da carga nao linear (VP4)',
    vab_V='tensao entre as pernas da ponte, v(perna direita) - v(Vout2)')
UNID = {k: k.rsplit('_', 1)[1] for k, _ in SAIDAS_EST}


def carga_isolada():
    m = Modelo('carga_nao_linear_isolada', INIT_NL, x_saida=900, y_saida=60, passo_saida=40)
    m.add('Voltmeter', 'Vm_f', 60, 240, direcao='up')
    m.add('ACVoltageSource', 'Vf', 140, 240, dict(V='Vf_pk', w='2*pi*fr', phi=0), 'up')
    m.add('Ammeter', 'Am_f', 220, 140, direcao='left')
    m.add('Resistor', 'Rs', 300, 140, dict(R='Rs_nl'), 'left')
    m.add('Ground', 'GND', 140, 380, direcao='up')
    for nome, x, y in (('D1', 380, 200), ('D2', 380, 320), ('D3', 460, 200), ('D4', 460, 320)):
        m.add('Diode', nome, x, y, dict(Vf='Vf_d', Ron='Ron_d'), 'down')
    m.add('Resistor', 'R12', 540, 230, dict(R='Resr_nl'), 'up')
    m.add('Capacitor', 'C3', 540, 300, dict(C='C_nl', v_init='Vnl0'), 'up')
    m.add('Resistor', 'R10', 610, 260, dict(R='R_nl'), 'up')
    m.add('Voltmeter', 'Vm_cc', 680, 260, direcao='up')
    m.no('f_p', ('Vf', 1), ('Vm_f', 1), ('Am_f', 1))
    m.no('f_a', ('Am_f', 2), ('Rs', 1))
    m.no('ca', ('Rs', 2), ('D1', 1), ('D2', 2))
    m.no('f_n', ('Vf', 2), ('Vm_f', 2), ('GND', 1), ('D3', 1), ('D4', 2))
    m.no('cc_p', ('D1', 2), ('D3', 2), ('R12', 1), ('R10', 1), ('Vm_cc', 1))
    m.no('c3', ('R12', 2), ('C3', 1))
    m.no('cc_n', ('D2', 1), ('D4', 1), ('C3', 2), ('R10', 2), ('Vm_cc', 2))
    for nome, o in (('vf_V', ('Vm_f', 3)), ('if_A', ('Am_f', 3)), ('vdc_nl_V', ('Vm_cc', 3))):
        m.saida(nome, o)
    return m


# ---------------------------------------------------------------------------
# Comandos de inicializacao (valores padrao; ModelVars do executor sobrescrevem)
# ---------------------------------------------------------------------------
def g(v):
    return f'{v:.12g}'


T_, R_, I_, C_, N_, H_ = 'transformador', 'retificador', 'inversor', 'controle', 'carga_nao_linear', 'simulacao'
PSIM = {f'c{k}': V(C_, f'{k}_psim') for k in ('R1', 'R2', 'R3', 'C1', 'C2', 'C3')}
CALC = {f'c{k}': float('%.6g' % V(C_, f'{k}_calc')) for k in ('R1', 'R2', 'R3', 'C1', 'C2', 'C3')}
COMUM = ('% Trabalho 5 - condicionador de tensao alternada 2 kVA, compensacao serie aditiva.\n'
         '% Gerado por gerar_modelos.py a partir de desenvolvimento/calculos/parametros.json; unidades SI.\n'
         f"fr={g(V('especificacao', 'fr'))}; fs={g(V(I_, 'fs'))}; Vd={g(V(C_, 'Vtri_pk'))};\n"
         f"Np={g(V(T_, 'Np'))}; Ns={g(V(T_, 'Ns_direto'))}; Nt={g(V(T_, 'Nt_ret'))}; Lm={g(V(T_, 'Lm'))}; "
         f"Rw={g(V(T_, 'R_enrol'))}; Llk={g(V(T_, 'L_disp'))};\n"
         f"Vf_d={g(V(H_, 'Vf_diodo'))}; Ron_d={g(V(H_, 'Ron_diodo'))}; Ron_m={g(V(H_, 'Ron_mos'))};\n"
         f"C4={g(V(R_, 'C4'))}; R2_bus={g(V(R_, 'R2_esr'))}; L2={g(V(I_, 'L2'))}; C1f={g(V(I_, 'C1f'))}; R5={g(V(I_, 'R5f'))};\n"
         f"Rs_nl={g(V(N_, 'Rs'))}; R_nl={g(V(N_, 'Rcc'))}; C_nl={g(V(N_, 'Ccc'))}; Resr_nl={g(V(N_, 'Resr'))};\n"
         f"Hv={g(V(C_, 'Hv_psim'))}; Vref_pk={g(V(C_, 'Vref_pk'))}; Vsat={g(V(C_, 'Vsat'))}; f_filtro={g(V(H_, 'f_filtro'))};\n")
INIT = (COMUM + '% Variaveis de cenario (sobrescritas por ModelVars); padrao = 220 V, carga resistiva plena, Fig. A.1:\n'
        + ' '.join(f'{k}={g(v)};' for k, v in PSIM.items()) + '\n'
        "Vin_pk=311.126983722; im0=-0.137549; k_res=1; k_nl=0; R_carga=34.5714285714; Vbus0=170; Vnl0=0;\n"
        "x0=0; anti_windup=1; Tstop=0.5;\n")
INIT_NL = (COMUM + '% Variaveis de cenario:\nVf_pk=311.126983722; Vnl0=285; Tstop=0.5;\n')
SOL = V(H_, 'solver')
OPC = dict(Solver=SOL['Solver'], MaxStep=f"{SOL['MaxStep']:g}", RelTol=f"{SOL['RelTol']:g}", AbsTol=f"{SOL['AbsTol']:g}")

# ---------------------------------------------------------------------------
# Matriz de ensaios
# ---------------------------------------------------------------------------
FR = V('especificacao', 'fr')
TSPAN = V(H_, 'TimeSpan')
JAN = V(H_, 'janela')
VNL0 = 285.0


def grade(*faixas):
    return [[round(a, 9), round(b, 9), p] for a, b, p in faixas]


def cenario(vin, carga, P=0.0, conj=PSIM):
    vpk = math.sqrt(2) * vin
    R = 1e6 if carga != 'res' else V('especificacao', 'Vo') ** 2 / P
    vbus0 = math.sqrt(2) * vin * V(T_, 'Nt_ret') / V(T_, 'Np') * (0.985 - (0.05 * P / 1400 if carga == 'res' else 0.06 if carga == 'nl' else 0))
    return dict(conj, Vin_pk=round(vpk, 9), im0=round(-vpk / (2 * math.pi * FR * V(T_, 'Lm')), 9),
                k_res=1 if carga == 'res' else 0, k_nl=1 if carga == 'nl' else 0, R_carga=round(R, 9),
                Vbus0=round(vbus0, 3), Vnl0=VNL0 if carga == 'nl' else 0.0, x0=0.0, anti_windup=1, Tstop=TSPAN)


DESC = dict(vazio='a vazio (Sw_R e Sw_NL abertas)', res='carga resistiva', nl='carga nao linear da Fig. A.1')
SECAO = {176: '5.1', 220: '5.2', 264: '5.3'}
E = {}
for vin in (176, 220, 264):
    for carga in ('vazio', 'res', 'nl'):
        P = 1400.0 if carga == 'res' else 0.0
        E[f'sec5_{vin}_{carga}'] = dict(
            modelo='estabilizador_serie', grupo='secao_5',
            descricao=f'Secao {SECAO[vin]}: Vin = {vin} V eficazes, {DESC[carga]}' + (' plena (1400 W, 34,571 Ohm)' if carga == 'res' else ''),
            ModelVars=cenario(vin, carga, P), TimeSpan=TSPAN,
            grade=grade((0.0, TSPAN, 1e-4), (JAN[0], JAN[1], 5e-6), (JAN[0], JAN[0] + 1 / FR, 5e-7)),
            janelas=dict(regime=JAN, detalhe_pwm=[JAN[0], JAN[0] + 1 / FR]), Timeout=3600,
            vin=vin, carga=carga, P_alvo=P)
    for k in range(1, 10):
        P = 140.0 * k
        E[f'reg_{vin}_{int(P):04d}'] = dict(
            modelo='estabilizador_serie', grupo='regulacao',
            descricao=f'Secao 5.4: Vin = {vin} V eficazes, carga resistiva de {P:.0f} W nominais (R = 220^2/P)',
            ModelVars=cenario(vin, 'res', P), TimeSpan=TSPAN, grade=grade((0.0, TSPAN, 1e-4), (JAN[0], JAN[1], 1e-5)),
            janelas=dict(regime=JAN), Timeout=3600, vin=vin, carga='res', P_alvo=P)
E['conv_176_nl'] = dict(E['sec5_176_nl'], grupo='convergencia', MaxStep=5e-7, RelTol=1e-6,
                       descricao='Convergencia: Secao 5.1 com carga nao linear, MaxStep = 0,5 us e RelTol = 1e-6',
                       grade=grade((0.0, TSPAN, 1e-4), (JAN[0], JAN[1], 5e-6)), janelas=dict(regime=JAN))
E['cnl_isolada_220'] = dict(
    modelo='carga_nao_linear_isolada', grupo='carga_isolada',
    descricao='Carga nao linear da Fig. A.3 (1,065 Ohm, 2200 uF + 0,1 Ohm, 65 Ohm) com fonte ideal de 311 V de pico e 60 Hz',
    ModelVars=dict(Vf_pk=round(math.sqrt(2) * 220, 9), Vnl0=VNL0, Tstop=TSPAN), TimeSpan=TSPAN,
    grade=grade((0.0, TSPAN, 1e-4), (JAN[0], JAN[1], 5e-6)), janelas=dict(regime=JAN), Timeout=1200,
    vin=220, carga='nl', P_alvo=0.0)

if __name__ == '__main__':
    info = {}
    for m in (estabilizador(), carga_isolada()):
        caminho = m.gravar(OPC)
        info[m.nome] = dict(arquivo=caminho.name, colunas=['tempo_s'] + [n for _, n in m.saidas],
                            componentes=len(m.comp), nos=len(m.nets), sinais=len(m.sigs))
        print(f'{caminho.name}: {len(m.comp)} componentes, {len(m.nets)} nos, {len(m.saidas)} saidas, '
              f'extensao {m.extensao}')
    info['estabilizador_serie']['sentidos'] = SENTIDOS
    info['estabilizador_serie']['unidades'] = UNID
    info['carga_nao_linear_isolada']['sentidos'] = dict(vf_V='fonte ideal', if_A='corrente da fonte para a carga',
                                                         vdc_nl_V='tensao CC da carga')
    (SIM / 'modelos.json').write_text(json.dumps(dict(solver=OPC, modelos=info), indent=1, ensure_ascii=False), encoding='utf-8')
    (SIM / 'ensaios.json').write_text(json.dumps(E, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(E), 'ensaios gravados em ensaios.json')
