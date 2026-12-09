# Métricas dos ensaios no PLECS (gerado por analisar_resultados.py)

Janelas de regime com três ciclos de 60 Hz (0,20 a 0,25 s com plena carga e 0,45 a 0,50 s com 50 %), reamostradas na grade de 2,5 µs exportada pelo PLECS; integração trapezoidal. Hash de cada CSV conferido com o registro de execução. Ondulação de alta frequência de iL e corrente eficaz em C4 também em meio ciclo com grade de 0,5 µs. FP = P/(Vef Ief) na rede; deslocamento = fase da fundamental de Iin menos a de VP2.

| Ensaio | Carga | Vo médio (V) | Ondulação 120 Hz (Vpp) | Iin ef. (A) | Iin pico (A) | DHT Iin (%) | 3ª harm. (%) | FP | Desloc. (°) | P entrada (W) | P saída (W) | IC ef. (A) | vcv médio (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| degrau_176 | 100 % | 400.00 | 12.8 | 40.17 | 62.1 | 3.61 | 3.06 | 0.9959 | 3.38 | 7041 | 7003 | 23.3 | 2.157 |
| degrau_176 | 50 % | 400.00 | 6.4 | 20.19 | 33.2 | 4.95 | 3.91 | 0.9886 | 4.85 | 3513 | 3501 | 11.8 | 1.075 |
| degrau_220 | 100 % | 400.00 | 12.8 | 32.16 | 49.7 | 4.73 | 3.97 | 0.9935 | 4.48 | 7031 | 7003 | 19.4 | 1.714 |
| degrau_220 | 50 % | 400.00 | 6.5 | 16.25 | 26.6 | 7.47 | 5.91 | 0.9821 | 6.34 | 3511 | 3501 | 9.9 | 0.855 |
| degrau_264 | 100 % | 400.00 | 12.9 | 26.85 | 40.4 | 6.11 | 4.99 | 0.9909 | 5.63 | 7025 | 7003 | 16.3 | 1.420 |
| degrau_264 | 50 % | 400.00 | 6.5 | 13.61 | 21.4 | 10.45 | 8.49 | 0.9767 | 7.46 | 3510 | 3501 | 8.4 | 0.708 |
| degrau_220_projeto | 100 % | 400.00 | 12.8 | 32.15 | 49.8 | 4.61 | 4.06 | 0.9940 | 4.12 | 7030 | 7003 | 19.4 | 1.722 |
| degrau_220_projeto | 50 % | 400.00 | 6.5 | 16.23 | 26.6 | 6.89 | 5.63 | 0.9834 | 5.85 | 3511 | 3501 | 9.8 | 0.859 |

| Ensaio | Degrau | Vo extremo (V) | Desvio (V) | Acomodação ±2 % (ms) | Acomodação ±1 % (ms) |
|---|---|---|---|---|---|
| degrau_176 | reducao de carga (100 para 50 %) em 0.25 s | 423.5 | +23.5 | 51 | 60 |
| degrau_176 | aumento de carga (50 para 100 %) em 0.50 s | 373.9 | -26.1 | 52 | 64 |
| degrau_176 | reducao de carga (100 para 50 %) em 0.75 s | 423.5 | +23.5 | 51 | 60 |
| degrau_220 | reducao de carga (100 para 50 %) em 0.25 s | 421.1 | +21.1 | 44 | 53 |
| degrau_220 | aumento de carga (50 para 100 %) em 0.50 s | 376.4 | -23.6 | 44 | 56 |
| degrau_220 | reducao de carga (100 para 50 %) em 0.75 s | 421.1 | +21.1 | 44 | 53 |
| degrau_264 | reducao de carga (100 para 50 %) em 0.25 s | 419.0 | +19.0 | 38 | 47 |
| degrau_264 | aumento de carga (50 para 100 %) em 0.50 s | 378.6 | -21.4 | 38 | 51 |
| degrau_264 | reducao de carga (100 para 50 %) em 0.75 s | 419.0 | +19.0 | 38 | 47 |
| degrau_220_projeto | reducao de carga (100 para 50 %) em 0.25 s | 419.7 | +19.7 | 41 | 52 |
| degrau_220_projeto | aumento de carga (50 para 100 %) em 0.50 s | 377.9 | -22.1 | 41 | 56 |
| degrau_220_projeto | reducao de carga (100 para 50 %) em 0.75 s | 419.7 | +19.7 | 41 | 52 |

| Ensaio | ΔiL máx. (A) | vin no ΔiL máx. (V) | ΔiL no pico da rede (A) | ΔiL perto de 200 V (A) | Teoria máx. (A) | IC ef. meio ciclo (A) |
|---|---|---|---|---|---|---|
| degrau_176 | 9.54 | 193 | 8.89 | 9.22 | 9.45 | 23.3 |
| degrau_220 | 9.55 | 201 | 6.53 | 9.18 | 9.45 | 19.4 |
| degrau_264 | 9.54 | 201 | 2.40 | 9.26 | 9.45 | 16.3 |
| degrau_220_projeto | 9.57 | 201 | 6.53 | 9.18 | 9.45 | 19.4 |

| Ensaio | SHA-256 do CSV | Duração da simulação (s) | Amostras |
|---|---|---|---|
| degrau_176 | `e80097c978927ff4...` | 72.094 | 75345 |
| degrau_220 | `490d7e53fd491494...` | 72.094 | 71345 |
| degrau_264 | `181617cca8dad338...` | 72.094 | 71345 |
| degrau_220_projeto | `ec3ef2eabfc3f62c...` | 72.094 | 71345 |
