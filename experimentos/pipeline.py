"""Roda todos os experimentos da T2, em ordem, e grava as escolhas feitas em resultados/escolha.json.

1. calibração (calibracao.py): 27 combinações de B, NP e rho nas 3 instâncias do conjunto T;
2. escolha da combinação: menor gap médio nas 5 sementes; no empate, menor tempo médio até a
   melhor solução em A-n80-k10 e B-n78-k10;
3. experimento final (final.py): 53 instâncias x 5 sementes com a combinação escolhida;
4. escolha da instância média para a convergência e o TTT-plot: entre as instâncias com 50 a 70
   clientes em que as 5 execuções atingiram o ótimo, a que precisou de mais iterações, em média,
   para chegar à melhor solução;
5. TTT-plot (ttt.py) com 100 execuções, e o mesmo com B = 10 e NP = 3, para comparar com uma colônia
   que faz passos de retorno (recrutamento) dentro de cada iteração;
6. tabelas e figuras (analisa.py).

Retomável: cada etapa pula as execuções já gravadas.
Uso: python experimentos/pipeline.py
"""
import json
import statistics as st
import subprocess
import sys
from collections import defaultdict

import executor as ex

PY = sys.executable
PASTA = ex.RAIZ / "experimentos"
# Critério de parada do experimento final. Com a combinação escolhida, a execução mais lenta da calibração
# precisou de 1664 iterações para atingir o ótimo de A-n80-k10; um primeiro teste com 1000/300 parou cedo
# demais em várias instâncias (resultados/final_I1000_S300.jsonl). Por isso, 5000 iterações no máximo ou
# 2000 seguidas sem melhora, o que deixa espaço para várias reconstruções da colônia (E = 100).
MAX_ITER, MAX_SEM_MELHORA = 5000, 2000
TTT_EXECUCOES, TTT_TEMPO = 100, 300


def roda(*args):
    print(">>", " ".join(map(str, args)), flush=True)
    subprocess.run([PY, str(PASTA / args[0]), *map(str, args[1:])], check=True, cwd=ex.RAIZ)


def escolhe_combinacao():
    rs = ex.le("calibracao.jsonl")
    por = defaultdict(list)
    for r in rs:
        por[(r["abelhas"], r["np"], r["rho"])].append(r)
    ranking = []
    for comb, lst in por.items():
        dif = [r["t_melhor"] for r in lst if r["instancia"] != "A-n32-k5"]
        ranking.append((round(st.mean(r["gap"] for r in lst), 6), st.mean(dif), comb, len(lst)))
    ranking.sort()
    for g, t, comb, n in ranking[:5]:
        print(f"  B={comb[0]} NP={comb[1]} rho={comb[2]}: gap {g:.3f}%, t {t:.1f} s ({n} execuções)", flush=True)
    return ranking[0][2]


def escolhe_instancia_media():
    rs = ex.le("final.jsonl")
    por = defaultdict(list)
    for r in rs:
        por[r["instancia"]].append(r)
    cand = []
    for nome, lst in por.items():
        n = lst[0]["n"]
        if 50 <= n <= 70 and all(r["custo"] == r["otimo"] for r in lst):
            cand.append((st.mean(r["iter_melhor"] for r in lst), nome))
    cand.sort(reverse=True)
    print("  candidatas:", [(nome, round(it, 1)) for it, nome in cand[:6]], flush=True)
    return cand[0][1] if cand else "B-n57-k9"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    escolha_arq = ex.RESULTADOS / "escolha.json"
    escolha = json.loads(escolha_arq.read_text(encoding="utf-8")) if escolha_arq.exists() else {}

    roda("calibracao.py")
    if "abelhas" not in escolha:
        b, np_, rho = escolhe_combinacao()
        escolha.update(abelhas=b, np=np_, rho=rho, max_iter=MAX_ITER, max_sem_melhora=MAX_SEM_MELHORA)
        escolha_arq.write_text(json.dumps(escolha, ensure_ascii=False, indent=1), encoding="utf-8")
    print("combinação escolhida:", escolha, flush=True)

    par = [f"{k}={escolha[k]}" for k in ("abelhas", "np", "rho", "max_iter", "max_sem_melhora")]
    roda("final.py", *par)

    if "instancia_media" not in escolha:
        escolha["instancia_media"] = escolhe_instancia_media()
        escolha_arq.write_text(json.dumps(escolha, ensure_ascii=False, indent=1), encoding="utf-8")
    nome = escolha["instancia_media"]
    print("instância média:", nome, flush=True)

    p3 = [f"{k}={escolha[k]}" for k in ("abelhas", "np", "rho")]
    roda("ttt.py", nome, *p3, f"execucoes={TTT_EXECUCOES}", f"tempo={TTT_TEMPO}")
    # comparação: colônia maior, com passos de retorno (recrutamento) dentro de cada iteração, mesmo rho
    roda("ttt.py", nome, "abelhas=10", "np=3", f"rho={escolha['rho']}", f"execucoes={TTT_EXECUCOES}",
         f"tempo={TTT_TEMPO}", "sufixo=B10_NP3")
    roda("ilustra.py", "A-n33-k5")
    roda("analisa.py", nome)
    roda("verifica_solucoes.py")
    print("PIPELINE CONCLUÍDO", flush=True)
