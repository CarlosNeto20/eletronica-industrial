"""Conferencia estrutural dos modelos .plecs gerados, sem executar o PLECS (adaptado dos Trabalhos 6 e 7).

Verifica chaves balanceadas, texto ASCII, nomes unicos, parametros existentes na biblioteca do
PLECS 5.0 (simulação PLECS/blocos_biblioteca.json), terminais eletricos ligados uma unica vez,
entradas de sinal com uma unica origem, variaveis dos parametros definidas nos comandos de
inicializacao e ModelVars existentes no modelo. Compila o C-Script com gcc (se houver) sobre
macros simuladas e confere, pela resposta em frequencia, que a realizacao em espaco de estados
reproduz Zf/R1 dos compensadores Tipo 2. Nada disso substitui carregar o modelo no PLECS.
Uso: python "simulação PLECS/conferir_modelos.py"
"""
from pathlib import Path
import re, json, shutil, subprocess, tempfile, sys

SIM = Path(__file__).resolve().parent
ROOT = SIM.parent
BIB = json.loads((SIM / 'blocos_biblioteca.json').read_text(encoding='utf-8'))
MOD = json.loads((SIM / 'modelos.json').read_text(encoding='utf-8'))
ENS = json.loads((SIM / 'ensaios.json').read_text(encoding='utf-8'))
ELETRICO = {'Resistor': 2, 'Inductor': 2, 'Capacitor': 2, 'ACVoltageSource': 2, 'CurrentSource': 2,
            'Voltmeter': 2, 'Ammeter': 2, 'MosfetWithDiode': 2, 'Ground': 1, 'Diode': 2}
ENTRADA_SINAL = {'MosfetWithDiode': [3], 'Comparator': [1, 2], 'Output': [1], 'CurrentSource': [3], 'Goto': [1],
                 'Gain': [1], 'Abs': [1], 'Product': [2, 3]}
FUNCOES = {'sqrt', 'pi', 'inf', 'exp', 'sin', 'cos'}


def blocos(texto, tipo):
    for m in re.finditer(r'\b' + tipo + r'\s*\{', texto):
        i, nivel, aspas, esc = m.end(), 1, False, False
        while nivel and i < len(texto):
            c = texto[i]
            if aspas:
                if esc:
                    esc = False
                elif c == '\\':
                    esc = True
                elif c == '"':
                    aspas = False
            elif c == '"':
                aspas = True
            elif c == '{':
                nivel += 1
            elif c == '}':
                nivel -= 1
            i += 1
        yield texto[m.start():i]


def desescapa(s):
    return json.loads('"' + s + '"')


def portas(v):
    return len(str(v).strip('[]').split())


def conferir(nome):
    erros = []
    texto = (SIM / f'{nome}.plecs').read_bytes().decode('ascii')
    if texto.count('{') != texto.count('}'):
        erros.append('chaves desbalanceadas')
    if '\r\n' not in texto or texto.replace('\r\n', '').count('\n'):
        erros.append('quebras de linha nao sao CRLF')
    init = desescapa(re.search(r'InitializationCommands\s+"((?:[^"\\]|\\.)*)"', texto)[1])
    definidas = set(re.findall(r'(?m)(?:^|;)\s*([A-Za-z_]\w*)\s*=', init))
    comps = {}
    for b in blocos(texto, 'Component'):
        m = re.match(r'Component\s*\{\s*Type\s+(\S+)\s+Name\s+"([^"]*)"', b)
        tipo, cn = m[1], m[2]
        if cn in comps:
            erros.append(f'nome duplicado {cn}')
        params = {k: desescapa(v) for k, v in re.findall(r'Variable\s+"([^"]+)"\s+Value\s+"((?:[^"\\]|\\.)*)"', b)}
        comps[cn] = (tipo, params)
        if tipo not in BIB:
            erros.append(f'tipo sem exemplo na biblioteca: {tipo}')
        else:
            for k in params:
                if k not in BIB[tipo]['parametros']:
                    erros.append(f'{cn}: parametro {k} nao existe em {tipo}')
        alvo = [params.get('Parameters', '')] if tipo == 'CScript' else list(params.values())
        if tipo in ('Goto', 'From'):
            alvo = []                      # rotulos de sinal, nao sao variaveis
        for v in alvo:
            for ident in re.findall(r'(?<![\d.])[A-Za-z_]\w*', v):
                if ident not in definidas and ident not in FUNCOES:
                    erros.append(f'{cn}: variavel {ident} nao definida')
    usados, destinos = {}, {}
    for b in blocos(texto, 'Connection'):
        tipo_con = re.search(r'Type\s+(Wire|Signal)', b)[1]
        for papel, cn, t in re.findall(r'(Src|Dst)Component\s+"([^"]*)"\s+(?:Src|Dst)Terminal\s+(\d+)', b):
            t = int(t)
            if cn not in comps:
                erros.append(f'conexao para componente inexistente {cn}')
                continue
            tipo = comps[cn][0]
            if tipo_con == 'Wire':
                if not 1 <= t <= ELETRICO.get(tipo, 0):
                    erros.append(f'{cn}: terminal eletrico {t} invalido para {tipo}')
                if (cn, t) in usados:
                    erros.append(f'{cn}:{t} ligado em dois fios')
                usados[(cn, t)] = True
            elif papel == 'Dst':
                destinos[(cn, t)] = destinos.get((cn, t), 0) + 1
    for cn, (tipo, params) in comps.items():
        for t in range(1, ELETRICO.get(tipo, 0) + 1):
            if (cn, t) not in usados:
                erros.append(f'{cn}: terminal eletrico {t} desligado')
        entradas = ENTRADA_SINAL.get(tipo, [])
        if tipo == 'CScript':
            entradas = list(range(1, portas(params['NumInputs']) + 1))
        for t in entradas:
            if destinos.get((cn, t), 0) != 1:
                erros.append(f'{cn}: entrada de sinal {t} com {destinos.get((cn, t), 0)} origens')
    idx_top = sorted(int(i) for i in re.findall(r'Terminal\s*\{\s*Type Output Index "(\d+)"', texto))
    idx_out = sorted(int(p['Index']) for t, p in comps.values() if t == 'Output')
    if idx_top != idx_out or idx_out != list(range(1, len(idx_out) + 1)):
        erros.append('terminais de saida inconsistentes')
    if len(MOD['modelos'][nome]['colunas']) != len(idx_out) + 1:
        erros.append('modelos.json nao corresponde aos terminais de saida')
    for en, e in ENS.items():
        if e['modelo'] == nome:
            for k in e['ModelVars']:
                if k not in definidas:
                    erros.append(f'{en}: ModelVar {k} nao definida nos comandos de inicializacao')
    return erros, comps


def compilar_cscript(params):
    gcc = shutil.which('gcc')
    if not gcc:
        return 'gcc ausente; compilacao nao verificada'
    mock = r'''#define _USE_MATH_DEFINES
#include <math.h>
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif
static double _p[32]={1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1}; static double _x[16],_dx[16],_y[8],_z[8],_u[8]; static double CurrentTime;
#define ParamRealData(i,j) (_p[i])
#define ContState(i) (_x[i])
#define ContDeriv(i) (_dx[i])
#define OutputSignal(i,j) (_y[i])
#define ZCSignal(i) (_z[i])
#define InputSignal(i,j) (_u[i])
'''
    fonte = (mock + params['Declarations'] + '\nvoid start(void){\n' + params['StartFcn'] + '\n}\nvoid out(void){\n' +
             params['OutputFcn'] + '\n}\nvoid der(void){\n' + params['DerivativeFcn'] + '\n}\nint main(void){(void)CurrentTime;start();out();der();return 0;}\n')
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / 'cs.c'
        c.write_text(fonte)
        r = subprocess.run([gcc, '-std=c99', '-Wall', '-Wextra', '-Werror', '-o', str(Path(d) / 'a.out'), str(c), '-lm'],
                           capture_output=True, text=True)
        return 'compilado sem avisos (gcc -std=c99 -Wall -Wextra -Werror)' if r.returncode == 0 else 'ERRO: ' + r.stderr


def realizacao_confere():
    """Realizacao do C-Script (x0' = e/(R1 C2); x1' = wp (x0 - x1); y = x0 + (wz/wp - 1) x1) contra Zf/R1."""
    import numpy as np
    P = json.loads((ROOT / 'desenvolvimento/calculos/parametros.json').read_text(encoding='utf-8'))
    pior = 0.0
    for c in (P['corrente']['comp_calc'], P['corrente']['comp_psim'], P['tensao']['comp_calc'], P['tensao']['comp_psim']):
        R1, R2, C1, C2 = c['R1'], c['R2'], c['C1'], c['C2']
        wz, wp = 1 / (R2 * C1), (C1 + C2) / (R2 * C1 * C2)
        A = np.array([[0.0, 0.0], [wp, -wp]])
        B = np.array([[1 / (R1 * C2)], [0.0]])
        Cm = np.array([[1.0, wz / wp - 1]])
        f = np.logspace(-1, 5.5, 400)
        s = 2j * np.pi * f
        h = np.array([(Cm @ np.linalg.solve(si * np.eye(2) - A, B))[0, 0] for si in s])
        ref = (1 + s * C1 * R2) / (R1 * s * (C1 + C2 + s * R2 * C1 * C2))
        pior = max(pior, float(np.max(np.abs(h / ref - 1))))
    return pior


if __name__ == '__main__':
    relatorio, total = {}, 0
    for nome in MOD['modelos']:
        erros, comps = conferir(nome)
        total += len(erros)
        relatorio[nome] = dict(componentes=len(comps), erros=erros)
        print(nome, 'OK' if not erros else erros)
        cs = [p for t, p in comps.values() if t == 'CScript']
        if cs:
            relatorio[nome]['cscript'] = compilar_cscript(cs[0])
            print('  C-Script:', relatorio[nome]['cscript'])
            if relatorio[nome]['cscript'].startswith('ERRO'):
                total += 1
    try:
        err = realizacao_confere()
        relatorio['realizacao_compensadores_erro_relativo_max'] = err
        print('Realizacao dos compensadores: erro relativo maximo %.2e frente a Zf/R1' % err)
    except ImportError:
        relatorio['realizacao_compensadores_erro_relativo_max'] = 'numpy ausente'
    (SIM / 'conferencia_modelos.json').write_text(json.dumps(relatorio, indent=1, ensure_ascii=False), encoding='utf-8')
    sys.exit(1 if total else 0)
