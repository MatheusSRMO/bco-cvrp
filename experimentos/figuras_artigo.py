"""Figuras didáticas do artigo e dos slides que não dependem dos experimentos:

- representação de uma solução (A-n33-k5, a instância de exemplo do material da disciplina):
  as rotas no plano e a estrutura de dados correspondente;
- exemplo numérico do retorno à colmeia (normalização, lealdade e recrutamento).
"""
import json
import math
import sys

import executor as ex
import analisa as an

sys.path.insert(0, str(ex.RAIZ))
import bco_cvrp  # noqa: E402
from bco_cvrp import Instancia  # noqa: E402

plt = an.plt


def representacao(nome="A-n33-k5"):
    r = bco_cvrp.roda(ex.vrp(nome), semente=1, max_iter=100, max_sem_melhora=100)
    assert r["viavel"] == "ok"
    ins = Instancia.ler(ex.vrp(nome))
    rotas = sorted(r["solucao"], key=lambda rota: -len(rota))
    fig = plt.figure(figsize=(10.4, 4.3))
    ax = fig.add_axes([0.0, 0.0, 0.44, 1.0])
    an.desenha(nome, rotas, "", None, ax=ax, rotulos=True)
    ax.set_title("")
    tx = fig.add_axes([0.47, 0.0, 0.53, 1.0])
    tx.axis("off")
    linhas = []
    custos = []
    for k, rota in enumerate(rotas):
        ext = [0, *rota, 0]
        c = sum(ins.d[a][b] for a, b in zip(ext, ext[1:]))
        custos.append(c)
        carga = sum(ins.q[v] for v in rota)
        linhas.append((k, ext, carga, c))
    y = 0.95
    tx.text(0.0, y, f"{nome}: n = {ins.n - 1} clientes, K = {ins.K} veículos, Q = {ins.Q}", fontsize=10.5,
            color=an.ESCURO, weight="bold", transform=tx.transAxes)
    y -= 0.11
    tx.text(0.0, y, "rota (lista)", fontsize=9.5, color=an.CINZA, transform=tx.transAxes)
    tx.text(0.80, y, "carga", fontsize=9.5, color=an.CINZA, transform=tx.transAxes, ha="right")
    tx.text(0.97, y, "custo", fontsize=9.5, color=an.CINZA, transform=tx.transAxes, ha="right")
    for k, ext, carga, c in linhas:
        y -= 0.095
        cor = an.CORES_ROTAS[k % len(an.CORES_ROTAS)]
        texto = "[" + ", ".join(map(str, ext)) + "]"
        tx.text(0.0, y, texto, fontsize=9, family="Consolas", color=cor, transform=tx.transAxes)
        tx.text(0.80, y, str(carga), fontsize=9.5, family="Consolas", color=an.ESCURO, transform=tx.transAxes, ha="right")
        tx.text(0.97, y, str(c), fontsize=9.5, family="Consolas", color=an.ESCURO, transform=tx.transAxes, ha="right")
    y -= 0.11
    tx.plot([0.0, 0.97], [y + 0.07, y + 0.07], color=an.CINZA, lw=0.6, transform=tx.transAxes)
    tx.text(0.0, y, f"f(S) = {' + '.join(map(str, custos))} = {sum(custos)}", fontsize=10, family="Consolas",
            color=an.ESCURO, transform=tx.transAxes)
    y -= 0.1
    tx.text(0.0, y, f"cargas ≤ Q = {ins.Q};  {len(rotas)} rotas ≤ K = {ins.K};  cada cliente aparece uma vez",
            fontsize=9.5, color=an.ESCURO, transform=tx.transAxes)
    an.FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(an.FIG / f"representacao_{nome}.png")
    plt.close(fig)
    print(f"{nome}: custo {r['custo']} (ótimo {r['otimo']}), rotas {rotas}")
    return r


def exemplo_retorno():
    """Exemplo do retorno à colmeia com 5 abelhas no passo u = 2."""
    custos = [1020, 1035, 1060, 1090, 1120]
    u = 2
    mn, mx = min(custos), max(custos)
    O = [(mx - c) / (mx - mn) for c in custos]
    p = [math.exp(-(1 - o) / u) for o in O]
    ex_ = dict(u=u, custos=custos, O=O, p=p)
    # suponha que as abelhas 1, 2 e 4 fiquem leais (sorteio) e as 3 e 5 virem seguidoras
    leais = [0, 1, 3]
    soma = sum(O[k] for k in leais)
    ex_["leais"] = [k + 1 for k in leais]
    ex_["prob_recrutadora"] = {k + 1: O[k] / soma for k in leais}
    (ex.RESULTADOS / "exemplo_retorno.json").write_text(json.dumps(ex_, ensure_ascii=False, indent=1), encoding="utf-8")
    for b, (c, o, pp) in enumerate(zip(custos, O, p), 1):
        print(f"abelha {b}: C = {c}, O = {o:.3f}, p = {pp:.3f}")
    print("recrutadoras:", {k: round(v, 3) for k, v in ex_["prob_recrutadora"].items()})


def convergencia_e_ttt(nome):
    """Figura do artigo com dois painéis: (a) convergência da melhor das 5 execuções do experimento
    final e (b) TTT-plot da configuração calibrada e da comparação com B = 10 e NP = 3."""
    lst = [r for r in ex.le("final.jsonl") if r["instancia"] == nome]
    a = an._ttt_dados(f"ttt_{nome}.jsonl")
    b = an._ttt_dados(f"ttt_{nome}_B10_NP3.jsonl")
    if not lst or not a:
        print("faltam dados para", nome)
        return
    m = min(lst, key=lambda r: (r["custo"], r["t_melhor"]))
    with plt.rc_context({"font.size": 8}):
        fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.6, 2.9), gridspec_kw={"wspace": 0.28})
        h, hi = m["historico"], m["historico_iter"]
        ax.plot(range(1, len(hi) + 1), hi, color=an.AMBAR, lw=0.5, alpha=0.9, label="melhor solução da iteração")
        ax.step(range(1, len(h) + 1), h, where="post", color=an.AZUL, lw=1.5, label="melhor solução até a iteração")
        ax.axhline(m["otimo"], color=an.VERMELHO, ls="--", lw=1.0, label=f"ótimo ({m['otimo']})")
        for k, it in enumerate(m["reinicios"]):
            ax.axvline(it + 0.5, color=an.CINZA, ls=":", lw=0.7, label="nova colônia" if k == 0 else None)
        topo = max(h[0], sorted(hi)[int(0.97 * (len(hi) - 1))])
        folga = topo - m["otimo"] + 1
        ax.set_xlim(0, len(h) + 1)
        ax.set_ylim(m["otimo"] - 0.05 * folga - 1, topo + 0.1 * folga)
        ax.set_xlabel("iteração")
        ax.set_ylabel("custo")
        ax.set_title(f"(a) convergência, semente {m['semente']}", fontsize=8.5, color=an.ESCURO)
        ax.legend(frameon=False, fontsize=6.5, loc="upper right")
        fim = max(a["maximo"], b["maximo"] if b else 0) * 1.05
        tt = [i * fim / 400 for i in range(401)]
        pa = a["rs"][0]
        bx.plot(tt, [max(0.0, 1 - math.exp(-(t - a["mu"]) / a["lam"])) for t in tt], color=an.AZUL, lw=0.9,
                alpha=0.7, label="exponencial ajustada")
        bx.scatter(a["ts"], a["ps"], color=an.AZUL, s=7, zorder=3,
                   label=f"B = {pa['abelhas']}, NP = {pa['np']} ({a['atingiram']}/{a['n']} no alvo)")
        if b:
            pb = b["rs"][0]
            bx.scatter(b["ts"], b["ps"], color=an.AMBAR, s=8, marker="^", zorder=3,
                       label=f"B = {pb['abelhas']}, NP = {pb['np']} ({b['atingiram']}/{b['n']} no alvo)")
        bx.set_xlim(0, fim)
        bx.set_ylim(0, 1.02)
        bx.set_xlabel("tempo até atingir o ótimo (s)")
        bx.set_ylabel("probabilidade acumulada")
        bx.set_title(f"(b) TTT-plot, alvo = {a['otimo']}", fontsize=8.5, color=an.ESCURO)
        bx.legend(frameon=False, fontsize=6.5, loc="lower right")
        fig.savefig(an.FIG / f"artigo_conv_ttt_{nome}.png")
        plt.close(fig)
    print("figura:", an.FIG / f"artigo_conv_ttt_{nome}.png")


def problema_slide(nome="A-n33-k5"):
    """Slide do problema: a instância (depósito e clientes, com a demanda no tamanho do ponto) e uma
    solução ótima encontrada pelo BCO."""
    r = bco_cvrp.roda(ex.vrp(nome), semente=1, max_iter=100, max_sem_melhora=100)
    ins = Instancia.ler(ex.vrp(nome))
    rotas = sorted(r["solucao"], key=lambda rota: -len(rota))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.6))
    cli = range(1, ins.n)
    ax.scatter([ins.x[v] for v in cli], [ins.y[v] for v in cli], s=[6 + 2.2 * ins.q[v] for v in cli],
               color=an.AZUL, alpha=0.75, zorder=3)
    ax.scatter([ins.x[0]], [ins.y[0]], marker="s", s=90, color=an.AMBAR, edgecolor=an.ESCURO, zorder=5)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for lado in ("left", "bottom"):
        ax.spines[lado].set_visible(False)
    ax.set_title(f"{ins.n - 1} clientes (tamanho = demanda), depósito ■", fontsize=11, color=an.ESCURO)
    an.desenha(nome, rotas, f"{len(rotas)} rotas, cargas ≤ {ins.Q}, custo {r['custo']}", None, ax=bx)
    bx.title.set_fontsize(11)
    fig.savefig(an.FIG / f"slide_problema_{nome}.png")
    plt.close(fig)


def efeitos_calibracao():
    """Efeito de cada parâmetro (tempo médio até o ótimo em A-n80-k10 e B-n78-k10) e a interação B x NP."""
    import statistics as st
    rs = [r for r in ex.le("calibracao.jsonl") if r["instancia"] in ("A-n80-k10", "B-n78-k10")]
    fig, eixos = plt.subplots(1, 4, figsize=(12.5, 3.3), gridspec_kw={"width_ratios": [1, 1, 1, 1.35],
                                                                       "wspace": 0.35})
    for ax, (chave, rot) in zip(eixos, (("abelhas", "B"), ("np", "NP"), ("rho", "ρ"))):
        niv = sorted({r[chave] for r in rs})
        med = [st.mean(r["t_melhor"] for r in rs if r[chave] == v) for v in niv]
        rotulos = [an.fmt(v, 1) if chave == "rho" else str(v) for v in niv]
        cores = [an.AMBAR if m == min(med) else an.AZUL for m in med]
        ax.bar(rotulos, med, color=cores, width=0.6)
        for k, m in enumerate(med):
            ax.text(k, m + 0.4, an.fmt(m, 1), ha="center", fontsize=9.5, color=an.ESCURO)
        ax.set_title(rot, fontsize=12, color=an.ESCURO)
        ax.set_ylim(0, max(med) * 1.22)
        ax.set_ylabel("tempo médio (s)" if chave == "abelhas" else "")
    ax = eixos[3]
    for n_, cor, marca in ((1, an.AMBAR, "o"), (3, an.AZUL, "s"), (5, an.VERDE, "^")):
        ys = [st.mean(r["t_melhor"] for r in rs if r["np"] == n_ and r["abelhas"] == b) for b in (5, 10, 20)]
        ax.plot(["5", "10", "20"], ys, color=cor, marker=marca, lw=1.8, label=f"NP = {n_}")
    ax.set_title("interação B × NP", fontsize=12, color=an.ESCURO)
    ax.set_xlabel("B")
    ax.legend(frameon=False, fontsize=9)
    fig.savefig(an.FIG / "calibracao_efeitos.png")
    plt.close(fig)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        convergencia_e_ttt(sys.argv[1])
    else:
        representacao()
        exemplo_retorno()
        problema_slide()
        efeitos_calibracao()
