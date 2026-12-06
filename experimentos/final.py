"""Experimento final (enunciado da T2): todas as 53 instâncias, 5 execuções cada, com os parâmetros
escolhidos na calibração. Cada execução para em MAX_ITER iterações ou em MAX_SEM_MELHORA iterações
seguidas sem melhorar a melhor solução, o que vier primeiro.

Uso: python experimentos/final.py abelhas=10 np=3 rho=0.2 [max_iter=1000] [max_sem_melhora=300]
"""
import json
import sys

import executor as ex

SEMENTES = (1, 2, 3, 4, 5)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = {"max_iter": 1000, "max_sem_melhora": 300}
    for a in sys.argv[1:]:
        k, v = a.split("=")
        p[k] = v if k in ("referencia", "arquivo") else (float(v) if "." in v else int(v))
    arquivo = p.pop("arquivo", "final.jsonl")
    tarefas = []
    for nome in ex.todas_instancias():
        for s in SEMENTES:
            tarefas.append((f"{nome}|{s}", ex.vrp(nome), dict(semente=s, **p)))
    tarefas.sort(key=lambda t: -int(t[0].split("-n")[1].split("-")[0]))   # as maiores primeiro
    ex.executa(tarefas, arquivo, campos_fora=("ilustracao",))
    # grava as soluções no formato da CVRPLIB, para a conferência independente
    pasta = ex.RESULTADOS / "solucoes"
    pasta.mkdir(exist_ok=True)
    for r in ex.le(arquivo):
        linhas = [f"Route #{k}: " + " ".join(map(str, rota)) for k, rota in enumerate(r["solucao"], 1)]
        (pasta / f"{r['instancia']}_s{r['semente']}.sol").write_text(
            "\n".join(linhas) + f"\nCost {r['custo']}\n", encoding="utf-8")
    print(json.dumps(p))
