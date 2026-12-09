# Trabalho 8: retificador Boost PFC de 7 kW com controle por corrente média

Eletrônica Industrial (TH0263), UFC. Jonatas Manoel Assunção Felix (539729) e Jose Carlos Moreira de Brito Neto (536962).

## Arquivos principais

- `artigo/Trabalho8_Boost_PFC_7kW.docx` e `.pdf`: artigo IEEE A4 de 7 páginas (11 figuras, 14 equações, 4 tabelas) gerado a partir do template sem alterar estilos, com equações editáveis. O PDF foi exportado do docx com LibreOffice em outro ambiente, porque este computador não tem Word nem LibreOffice, e as 7 páginas foram renderizadas e conferidas. Todo número do texto sai de `parametros.json` ou `metricas.json` (`artigo/fonte/conteudo.py`); a única exceção é a leitura visual aproximada das Figs. 15 a 17 do material do professor, marcada como tal na Tabela III. A figura do circuito no PLECS entra automaticamente quando existe uma captura feita pelos autores com o modelo aberto, sem salvar (`simulação PLECS/circuito_melhor_visualizacao.png`, ou `circuito.png` na falta dela), clareada por `artigo/fonte/clarear_circuito_plecs.py`.
- `desenvolvimento/calculos.py` e `desenvolvimento/calculos/parametros.json`: recálculo do estágio de potência e dos compensadores (fonte numérica única), com as divergências do material anotadas em `observacoes` e os Bodes em PNG/PDF.
- `simulação PLECS/boost_pfc_completo.plecs`: modelo gerado como texto por `gerar_modelos.py` (netlist adotada comentada no gerador), parametrizado por ModelVars; `conferir_modelos.py` confere a estrutura e compila o C-Script; `ensaios.json` e `modelos.json` descrevem ensaios, janelas e colunas. `exemplo.plecs` está intacto.
- `resultados PLECS/`: ensaios `degrau_176`, `degrau_220`, `degrau_264` (componentes do PSIM) e `degrau_220_projeto` (componentes calculados), cada um com CSV, retorno RPC compactado e registro `_execucao.json` com os hashes do modelo, das opções e do CSV; `metricas.json`, `metricas.md` e `graficos/`.

## Reprodução (na pasta Trabalho 8)

```
C:\radioconda\python.exe desenvolvimento/calculos.py                  # numpy e matplotlib
C:\radioconda\python.exe "simulação PLECS/gerar_modelos.py"           # só biblioteca padrão
C:\radioconda\python.exe "simulação PLECS/conferir_modelos.py"        # numpy; gcc opcional
<python> "resultados PLECS/executar_ensaios.py" --teste               # PLECS aberto com RPC na porta 1080
<python> "resultados PLECS/executar_ensaios.py" --todos --paralelo 4  # cerca de 75 s para os quatro ensaios
C:\radioconda\python.exe "resultados PLECS/analisar_resultados.py"    # numpy e matplotlib
C:\radioconda\python.exe artigo/fonte/gerar_figuras_artigo.py
C:\radioconda\python.exe artigo/fonte/clarear_circuito_plecs.py       # só se houver captura em simulação PLECS/
C:\radioconda\python.exe artigo/fonte/gerar_artigo.py                 # lxml
C:\radioconda\python.exe artigo/fonte/exportar_pdf.py                 # LibreOffice (ou exportar_pdf.ps1 com o Word)
```

O executor só usa a biblioteca padrão e foi rodado com `C:\Users\Carlos Neto\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`; no lugar de `<python>` serve qualquer Python 3. Nenhuma etapa usa a interface gráfica do PLECS.

## Limitações

- Diodos da ponte ideais, chave com 15 mΩ e diodo de saída com 0,7 V, sem perdas de comutação nem recuperação reversa; indutor linear, sensores ideais e rede ideal sem impedância. O rendimento do modelo fica perto de 99,5 %.
- Amplificadores dos compensadores em C-Script, com a mesma topologia do circuito do professor, saturação em ±15 V, anti-windup e filtro numérico de 500 kHz nas entradas (evita laço algébrico).
- Solver Radau com tolerância absoluta automática: com 1e-8 fixo o PLECS interrompe a simulação quando a ponte bloqueia na passagem por zero.
- As Figs. 15 a 17 do material parecem ser da versão de 5 kW (Io de cerca de 12,4 e 6,2 A); a simulação de 7 kW dá 17,5 e 8,75 A. A acomodação simulada (38 a 52 ms) é mais rápida que os cerca de 150 ms citados.
- A corrente eficaz no capacitor segue a dedução do artigo (23,3 A em 176 V na simulação), e não os 19,54 A impressos no material.
- O ensaio de manutenção com interrupção da rede e a comparação harmônica a harmônica com a IEC 61000-3-12 não foram feitos.
- O PDF do professor, as imagens de conferência e `artigo/qa/` não devem ir para repositório público (ver `.gitignore`). No GitHub ficam modelos, scripts, métricas, gráficos, registros de execução e o artigo; os CSVs brutos e os retornos RPC ficam só na pasta local e são regenerados com `executar_ensaios.py --todos`.
