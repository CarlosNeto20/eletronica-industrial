# Trabalho 5: condicionador de tensão alternada de 2 kVA com compensação série aditiva

Eletrônica Industrial (TH0263), UFC. Jonatas Manoel Assunção Felix (539729) e Jose Carlos Moreira de Brito Neto (536962).

Circuito da Fig. A.1 do material da disciplina montado por edição direta do arquivo `.plecs` e simulado no PLECS 5.0 pela interface XML-RPC. Os 38 ensaios previstos foram executados, cada um com CSV e registro de execução.

## Arquivos principais

| Caminho | Conteúdo |
|---|---|
| `artigo/Trabalho5_Condicionador_Serie_2kVA.pdf` e `.docx` | Artigo IEEE A4, 7 páginas. O texto e as figuras são gerados por `artigo/fonte/` a partir dos resultados; as limitações estão no fim da Seção VII. |
| `desenvolvimento/calculos.py` | Gera `calculos/parametros.json` (cada valor marcado como especificação, analítico, psim ou hipótese, com unidade e página) e o Bode da malha. |
| `simulação PLECS/gerar_modelos.py` | Gera `estabilizador_serie.plecs`, `carga_nao_linear_isolada.plecs`, `modelos.json` (sinais, unidades, ordem das colunas) e `ensaios.json` (38 casos). O `exemplo.plecs` original serve só de base e não foi alterado. As capturas dos dois esquemas abertos no PLECS estão em `figura/` (Figs. 4 e 5 do artigo). |
| `resultados PLECS/executar_ensaios.py` | Executor XML-RPC (biblioteca padrão). Grava, por ensaio, `<nome>.csv`, `<nome>_rpc.json.gz` e `<nome>_execucao.json` com hashes do modelo e do CSV. |
| `resultados PLECS/analisar_resultados.py` | Confere hashes e regime e gera `metricas.json`, `metricas.md` e `graficos/` (PNG e PDF). |
| `resultados PLECS/log_execucao_todos.txt` | Registro da execução completa: 38 executados, 0 falhas. |

## Ensaios executados

| Grupo | Casos | Conteúdo |
|---|---:|---|
| Seções 5.1 a 5.3 | 9 | 176, 220 e 264 V; a vazio, resistiva plena (34,571 Ω) e não linear plena. |
| Seção 5.4 | 27 | Patamares de 140 a 1260 W; os pontos de 0 e 1400 W vêm dos ensaios acima (11 pontos por curva, eixo em potência ativa medida). |
| Convergência | 1 | 176 V com carga não linear, passo máximo de 0,5 µs e tolerância relativa de 10⁻⁶. |
| Carga não linear isolada | 1 | Mesma carga alimentada por fonte senoidal ideal de 220 V. |

## Principais resultados

- Tensão eficaz da carga entre 219,92 e 220,59 V em todas as condições; erro máximo de +0,27 % e distorção de `vout` abaixo de 1,18 %.
- Regulação de carga: −0,065 %, −0,046 % e −0,040 % para 176, 220 e 264 V.
- O desvio de 220 V tem duas causas verificadas. O divisor R6-R7 da Fig. A.1 com referência de 4 V de pico fixa o alvo em 219,90 V. O OP_AMP14 soma `vref` ao comando; com rede alta o compensador precisa cancelar quase toda essa parcela, e o erro residual em fase eleva a saída em até 0,27 %.
- Carga não linear com o condicionador: 1345 a 1352 W, 2044 a 2078 VA e fator de crista de 2,71 a 2,76. Isolada, com fonte ideal: 1327 W, 2008 VA e fator de crista de 2,63. A diferença para 1400 W e fator 3 vem dos componentes da Fig. A.1 (65 Ω no lado CC contra 54,6 Ω das equações do Anexo 02).
- Convergência: com passo menor, a tensão da carga mudou 0,03 V e a potência 1,0 W.

## Reprodução

Cálculos, modelos, métricas e artigo usam Python 3 com NumPy, Matplotlib, schemdraw e lxml. A partir da pasta `Trabalho 5`:

```bash
python desenvolvimento/calculos.py
```

```bash
python "simulação PLECS/gerar_modelos.py"
```

Com o PLECS Standalone aberto e o XML-RPC habilitado na porta 1080, rode o executor no próprio Windows (no WSL2 em modo NAT a porta do Windows não é alcançável por `localhost`; use o Python do Windows ou `--url`):

```powershell
python "resultados PLECS\executar_ensaios.py" --teste
```

```powershell
python "resultados PLECS\executar_ensaios.py" --todos
```

`--ensaio NOME` roda um caso e `--forcar` refaz casos já concluídos. Depois:

```bash
python "resultados PLECS/analisar_resultados.py"
```

```bash
python artigo/fonte/gerar_figuras_artigo.py
```

```bash
python artigo/fonte/gerar_artigo.py
```

O PDF é exportado pelo Word com `artigo\fonte\exportar_pdf.ps1 -Arquivo <caminho do DOCX>`; se o Word não abrir caminhos `\\wsl`, copie o DOCX para uma pasta do Windows antes.

## Hipóteses e limitações

Declaradas no artigo (Seções V e VII):

- Resultados só de simulação, sem confirmação em bancada. Chaves e diodos ideais (1 mΩ, sem queda direta, sem perdas de comutação), sem tempo morto; transformador linear com os parâmetros da Fig. A.1, sem saturação nem perdas no núcleo; rede sem impedância; amplificadores operacionais sem taxa de subida nem offset. O rendimento de 99,7 % conta apenas as resistências do modelo.
- OP_AMP1 e OP_AMP14 estão num C-Script com saída limitada a ±5 V. Foram acrescentados um anti-windup no integrador e um filtro de 500 kHz na medição (evita laço algébrico); a detecção de cruzamento por zero do bloco foi desligada porque a ondulação de comutação junto ao limite gerava cruzamentos sucessivos.
- Compensador Tipo 3 e carga não linear usam os componentes da Fig. A.1, não os recalculados; a comparação está na Tabela II do artigo e em `parametros.json`.
- O último patamar da seção 5.4 é 1400 W, embora a sequência do material termine em 1000 W. As demais divergências do material (ondulação de 10 % ou 12 %, ganho de −33,23 dB, margem de ganho finita) estão em `parametros.json`, seção `observacoes`.
- O `.gitignore` deixa fora da entrega pública o PDF do professor, as páginas renderizadas em `artigo/qa/`, os CSVs e retornos RPC (cerca de 250 MB, regeneráveis com `--todos`) e os diagnósticos em `resultados PLECS/testes/`.
