"""Reparo da frota: devolve a solução a no máximo K rotas.

A construção das abelhas e a reinserção de clientes podem precisar abrir uma rota além dos K
veículos quando as cargas estão muito justas (B-n57-k7 usa 99,6% da frota). O reparo:
  1. desfaz a rota de menor carga e insere cada cliente dela na posição de menor custo
     penalizado (distância + alfa * excesso de carga), mesmo que estoure a capacidade;
  2. faz uma busca local (Shift(1,0) e Swap(1,1)) na função penalizada até zerar o excesso.
Se o excesso não zerar, tenta de novo com outra ordem de inserção; depois de algumas tentativas,
desiste e a solução continua com rotas a mais (e perde para qualquer solução dentro da frota).
"""
from .solucao import Solucao


def repara_frota(ins, s, rnd, tentativas=3):
    if len(s.rotas) <= ins.K:
        return True
    for _ in range(tentativas):
        listas = _tenta(ins, [rota[1:-1] for rota in s.rotas], rnd)
        if listas is not None:
            nova = Solucao.de_listas(ins, listas)
            s.rotas, s.cargas, s.custos, s.chaves, s.custo = nova.rotas, nova.cargas, nova.custos, nova.chaves, nova.custo
            return True
    return False


def _tenta(ins, rotas, rnd):
    d, q, Q, K = ins.d, ins.q, ins.Q, ins.K
    alfa = 4 * max(map(max, d)) + 1          # uma unidade de excesso pesa mais que qualquer ganho de distância
    rotas = [r[:] for r in rotas]
    cargas = [sum(q[v] for v in r) for r in rotas]

    def excesso(c):
        return c - Q if c > Q else 0

    # 1. junta as rotas de menor carga às demais
    while len(rotas) > K:
        menor = min(range(len(rotas)), key=lambda r: (cargas[r], rnd.random()))
        clientes = rotas.pop(menor)
        cargas.pop(menor)
        clientes.sort(key=lambda v: (-q[v], rnd.random()))
        for v in clientes:
            dv, qv = d[v], q[v]
            melhor = None
            for r, rota in enumerate(rotas):
                pen = alfa * (excesso(cargas[r] + qv) - excesso(cargas[r]))
                ext = [0, *rota, 0]
                for j in range(len(ext) - 1):
                    x, y = ext[j], ext[j + 1]
                    val = pen + dv[x] + dv[y] - d[x][y]
                    if melhor is None or val < melhor[0]:
                        melhor = (val, r, j)
            _, r, j = melhor
            rotas[r].insert(j, v)
            cargas[r] += qv

    # 2. busca local na função penalizada até zerar o excesso
    while any(c > Q for c in cargas):
        R = len(rotas)
        ext = [[0, *r, 0] for r in rotas]
        exc = [excesso(c) for c in cargas]
        melhor, mov = 0, None
        for r1 in range(R):
            e1, c1, x1 = ext[r1], cargas[r1], exc[r1]
            for i in range(1, len(e1) - 1):
                u, p, nx = e1[i], e1[i - 1], e1[i + 1]
                qu, du = q[u], d[u]
                rem = d[p][nx] - du[p] - du[nx]
                x1_sem_u = excesso(c1 - qu)
                for r2 in range(R):                      # Shift(1,0): u vai para a rota r2
                    if r2 == r1:
                        continue
                    dexc = x1_sem_u - x1 + excesso(cargas[r2] + qu) - exc[r2]
                    if dexc > 0:
                        continue
                    base = rem + alfa * dexc
                    e2 = ext[r2]
                    for j in range(len(e2) - 1):
                        x, y = e2[j], e2[j + 1]
                        val = base + du[x] + du[y] - d[x][y]
                        if val < melhor:
                            melhor, mov = val, (0, r1, i, r2, j)
                for r2 in range(r1 + 1, R):              # Swap(1,1): u troca de lugar com v
                    e2, c2 = ext[r2], cargas[r2]
                    for j in range(1, len(e2) - 1):
                        v = e2[j]
                        qv = q[v]
                        dexc = excesso(c1 - qu + qv) - x1 + excesso(c2 - qv + qu) - exc[r2]
                        if dexc > 0:
                            continue
                        p2, n2 = e2[j - 1], e2[j + 1]
                        dv = d[v]
                        val = (alfa * dexc + dv[p] + dv[nx] - du[p] - du[nx]
                               + du[p2] + du[n2] - dv[p2] - dv[n2])
                        if val < melhor:
                            melhor, mov = val, (1, r1, i, r2, j)
        if mov is None:
            return None
        tipo, r1, i, r2, j = mov
        if tipo == 0:
            u = rotas[r1].pop(i - 1)
            rotas[r2].insert(j, u)
            cargas[r1] -= q[u]
            cargas[r2] += q[u]
        else:
            u, v = rotas[r1][i - 1], rotas[r2][j - 1]
            rotas[r1][i - 1], rotas[r2][j - 1] = v, u
            cargas[r1] += q[v] - q[u]
            cargas[r2] += q[u] - q[v]
        if not rotas[r1]:
            rotas.pop(r1)
            cargas.pop(r1)
    return rotas
