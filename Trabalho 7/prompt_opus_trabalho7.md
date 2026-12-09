Você vai conduzir o Trabalho 7 de Eletrônica Industrial (UFC): projeto de um inversor monofásico em ponte completa, de 6 kW, que injeta na rede de 220 V e 60 Hz a energia de painéis fotovoltaicos, com controle por corrente média (malha de corrente rápida e malha de tensão do barramento lenta). O prazo é curto, por isso o foco deste trabalho é ir direto à simulação no PLECS e recolher os resultados. Trabalhe de forma autônoma e só interrompa para perguntar quando algo realmente impedir o avanço.

## Prioridades por causa do prazo

- NÃO escreva o memorial de desenvolvimento em arquivos .md (nada de índice, inventário, auditoria, capítulos de cálculo, guia do PLECS, resultados ou melhorias em .md na pasta `desenvolvimento`). Esses arquivos, que nos trabalhos anteriores eram parte da entrega, ficam de fora agora.
- Os cálculos entram apenas no que os modelos precisam: um `desenvolvimento/calculos.py` curto que gera `desenvolvimento/calculos/parametros.json` (fonte numérica única dos modelos) e, se útil, os Bodes analíticos em PNG. Nada de texto explicativo além de comentários no código.
- A sequência é: parâmetros, modelos PLECS, execução, CSVs, métricas e gráficos. O artigo só começa depois que houver resultados reais do PLECS (seção 6 deste prompt).

## Importante: você NÃO precisa do mouse nem da interface gráfica do PLECS

Você não precisa controlar o computador, o mouse, o teclado nem a tela do usuário para montar ou editar os circuitos. Um arquivo `.plecs` é texto puro (ASCII, quebras CRLF), com uma estrutura de chaves `Plecs { ... Schematic { Component {...} Connection {...} } }`. Você monta e edita os modelos escrevendo esse texto diretamente, a partir do arquivo exemplo fornecido, exatamente como foi feito nos Trabalhos 4 e 6. Para simular, o PLECS já está aberto no Windows do usuário, com a interface XML-RPC habilitada na porta 1080; ele recebe os comandos de carregar e simular e devolve os sinais, que você grava em CSV. Nenhuma etapa exige clicar em nada. Não use ferramentas de controle de tela (computer use) para este trabalho.

## 0. Leitura obrigatória e ambiente

A pasta do trabalho é `Trabalho 7`, dentro da pasta "Eletrônica Industrial" conectada nesta sessão (`C:\Users\Carlos Neto\Documents\Eletrônica de Potência\Eletrônica Industrial`). Leia, nesta ordem:

1. `Trabalho 7/readme.txt`. É a especificação do projeto (escopo, pontos de atenção, ensaios e entregáveis) e prevalece sobre qualquer suposição sua.
2. `Trabalho 7/documento explicativo/T07-Inversor_Grid_Monofásico_2026.pdf`. Planilha Mathcad impressa (23 páginas). A extração de texto perde raízes, π, expoentes e módulos e troca ohm por "W", então rasterize as páginas que for usar e confira na imagem. O essencial para a simulação está nas seções 3 a 5 (valores e compensadores), no Apêndice 1 (circuito PSIM completo, com todos os valores) e no Apêndice 2 (formas de onda de referência).
3. O arquivo exemplo `Trabalho 7/simulação PLECS/exemplo.plecs`.
4. Como fonte de infraestrutura pronta, e não de valores: o Trabalho 6, que tem um inversor unipolar em ponte de MOSFETs muito próximo deste. Use `Trabalho 6/simulação PLECS/gerar_modelos.py`, `conferir_modelos.py` e `inversor_malha_fechada.plecs` (sintaxe aceita pelo PLECS 5.0, C-Script de compensador, duas portadoras defasadas, terminais de saída), `Trabalho 6/resultados PLECS/executar_ensaios.py` e `analisar_resultados.py`, e `Trabalho 4/desenvolvimento/blocos_biblioteca.json` (nomes de parâmetros por tipo de bloco). Copie e adapte o código; nunca importe valores, ensaios, figuras ou conclusões desses trabalhos.

Crie uma lista de tarefas e mantenha-a atualizada. Antes de cada ferramenta, diga em uma frase o que vai fazer.

Faça uma checagem rápida de ambiente: tipo de shell (Windows ou Linux em VM), Python e bibliotecas disponíveis (numpy, scipy, matplotlib), campo `Version` e hash SHA-256 do exemplo e se `http://localhost:1080` responde como PLECS (por exemplo carregando o exemplo). Se precisar de sintaxe de algum bloco que não está nos Trabalhos 4 e 6, peça acesso de leitura à pasta de instalação do PLECS (`C:\Users\Carlos Neto\Documents\Plexim\PLECS 5.0 (64 bit)`), onde `components.plecs` e as demos mostram cada bloco serializado.

## 1. Regras que valem em todas as fases

- Evidência rastreável. Nenhuma curva, forma de onda ou tabela de simulação pode ser inventada, digitalizada das figuras do PDF ou gerada por um integrador em Python no lugar do solver do PLECS. Python serve para cálculos analíticos, geração dos arquivos .plecs, chamada do PLECS por RPC e pós-processamento. Cada resultado de simulação precisa estar ligado a modelo, hash, opções, CSV e registro de execução.
- Valores do professor. Use os valores do PDF e do Apêndice 1 como base. Ao montar `parametros.json`, recalcule os valores principais e anote no próprio JSON (campo de observação) as divergências que afetam a simulação, sem escrever relatório. As divergências já conhecidas estão na seção 3 do `readme.txt`; as que mudam o resultado são: filtro LCL do Apêndice 1 com ressonância perto de 5,2 kHz, abaixo do cruzamento de 10 kHz da malha de corrente; ganho do sensor de corrente 0,064818 no PSIM contra 0,0776 no projeto; componentes dos compensadores do PSIM diferentes dos calculados; planta da malha de tensão com ganho CC negativo e polo no semiplano direito (atenção ao sinal da realimentação, OP_AMP3 inversor); Mmax = 0,889 em 350 V.
- O PDF é material didático do professor. Não o publique nem copie trechos extensos, e mantenha imagens e extrações de conferência fora de qualquer entrega pública (`.gitignore`).
- Não altere `exemplo.plecs`: trabalhe em arquivos novos. Não apague arquivos do usuário.
- Honestidade nos resultados. Se um critério não for atendido ou uma simulação divergir do Apêndice 2, diga. Limitações (sem perdas de comutação, sem tempo morto, indutores lineares, rede ideal) devem ser declaradas.

## 2. Fase 1: parâmetros (curta)

Escreva `desenvolvimento/calculos.py` e gere `desenvolvimento/calculos/parametros.json` com: Pi, Po, Vimax, Vimin, Voef, fs, fr, Ci, Rci, Lf, Cf, L1 e R8 do Apêndice 1, ganhos dos sensores (projeto e PSIM), Vd, referências de 2,5 V, os dois compensadores Tipo 2 nas duas versões (calculada: R2 = 28,01 kΩ, C1 = 2,102 nF, C2 = 165,7 pF na corrente e R2 = 59,34 kΩ, C1 = 804,6 nF, C2 = 22,99 nF na tensão, ambos com R1 = 10 kΩ; PSIM: 27 kΩ, 2,2 nF, 180 pF e 56 kΩ, 820 nF, 27 nF) e as constantes de tempo usadas no C-Script. Confira rapidamente, em código, Ci = 2,888 mF, Lf = 256 µH, Cf = 35,6 µF, Ai = −8,288 dB e Av = −15,222 dB. Se for barato, gere os Bodes analíticos do laço de corrente e de tensão em PNG para uso posterior no artigo. Não escreva .md.

Interprete o Apêndice 1 e registre a netlist adotada como comentário no gerador de modelos: fonte de corrente quadrada ISQU2 (13 A, 2 Hz, razão 0,5) em paralelo com IDC1 de 3,25 A, ou o módulo SCN1 (420 V, 17,5 A, 400 V, 16,25 A); R5 = 30 mΩ e C1 = 2820 µF; quatro MOSFETs; L2 = 256 µH, sensor ISEN1 no retorno da ponte, R8 = 5 mΩ e C4 = 40 µF, L1 = 25,6 µH e a rede V1 de 311 V de pico e 60 Hz; sensor de rede VSEN1 de 0,003215; divisor R11 = 1000 kΩ e R12 = 6,29 kΩ com OP_AMP3; compensador de tensão com referência de 2,5 V; multiplicador da saída do compensador de tensão pela amostra da rede, formando a referência de corrente; compensador de corrente; dois moduladores com portadoras de ±5 V e 20 kHz, a segunda defasada de 180°, e os inversores lógicos que formam os quatro comandos. Onde a figura for ambígua, escolha a interpretação fisicamente coerente e confirme no PLECS (por exemplo, a corrente injetada deve ficar em fase com a tensão da rede e o barramento deve se manter em torno de 400 V).

## 3. Fase 2: modelos PLECS por edição direta do arquivo de texto

### 3.1 Como o arquivo .plecs é estruturado e editado

Abra `exemplo.plecs` como texto. Ele tem um cabeçalho `Plecs { Name ... Version "5.0" ... InitializationCommands "" ... }` com as opções do solver e um bloco `Schematic { ... }` que contém um único `Component { Type Resistor Name "R1" ... Parameter { Variable "R" Value "1" Show off } }`. A partir dele:

- Copie o cabeçalho inteiro, alterando apenas `Name`, `TimeSpan`, `Solver`, `MaxStep`, `RelTol`, `AbsTol` e `InitializationCommands` (onde ficam as variáveis do modelo, como `Lf = 256e-6;`). Mantenha ASCII e CRLF.
- Cada bloco é um `Component { Type <tipo> Name "<nome>" Show on Position [x, y] Direction <up|down|left|right> Flipped off LabelPosition <lado> Parameter { Variable "<var>" Value "<expressão>" Show off } ... }`. Os nomes de `Variable` de cada tipo devem ser exatamente os da biblioteca (`blocos_biblioteca.json`, modelos do Trabalho 6 ou `components.plecs`). Valores podem ser expressões com as variáveis do `InitializationCommands` ou de `ModelVars`.
- Ligações elétricas são `Connection { Type Wire SrcComponent "A" SrcTerminal 1 DstComponent "B" DstTerminal 2 }`; um nó com vários ramos usa `Branch { DstComponent ... DstTerminal ... }` repetido. Sinais de controle usam `Type Signal`. Numeração de terminais usada no Trabalho 6: diodo 1 anodo e 2 catodo; MOSFET 1 dreno, 2 fonte e 3 gate; fontes 1 positivo; medidores 1 e 2 elétricos e 3 saída; comparador 1 não inversora, 2 inversora e 3 saída.
- Os sinais a exportar vão a blocos `Output` e são declarados no nível superior como `Terminal { Type Output Index "n" }`. Não use Scopes: a exportação por RPC só enxerga terminais de saída. Registre em `simulação PLECS/modelos.json` a ordem das colunas de cada modelo.
- Controle: C-Script (como o `Controle` do Trabalho 6) ou blocos nativos de função de transferência para os dois compensadores Tipo 2, com saturação de ±5 V e anti-windup, o multiplicador pela amostra da rede e o modulador unipolar com duas portadoras triangulares de ±5 V e 20 kHz, a segunda atrasada de meio período.

Escreva `simulação PLECS/gerar_modelos.py`, que lê `parametros.json` e o cabeçalho do exemplo e grava os modelos, e reaproveite `conferir_modelos.py` do Trabalho 6 para uma conferência estrutural antes de mandar ao PLECS (chaves balanceadas, nomes únicos, parâmetros válidos, terminais ligados uma única vez, sinais com uma única origem). O PLECS recusa carregar modelos com terminal solto coberto por fio ou com blocos sobrepostos, então posicione os blocos numa grade sem colisões.

### 3.2 Modelos

- `inversor_grid_completo.plecs`: fontes de corrente de entrada (ou módulo FV), R5 e C1, ponte, LCL, rede, sensores, malha de tensão, multiplicador pela amostra da rede, malha de corrente e modulador. É o modelo dos ensaios da seção 6 do PDF, parametrizado por variáveis em `ModelVars` (corrente mínima e máxima de entrada, período do degrau, fonte de corrente ou FV, ganhos e componentes "projeto" ou "PSIM").
- Gerador FV dentro do mesmo modelo ou em cópia: modelo de um diodo com fonte de corrente controlada por C-Script ou tabela, ajustado a Voc = 420 V, Isc = 17,5 A, Vmp = 400 V e Imp = 16,25 A.
- `inversor_malha_corrente.plecs` (opcional, só se precisar diagnosticar a malha de corrente): barramento CC ideal, ponte, LCL, rede e malha de corrente com referência senoidal imposta.

### 3.3 Regras de implementação

- Condições iniciais coerentes (C1 em 400 V, estados dos compensadores próximos do regime) para encurtar a partida. Solver implícito com passo máximo e tolerâncias explícitas (por exemplo Radau, MaxStep de 2,5 µs, RelTol 1e−6, AbsTol 1e−8), registrados no `_execucao.json`.
- A simulação de 1,2 s a 20 kHz é pesada. Use grade de saída por janela (`OutputTimes` especificados): grade grossa (por exemplo 50 µs) na visão completa e grade fina (por exemplo 1 µs) só nas janelas de detalhe. Evite CSVs de dezenas de megabytes.
- Valide cada modelo antes de rodar longo: carregue no PLECS e simule 2 ms. Se o PLECS acusar erro de carga, leia a mensagem, corrija o gerador e repita. Não salve os modelos pela interface do PLECS, porque a gravação normaliza a formatação e muda o hash.

## 4. Fase 3: execução por RPC

O PLECS está aberto no Windows do usuário com a interface RPC na porta 1080. Escreva `resultados PLECS/executar_ensaios.py` usando apenas a biblioteca padrão do Python (xmlrpc.client, json, gzip, csv, hashlib, argparse), adaptado do Trabalho 6. O núcleo é:

```python
import xmlrpc.client
p = xmlrpc.client.ServerProxy('http://localhost:1080', allow_none=True)
p.plecs.load(r'C:/Users/Carlos Neto/Documents/Eletrônica de Potência/Eletrônica Industrial/Trabalho 7/simulação PLECS/inversor_grid_completo.plecs')
r = p.plecs.simulate('inversor_grid_completo', {
    'ModelVars': {...},
    'SolverOpts': {'Solver': 'radau', 'MaxStep': 2.5e-6, 'RelTol': 1e-6, 'AbsTol': 1e-8,
                   'TimeSpan': 1.2, 'OutputTimesOption': 'specified', 'OutputTimes': [...],
                   'Timeout': 1800}})
t, valores = r['Time'], r['Values']   # uma lista por terminal de saída
```

O executor aceita `--teste` (2 ms), `--ensaio nome` (repetível), `--todos` e `--forcar`; preserva execuções já concluídas com o mesmo hash de modelo e de opções; grava para cada ensaio o `.csv`, o retorno nativo compactado `_rpc.json.gz` e um `_execucao.json` (data, hash do modelo, ModelVars, opções do solver, duração, amostras, colunas, hash do CSV, status); fecha e recarrega o modelo antes de simular; e registra falhas sem criar resultado fictício.

Como alcançar a porta 1080:

1. Teste primeiro a partir da sua shell. Se ela alcançar `http://localhost:1080`, rode tudo você mesmo.
2. Se a sua shell for uma VM Linux, ela não enxerga o `localhost` do Windows (foi o que aconteceu no Trabalho 6). Nesse caso, se você tiver a ferramenta de sessão Remote Control no computador do usuário, inicie-a na pasta "Eletrônica Industrial" e peça a ela que rode o executor no PowerShell do Windows, na pasta `Trabalho 7`; os CSVs aparecem na pasta compartilhada e você continua a análise a partir deles. Isso não envolve mouse nem tela.
3. Só se nenhuma das duas opções existir, peça ao usuário, numa única mensagem, que rode no PowerShell, na pasta `Trabalho 7`, o comando `python "resultados PLECS\executar_ensaios.py" --todos` (qualquer Python 3 do Windows serve, porque o executor só usa a biblioteca padrão; se `python` não existir, use `C:\Users\Carlos Neto\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, conferindo antes se ainda existe).

Nunca declare um ensaio concluído sem o CSV e o registro correspondentes.

## 5. Fase 4: ensaios e análise

Execute, no mínimo:

- Ensaio 6.1 (degrau de potência na entrada): corrente de entrada alternando entre 3,25 A (20%, 1300 W) e 16,25 A (100%, 6500 W) em onda quadrada de 2 Hz, por 1,2 s, como no Apêndice 1. Reproduza as Figuras A2(a), (b) e (c): três painéis empilhados com a corrente de entrada I4; a tensão da rede VP1 e a corrente injetada I8 multiplicada por 5; a tensão do barramento V8. Visão completa de 0 a 1,2 s e detalhes de cerca de 0,42 a 0,46 s (20%) e 0,70 a 0,74 s (100%). Rode primeiro com os componentes e ganhos do PSIM (comparação direta com o Apêndice 2) e depois com os calculados, se a diferença for relevante.
- Ensaio 6.2 (módulo fotovoltaico): fontes de corrente substituídas pelo gerador FV, em regime, comparável à Fig. A2(c).
- Se o tempo permitir: malha de corrente com barramento ideal em 350 V (Mmax = 0,889) e efeito da ressonância LCL.

Em `resultados PLECS/analisar_resultados.py`, calcule por integração trapezoidal sobre janelas com número inteiro de ciclos de 60 Hz em regime: tensão média e ondulação de 120 Hz do barramento; sobressinal, afundamento e tempo de acomodação de V8 em cada degrau; corrente injetada eficaz e de pico; DHT e espectro até a 40ª harmônica da corrente injetada; fator de potência e defasagem em relação à rede; potências de entrada e injetada; ondulação de alta frequência em L2. Compare com o esperado (barramento em torno de 400 V com cerca de 15 Vpp de ondulação; corrente injetada eficaz de cerca de 27 A com 100%; afundamento e sobressinal parecidos com os do Apêndice 2, cerca de 355 V e 450 V). Gere `metricas.json` e uma tabela `metricas.md` gerada automaticamente pelo script, conferindo o hash de cada CSV, e gráficos PNG e PDF legíveis (fontes grandes, eixos com unidades, cores distintas, legendas curtas) em `resultados PLECS/graficos`.

Ao terminar esta fase, envie ao usuário um resumo curto dos resultados (o que foi executado, métricas principais, o que bate e o que diverge do Apêndice 2) com os gráficos principais anexados.

## 6. Fase 5: artigo IEEE A4 (depois dos resultados)

Só comece quando os CSVs e as métricas existirem. Monte o artigo em `artigo/` a partir de `documentos de referência/template-a4.docx`, preservando estilos, com autores Jonatas Manoel Assunção Felix (539729) e Jose Carlos Moreira de Brito Neto (536962). Siga a estrutura do documento do professor: introdução, topologia, capacitor de entrada, projeto do inversor e do filtro, projeto do controle (malha de corrente, malha de tensão e sincronismo), formas de onda de simulação (seção 6), considerações finais (seção 7) e referências. Os cálculos entram resumidos no próprio artigo, com as equações principais e os valores de `parametros.json`. Use figuras próprias (topologia redesenhada, Bodes, formas de onda do PLECS), equações nativas editáveis, tabelas enxutas e entre seis e oito páginas. Toda afirmação numérica deve vir de `parametros.json` ou `metricas.json`. Mantenha o código gerador em `artigo/fonte`. Escreva em português do Brasil, linguagem natural, sem travessões e sem emojis.

Referências: padronize as sete do PDF (Dixon, Ridley, Todd, Teodorescu et al., Bacha et al., Melo 2007, Terán 2012), conferindo cada uma, e acrescente apenas fontes realmente consultadas. Nunca invente referência.

Entregue `artigo/<nome>.docx` e `artigo/<nome>.pdf` consistentes entre si; teste cedo a conversão do template (OOXML Strict) para PDF pelo Word via PowerShell ou LibreOffice, renderize as páginas do PDF e inspecione cada uma antes de entregar. Por fim, escreva um `LEIA-ME-ENTREGA.md` curto na raiz do Trabalho 7 com os arquivos principais, os comandos de reprodução e as limitações.

## 7. Forma de trabalhar e de responder

Use a lista de tarefas, narre pouco entre chamadas e avise logo quando surgir uma limitação que mude o que o usuário vai receber. Escreva os arquivos diretamente nas pastas do trabalho. A resposta final deve conter só o resultado, os arquivos entregues, o que foi realmente executado no PLECS, as pendências e limitações e um próximo passo natural, sem recapitular o passo a passo.
