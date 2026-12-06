"""Grava um movimento de abelha (referência, retirada, reinserção e RVND) para as figuras do artigo.

Usa a configuração calibrada (resultados/escolha.json, se existir) e procura a primeira semente em
que o movimento registrado retira os vizinhos de um cliente sorteado e termina, depois da RVND,
numa solução melhor que a referência. Se nenhuma semente servir, aceita um movimento em que a RVND
melhora a solução reinserida.
"""
import json
import sys

import executor as ex

sys.path.insert(0, str(ex.RAIZ))
import bco_cvrp  # noqa: E402


def procura(nome, parametros, criterio, sementes=range(1, 300)):
    for semente in sementes:
        r = bco_cvrp.roda(ex.vrp(nome), semente=semente, max_iter=3, max_sem_melhora=10,
                          ilustrar_na_iteracao=2, **parametros)
        il = r["ilustracao"]
        if il and il["estrategia"] == "vizinhos" and criterio(il):
            return semente, il
    return None, None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    nome = sys.argv[1] if len(sys.argv) > 1 else "A-n33-k5"
    arq = ex.RESULTADOS / "escolha.json"
    esc = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    par = {k: esc[k] for k in ("abelhas", "np", "rho") if k in esc}
    semente, il = procura(nome, par, lambda x: x["custo_depois"] < x["custo_antes"])
    if il is None:
        semente, il = procura(nome, par, lambda x: x["custo_depois"] < x["custo_reinserida"])
    if il is None:
        sys.exit("nenhum movimento serviu para a ilustração")
    il.update(instancia=nome, semente=semente, parametros=par)
    (ex.RESULTADOS / f"ilustracao_{nome}.json").write_text(json.dumps(il, ensure_ascii=False), encoding="utf-8")
    print(f"semente {semente}: {il['custo_antes']} -> retira {il['removidos']} -> "
          f"{il['custo_reinserida']} -> RVND {il['custo_depois']}")
