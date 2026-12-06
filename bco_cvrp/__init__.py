"""BCO (Bee Colony Optimization) para o Problema de Roteamento de Veículos Capacitados (CVRP)."""
from .bco import BCO
from .busca_local import NOMES as VIZINHANCAS
from .instancia import Instancia
from .solucao import Solucao

PADRAO = dict(abelhas=10, np=3, rho=0.2, ncc=5, L=10, beta=2.0, recrutamento=True,
              referencia="iteracao", remove_rota=True, estagnacao=100)


def roda(caminho_vrp, semente=1, max_iter=10 ** 9, max_sem_melhora=10 ** 9, tempo=None, alvo=None,
         ilustrar_na_iteracao=None, **parametros):
    """Executa o BCO numa instância e devolve um dicionário com o resultado e as estatísticas.
    alvo pode ser um custo ou "otimo" (o custo ótimo publicado)."""
    ins = Instancia.ler(caminho_vrp)
    p = {**PADRAO, **parametros}
    bco = BCO(ins, semente=semente, **p)
    bco.ilustrar_na_iteracao = ilustrar_na_iteracao
    if alvo == "otimo":
        alvo = ins.otimo
    s = bco.executa(max_iter=max_iter, max_sem_melhora=max_sem_melhora, tempo=tempo, alvo=alvo)
    erro = s.verifica(ins)
    gap = 100.0 * (s.custo - ins.otimo) / ins.otimo if ins.otimo > 0 else float("nan")
    return {
        "instancia": ins.nome, "n": ins.n - 1, "K": ins.K, "semente": semente, **p,
        "max_iter": max_iter, "max_sem_melhora": max_sem_melhora, "tempo": tempo, "alvo": alvo,
        "custo": s.custo, "otimo": ins.otimo, "gap": gap, "rotas": len(s.rotas),
        "viavel": "ok" if erro is None else erro,
        "t_melhor": bco.t_melhor, "t_total": bco.t_total, "t_alvo": bco.t_alvo,
        "iteracoes": bco.iter, "iter_melhor": bco.iter_melhor, "custo_inicial": bco.custo_inicial,
        "buscas_locais": bco.buscas_locais, "recrutamentos": bco.recrutamentos, "colonias": bco.colonias,
        "reparos_tentados": bco.reparos[0], "reparos_ok": bco.reparos[1],
        "melhorias_vizinhancas": list(bco.bl.melhorias),
        "historico": bco.historico, "historico_iter": bco.historico_iter, "reinicios": bco.reinicios,
        "registro": bco.melhorias_registro,
        "solucao": [r[1:-1] for r in s.rotas], "ilustracao": bco.ilustracao,
    }
