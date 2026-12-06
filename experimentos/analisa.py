"""Tabelas e gráficos dos experimentos (calibração, execução final, convergência e TTT-plot).

Uso: python experimentos/analisa.py [instancia_convergencia]
Saídas em resultados/tabelas e resultados/figuras.
"""
import csv
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import executor as ex  # noqa: E402

sys.path.insert(0, str(ex.RAIZ))
from bco_cvrp import VIZINHANCAS, Instancia  # noqa: E402

TAB = ex.RESULTADOS / "tabelas"
FIG = ex.RESULTADOS / "figuras"
ESCURO, AMBAR, AZUL, CINZA, VERDE, VERMELHO = "#1f1b16", "#b7862a", "#2f5d8a", "#8a8378", "#4f7a4a", "#a8452f"
CORES_ROTAS = ["#2f5d8a", "#b7862a", "#4f7a4a", "#a8452f", "#6b4f8a", "#2a8a84", "#8a6b2a", "#8a2a5d",
               "#4a6b8a", "#7a8a2a", "#5d2a8a", "#2a5d3f", "#8a4a2a", "#3f3f8a"]

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": CINZA, "axes.labelcolor": ESCURO,
    "xtick.color": ESCURO, "ytick.color": ESCURO, "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def fmt(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def grava_csv(nome, cab, linhas):
    TAB.mkdir(parents=True, exist_ok=True)
    with open(TAB / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cab)
        w.writerows(linhas)


# ---------------------------------------------------------------------------- calibração

def calibracao():
    rs = ex.le("calibracao.jsonl")
    if not rs:
        return None
    por_comb = defaultdict(list)
    for r in rs:
        por_comb[(r["abelhas"], r["np"], r["rho"])].append(r)
    # tabela do enunciado: uma execução (semente 1) por combinação e instância
    instancias = sorted({r["instancia"] for r in rs}, key=lambda s: int(s.split("-n")[1].split("-")[0]))
    s1 = {(r["instancia"], r["abelhas"], r["np"], r["rho"]): r for r in rs if r["semente"] == 1}
    linhas = []
    for nome in instancias:
        for (b, np_, rho) in sorted(por_comb):
            r = s1.get((nome, b, np_, rho))
            if r:
                linhas.append([nome, b, np_, fmt(rho, 1), r["custo"], fmt(r["t_melhor"])])
    grava_csv("calibracao_execucoes.csv", ["Instância", "B", "NP", "rho", "fMH", "t_melhor(s)"], linhas)
    # forma compacta (27 linhas, uma coluna por instância) para o artigo
    comp = []
    for (b, np_, rho) in sorted(por_comb):
        linha = [b, np_, fmt(rho, 1)]
        for nome in instancias:
            r = s1.get((nome, b, np_, rho))
            linha += [r["custo"], fmt(r["t_melhor"], 1)] if r else ["-", "-"]
        comp.append(linha)
    cab = ["B", "NP", "rho"] + [c for nome in instancias for c in (f"fMH {nome}", f"t {nome}")]
    grava_csv("calibracao_compacta.csv", cab, comp)
    # resumo de todas as sementes: gap médio, execuções no ótimo e tempo até a melhor solução
    resumo = []
    for comb, lst in por_comb.items():
        gaps = [r["gap"] for r in lst]
        tempos = [r["t_melhor"] for r in lst]
        dificeis = [r["t_melhor"] for r in lst if r["instancia"] != "A-n32-k5"]
        resumo.append(dict(B=comb[0], NP=comb[1], rho=comb[2], execucoes=len(lst), gap=st.mean(gaps),
                           otimos=sum(1 for g in gaps if g <= 1e-9), t=st.mean(tempos),
                           t_dif=st.mean(dificeis) if dificeis else float("nan"),
                           t_mediana=st.median(dificeis) if dificeis else float("nan")))
    resumo.sort(key=lambda x: (round(x["gap"], 6), x["t_dif"]))
    grava_csv("calibracao_resumo.csv", ["B", "NP", "rho", "execuções", "gap médio (%)", "no ótimo", "t médio (s)",
                                        "t médio A-n80/B-n78 (s)", "t mediano A-n80/B-n78 (s)"],
              [[x["B"], x["NP"], fmt(x["rho"], 1), x["execucoes"], fmt(x["gap"], 3), x["otimos"], fmt(x["t"]),
                fmt(x["t_dif"]), fmt(x["t_mediana"])] for x in resumo])
    # mapa de calor: tempo médio até a melhor solução nas duas instâncias maiores
    fig, eixos = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    vals = [x["t_dif"] for x in resumo]
    vmin, vmax = min(vals), max(vals)
    for ax, rho in zip(eixos, (0.1, 0.2, 0.3)):
        m = [[next(x["t_dif"] for x in resumo if x["B"] == b and x["NP"] == np_ and x["rho"] == rho)
              for b in (5, 10, 20)] for np_ in (1, 3, 5)]
        im = ax.imshow(m, cmap="YlOrBr", vmin=vmin, vmax=vmax, origin="lower")
        for i, np_ in enumerate((1, 3, 5)):
            for j, b in enumerate((5, 10, 20)):
                x = next(x for x in resumo if x["B"] == b and x["NP"] == np_ and x["rho"] == rho)
                cor = "white" if m[i][j] > (vmin + vmax) / 2 else ESCURO
                txt = fmt(m[i][j], 1) + (f"\n{x['otimos']}/{x['execucoes']}" if x["otimos"] < x["execucoes"] else "")
                ax.text(j, i, txt, ha="center", va="center", fontsize=9, color=cor)
        ax.set_xticks(range(3), ["5", "10", "20"])
        ax.set_yticks(range(3), ["1", "3", "5"])
        ax.set_xlabel("B (abelhas)")
        ax.set_title(f"ρ = {fmt(rho, 1)}", fontsize=10, color=ESCURO)
    eixos[0].set_ylabel("NP (passos por iteração)")
    fig.colorbar(im, ax=eixos, shrink=0.85, label="tempo médio até a melhor (s)")
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "calibracao_mapa.png")
    plt.close(fig)
    return resumo


# ---------------------------------------------------------------------------- execução final

def final(arquivo="final.jsonl"):
    rs = ex.le(arquivo)
    if not rs:
        return None
    por = defaultdict(list)
    for r in rs:
        por[r["instancia"]].append(r)
    ordem = sorted(por, key=lambda s: (s[0], int(s.split("-n")[1].split("-")[0]), s))
    linhas, dados = [], []
    for nome in ordem:
        lst = sorted(por[nome], key=lambda r: (r["custo"], r["t_melhor"]))
        melhor = lst[0]
        otimo = melhor["otimo"]
        custos = [r["custo"] for r in lst]
        tempos = [r["t_total"] for r in lst]
        media = st.mean(custos)
        g_min = 100 * (min(custos) - otimo) / otimo
        g_med = 100 * (media - otimo) / otimo
        dados.append(dict(nome=nome, n=melhor["n"], otimo=otimo, min=min(custos), media=media,
                          t_min=melhor["t_total"], t_media=st.mean(tempos), t_melhor_min=melhor["t_melhor"],
                          g_min=g_min, g_med=g_med, no_otimo=sum(1 for c in custos if c == otimo),
                          viaveis=sum(1 for r in lst if r["viavel"] == "ok"), execucoes=len(lst),
                          iters=st.mean(r["iteracoes"] for r in lst)))
        linhas.append([nome, otimo, min(custos), fmt(media, 1), fmt(melhor["t_total"]), fmt(st.mean(tempos)),
                       fmt(g_min), fmt(g_med)])
    grava_csv("final_por_instancia.csv", ["Instância", "fSol_Ótima", "fMH Min5", "fMH Média5", "Tempo Min5 (s)",
                                         "Tempo Média5 (s)", "gapMin (%)", "gapMédia (%)"], linhas)
    # resumo por conjunto
    res = []
    for conj in ("A", "B", "F", "Total"):
        ds = [x for x in dados if conj == "Total" or x["nome"][0] == conj]
        res.append([conj, len(ds), fmt(st.mean(x["g_min"] for x in ds), 3), fmt(st.mean(x["g_med"] for x in ds), 3),
                    sum(1 for x in ds if x["g_min"] <= 1e-9), sum(x["no_otimo"] for x in ds),
                    sum(x["execucoes"] for x in ds), fmt(st.mean(x["t_media"] for x in ds), 1)])
    grava_csv("final_resumo.csv", ["Conjunto", "Instâncias", "gapMin médio (%)", "gapMédia médio (%)",
                                   "Instâncias com ótimo (Min5)", "Execuções no ótimo", "Execuções",
                                   "Tempo médio (s)"], res)
    # gráfico do gap por instância (mínimo e médio das 5 execuções)
    fig, ax = plt.subplots(figsize=(11, 3.6))
    xs = range(len(dados))
    ax.bar(xs, [x["g_med"] for x in dados], color=AMBAR, width=0.7, label="gapMédia (5 execuções)")
    ax.scatter(xs, [x["g_min"] for x in dados], color=AZUL, s=14, zorder=3, label="gapMin (melhor das 5)")
    ax.set_xticks(list(xs), [x["nome"] for x in dados], rotation=90, fontsize=7.5)
    ax.set_ylabel("gap em relação ao ótimo (%)")
    ax.legend(frameon=False, loc="upper left")
    ax.set_xlim(-0.8, len(dados) - 0.2)
    fig.savefig(FIG / "final_gap_por_instancia.png")
    plt.close(fig)
    # tempo médio por tamanho
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for conj, cor in (("A", AZUL), ("B", AMBAR), ("F", VERDE)):
        ds = [x for x in dados if x["nome"][0] == conj]
        ax.scatter([x["n"] for x in ds], [x["t_media"] for x in ds], color=cor, s=18, label=f"conjunto {conj}")
    ax.set_xlabel("clientes")
    ax.set_ylabel("tempo médio por execução (s)")
    ax.set_yscale("log")
    ax.legend(frameon=False)
    fig.savefig(FIG / "final_tempo_por_tamanho.png")
    plt.close(fig)
    # melhorias por vizinhança (soma de todas as execuções)
    tot = [0] * len(VIZINHANCAS)
    for r in rs:
        for k, m in enumerate(r["melhorias_vizinhancas"]):
            tot[k] += m
    fig, ax = plt.subplots(figsize=(5.2, 2.8))
    soma = sum(tot)
    ax.barh(range(len(tot)), [100 * t / soma for t in tot], color=AZUL)
    ax.set_yticks(range(len(tot)), VIZINHANCAS)
    ax.invert_yaxis()
    ax.set_xlabel("movimentos de melhora aplicados (%)")
    for k, t in enumerate(tot):
        ax.text(100 * t / soma + 0.3, k, fmt(100 * t / soma, 1) + "%", va="center", fontsize=8.5)
    fig.savefig(FIG / "final_vizinhancas.png")
    plt.close(fig)
    grava_csv("final_vizinhancas.csv", ["Vizinhança", "Melhorias", "%"],
              [[n, t, fmt(100 * t / soma, 1)] for n, t in zip(VIZINHANCAS, tot)])
    return dados, rs


# ---------------------------------------------------------------------------- convergência

def convergencia(rs, nome, tamanho=(6.4, 3.7)):
    lst = [r for r in rs if r["instancia"] == nome]
    if not lst:
        return None
    melhor = min(lst, key=lambda r: (r["custo"], r["t_melhor"]))
    h = melhor["historico"]
    hi = melhor.get("historico_iter") or []
    xs = range(1, len(h) + 1)
    fig, ax = plt.subplots(figsize=tamanho)
    if hi:
        ax.plot(range(1, len(hi) + 1), hi, color=AMBAR, lw=0.8, alpha=0.9, label="melhor solução da iteração")
    ax.step(xs, h, where="post", color=AZUL, lw=1.8, label="melhor solução até a iteração")
    ax.axhline(melhor["otimo"], color=VERMELHO, ls="--", lw=1.2, label=f"ótimo conhecido ({melhor['otimo']})")
    for k, it in enumerate(melhor.get("reinicios") or []):
        ax.axvline(it + 0.5, color=CINZA, ls=":", lw=1.0, label="nova colônia (reconstrução)" if k == 0 else None)
    ax.set_xlim(0, len(h) + 1)
    topo = max(h[0], sorted(hi)[int(0.97 * (len(hi) - 1))]) if hi else h[0]
    folga = topo - melhor["otimo"] + 1
    ax.set_ylim(melhor["otimo"] - 0.05 * folga - 1, topo + 0.08 * folga)
    ax.set_xlabel("iteração")
    ax.set_ylabel("custo (distância total)")
    ax.set_title(f"{nome}: melhor das 5 execuções (semente {melhor['semente']})", fontsize=10, color=ESCURO)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.savefig(FIG / f"convergencia_{nome}.png")
    plt.close(fig)
    return melhor


# ---------------------------------------------------------------------------- TTT-plot

def _ttt_dados(arquivo):
    rs = ex.le(arquivo)
    if not rs:
        return None
    ts = sorted(r["t_alvo"] for r in rs if r["t_alvo"] is not None)
    if not ts:
        return None
    n = len(rs)
    ps = [(i - 0.5) / n for i in range(1, len(ts) + 1)]       # P_i = (i - 1/2)/n, como em Aiex et al. (2007)

    def quantil(p):
        k = p * len(ts) - 0.5
        i = min(max(int(math.floor(k)), 0), len(ts) - 2)
        return ts[i] + (k - i) * (ts[i + 1] - ts[i])
    # exponencial deslocada ajustada pelos quartis, como em Aiex, Resende e Ribeiro (2007)
    z1, z3 = quantil(0.25), quantil(0.75)
    lam = (z3 - z1) / (math.log(4) - math.log(4 / 3))
    mu = z1 - lam * math.log(4 / 3)
    return dict(rs=rs, ts=ts, ps=ps, n=n, atingiram=len(ts), mediana=st.median(ts), media=st.mean(ts),
                minimo=ts[0], maximo=ts[-1], mu=mu, lam=lam, tempo_limite=rs[0]["tempo"],
                p90=quantil(0.9) if len(ts) > 2 else float("nan"), otimo=rs[0]["otimo"])


def ttt(nome, tamanho=(6.2, 3.8)):
    a = _ttt_dados(f"ttt_{nome}.jsonl")
    if not a:
        return None
    b = _ttt_dados(f"ttt_{nome}_B10_NP3.jsonl")
    pa = a["rs"][0]
    fig, ax = plt.subplots(figsize=tamanho)
    fim = max(a["maximo"], b["maximo"] if b else 0) * 1.05
    tt = [i * fim / 400 for i in range(401)]
    ax.plot(tt, [max(0.0, 1 - math.exp(-(t - a["mu"]) / a["lam"])) for t in tt], color=AZUL, lw=1.1, alpha=0.7,
            label=f"exponencial ajustada (μ = {fmt(a['mu'])} s, λ = {fmt(a['lam'])} s)")
    ax.scatter(a["ts"], a["ps"], color=AZUL, s=13, zorder=3,
               label=f"B = {pa['abelhas']}, NP = {pa['np']} (calibrado): {a['atingiram']}/{a['n']} no alvo")
    if b:
        pb = b["rs"][0]
        ax.scatter(b["ts"], b["ps"], color=AMBAR, s=13, marker="^", zorder=3,
                   label=f"B = {pb['abelhas']}, NP = {pb['np']}: {b['atingiram']}/{b['n']} no alvo")
    ax.set_xlabel("tempo até atingir o ótimo (s)")
    ax.set_ylabel("probabilidade acumulada")
    ax.set_ylim(0, 1.02)
    ax.set_xlim(0, fim)
    ax.set_title(f"TTT-plot, {nome} (alvo = ótimo, {a['otimo']})", fontsize=10, color=ESCURO)
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    fig.savefig(FIG / f"ttt_{nome}.png")
    plt.close(fig)
    res = {k: v for k, v in a.items() if k not in ("rs", "ts", "ps")}
    res.update(abelhas=pa["abelhas"], np=pa["np"], rho=pa["rho"])
    if b:
        res["comparacao"] = {k: v for k, v in b.items() if k not in ("rs", "ts", "ps")}
        res["comparacao"].update(abelhas=pb["abelhas"], np=pb["np"], rho=pb["rho"])
    c = _ttt_dados(f"ttt_{nome}_sem_recrutamento.jsonl")
    if c:
        res["sem_recrutamento"] = {k: v for k, v in c.items() if k not in ("rs", "ts", "ps")}
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / f"ttt_{nome}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


# ---------------------------------------------------------------------------- variantes (projeto do algoritmo)

NOMES_VARIANTES = {
    "global": ("melhor global", "não"),
    "diferente": ("melhor da iteração diferente da referência", "não"),
    "global+E100": ("melhor global", "sim"),
    "diferente+E100": ("melhor da iteração diferente da referência", "sim"),
    "iteracao+E100": ("melhor da iteração", "sim"),
}


def variantes():
    rs = ex.le("variantes.jsonl")
    if not rs:
        return None
    por = defaultdict(list)
    for r in rs:
        por[r["rotulo"].split("|")[1]].append(r)
    linhas, res = [], []
    for var, (ref, rec) in NOMES_VARIANTES.items():
        lst = por.get(var, [])
        if not lst:
            continue
        x = dict(variante=var, referencia=ref, reconstrucao=rec, execucoes=len(lst),
                 gap=st.mean(r["gap"] for r in lst), otimos=sum(1 for r in lst if r["gap"] <= 1e-9),
                 t=st.mean(r["t_total"] for r in lst), instancias=len({r["instancia"] for r in lst}))
        res.append(x)
        linhas.append([ref, rec, fmt(x["gap"], 3), f"{x['otimos']}/{x['execucoes']}", fmt(x["t"], 1)])
    grava_csv("variantes_resumo.csv", ["Referência da iteração seguinte", "Reconstrução (E = 100)",
                                       "gap médio (%)", "execuções no ótimo", "tempo médio (s)"], linhas)
    (TAB / "variantes_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


# ---------------------------------------------------------------------------- desenho de soluções

def desenha(nome, rotas, titulo, arquivo, destaque=(), ax=None, rotulos=False, cores=None):
    ins = Instancia.ler(ex.vrp(nome))
    proprio = ax is None
    if proprio:
        fig, ax = plt.subplots(figsize=(5, 5))
    for k, rota in enumerate(rotas):
        pts = [0, *rota, 0]
        cor = CORES_ROTAS[(cores[k] if cores else k) % len(CORES_ROTAS)]
        ax.plot([ins.x[v] for v in pts], [ins.y[v] for v in pts], color=cor, lw=1.3)
    cli = [v for r in rotas for v in r]
    ax.scatter([ins.x[v] for v in cli], [ins.y[v] for v in cli], s=12, color=ESCURO, zorder=3)
    if destaque:
        ax.scatter([ins.x[v] for v in destaque], [ins.y[v] for v in destaque], s=46, facecolor="white",
                   edgecolor=VERMELHO, lw=1.6, zorder=4)
    ax.scatter([ins.x[0]], [ins.y[0]], marker="s", s=60, color=AMBAR, edgecolor=ESCURO, zorder=5)
    if rotulos:
        for v in cli:
            ax.annotate(str(v), (ins.x[v], ins.y[v]), fontsize=6.5, xytext=(2, 2), textcoords="offset points")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_aspect("equal")
    for lado in ("left", "bottom"):
        ax.spines[lado].set_visible(False)
    ax.set_title(titulo, fontsize=10, color=ESCURO)
    if proprio:
        fig.savefig(FIG / arquivo)
        plt.close(fig)


def cores_consistentes(ref, rotas):
    """Dá a cada rota a cor da rota de referência com que ela mais compartilha clientes, para que a
    mesma rota mantenha a cor nos vários painéis; rotas sem correspondente ganham cores novas."""
    pares = sorted(((len(set(r) & set(f)), i, j) for i, r in enumerate(rotas) for j, f in enumerate(ref)),
                   reverse=True)
    cores, usadas = [None] * len(rotas), set()
    for comum, i, j in pares:
        if comum and cores[i] is None and j not in usadas:
            cores[i] = j
            usadas.add(j)
    prox = len(ref)
    for i in range(len(rotas)):
        if cores[i] is None:
            cores[i], prox = prox, prox + 1
    return cores


def ilustracao_movimento(arquivo_json):
    il = json.loads(Path(arquivo_json).read_text(encoding="utf-8"))
    nome = il["instancia"]
    ref = il["antes"]
    fig, eixos = plt.subplots(1, 4, figsize=(14, 3.9))
    desenha(nome, ref, f"1. referência (custo {il['custo_antes']})", None, ax=eixos[0])
    desenha(nome, il["parcial"], f"2. retira {len(il['removidos'])} clientes", None, destaque=il["removidos"],
            ax=eixos[1], cores=cores_consistentes(ref, il["parcial"]))
    desenha(nome, il["reinserida"], f"3. reinsere por roleta ({il['custo_reinserida']})", None,
            destaque=il["removidos"], ax=eixos[2], cores=cores_consistentes(ref, il["reinserida"]))
    desenha(nome, il["depois"], f"4. após a RVND ({il['custo_depois']})", None, ax=eixos[3],
            cores=cores_consistentes(ref, il["depois"]))
    fig.savefig(FIG / f"movimento_{nome}.png")
    plt.close(fig)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    FIG.mkdir(parents=True, exist_ok=True)
    nome_conv = sys.argv[1] if len(sys.argv) > 1 else None
    print("variantes:", variantes())
    resumo = calibracao()
    if resumo:
        print("calibração, 5 melhores combinações:")
        for x in resumo[:5]:
            print(f"  B={x['B']:2} NP={x['NP']} rho={x['rho']}: gap {x['gap']:.3f}%, ótimo {x['otimos']}/{x['execucoes']},"
                  f" t médio (A-n80/B-n78) {x['t_dif']:.1f} s, mediana {x['t_mediana']:.1f} s")
    saida = final()
    if saida:
        dados, rs = saida
        for linha in (TAB / "final_resumo.csv").read_text(encoding="utf-8").splitlines():
            print(" ", linha)
        if nome_conv:
            m = convergencia(rs, nome_conv)
            if m:
                desenha(nome_conv, m["solucao"], f"{nome_conv}: melhor solução ({m['custo']})",
                        f"solucao_{nome_conv}.png")
            print("TTT:", ttt(nome_conv))
    for arq in sorted(ex.RESULTADOS.glob("ilustracao_*.json")):
        ilustracao_movimento(arq)
