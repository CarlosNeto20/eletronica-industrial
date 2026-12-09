# Métricas dos ensaios no PLECS (gerado por analisar_resultados.py)

Janelas de regime com três ciclos de 60 Hz; integração trapezoidal. Hash de cada CSV conferido com o registro de execução. I8 é a corrente injetada na rede, depois de C4; a corrente reativa de C4 (cerca de 3,3 A eficazes) explica a defasagem e o FP menores com 20 %. Ondulação AF e M máx só nas janelas de grade fina (2,5 µs); M máx inclui a ondulação de vci.

| Ensaio | Janela | V8 médio (V) | Ondulação 120 Hz (Vpp) | I8 ef. (A) | I8 pico (A) | DHT I8 (%) | FP | Defasagem (°) | P entrada (W) | P injetada (W) | Ondulação AF L2 (App) | M máx |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ensaio61_psim | regime_20 | 398.8 | 4.2 | 6.70 | 9.4 | 2.98 | 0.8540 | -31.30 | 1296 | 1259 | 9.6 | 0.865 |
| ensaio61_psim | regime_100 | 399.9 | 15.7 | 29.62 | 42.6 | 3.84 | 0.9958 | -4.77 | 6499 | 6487 | 9.8 | 0.862 |
| ensaio61_psim | regime_100_inicial | 400.4 | 15.6 | 29.65 | 42.6 | 3.84 | 0.9958 | -4.77 | 6507 | 6496 | - | - |
| ensaio61_projeto | regime_20 | 398.6 | 4.5 | 6.63 | 9.3 | 2.72 | 0.8564 | -31.05 | 1296 | 1249 | 9.6 | 0.888 |
| ensaio61_projeto | regime_100 | 399.8 | 15.8 | 29.59 | 42.5 | 3.53 | 0.9959 | -4.78 | 6497 | 6480 | 9.8 | 0.885 |
| ensaio61_projeto | regime_100_inicial | 400.5 | 15.6 | 29.65 | 42.5 | 3.53 | 0.9959 | -4.76 | 6508 | 6497 | - | - |
| ensaio62_fv | regime_100 | 399.9 | 15.2 | 29.02 | 41.6 | 3.79 | 0.9957 | -4.83 | 6365 | 6354 | 9.8 | 0.863 |

| Ensaio | Degrau | V8 extremo (V) | Desvio (V) | Acomodação ±2 % (ms) |
|---|---|---|---|---|
| ensaio61_psim | reducao de potencia em 0.25 s | 355.4 | -44.6 | 153 |
| ensaio61_psim | aumento de potencia em 0.50 s | 454.6 | +54.6 | 201 |
| ensaio61_psim | reducao de potencia em 0.75 s | 355.4 | -44.6 | 106 |
| ensaio61_psim | aumento de potencia em 1.00 s | 454.6 | +54.6 | 100 |
| ensaio61_projeto | reducao de potencia em 0.25 s | 350.2 | -49.8 | 153 |
| ensaio61_projeto | aumento de potencia em 0.50 s | 460.1 | +60.1 | 201 |
| ensaio61_projeto | reducao de potencia em 0.75 s | 350.1 | -49.9 | 115 |
| ensaio61_projeto | aumento de potencia em 1.00 s | 460.1 | +60.1 | 107 |

| Ensaio | SHA-256 do CSV | Duração da simulação (s) | Amostras |
|---|---|---|---|
| ensaio61_psim | `1c2f33aad77d43f7...` | 227.047 | 62001 |
| ensaio61_projeto | `ac1f722df00571cd...` | 225.203 | 62001 |
| ensaio62_fv | `befecafef62313d7...` | 70.828 | 27001 |
