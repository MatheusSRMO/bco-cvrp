"""Calibração manual dos parâmetros (enunciado da T2).

Conjunto T = {A-n32-k5, A-n80-k10, B-n78-k10}. Três parâmetros, cada um com um valor pequeno,
médio e grande: B (abelhas), NP (passos de avanço e retorno por iteração) e rho (fração máxima de
clientes retirados por movimento). Cada combinação roda por até 180 s. Como fMH não pode ficar
abaixo do ótimo, a execução também termina ao atingir o ótimo conhecido; o tempo até a melhor
solução é registrado e desempata as combinações. A semente 1 é a execução da tabela do enunciado;
as sementes 2 a 5 medem a variação entre execuções.
"""
import itertools
import sys

import executor as ex

INSTANCIAS = ["A-n32-k5", "A-n80-k10", "B-n78-k10"]
ABELHAS = (5, 10, 20)
NP = (1, 3, 5)
RHO = (0.1, 0.2, 0.3)
SEMENTES = (1, 2, 3, 4, 5)
TEMPO = 180

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    fixos = {}
    for a in sys.argv[1:]:
        k, v = a.split("=")
        fixos[k] = v if k == "referencia" else int(v)
    tarefas = []
    for s in SEMENTES:                     # semente 1 primeiro: é a tabela do enunciado
        for nome, b, np_, rho in itertools.product(INSTANCIAS, ABELHAS, NP, RHO):
            kw = dict(semente=s, tempo=TEMPO, alvo="otimo", abelhas=b, np=np_, rho=rho, **fixos)
            tarefas.append((f"{nome}|{b}|{np_}|{rho}|{s}", ex.vrp(nome), kw))
    ex.executa(tarefas, "calibracao.jsonl", campos_fora=("historico", "ilustracao", "solucao", "registro"))
