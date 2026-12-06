# BCO para o CVRP

Otimização por Colônia de Abelhas (*Bee Colony Optimization*, BCO) aplicada ao Problema de Roteamento de Veículos Capacitados (CVRP).
Atividade T2 da disciplina Meta-heurísticas (INF17407, UFES, 2026/2, profa. Maria Claudia Silva Boeres).

Autores: Gabriella Borges e Matheus Souza Ribeiro.

Todo o algoritmo usa só a biblioteca padrão do Python (`random`, `math`, `time`, `bisect`). O `matplotlib` só é usado para os gráficos.

## O algoritmo

- **Fase construtiva (BCO de Teodorović):** B abelhas partem de soluções vazias. Em cada passo de avanço, cada abelha acrescenta NC clientes à rota atual, escolhendo por roleta entre os L clientes mais próximos que cabem no veículo (peso `(1/(1+d))^β`). No retorno à colmeia, cada abelha decide se é leal à própria solução parcial; as que não são copiam, por roleta, a solução de uma recrutadora. Cada solução completa passa pela RVND.
- **Fase de melhoria (BCOi):** a cada iteração, todas as abelhas partem da mesma solução de referência e fazem NP passos de avanço e retorno. No avanço, cada abelha retira de 50% a 100% de `ρ·n` clientes (os vizinhos de um cliente sorteado, clientes ao acaso ou uma rota inteira), reinsere cada um por roleta entre as 3 posições mais baratas e aplica a RVND. A referência da iteração seguinte é a melhor solução produzida na iteração, mesmo que pior que a melhor global.
- **Lealdade:** `p_b = exp(−(O_max − O_b)/u)`, com `O_b = (C_max − C_b)/(C_max − C_min)` e `u` o número do passo de avanço.
- **Recrutamento:** a seguidora escolhe a recrutadora `r` com probabilidade `O_r / Σ O_recrutadoras`.
- **Busca local RVND:** Shift(1,0), Swap(1,1), Shift(2,0), Swap(2,1), Swap(2,2) e 2-opt*, com 2-opt e Or-opt dentro das rotas alteradas.
- **Reconstrução da colônia:** depois de E = 100 iterações sem melhorar a melhor solução da colônia, uma nova colônia é construída do zero.
- **Parada:** número máximo de iterações ou número máximo de iterações seguidas sem melhorar a melhor solução (o que vier primeiro). Na calibração, tempo limite de 180 s; no TTT-plot, alvo atingido ou tempo limite.

## Estrutura

```
bco_cvrp/
  instancia.py     leitura do .vrp da CVRPLIB, matriz de distâncias EUC_2D e listas de vizinhos
  solucao.py       representação da solução (lista de rotas), custo e verificação de viabilidade
  construcao.py    abelha da fase construtiva
  busca_local.py   RVND com as seis vizinhanças entre rotas, 2-opt e Or-opt
  reparo.py        reparo quando a solução tem mais rotas que veículos
  bco.py           laço principal: fase construtiva, fase de melhoria, retorno à colmeia
  __main__.py      linha de comando
experimentos/      scripts dos experimentos, das tabelas e dos gráficos
instancias/        conjuntos A, B e F da CVRPLIB com as soluções ótimas
resultados/        resultados brutos (JSON por linha), tabelas (CSV) e figuras
```

## Como rodar

Requer Python 3.10 ou mais novo (testado no 3.12). Os gráficos usam `matplotlib`.

```
python -m bco_cvrp instancias/A/Instances/A-n32-k5.vrp --semente 1 --max-iter 1000 --max-sem-melhora 300
```

Opções principais: `--abelhas` (B), `--np` (NP), `--rho` (ρ), `--ncc` (NC), `--estagnacao` (E), `--tempo` (limite em segundos), `--alvo otimo` (para ao atingir o ótimo), `--saida solucao.sol` (grava a solução no formato da CVRPLIB), `--json` (resultado completo).

Todos os experimentos do artigo, em ordem (calibração, execução final, TTT-plot, tabelas e figuras):

```
python experimentos/pipeline.py
```

As execuções rodam em paralelo (6 processos) e cada resultado é gravado numa linha de `resultados/*.jsonl`; o script pode ser interrompido e retomado. A combinação de parâmetros escolhida fica em `resultados/escolha.json`. O script `experimentos/verifica_solucoes.py` confere todas as soluções finais com um leitor e um cálculo de custo independentes do código do BCO.

## Instâncias

Conjuntos A (27 instâncias), B (23) e F (3) da CVRPLIB (Augerat et al., 1995; Fisher, 1994), com as soluções ótimas publicadas. Distância euclidiana arredondada para o inteiro mais próximo (EUC_2D da TSPLIB).

Observação sobre os arquivos `.sol`: o de B-n50-k8 repete o cliente 2 e o de B-n57-k7 soma 1155 com essa distância, embora declare 1153. Usamos os valores ótimos declarados (1312 e 1153); o BCO encontrou soluções de custo 1153 para a B-n57-k7, conferidas pelo verificador independente.
