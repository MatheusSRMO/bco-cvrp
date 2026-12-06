"""Conferência independente das soluções do experimento final.

Não usa o código do BCO: lê o .vrp com um leitor próprio, recalcula as distâncias e confere, para
cada arquivo resultados/solucoes/*.sol, que (1) todo cliente aparece exatamente uma vez, (2) nenhuma
rota passa da capacidade, (3) há no máximo K rotas e (4) o custo recalculado é igual ao declarado
no arquivo e ao registrado em resultados/final.jsonl.
"""
import json
import math
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def le_vrp(caminho):
    txt = caminho.read_text(encoding="utf-8")
    cap = int(re.search(r"CAPACITY\s*:\s*(\d+)", txt).group(1))
    coords = re.search(r"NODE_COORD_SECTION(.*?)DEMAND_SECTION", txt, re.S).group(1).split()
    dem = re.search(r"DEMAND_SECTION(.*?)DEPOT_SECTION", txt, re.S).group(1).split()
    pts = {int(coords[i]): (float(coords[i + 1]), float(coords[i + 2])) for i in range(0, len(coords), 3)}
    q = {int(dem[i]): int(dem[i + 1]) for i in range(0, len(dem), 2)}
    k = int(re.search(r"-k(\d+)", caminho.stem).group(1))
    return cap, pts, q, k


def dist(pts, a, b):
    (xa, ya), (xb, yb) = pts[a], pts[b]
    return int(math.floor(math.sqrt((xa - xb) ** 2 + (ya - yb) ** 2) + 0.5))


def confere(caminho_sol):
    nome = caminho_sol.stem.rsplit("_s", 1)[0]
    cap, pts, q, k = le_vrp(RAIZ / "instancias" / nome[0] / "Instances" / f"{nome}.vrp")
    rotas, declarado = [], None
    for linha in caminho_sol.read_text(encoding="utf-8").splitlines():
        if linha.startswith("Route"):
            rotas.append([int(v) + 1 for v in linha.split(":", 1)[1].split()])   # nó do arquivo = cliente + 1
        elif linha.startswith("Cost"):
            declarado = int(linha.split()[1])
    vistos = [v for r in rotas for v in r]
    clientes = set(q) - {1}
    if sorted(vistos) != sorted(clientes):
        return nome, None, "clientes faltando ou repetidos"
    for r in rotas:
        if sum(q[v] for v in r) > cap:
            return nome, None, "capacidade excedida"
    if len(rotas) > k:
        return nome, None, f"{len(rotas)} rotas para {k} veículos"
    custo = sum(dist(pts, a, b) for r in rotas for a, b in zip([1] + r, r + [1]))
    if custo != declarado:
        return nome, custo, f"custo recalculado {custo} difere do declarado {declarado}"
    confere.exatamente_k += len(rotas) == k
    return nome, custo, None


confere.exatamente_k = 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    registrados = {}
    final = RAIZ / "resultados" / "final.jsonl"
    if final.exists():
        for linha in final.read_text(encoding="utf-8").splitlines():
            r = json.loads(linha)
            registrados[f"{r['instancia']}_s{r['semente']}"] = r["custo"]
    erros, total = 0, 0
    for sol in sorted((RAIZ / "resultados" / "solucoes").glob("*.sol")):
        total += 1
        nome, custo, erro = confere(sol)
        if erro is None and sol.stem in registrados and registrados[sol.stem] != custo:
            erro = f"custo {custo} difere do registrado {registrados[sol.stem]}"
        if erro:
            erros += 1
            print(f"{sol.name}: {erro}")
    print(f"{total} soluções conferidas, {erros} com problema, {confere.exatamente_k} com exatamente K rotas")
    saida = RAIZ / "resultados" / "tabelas" / "verificacao.json"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"total": total, "erros": erros, "exatamente_k": confere.exatamente_k,
                                 "registradas": len(registrados)}, indent=1), encoding="utf-8")
