"""Linha de comando.

Exemplo:
    python -m bco_cvrp instancias/A/Instances/A-n32-k5.vrp --semente 1 --max-iter 300 --max-sem-melhora 100
"""
import argparse
import json
import sys
from pathlib import Path

from . import PADRAO, VIZINHANCAS, roda


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m bco_cvrp", description="BCO para o CVRP")
    ap.add_argument("instancia", help="arquivo .vrp da CVRPLIB (o .sol ao lado é usado para o ótimo)")
    ap.add_argument("--semente", type=int, default=1)
    ap.add_argument("--abelhas", type=int, default=PADRAO["abelhas"], help="B: número de abelhas")
    ap.add_argument("--np", type=int, default=PADRAO["np"], help="NP: passos de avanço e retorno por iteração")
    ap.add_argument("--rho", type=float, default=PADRAO["rho"], help="fração máxima de clientes retirados")
    ap.add_argument("--ncc", type=int, default=PADRAO["ncc"], help="clientes por passo na construção")
    ap.add_argument("--L", type=int, default=PADRAO["L"], help="candidatos na construção")
    ap.add_argument("--beta", type=float, default=PADRAO["beta"])
    ap.add_argument("--referencia", default=PADRAO["referencia"],
                    choices=("global", "iteracao", "diferente", "populacao"))
    ap.add_argument("--sem-recrutamento", action="store_true")
    ap.add_argument("--sem-remove-rota", action="store_true")
    ap.add_argument("--estagnacao", type=int, default=PADRAO["estagnacao"],
                    help="reconstrói a colônia após tantas iterações sem melhora (0 desliga)")
    ap.add_argument("--max-iter", type=int, default=300)
    ap.add_argument("--max-sem-melhora", type=int, default=100)
    ap.add_argument("--tempo", type=float, default=None, help="limite de tempo em segundos")
    ap.add_argument("--alvo", default=None, help="para ao atingir este custo ('otimo' = ótimo publicado)")
    ap.add_argument("--saida", help="grava a melhor solução no formato .sol da CVRPLIB")
    ap.add_argument("--json", action="store_true", help="imprime o resultado completo em JSON")
    a = ap.parse_args(argv)

    alvo = a.alvo if a.alvo in (None, "otimo") else int(a.alvo)
    r = roda(a.instancia, semente=a.semente, max_iter=a.max_iter, max_sem_melhora=a.max_sem_melhora,
             tempo=a.tempo, alvo=alvo, abelhas=a.abelhas, np=a.np, rho=a.rho, ncc=a.ncc, L=a.L, beta=a.beta,
             recrutamento=not a.sem_recrutamento, referencia=a.referencia,
             remove_rota=not a.sem_remove_rota, estagnacao=a.estagnacao)
    if a.saida:
        linhas = [f"Route #{k}: " + " ".join(map(str, rota)) for k, rota in enumerate(r["solucao"], 1)]
        Path(a.saida).write_text("\n".join(linhas) + f"\nCost {r['custo']}\n", encoding="utf-8")
    if a.json:
        json.dump(r, sys.stdout, ensure_ascii=False)
        print()
        return
    print(f"{r['instancia']}: custo {r['custo']} (ótimo {r['otimo']}, gap {r['gap']:.2f}%), "
          f"{r['rotas']} rotas, solução {r['viavel']}")
    print(f"tempo {r['t_total']:.2f} s (melhor em {r['t_melhor']:.2f} s), {r['iteracoes']} iterações, "
          f"{r['buscas_locais']} buscas locais, {r['recrutamentos']} recrutamentos")
    print("melhorias por vizinhança: " + ", ".join(f"{n} {m}" for n, m in zip(VIZINHANCAS, r["melhorias_vizinhancas"])))


if __name__ == "__main__":
    main()
