"""Executa lotes de execuções do BCO em paralelo e grava cada resultado como uma linha JSON.

Cada tarefa é (rótulo, caminho do .vrp, argumentos de bco_cvrp.roda). O arquivo de saída é
retomável: tarefas cujo rótulo já está no arquivo não rodam de novo.
"""
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
RESULTADOS = RAIZ / "resultados"
INSTANCIAS = RAIZ / "instancias"
TRABALHADORES = 6


def vrp(nome):
    return str(INSTANCIAS / nome[0] / "Instances" / f"{nome}.vrp")


def todas_instancias():
    return sorted((p.stem for p in INSTANCIAS.glob("*/Instances/*.vrp")),
                  key=lambda s: (s[0], int(s.split("-n")[1].split("-")[0]), s))


def _roda(tarefa):
    import bco_cvrp
    rotulo, caminho, kw = tarefa
    r = bco_cvrp.roda(caminho, **kw)
    r["rotulo"] = rotulo
    return r


def executa(tarefas, arquivo, trabalhadores=TRABALHADORES, campos_fora=()):
    RESULTADOS.mkdir(exist_ok=True)
    saida = RESULTADOS / arquivo
    feitos = set()
    if saida.exists():
        for linha in saida.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                feitos.add(json.loads(linha)["rotulo"])
    pendentes = [t for t in tarefas if t[0] not in feitos]
    print(f"{arquivo}: {len(feitos)} feitas, {len(pendentes)} pendentes", flush=True)
    if not pendentes:
        return
    inicio = time.time()
    with mp.Pool(trabalhadores, maxtasksperchild=1) as pool, open(saida, "a", encoding="utf-8") as f:
        for k, r in enumerate(pool.imap_unordered(_roda, pendentes), 1):
            for c in campos_fora:
                r.pop(c, None)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if k % 10 == 0 or k == len(pendentes):
                print(f"{arquivo}: {k}/{len(pendentes)} ({time.time() - inicio:.0f} s)", flush=True)


def le(arquivo):
    caminho = RESULTADOS / arquivo
    if not caminho.exists():
        return []
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]
