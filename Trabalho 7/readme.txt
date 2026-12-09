TRABALHO 7 DE ELETRÔNICA INDUSTRIAL
Projeto de um inversor monofásico de 6 kW para injetar energia na rede elétrica

Disciplina: Eletrônica Industrial (UFC), código TH0263
Professor: Prof. Dr. René Pastor Torrico-Bascopé
Discentes:
  Jonatas Manoel Assunção Felix, matrícula 539729
  Jose Carlos Moreira de Brito Neto, matrícula 536962

1. OBJETIVO

Completar, verificar e documentar o projeto de um inversor fonte de tensão (VSI) monofásico em ponte completa, conectado à rede de 220 V e 60 Hz, que recebe energia de painéis fotovoltaicos (diretamente ou através de um estágio CC-CC) por um barramento CC de 350 a 400 V e injeta até 6000 W na rede. O inversor usa modulação SPWM unipolar a 20 kHz e controle por corrente média (ACMC), com uma malha interna rápida de corrente no indutor de saída e uma malha externa lenta que regula a tensão do barramento CC. A referência de corrente é sincronizada com a rede por uma amostra da tensão da rede (no diagrama do professor, por um bloco PLL). O projeto deve incluir os cálculos, as duas malhas de controle, a simulação no PLECS, a análise dos resultados e um artigo final no formato IEEE A4.

2. FONTES E CRITÉRIOS

- Documento principal do professor: "documento explicativo/T07-Inversor_Grid_Monofásico_2026.pdf". É uma planilha Mathcad impressa em PDF (23 páginas, outubro de 2026, entrega indicada para 16/11/2026) com introdução, topologia (Fig. 1), capacitor de entrada (seção 3), projeto do inversor e do filtro (seção 4), projeto das malhas de corrente e de tensão com compensadores Tipo 2 e diagramas de Bode (seção 5), o Apêndice 1 com o circuito de simulação PSIM e o Apêndice 2 com as formas de onda de referência. A seção 6 (formas de onda) traz apenas instruções e a seção 7 (considerações finais) está em branco ("ESCREVER"). Há sete referências listadas. Conferir equações, unidades, hipóteses e coerência dos valores antes de reproduzi-los. Registrar e justificar qualquer correção ou adaptação. A extração de texto do PDF perde símbolos (raiz quadrada, π, expoentes, módulos) e troca a unidade ohm por "W", por isso toda fórmula deve ser confrontada com a imagem da página.
- Modelo do artigo: "documentos de referência/template-a4.docx".
- Arquivo-base do PLECS: "simulação PLECS/exemplo.plecs" (formato Version "5.0", um único resistor, ASCII com quebras CRLF). Serve para identificar a versão e o cabeçalho a copiar nos modelos. Não deve ser alterado; os modelos são cópias com nomes novos.
- Trabalhos anteriores: as pastas dos Trabalhos 4 e 6 são o padrão de organização, documentação, geração de modelos PLECS por texto, execução dos ensaios por RPC, análise, figuras e entrega. O Trabalho 6 é o mais recente e incorpora melhorias (conferência estrutural dos modelos antes do PLECS, grupos de ensaios, limite de tempo por ensaio, grade de saída por janela). Reaproveitar método e infraestrutura, nunca valores, ensaios, figuras ou conclusões técnicas. O Trabalho 4 (carregador Forward de 20 a 27 V) e o Trabalho 6 (no-break de 3 kVA) não têm relação numérica com este projeto, embora o inversor em ponte completa unipolar do Trabalho 6 seja tecnicamente próximo.
- O PDF não traz aviso explícito de circulação restrita, mas é material didático do professor. Por prudência, aplicar a regra dos Trabalhos 4 e 6: não publicar nem repassar o arquivo, imagens de conferência ou reproduções extensas sem autorização, e mantê-los fora de qualquer repositório público (.gitignore).

3. ESCOPO TÉCNICO

O documento do professor parte de potência de entrada Pi = 6500 W, potência ativa de saída Po = 6000 W (rendimento implícito de 0,923), barramento CC de 350 V (mínimo para injetar) a 400 V (nominal), tempo de manutenção de 8,33 ms, saída de 220 V eficazes e 60 Hz, frequência de comutação de 20 kHz e modulação unipolar (frequência aparente de 40 kHz no filtro). Desenvolver e verificar, na sequência do material:

  1) capacitor de entrada Ci pela energia de manutenção entre 400 V e 350 V (seção 3): Ci calculado de 2,888 mF, adotados 6 × 470 µF/450 V = 2820 µF, com Rci = 30 mΩ; ondulação de 120 Hz no barramento e corrente eficaz no capacitor;
  2) especificações e cálculos preliminares do inversor (seções 4.1 e 4.2): Vopk = 311,13 V, Ioef = 27,27 A, Iopk = 38,57 A, ΔILf = 20% de Iopk = 7,71 A, Mmax = 0,889 e Mmin = 0,778;
  3) filtro de saída (seções 4.3 e 4.4): Lf = 256 µH e Cf calculado de 35,6 µF, adotado 40 µF em polipropileno;
  4) malha de corrente (seção 5.1): sensor Hall de 50 A (Khall = 0,04) com amplificador diferencial (Kdif = 1,94), portadora de 5 V, planta Gi(s) = iLf/d avaliada no pico da senoide, cruzamento em fci = 2fs/4 = 10 kHz, MF de 60°, compensador Tipo 2 (K = 3,7; R1 = 10 kΩ; R2 = 28,01 kΩ; C1 = 2,102 nF; C2 = 165,7 pF) e Bodes da planta, do compensador e do laço;
  5) malha de tensão do barramento (seção 5.2): sensor Hv = 2,5/400, malha de corrente representada por 1/Hi, planta Z(s) = vi/iLf, amostra de rede unitária, cruzamento em fcv = 20 Hz (no máximo 1/4 de 120 Hz), MF de 60°, compensador Tipo 2 (K = 6; R1 = 10 kΩ; R2 = 59,34 kΩ; C1 = 804,6 nF; C2 = 22,99 nF) e Bodes;
  6) sincronismo com a rede: o diagrama da Fig. 1 prevê um PLL, enquanto o circuito do Apêndice 1 usa a tensão da rede amostrada (ganho 0,003215 ≈ 1/311) multiplicada pela saída do compensador de tensão. Reproduzir a solução do Apêndice 1 como caso base e tratar o PLL (por exemplo SOGI-PLL) como melhoria, comparando a qualidade da corrente injetada;
  7) modelo completo no PLECS e ensaios da seção 6, com reprodução das formas de onda do Apêndice 2;
  8) análise crítica dos cálculos e das formas de onda, considerações finais e referências.

Pontos que o documento deixa em aberto ou que pedem conferência cuidadosa, a tratar como itens de auditoria e não como conclusões prévias:

  - O texto da seção 4.2 recomenda índice de modulação menor que 0,85, mas Mmax = 0,889 com 350 V. Avaliar a consequência (saturação próxima, margem de controle no barramento mínimo) e se convém restringir a faixa ou aceitar o valor.
  - A expressão de Lf (atribuída a [Rashid]) usa Δt = 0,5·(1 + Mmin)/(2fs) com tensão Vimax − Vopk no pico. Deduzir a ondulação para modulação unipolar e conferir o ponto de pior caso ao longo do ciclo de rede e da faixa de 350 a 400 V.
  - A seção 4.4 diz que a frequência de corte do LC é 1/8 da de cruzamento, mas as equações usam fo = fc/6 com fc = 2fs/4, isto é, fo = fs/12 ≈ 1,67 kHz. Com Lf = 256 µH e Cf = 40 µF a ressonância fica em cerca de 1,57 kHz.
  - O circuito do Apêndice 1 não é um filtro LC simples: há L2 = 256 µH do lado do inversor, C4 = 40 µF com 5 mΩ e L1 = 25,6 µH do lado da rede, formando um LCL cuja ressonância fica em torno de 5,2 kHz, abaixo de fci = 10 kHz. A planta Gi(s) da seção 5.1 não inclui Cf nem L1. Verificar estabilidade e amortecimento da malha de corrente com o filtro real e dizer qual corrente é realimentada (o sensor ISEN1 do Apêndice 1 fica no retorno da ponte, lado do inversor).
  - O texto do Passo 2 da malha de corrente cita fs = 10 kHz, mas o cálculo usa fs = 20 kHz. O Passo 3 cita atenuação de 9,9 dB, mas o cálculo dá −8,288 dB (Gi = 2,597). Na malha de tensão o texto cita 15,168 dB e o cálculo dá −15,222 dB (Gv = 5,769).
  - O ganho de corrente do projeto é Hi = Khall·Kdif = 0,0776, mas o sensor ISEN1 do Apêndice 1 usa 0,064818 = 2,5/Iopk. Os componentes dos compensadores no PSIM também diferem dos calculados (corrente: 27 kΩ, 2,2 nF e 180 pF contra 28,01 kΩ, 2,102 nF e 165,7 pF; tensão: 56 kΩ, 820 nF e 27 nF contra 59,34 kΩ, 804,6 nF e 22,99 nF). Não declarar que a simulação do professor valida exatamente as funções publicadas; avaliar o efeito sobre cruzamento e margem.
  - A planta Z(s) da malha de tensão tem um polo no semiplano direito (cerca de 26,7 rad/s, 4,2 Hz) e ganho CC negativo, típico de barramento alimentado por fonte de corrente e descarregado por carga de potência. A margem de fase pelo Bode não basta nesse caso; confirmar a estabilidade por Nyquist ou pelos polos de malha fechada, e conferir o sinal da realimentação (amplificador inversor OP_AMP3 no Apêndice 1). A expressão de Z(s) impressa tem um "j" a mais no denominador (s·j·Ci·Rci), a ser interpretado como erro de digitação.
  - A margem de fase da malha de tensão aparece com o mesmo valor da malha de corrente (59,841°), o que sugere cópia. Recalcular.
  - O polo do compensador de tensão em 120 Hz e o cruzamento em 20 Hz definem quanto da ondulação de 120 Hz do barramento (cerca de 15 Vpp com 2820 µF) passa para a referência de corrente e vira terceiro harmônico na corrente injetada. Quantificar a distorção harmônica e o fator de potência da corrente na rede.
  - Ci adotado (2820 µF) é 2,4% menor que o calculado; o tempo de manutenção resultante é de cerca de 8,13 ms. Comentar.
  - O ensaio usa Pi = 6500 W na entrada (16,25 A em 400 V; 20% = 3,25 A e 1300 W), enquanto o inversor é dimensionado para Po = 6000 W na saída. Deixar claro qual potência vale em cada cálculo e conferir o balanço de potência na simulação.

As pendências do professor (reproduzir as formas de onda do Apêndice 2 no item 6, simular com modelo de módulo fotovoltaico no lugar das fontes de corrente, escrever as considerações finais e padronizar as referências) fazem parte do trabalho. Outras melhorias, como PLL no lugar da amostra direta da rede, rastreamento de máxima potência (MPPT) no lugar da referência fixa de 400 V, amortecimento do filtro LCL, verificação de limites de norma para conexão à rede (distorção harmônica e fator de potência), estimativa de perdas e rendimento ou ensaios com rede distorcida ou com variação de tensão, são oportunidades. Avaliar viabilidade e relevância, sem confundi-las com os resultados centrais descritos no documento.

4. SIMULAÇÃO E RESULTADOS

O material do professor usa PSIM, ao qual não temos acesso. Todas as simulações deste trabalho devem ser feitas no PLECS (Plexim). Os modelos são montados e editados diretamente no arquivo de texto .plecs, a partir do arquivo-base fornecido, como foi feito nos Trabalhos 4 e 6: um script Python gera o arquivo com componentes, parâmetros, conexões e terminais de saída de nível superior, e o solver do PLECS é chamado pela interface XML-RPC do PLECS Standalone (porta 1080), exportando os sinais em CSV. Não é necessário controlar mouse nem interface gráfica em nenhuma etapa. O PLECS só precisa estar aberto com a interface RPC habilitada (File, PLECS Preferences, General, RPC interface, porta 1080). Se o ambiente de trabalho não alcançar a porta 1080 do Windows (uma shell Linux em VM não enxerga o localhost do Windows), executar os scripts por uma sessão no próprio computador do usuário ou deixar tudo pronto, indicar o comando exato de PowerShell e manter os resultados como pendentes até os CSVs existirem.

Por causa do prazo curto, este trabalho vai direto à simulação: não serão escritos os arquivos .md de memorial em "desenvolvimento" (índice, auditoria, capítulos de cálculo, guia do PLECS, resultados). Os cálculos ficam restritos a um script que gera o arquivo de parâmetros usado pelos modelos, com as divergências relevantes anotadas no próprio arquivo, e o resumo dos cálculos entra diretamente no artigo. Salvar os modelos em "simulação PLECS" e exportar os sinais em .csv para "resultados PLECS", junto com o registro de cada execução (modelo, hash, parâmetros, solver, duração e amostras). A partir dos dados exportados, conferir grandezas e produzir gráficos legíveis para o artigo. Distinguir claramente valores calculados, resultados do PDF e resultados realmente obtidos no PLECS, e nunca apresentar estes últimos sem execução e evidência. As figuras do Apêndice 2 são referências qualitativas e não dados. O PLECS fica aberto no computador do usuário com a interface RPC habilitada na porta 1080.

Ensaios mínimos, com a interpretação adotada registrada no guia:

  - 6.1, degrau de potência na entrada: fontes de corrente no barramento alternando entre 20% (3,25 A, 1300 W) e 100% (16,25 A, 6500 W) em onda quadrada de 2 Hz, como no Apêndice 1 (ISQU2 de 13 A mais IDC1 de 3,25 A), por pelo menos 1,2 s. Mostrar a corrente de entrada (I4), a tensão da rede e a corrente injetada (VP1 e I8, esta multiplicada por 5 como no professor) e a tensão do barramento (V8), com a visão completa e os detalhes em regime com 20% (cerca de 0,42 a 0,46 s) e com 100% (cerca de 0,70 a 0,74 s), reproduzindo as Figuras A2(a), (b) e (c).
  - 6.2, modelo de módulo fotovoltaico: substituir as fontes de corrente por um gerador fotovoltaico com os parâmetros do Apêndice 1 (Voc = 420 V, Isc = 17,5 A, Vmp = 400 V, Imp = 16,25 A), implementado por modelo de um diodo ou curva tabelada e registrado como hipótese. Sem transitório de potência; resultado em regime equivalente à Fig. A2(c).
  - Verificação dos submodelos contra os valores calculados: ondulação e ressonância do filtro, ondulação de 120 Hz do barramento, índice de modulação efetivo e resposta da malha de corrente com barramento ideal.

Critérios e métricas a documentar: tensão média e ondulação do barramento, sobressinal e tempo de acomodação no degrau, corrente injetada eficaz e de pico, distorção harmônica total e espectro da corrente injetada, fator de potência e defasagem em relação à tensão da rede, potência injetada e balanço de potência, ondulação de alta frequência em Lf e índice de modulação. Informar com honestidade o que atende e o que não atende.

5. ORGANIZAÇÃO E ENTREGÁVEIS

  documento explicativo/     PDF-base do professor.
  documentos de referência/  Template IEEE A4 em .docx.
  desenvolvimento/           Apenas o script de cálculo e o arquivo de parâmetros que alimenta modelos e artigo (sem memorial em .md neste trabalho).
  simulação PLECS/           Arquivo-base intacto, modelos gerados, gerador e conferidor dos modelos e o que mais for necessário para reproduzir os ensaios.
  resultados PLECS/          CSVs, executor dos ensaios, scripts de análise, métricas e gráficos provenientes das simulações.
  artigo/                    Artigo final IEEE A4 em .docx e .pdf, com fontes de geração e figuras.

O artigo deve seguir a estrutura técnica do documento do professor (introdução, topologia, capacitor de entrada, projeto do inversor e do filtro, projeto do controle com malhas de corrente e de tensão, formas de onda de simulação, considerações finais e referências), com texto e figuras próprios, resultados rastreáveis, conclusões completas e referências conferidas. Entregar as versões .docx e .pdf visualmente revisadas e consistentes entre si, acompanhadas de um LEIA-ME-ENTREGA.md na raiz com os comandos de reprodução e as limitações conhecidas.
