"""Comparação das estratégias de diversificação da fase de melhoria (mesmo número de iterações).

Variantes: referência das abelhas (global = melhor da colônia, como na BCOi clássica;
diferente = melhor solução da iteração diferente da referência) com e sem reconstrução da colônia
após E iterações sem melhora.
"""
import sys
from collections import defaultdict

import executor as ex

DIFICEIS = ["A-n39-k6", "B-n45-k6", "A-n53-k7", "A-n62-k8", "A-n63-k9", "B-n63-k10",
            "A-n64-k9", "A-n65-k9", "B-n68-k9", "A-n69-k9"]
VARIANTES = {
    "global": dict(referencia="global", estagnacao=0),
    "diferente": dict(referencia="diferente", estagnacao=0),
    "global+E100": dict(referencia="global", estagnacao=100),
    "diferente+E100": dict(referencia="diferente", estagnacao=100),
    "iteracao+E100": dict(referencia="iteracao", estagnacao=100),
}
ITERACOES = 600
SEMENTES = (1, 2, 3)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tarefas = []
    for nome in DIFICEIS:
        for var, p in VARIANTES.items():
            for s in SEMENTES:
                kw = dict(semente=s, max_iter=ITERACOES, max_sem_melhora=ITERACOES, **p)
                tarefas.append((f"{nome}|{var}|{s}", ex.vrp(nome), kw))
    ex.executa(tarefas, "variantes.jsonl", campos_fora=("historico", "ilustracao", "solucao"))
    rs = ex.le("variantes.jsonl")
    g = defaultdict(list)
    for r in rs:
        g[r["rotulo"].split("|")[1]].append(r)
    print(f"{'variante':16} {'gap médio':>9} {'ótimos':>7} {'t médio':>8}  gap por instância")
    for var in VARIANTES:
        lst = g[var]
        if not lst:
            continue
        por = defaultdict(list)
        for r in lst:
            por[r["instancia"]].append(r["gap"])
        cel = " ".join(f"{sum(v)/len(v):.2f}" for k, v in sorted(por.items()))
        print(f"{var:16} {sum(r['gap'] for r in lst)/len(lst):9.3f} {sum(1 for r in lst if r['gap'] <= 1e-9):4d}/{len(lst)}"
              f" {sum(r['t_total'] for r in lst)/len(lst):7.1f}s  {cel}")
