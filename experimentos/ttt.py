"""TTT-plot (Aiex, Resende e Ribeiro, 2007): tempo até atingir o alvo (o ótimo conhecido) em
muitas execuções independentes da mesma instância, cada uma com uma semente diferente.
Cada execução para ao atingir o alvo ou ao fim do tempo limite.

Uso: python experimentos/ttt.py B-n56-k7 abelhas=10 np=3 rho=0.2 [execucoes=100] [tempo=300]
     [recrutamento=0 sufixo=sem_recrutamento]
"""
import sys

import executor as ex

TEXTO = ("referencia", "sufixo")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    nome = sys.argv[1]
    p = {"execucoes": 100, "tempo": 300}
    for a in sys.argv[2:]:
        k, v = a.split("=")
        p[k] = v if k in TEXTO else (float(v) if "." in v else int(v))
    n = p.pop("execucoes")
    sufixo = p.pop("sufixo", "")
    if "recrutamento" in p:
        p["recrutamento"] = bool(p["recrutamento"])
    arquivo = f"ttt_{nome}{'_' + sufixo if sufixo else ''}.jsonl"
    tarefas = [(f"{nome}|{s}", ex.vrp(nome), dict(semente=1000 + s, alvo="otimo", **p)) for s in range(1, n + 1)]
    ex.executa(tarefas, arquivo, campos_fora=("historico", "historico_iter", "ilustracao", "solucao"))
    rs = ex.le(arquivo)
    ts = sorted(r["t_alvo"] for r in rs if r["t_alvo"] is not None)
    print(f"{arquivo}: {len(ts)}/{len(rs)} execuções atingiram o ótimo; mediana {ts[len(ts)//2]:.2f} s"
          if ts else f"{arquivo}: nenhuma execução atingiu o ótimo")
