# Trabalho 5 de Eletrônica Industrial (UFC) — Condicionador de tensão alternada com compensação série aditiva

Você vai conduzir o projeto e a simulação no PLECS de um condicionador monofásico de **2 kVA, 220 V e 60 Hz**, com compensação série aditiva. O objetivo é demonstrar como o equipamento mantém a tensão da carga quando a rede varia entre **176, 220 e 264 V eficazes**, tanto com carga resistiva quanto com carga eletrônica não linear. Trabalhe de forma autônoma. Dê prioridade aos modelos, aos ensaios da seção 5 do PDF e à coleta de resultados reais. Só peça intervenção quando houver um bloqueio concreto.

## Prioridades por causa do prazo

- Siga a sequência **parâmetros → modelos PLECS → execução → CSVs → métricas e figuras → artigo**.
- Escreva apenas `desenvolvimento/calculos.py` e sua saída `desenvolvimento/calculos/parametros.json` para os cálculos. Os Bodes analíticos podem ser gerados pelo mesmo script. Dispense o memorial em Markdown, o inventário e os capítulos intermediários.
- Crie os modelos por edição direta de arquivos `.plecs` e execute pelo XML-RPC. Use a instalação do Windows já configurada, se disponível. Dispense mouse, teclado remoto e controle de tela.

## 0. Leitura obrigatória e ambiente

1. Localize a pasta `Trabalho 5` na pasta conectada de Eletrônica Industrial. O caminho de referência do ambiente anterior é `C:\Users\Carlos Neto\Documents\Eletrônica de Potência\Eletrônica Industrial`. Se houver um `readme.txt` próprio do T05 ou orientação explícita do professor, leia antes de decidir os entregáveis. Se houver apenas o PDF, prossiga com ele.
2. Leia as 19 páginas de `T05-Mathcad - Estabilizador006a.pdf`. Use as pp. 2–3 para especificações e topologia, pp. 3–8 para retificador e inversor, pp. 9–15 para controle, p. 16 para os ensaios, p. 17 para o circuito PSIM (Fig. A.1) e pp. 18–19 para a carga não linear. Renderize as páginas com esquemas e fórmulas. A extração de texto pode perder raízes, sinais, unidades e pontos de conexão.
3. Localize um `exemplo.plecs` compatível. Prefira o exemplo do T05, se existir. Dos Trabalhos 4 e 6, aproveite a infraestrutura disponível de geração e conferência dos modelos, biblioteca de blocos, executor XML-RPC, exportação e análise. Leia a serialização da ponte e dos moduladores antes de adaptá-los. Todos os parâmetros elétricos e ensaios devem vir do T05.
4. Confira a versão e o SHA-256 do exemplo, o ambiente Python e a disponibilidade de NumPy, SciPy e Matplotlib. Teste o carregamento do exemplo pelo PLECS em `http://localhost:1080`, a partir do host que executa o programa. Para blocos desconhecidos, consulte os modelos e demos da instalação acessível. Registre o que realmente encontrou.

Mantenha uma lista curta de tarefas. Avise quando uma divergência ou limitação mudar a entrega.

## 1. Regras para todas as fases

- Cada forma de onda de simulação deve vir do solver do PLECS e ser rastreável ao modelo, opções, sinais, CSV e registro de execução. Use Python para cálculo analítico, geração de arquivos, RPC e pós-processamento. As figuras do PDF servem para conferência visual.
- Diferencie no JSON **especificação**, **resultado analítico**, **valor do circuito PSIM** e **hipótese adotada**. Guarde unidade e página/figura de origem. Use nomes distintos para componentes cujos rótulos o PDF reutiliza, como os capacitores do barramento, do filtro LC, da carga e do compensador.
- Trabalhe em arquivos novos. Preserve o exemplo e os arquivos do usuário. Mantenha o PDF do professor e as imagens extraídas fora da entrega pública.
- Descreva idealizações que influenciam os resultados, em particular impedâncias do transformador, ESR, chaves, atraso do PWM e saturação do controlador. Se uma condição não regular ou não atingir a potência prevista, informe o resultado medido.

## 2. Fase 1 — Parâmetros e verificações

Crie `desenvolvimento/calculos.py`. Centralize os valores em `desenvolvimento/calculos/parametros.json` e faça o gerador de modelos consumir esse arquivo. Use as seguintes referências para verificar os cálculos.

### 2.1 Transformador, compensação e estágios de potência

| Grandeza | Referência do Trabalho 5 |
|---|---|
| Rede → secundário em série → secundário do retificador (V eficazes) | 176 → 143,33 → 100; 220 → 179,17 → 125; 264 → 215 → 150 (Fig. 1) |
| Tensão eficaz ideal que o inversor deve somar em fase | 76,67 V, 40,83 V e 5,00 V, respectivamente, antes das quedas internas |
| Saída | 220 V eficazes, 60 Hz, 2.000 VA, 1.400 W e fator de crista especificado de 3 para carga não linear |
| Correntes de referência | O dimensionamento resistivo usa 1.400/220 = 6,364 A. A base aparente da carga não linear é 2.000/220 = 9,09 A. Meça a corrente de cada configuração. |
| Estágio retificador da compensação | Na rede mínima, a planilha obtém 487,9 W para o inversor e 542,11 W para o retificador com rendimento de projeto de 0,90. |
| Barramento CC | A p. 3 especifica 10% de ondulação. A p. 5 dimensiona com 12%, obtendo 16,971 Vpp, 141,421 V máximos e 124,451 V mínimos no caso de secundário a 100 V. C calculado ≈ 1.687 µF (1,687 mF). A Fig. A.1 usa C4 = 1.880 µF e R2 = 0,075 Ω em série. |
| Inversor e filtro | A p. 7 usa 128 e 213 Vcc para projeto. A p. 6 obtém 124,451 e 212,132 Vcc nos extremos. O barramento do modelo completo deve resultar do retificador. PWM unipolar de 20 kHz, ΔIL de projeto = 2,7 A, Mmax = 0,80 e Mmin = 0,22 usados no dimensionamento. |
| Filtro de compensação | L calculado ≈ 1,163 mH e C calculado ≈ 21,778 µF. O circuito usa L2 = 1,163 mH, C1 = 20 µF e R5 = 5 mΩ em série com C1 (Fig. A.1). |
| Carga resistiva plena | 220²/1.400 ≈ 34,571 Ω. A frase que menciona 700 W na p. 8 conflita com a equação, o resultado e a especificação. |

Calcule também ângulo e tempo de condução, ondulação e esforços do retificador conforme as pp. 5–6. Identifique os resultados que dependem da aproximação de pulso retangular. Na p. 8, a linha intermediária com fs/40 diverge da expressão final do capacitor. Confira a frequência natural a partir do par L–C efetivamente usado. Trate Mmin e Mmax como hipóteses do cálculo de L e verifique no modelo o índice necessário em cada tensão, sobretudo para injetar apenas 5 V eficazes com entrada máxima.

### 2.2 Malha única de tensão e compensador Tipo 3

A realimentação mede a **tensão instantânea total nos terminais da carga**. A referência senoidal tem **4 V de pico**, 60 Hz e está sincronizada com a rede. A amplitude da portadora é 5 V. Reproduza as etapas e os Bodes das Figs. 5, 8 e 9 com as funções das pp. 9–15:

- Planta analítica da planilha: `Gp(s) = Vdc_max / (L*C*s² + (L/Ro)*s + 1)`, com C = 20 µF, Ro = 34,571 Ω, Vdc_max = 213 V. Sensor `Hv = 4/(sqrt(2)*220)`, modulador `Fm = 1/5`. Identifique as hipóteses dessa planta ao compará-la ao modelo chaveado.
- Projeto em 5 kHz, margem desejada de 60°, fase da planta com modulador e sensor ≈ −177,244°, ganho ≈ −32,072 dB, avanço ≈ 147,244°, K = 50. O texto cita −33,23 dB em outro trecho. Recalcule o módulo com os parâmetros usados. Confira os dois zeros em torno de 707,1 Hz, o polo na origem e os dois polos em torno de 35,36 kHz.
- Componentes calculados da Fig. 7: R1 = 10 kΩ, R2 ≈ 57,93 kΩ, R3 ≈ 204,08 Ω, C1 ≈ 3,886 nF, C2 ≈ 79,3 pF e C3 ≈ 22,06 nF. Na Fig. A.1, os correspondentes são RIZ = 10 kΩ, RF = 56 kΩ, RIP = 180 Ω, CFV2 = 3,9 nF, C7 = 100 pF e CI = 22 nF. Use o conjunto **Fig. A.1** na reprodução do circuito e preserve o **calculado** para comparação analítica.
- Gere Bodes da malha sem compensação, do compensador e da malha compensada. Calcule o cruzamento e as margens com frequência em Hz e fase contínua. Verifique a margem de fase de 60,558° indicada para o projeto e a indicação de margem de ganho infinita nas condições da planta analítica.

### 2.3 Carga não linear

A carga eletrônica é outra ponte de diodos, ligada à **saída de 220 V**, com resistência série no lado CA e capacitor em paralelo com a carga resistiva no lado CC. Preserve duas parametrizações:

| Parâmetro | Equações do Anexo 02, p. 18 | Circuito desenhado, pp. 17 e 19 |
|---|---:|---:|
| Resistência série CA | 0,968 Ω | 1,065 Ω |
| Resistência de carga CC | 54,575 Ω | 65 Ω |
| Capacitor CC | ≈ 2,29 mF | 2.200 µF |
| ESR do capacitor | Sem especificação nas equações | 0,1 Ω na Fig. A.1 |

Use o circuito desenhado para reproduzir o PSIM. Confira a configuração isolada com alimentação senoidal conhecida antes de conectá-la ao condicionador. A Fig. A.3 traz uma fonte marcada 311 V e 50 Hz. Adote **60 Hz nos ensaios do Trabalho 5**. Registre potência ativa, aparente e fator de crista realmente obtidos. Identifique a configuração por seus componentes mesmo se os resultados se afastarem de 1.400 W, 2 kVA ou FC = 3.

## 3. Fase 2 — Modelos PLECS por edição direta

### 3.1 Gerador e conferência estrutural

Escreva `simulação PLECS/gerar_modelos.py`. Leia o cabeçalho e o formato de texto do exemplo. Preserve versão, codificação e quebras de linha aceitas pela instalação. Preencha `InitializationCommands`, `Schematic`, `Component`, `Connection` e os terminais superiores `Output` de acordo com modelos que carreguem nessa versão. Use nomes e números de terminais da biblioteca. Confira chaves balanceadas, nomes únicos, polaridades, ramos, cruzamentos, ligações elétricas e direção dos sinais. Mantenha o esquema legível. Grave em `simulação PLECS/modelos.json` a ordem das saídas, unidades e sentidos de referência.

### 3.2 Modelo completo

Gere `simulação PLECS/estabilizador_serie.plecs`, parametrizável por tensão da rede, tipo e nível de carga e conjunto do compensador. Se a versão do PLECS exigir arquivos separados para as cargas, gere-os a partir da mesma definição do condicionador.

1. **Transformador.** Modele um primário e dois secundários acoplados. Um secundário fornece a parcela direta da saída. O outro alimenta a ponte retificadora e o capacitor de barramento. Preserve o isolamento e a polaridade dos enrolamentos. Confronte as tensões da Fig. 1 com as relações impressas em T_31 na Fig. A.1 (100:81:57, arredondadas). Identifique o modelo escolhido e os parâmetros de dispersão e magnetização que conseguir confirmar. Se usar transformador ideal, registre essa hipótese. Meça Iin na fonte primária para incluir a contribuição dos dois secundários.
2. **Caminho série.** Reproduza ponte de diodos, barramento, ponte completa com quatro MOSFETs e diodos antiparalelos, filtro LC e conexão série conforme a Fig. A.1. Conecte a carga entre Vout1 e Vout2. Meça a parcela direta, a tensão de compensação filtrada e a tensão total com os sentidos escolhidos para verificar, amostra a amostra, `vout = vsec_direto + vcomp`. Confira a polaridade nas três tensões. No ensaio a vazio, abra o ramo de carga no lado CA e preserve o filtro do condicionador.
3. **Sensor e referência.** Na Fig. A.1, R6 = 1 MΩ e R7 = 13,03 kΩ formam o divisor seguido por OP_AMP1. Confira seu ganho com o valor de projeto. Alimente a entrada de referência do controle com a senoide de 4 V de pico em fase com o secundário direto. A fonte de rede usa os níveis **eficazes** do ensaio. Se o bloco pedir amplitude de pico, converta por √2.
4. **Controle e PWM.** Implemente o Tipo 3 com blocos nativos, circuito analógico equivalente ou C-Script validado. Observe que na Fig. A.1 a referência entra no terminal não inversor de OP_AMP14. Ao usar função de transferência, derive os caminhos da referência e da medição a partir da rede da figura e verifique a polaridade de realimentação. Reproduza o limite de saída do amplificador (±5 V). As duas portadoras triangulares vão de −5 a +5 V a 20 kHz, defasadas de 180°. Confira as inversões e os pares complementares de cada braço com os rótulos da Fig. A.1. Valide a tensão diferencial de três níveis e o sentido da fundamental antes de habilitar a malha. Documente qualquer tempo morto ou anti-windup acrescentado.
5. **Saídas.** Exporte no mínimo `vin`, `iin`, `vout`, `iout`, `vsec_direto`, `vcomp`, `vdc` e `iL`. Para diagnóstico, inclua comando, referência, tensão medida e tensão CC da carga não linear. A corrente de saída da seção 5 é a corrente que entra na carga. Na Fig. A.1, I1 é a corrente do indutor e Iout mede a corrente da carga.

Faça um teste curto de carga do arquivo e chaveamento (por exemplo, 2 ms) e depois uma execução de vários ciclos. Ajuste passo máximo e tolerâncias por convergência. Confira as métricas de um caso representativo com passo menor, incluindo os pulsos de corrente da carga eletrônica. Registre solver, passo, tolerâncias e condições iniciais. Se o barramento for pré-carregado para reduzir o transitório, registre o valor adotado em cada caso.

## 4. Fase 3 — Execução por XML-RPC

Crie `resultados PLECS/executar_ensaios.py` com a biblioteca padrão do Python. Siga o padrão de executor já validado para a instalação:

```python
import xmlrpc.client

rpc = xmlrpc.client.ServerProxy("http://localhost:1080", allow_none=True)
rpc.plecs.load(caminho_absoluto_no_host_do_plecs)
resposta = rpc.plecs.simulate(nome_do_modelo, {
    "ModelVars": variaveis_do_caso,
    "SolverOpts": opcoes_do_ensaio,
})
tempo, sinais = resposta["Time"], resposta["Values"]
```

- Aceite `--teste`, `--ensaio NOME` (repetível), `--todos` e `--forcar`. Para cada caso, grave CSV, retorno nativo `_rpc.json.gz` e `_execucao.json` com data, status, modelo, hashes, parâmetros, opções, duração, número de amostras e colunas. Retome casos concluídos apenas se modelo, opções, parâmetros e arquivos corresponderem.
- Use o tempo necessário para estabilizar o barramento, a tensão de saída e a carga eletrônica. Salve janelas em regime com ciclos inteiros de 60 Hz e amostragem suficiente para representar pulsos de corrente. Reserve uma janela curta de resolução mais alta para detalhes do PWM.
- Se o RPC responder na sua shell, execute diretamente. Se estiver em uma VM, tente a sessão de terminal autorizada no Windows com acesso à pasta do trabalho. Se o PLECS estiver inacessível pelas duas rotas, deixe o modelo e o executor prontos e peça uma única ação no PowerShell, dentro de `Trabalho 5`: `python "resultados PLECS\executar_ensaios.py" --todos`. Informe qual etapa ficou pendente e retome a análise quando os retornos existirem.

## 5. Fase 4 — Ensaios e análise da seção 5 do PDF

### 5.1 a 5.3 — Tensões e correntes de entrada e saída

| Seção do PDF | Rede eficaz | Condições a apresentar |
|---|---:|---|
| 5.1 | 176 V | A vazio, com carga resistiva plena e com carga não linear plena |
| 5.2 | 220 V | A vazio, com carga resistiva plena e com carga não linear plena |
| 5.3 | 264 V | A vazio, com carga resistiva plena e com carga não linear plena |

Para cada condição, apresente **vin(t), iin(t), vout(t) e iout(t)** no mesmo intervalo em regime. Use dois pares de painéis alinhados, com unidades, polaridades, nível de entrada e carga identificados. O mesmo ensaio a vazio serve às duas famílias de carga se ambas estiverem fisicamente desconectadas. Na carga não linear, mostre a corrente pulsante e meça seu fator de crista. Inclua uma figura da soma das tensões para explicar como a contribuição do inversor muda com a rede.

### 5.4 — Curvas de regulação Vo = f(Po)

- Levante as três curvas exigidas, uma por tensão de entrada, com carga resistiva de **0 a 100% de 1.400 W** em passos de 10%. São **11 níveis por tensão, 33 pontos**. O último valor impresso como 1.000 W na p. 16 conflita com a progressão de 140 W. Use 0, 140, 280, 420, 560, 700, 840, 980, 1.120, 1.260 e **1.400 W**, salvo orientação expressa do professor.
- Para cada potência nominal positiva, use `R = 220²/P_alvo`; para zero, abra a carga. Reutilize os casos a vazio e a plena carga já executados quando modelo e condições coincidirem. Registre o alvo, a resistência, a potência ativa **medida** e Vo eficaz. Trace as três curvas juntas com **Po medida** no eixo horizontal, em watts, e **Vo eficaz** no vertical, em volts. Mostre 220 V como referência.
- Se houver orientação para levantar a família completa também com carga não linear, apresente-a em figura separada e declare como cada patamar foi produzido. Preserve primeiro a curva e os ensaios obrigatórios. No caso eletrônico, o percentual do resistor CC, a potência ativa medida na entrada CA da carga e a potência aparente são grandezas distintas.
- Calcule por tensão de entrada `RV(%) = 100*(Vo_vazio − Vo_plena)/Vo_plena` e o erro estático em cada ponto, declarando a convenção, por exemplo `erro(%) = 100*(Vo_ef − 220)/220`. Na fórmula de RV do PDF, “NL” significa *no load* (a vazio). Use identificadores claros para distingui-lo de “carga não linear”.

### Pós-processamento e entrega dos resultados

Escreva `resultados PLECS/analisar_resultados.py`. Confira a integridade e a ordem das colunas. Calcule por integração no tempo, em janela comum de ciclos inteiros em regime, Vin e Vo eficazes, Iin e Iout eficazes, Pin e Po como médias de v·i, potência aparente, fator de potência verdadeiro e fator de crista da corrente da carga. Em vazio, marque como indefinidas as razões cujo denominador seja zero. Para explicar desvios, verifique fundamental de vcomp, ondulação do barramento e saturação do comando. Informe as janelas e o critério usado para reconhecer o regime.

Gere `metricas.json`, uma tabela automática `metricas.md` e gráficos legíveis em PNG e PDF em `resultados PLECS/graficos/`. Entregue um resumo curto com os casos executados, a tensão de saída nos extremos, a regulação e o comportamento da carga não linear. Identifique os pontos ausentes e os casos que divergiram.

## 6. Fase 5 — Artigo IEEE A4 após a simulação

Comece o artigo quando houver CSVs e métricas reais. Use `documentos de referência/template-a4.docx`, se disponível, e preserve os estilos. Mantenha a autoria do prompt original, **Jonatas Manoel Assunção Felix (539729)** e **Jose Carlos Moreira de Brito Neto (536962)**, salvo identificação diferente no material específico do T05.

Organize o artigo em seis a oito páginas: introdução com literatura sobre condicionadores CA; especificações; topologia e princípio da compensação série aditiva; dimensionamento do retificador, barramento e filtro; projeto da malha de tensão Tipo 3; resultados das seções 5.1–5.4; conclusões e referências. Use equações nativas editáveis, esquema próprio, Bodes analíticos identificados e figuras provenientes dos CSVs. Dê espaço às formas de onda com carga não linear e ao gráfico que compara as três curvas de regulação. Vincule cada valor ao PDF, aos parâmetros calculados ou às métricas do ensaio, conforme a origem.

Confira as referências bibliográficas indicadas na p. 16, incluindo os trabalhos de Petry, Soeiro, Min e Kwon, Kim e colaboradores e Soeiro et al. Complete os dados em fontes verificáveis e cite apenas obras efetivamente consultadas. Ao descrever a carga, atribua as equações ao Anexo 02 quando essa for a fonte consultada. Escreva em português do Brasil, sem emojis e sem travessões.

Entregue `artigo/<nome>.docx` e `artigo/<nome>.pdf`, com gerador em `artigo/fonte/`. Teste a conversão do template e confira visualmente as páginas, equações e escalas dos gráficos. Escreva na raiz um `LEIA-ME-ENTREGA.md` curto com arquivos principais, comandos de reprodução e limitações.

## 7. Forma de trabalhar e de responder

Escreva diretamente nas pastas do Trabalho 5. Avise cedo sobre bloqueios que exijam ação do usuário. Na resposta final, liste os arquivos entregues, os ensaios efetivamente executados, os principais resultados e eventuais pendências. Só declare um ensaio concluído quando houver CSV e registro de execução correspondentes.
