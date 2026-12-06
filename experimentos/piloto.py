"""Execução piloto: todas as instâncias, uma semente, parâmetros padrão (para checar tempo e qualidade)."""
import sys
from collections import defaultdict

import executor as ex

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    arquivo = sys.argv[1] if len(sys.argv) > 1 else "piloto.jsonl"
    extra = {}
    for a in sys.argv[2:]:
        k, v = a.split("=")
        extra[k] = v if k == "referencia" else (float(v) if "." in v else int(v))
    kw = dict(semente=1, max_iter=200, max_sem_melhora=100, **extra)
    tarefas = [(nome, ex.vrp(nome), kw) for nome in ex.todas_instancias()]
    ex.executa(tarefas, arquivo, campos_fora=("historico", "registro", "ilustracao"))
    rs = ex.le(arquivo)
    por = defaultdict(list)
    for r in rs:
        por[r["instancia"][0]].append(r)
    for conj, lst in sorted(por.items()):
        gaps = [r["gap"] for r in lst]
        print(f"{conj}: {len(lst)} inst., gap médio {sum(gaps)/len(gaps):.3f}%, ótimo em "
              f"{sum(1 for g in gaps if g <= 1e-9)}, tempo médio {sum(r['t_total'] for r in lst)/len(lst):.1f} s")
    for r in sorted(rs, key=lambda r: -r["gap"])[:12]:
        print(f"  {r['instancia']:11} {r['custo']} / {r['otimo']} gap {r['gap']:.2f}% rotas {r['rotas']}/{r['K']} "
              f"t {r['t_total']:.1f}s it {r['iteracoes']} reparos {r['reparos_ok']}/{r['reparos_tentados']} {r['viavel']}")
