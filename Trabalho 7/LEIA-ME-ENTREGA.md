# Trabalho 7: inversor monofásico de 6 kW conectado à rede

Eletrônica Industrial (TH0263), UFC. Jonatas Manoel Assunção Felix (539729) e Jose Carlos Moreira de Brito Neto (536962).

## Arquivos principais

- `artigo/Trabalho7_Inversor_Grid_6kW.docx` e `.pdf`: artigo IEEE A4 (6 páginas, 14 figuras), gerado a partir do template sem alterar estilos. A Fig. 5 é a captura `simulação PLECS/circuito.png`, feita pelos autores com o modelo aberto no PLECS, com o fundo amarelo trocado por branco por `artigo/fonte/clarear_circuito_plecs.py` (gera `artigo/figuras/circuito_plecs.png`).
- `desenvolvimento/calculos.py` e `desenvolvimento/calculos/parametros.json`: cálculos e fonte numérica única (divergências do PDF anotadas em `observacoes`); Bodes e curva FV em PNG/PDF.
- `simulação PLECS/inversor_grid_completo.plecs`: modelo gerado por `gerar_modelos.py` (netlist adotada comentada no gerador), já desenhado para leitura (fios com dobras e rótulos Goto/From); o gerador confere que o desenho realiza exatamente a netlist declarada; `conferir_modelos.py` faz a conferência estrutural; `ensaios.json` e `modelos.json` descrevem ensaios e colunas. `exemplo.plecs` está intacto.
- `resultados PLECS backup 2026-12-09/`: resultados da primeira execução, antes do redesenho do circuito; os CSVs são idênticos byte a byte aos atuais.
- `resultados PLECS/`: `ensaio61_psim`, `ensaio61_projeto` e `ensaio62_fv` (CSV, retorno RPC compactado e registro `_execucao.json` com hashes), `metricas.json`, `metricas.md` e `graficos/`.

## Reprodução (na pasta Trabalho 7)

```
python desenvolvimento/calculos.py                         # requer numpy e matplotlib
python "simulação PLECS/gerar_modelos.py"                  # só biblioteca padrão
python "simulação PLECS/conferir_modelos.py"               # numpy e gcc opcionais
python "resultados PLECS/executar_ensaios.py" --teste      # PLECS aberto com RPC na porta 1080
python "resultados PLECS/executar_ensaios.py" --todos      # cerca de 8 min no total
python "resultados PLECS/analisar_resultados.py"           # numpy e matplotlib (no Windows: C:\radioconda\python.exe)
python artigo/fonte/gerar_figuras_artigo.py                # o circuito usa schemdraw
python artigo/fonte/clarear_circuito_plecs.py              # numpy e Pillow
python artigo/fonte/gerar_artigo.py                        # lxml
python artigo/fonte/exportar_pdf.py                        # LibreOffice (ou exportar_pdf.ps1 com o Word)
```

No Windows deste computador o `python` do PATH é o atalho da Microsoft Store; o executor foi rodado com
`C:\Users\Carlos Neto\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe` (3.12). Nenhuma etapa usa a interface gráfica do PLECS.

## Limitações

- Chaves com 1 mΩ, sem tempo morto nem perdas de comutação; indutores lineares; rede ideal de 311 V de pico.
- Controle implementado em C-Script com as funções de transferência dos amplificadores do Apêndice 1 e um filtro numérico de 500 kHz nas amostras (evita laço algébrico).
- Gerador FV: modelo explícito de um diodo sem resistências pelos quatro pontos do Apêndice 1; sem MPPT (barramento fixo em 400 V).
- As formas de onda do Apêndice 2 foram usadas só como referência qualitativa (leitura visual aproximada na Tabela IV do artigo).
- Com 20 % da potência o FP da corrente injetada é 0,85, pela corrente reativa de C4; a corrente eficaz com 100 % (29,6 A) é maior que 27,3 A porque o ensaio injeta 6500 W sem perdas.
- PDF do professor, imagens de conferência e `artigo/qa/` não devem ir para repositório público (ver `.gitignore`).
- No GitHub ficam os modelos, scripts, métricas, gráficos, registros de execução e o artigo; os CSVs brutos e os retornos RPC compactados ficam só na pasta local e podem ser regenerados com `executar_ensaios.py --todos`.
