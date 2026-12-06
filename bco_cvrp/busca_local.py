"""Busca local RVND (Random Variable Neighborhood Descent), no estilo de Subramanian et al. (2013).

Vizinhanças entre rotas: Shift(1,0), Swap(1,1), Shift(2,0), Swap(2,1), Swap(2,2) e 2-opt*.
A RVND sorteia uma vizinhança da lista, examina-a por inteiro e aplica o melhor movimento de
melhora. Se houve melhora, todas as vizinhanças voltam para a lista; se não, a vizinhança sai
dela. Termina quando a lista fica vazia (ótimo local em relação às seis vizinhanças).
Depois de cada movimento, as duas rotas alteradas passam pela busca dentro da rota
(2-opt e Or-opt com segmentos de 1 a 3 clientes).

Atalho de desempenho: o resultado de examinar um par de rotas só depende do conteúdo das duas.
Guardamos (vizinhança, chave da rota A, chave da rota B) dos pares sem movimento de melhora e não
os examinamos de novo enquanto as duas rotas não mudarem. Como as abelhas partem de cópias da
mesma solução, a maior parte dos pares já está nesse registro quando a RVND começa.

Frota: se a solução tiver mais rotas que veículos (K), os movimentos que esvaziam uma rota
recebem um prêmio que supera qualquer variação de distância.
"""

NOMES = ("Shift(1,0)", "Swap(1,1)", "Shift(2,0)", "Swap(2,1)", "Swap(2,2)", "2-opt*")
LIMITE_MEMORIA = 400_000


class BuscaLocal:
    def __init__(self, ins, rnd):
        self.ins = ins
        self.d = ins.d
        self.q = ins.q
        self.Q = ins.Q
        self.K = ins.K
        self.rnd = rnd
        self.bonus = 4 * max(map(max, ins.d)) + 1    # prêmio por esvaziar uma rota excedente
        self.sem_melhora = set()     # pares de rotas sem movimento de melhora
        self.intra_otimas = set()    # rotas que já são ótimos locais do 2-opt e do Or-opt
        self.melhorias = [0] * len(NOMES)
        self.vizinhancas = (self._shift10, self._swap11, self._shift20,
                            self._swap21, self._swap22, self._cruzamento)

    # ------------------------------------------------------------------ RVND

    def rvnd(self, s):
        for r in range(len(s.rotas)):
            self._intra(s, r)
        lista = list(range(len(NOMES)))
        tam = len(lista)
        rnd = self.rnd
        while tam:
            k = int(rnd.random() * tam)
            v = lista[k]
            if self.vizinhancas[v](s):
                self.melhorias[v] += 1
                tam = len(lista)                      # todas as vizinhanças voltam à lista
            else:
                tam -= 1                              # a vizinhança sai da lista
                lista[k], lista[tam] = lista[tam], lista[k]
        if len(self.sem_melhora) > LIMITE_MEMORIA:
            self.sem_melhora.clear()
        if len(self.intra_otimas) > LIMITE_MEMORIA:
            self.intra_otimas.clear()

    def _aplica(self, s, r1, nova1, carga1, r2, nova2, carga2):
        """Grava as duas rotas alteradas, otimiza cada uma por dentro e tira as rotas vazias."""
        ins = self.ins
        s.define(ins, r1, nova1, carga1)
        s.define(ins, r2, nova2, carga2)
        if len(nova1) > 2:
            self._intra(s, r1)
        if len(nova2) > 2:
            self._intra(s, r2)
        s.remove_vazias()

    # ------------------------------------------------------------------ vizinhanças entre rotas

    def _arestas(self, rotas):
        """Para cada rota, as arestas (j, x, y, d[x][y]) entre posições consecutivas."""
        d = self.d
        return [[(j, b[j], b[j + 1], d[b[j]][b[j + 1]]) for j in range(len(b) - 1)] for b in rotas]

    def _posicoes(self, rotas):
        """Para cada rota, (i, cliente, anterior, seguinte, custo das duas arestas do cliente)."""
        d = self.d
        return [[(i, b[i], b[i - 1], b[i + 1], d[b[i - 1]][b[i]] + d[b[i]][b[i + 1]])
                 for i in range(1, len(b) - 1)] for b in rotas]

    def _pares(self, rotas):
        """Para cada rota, (i, c1, c2, anterior, seguinte, custo das arestas externas) de cada par consecutivo."""
        d = self.d
        return [[(i, b[i], b[i + 1], b[i - 1], b[i + 2], d[b[i - 1]][b[i]] + d[b[i + 1]][b[i + 2]])
                 for i in range(1, len(b) - 2)] for b in rotas]

    def _shift10(self, s):
        """Shift(1,0): leva um cliente para outra rota."""
        d, q, Q = self.d, self.q, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        bonus = self.bonus if exc else 0
        memo = self.sem_melhora
        arestas = self._arestas(rotas)
        melhor, mov = 0, None
        for r1 in range(R):
            a = rotas[r1]
            ka = chaves[r1]
            m1 = len(a) - 2
            elim = bonus if m1 == 1 else 0
            for r2 in range(R):
                if r2 == r1:
                    continue
                chave = (0, ka, chaves[r2], exc)
                if chave in memo:
                    continue
                folga = Q - cargas[r2]
                arb = arestas[r2]
                melhor_par = 0
                for i in range(1, m1 + 1):
                    u = a[i]
                    if q[u] > folga:
                        continue
                    du = d[u]
                    p, nx = a[i - 1], a[i + 1]
                    rem = d[p][nx] - du[p] - du[nx] - elim
                    for j, x, y, e in arb:
                        delta = rem + du[x] + du[y] - e
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, i, r2, j)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, i, r2, j = mov
        a, b = rotas[r1], rotas[r2]
        u = a[i]
        self._aplica(s, r1, a[:i] + a[i + 1:], cargas[r1] - q[u],
                     r2, b[:j + 1] + [u] + b[j + 1:], cargas[r2] + q[u])
        return True

    def _swap11(self, s):
        """Swap(1,1): troca dois clientes de rotas diferentes."""
        d, q, Q = self.d, self.q, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        memo = self.sem_melhora
        pos = self._posicoes(rotas)
        melhor, mov = 0, None
        for r1 in range(R):
            ka, c1, pa = chaves[r1], cargas[r1], pos[r1]
            for r2 in range(r1 + 1, R):
                kb = chaves[r2]
                chave = (1, ka, kb, exc) if ka <= kb else (1, kb, ka, exc)
                if chave in memo:
                    continue
                c2, pb = cargas[r2], pos[r2]
                melhor_par = 0
                for i, u, p1, n1, sai1 in pa:
                    qu = q[u]
                    lim_sup = Q - c1 + qu        # a rota 1 recebe v
                    lim_inf = c2 + qu - Q        # a rota 2 recebe u
                    du, dp1, dn1 = d[u], d[p1], d[n1]
                    base = -sai1
                    for j, v, p2, n2, sai2 in pb:
                        qv = q[v]
                        if qv > lim_sup or qv < lim_inf:
                            continue
                        delta = base + dp1[v] + dn1[v] + du[p2] + du[n2] - sai2
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, i, r2, j)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, i, r2, j = mov
        a, b = rotas[r1], rotas[r2]
        u, v = a[i], b[j]
        na, nb = a[:], b[:]
        na[i], nb[j] = v, u
        self._aplica(s, r1, na, cargas[r1] - q[u] + q[v], r2, nb, cargas[r2] - q[v] + q[u])
        return True

    def _shift20(self, s):
        """Shift(2,0): leva dois clientes consecutivos para outra rota, na ordem original ou invertidos."""
        d, q, Q = self.d, self.q, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        bonus = self.bonus if exc else 0
        memo = self.sem_melhora
        arestas = self._arestas(rotas)
        melhor, mov = 0, None
        for r1 in range(R):
            a = rotas[r1]
            m1 = len(a) - 2
            if m1 < 2:
                continue
            ka = chaves[r1]
            elim = bonus if m1 == 2 else 0
            for r2 in range(R):
                if r2 == r1:
                    continue
                chave = (2, ka, chaves[r2], exc)
                if chave in memo:
                    continue
                folga = Q - cargas[r2]
                arb = arestas[r2]
                melhor_par = 0
                for i in range(1, m1):
                    u1, u2 = a[i], a[i + 1]
                    if q[u1] + q[u2] > folga:
                        continue
                    d1, d2 = d[u1], d[u2]
                    p, nx = a[i - 1], a[i + 2]
                    rem = d[p][nx] - d1[p] - d2[nx] - elim
                    for j, x, y, e in arb:
                        c1 = d1[x] + d2[y]            # x, u1, u2, y
                        c2 = d2[x] + d1[y]            # x, u2, u1, y
                        delta = rem + (c1 if c1 <= c2 else c2) - e
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, i, r2, j, c2 < c1)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, i, r2, j, inv = mov
        a, b = rotas[r1], rotas[r2]
        seg = [a[i + 1], a[i]] if inv else [a[i], a[i + 1]]
        dq = q[a[i]] + q[a[i + 1]]
        self._aplica(s, r1, a[:i] + a[i + 2:], cargas[r1] - dq, r2, b[:j + 1] + seg + b[j + 1:], cargas[r2] + dq)
        return True

    def _swap21(self, s):
        """Swap(2,1): troca um par de clientes consecutivos de uma rota por um cliente de outra."""
        d, q, Q = self.d, self.q, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        memo = self.sem_melhora
        pos = self._posicoes(rotas)
        pares = self._pares(rotas)
        melhor, mov = 0, None
        for r1 in range(R):
            pa = pares[r1]
            if not pa:
                continue
            ka, c1 = chaves[r1], cargas[r1]
            for r2 in range(R):
                if r2 == r1:
                    continue
                chave = (3, ka, chaves[r2], exc)
                if chave in memo:
                    continue
                c2, pb = cargas[r2], pos[r2]
                melhor_par = 0
                for i, u1, u2, p1, n1, sai1 in pa:
                    qu = q[u1] + q[u2]
                    lim_sup = Q - c1 + qu
                    lim_inf = c2 + qu - Q
                    d1, d2, dp1, dn1 = d[u1], d[u2], d[p1], d[n1]
                    for j, v, p2, n2, sai2 in pb:
                        qv = q[v]
                        if qv > lim_sup or qv < lim_inf:
                            continue
                        ca = d1[p2] + d2[n2]          # p2, u1, u2, n2
                        cb = d2[p2] + d1[n2]          # p2, u2, u1, n2
                        delta = dp1[v] + dn1[v] - sai1 + (ca if ca <= cb else cb) - sai2
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, i, r2, j, cb < ca)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, i, r2, j, inv = mov
        a, b = rotas[r1], rotas[r2]
        u1, u2, v = a[i], a[i + 1], b[j]
        seg = [u2, u1] if inv else [u1, u2]
        dq = q[u1] + q[u2] - q[v]
        self._aplica(s, r1, a[:i] + [v] + a[i + 2:], cargas[r1] - dq, r2, b[:j] + seg + b[j + 1:], cargas[r2] + dq)
        return True

    def _swap22(self, s):
        """Swap(2,2): troca pares de clientes consecutivos entre duas rotas, na melhor orientação de cada par."""
        d, q, Q = self.d, self.q, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        memo = self.sem_melhora
        pares = self._pares(rotas)
        melhor, mov = 0, None
        for r1 in range(R):
            pa = pares[r1]
            if not pa:
                continue
            ka, c1 = chaves[r1], cargas[r1]
            for r2 in range(r1 + 1, R):
                pb = pares[r2]
                if not pb:
                    continue
                kb = chaves[r2]
                chave = (4, ka, kb, exc) if ka <= kb else (4, kb, ka, exc)
                if chave in memo:
                    continue
                c2 = cargas[r2]
                melhor_par = 0
                for i, u1, u2, p1, n1, sai1 in pa:
                    qu = q[u1] + q[u2]
                    lim_sup = Q - c1 + qu
                    lim_inf = c2 + qu - Q
                    d1, d2, dp1, dn1 = d[u1], d[u2], d[p1], d[n1]
                    for j, v1, v2, p2, n2, sai2 in pb:
                        qv = q[v1] + q[v2]
                        if qv > lim_sup or qv < lim_inf:
                            continue
                        a1 = dp1[v1] + dn1[v2]        # p1, v1, v2, n1
                        a2 = dp1[v2] + dn1[v1]        # p1, v2, v1, n1
                        b1 = d1[p2] + d2[n2]          # p2, u1, u2, n2
                        b2 = d2[p2] + d1[n2]          # p2, u2, u1, n2
                        delta = (a1 if a1 <= a2 else a2) + (b1 if b1 <= b2 else b2) - sai1 - sai2
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, i, r2, j, a2 < a1, b2 < b1)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, i, r2, j, inv_a, inv_b = mov
        a, b = rotas[r1], rotas[r2]
        u1, u2, v1, v2 = a[i], a[i + 1], b[j], b[j + 1]
        seg_a = [v2, v1] if inv_a else [v1, v2]
        seg_b = [u2, u1] if inv_b else [u1, u2]
        dq = q[u1] + q[u2] - q[v1] - q[v2]
        self._aplica(s, r1, a[:i] + seg_a + a[i + 2:], cargas[r1] - dq, r2, b[:j] + seg_b + b[j + 2:], cargas[r2] + dq)
        return True

    def _cruzamento(self, s):
        """2-opt*: corta duas rotas e troca os pedaços.

        Variante 1: início de A + fim de B e início de B + fim de A.
        Variante 2: início de A + início de B invertido e fim de A invertido + fim de B.
        Com um pedaço vazio, o movimento junta duas rotas em uma.
        """
        d, Q = self.d, self.Q
        rotas, cargas, chaves = s.rotas, s.cargas, s.chaves
        R = len(rotas)
        exc = R > self.K
        bonus = self.bonus if exc else 0
        memo = self.sem_melhora
        q = self.q
        # prefixos de carga: pc[t] = carga dos t primeiros clientes
        prefixos = []
        for b in rotas:
            pc = [0]
            for v in b[1:-1]:
                pc.append(pc[-1] + q[v])
            prefixos.append(pc)
        cortes = [[(w, b[w], b[w + 1], d[b[w]][b[w + 1]], pc[w]) for w in range(len(b) - 1)]
                  for b, pc in zip(rotas, prefixos)]
        melhor, mov = 0, None
        for r1 in range(R):
            a, ka, La, pa = rotas[r1], chaves[r1], cargas[r1], prefixos[r1]
            m1 = len(a) - 2
            for r2 in range(r1 + 1, R):
                kb = chaves[r2]
                chave = (5, ka, kb, exc) if ka <= kb else (5, kb, ka, exc)
                if chave in memo:
                    continue
                b, Lb, cb = rotas[r2], cargas[r2], cortes[r2]
                m2 = len(b) - 2
                melhor_par = 0
                for t in range(m1 + 1):
                    at, at1 = a[t], a[t + 1]
                    dat, dat1 = d[at], d[at1]
                    base_a = dat[at1]
                    lt = pa[t]
                    lo1, hi1 = lt + Lb - Q, Q - La + lt          # variante 1 cabe se lo1 <= pc_b[w] <= hi1
                    lo2, hi2 = La + Lb - lt - Q, Q - lt          # variante 2 cabe se lo2 <= pc_b[w] <= hi2
                    for w, bw, bw1, eb, pw in cb:
                        if lo1 <= pw <= hi1:
                            delta = dat[bw1] + d[bw][at1] - base_a - eb
                            if delta < melhor_par:
                                melhor_par = delta
                                if delta < melhor:
                                    melhor, mov = delta, (r1, t, r2, w, 1)
                        if lo2 <= pw <= hi2:
                            delta = dat[bw] + dat1[bw1] - base_a - eb
                            if delta < melhor_par:
                                melhor_par = delta
                                if delta < melhor:
                                    melhor, mov = delta, (r1, t, r2, w, 2)
                if bonus:
                    # cortes que esvaziam uma das rotas (junção das duas), premiados quando sobra rota
                    for t, w, var in ((0, m2, 1), (m1, 0, 1), (0, 0, 2), (m1, m2, 2)):
                        if La + Lb > Q:
                            break
                        at, at1, bw, bw1 = a[t], a[t + 1], b[w], b[w + 1]
                        base = d[at][at1] + d[bw][bw1]
                        if var == 1:
                            delta = d[at][bw1] + d[bw][at1] - base - bonus
                        else:
                            delta = d[at][bw] + d[at1][bw1] - base - bonus
                        if delta < melhor_par:
                            melhor_par = delta
                            if delta < melhor:
                                melhor, mov = delta, (r1, t, r2, w, var)
                if melhor_par == 0:
                    memo.add(chave)
        if mov is None:
            return False
        r1, t, r2, w, var = mov
        a, b = rotas[r1], rotas[r2]
        m1, m2 = len(a) - 2, len(b) - 2
        ini_a, fim_a = a[1:t + 1], a[t + 1:m1 + 1]
        ini_b, fim_b = b[1:w + 1], b[w + 1:m2 + 1]
        pa, pb = prefixos[r1][t], prefixos[r2][w]
        La, Lb = cargas[r1], cargas[r2]
        if var == 1:
            na, ca = [0] + ini_a + fim_b + [0], pa + Lb - pb
            nb, cb = [0] + ini_b + fim_a + [0], pb + La - pa
        else:
            na, ca = [0] + ini_a + ini_b[::-1] + [0], pa + pb
            nb, cb = [0] + fim_a[::-1] + fim_b + [0], La - pa + Lb - pb
        self._aplica(s, r1, na, ca, r2, nb, cb)
        return True

    # ------------------------------------------------------------------ busca dentro da rota

    def _intra(self, s, r):
        chave = s.chaves[r]
        if chave in self.intra_otimas:
            return
        rota = s.rotas[r]
        nova = self.otimiza_rota(rota)
        if nova is not rota:
            s.define(self.ins, r, nova, s.cargas[r])
        self.intra_otimas.add(s.chaves[r])

    def otimiza_rota(self, rota):
        """2-opt e Or-opt (segmentos de 1 a 3 clientes) até não haver melhora."""
        while True:
            nova = self._or_opt(self._dois_opt(rota))
            if nova is rota:
                return rota
            rota = nova

    def _dois_opt(self, a):
        d = self.d
        m = len(a) - 2
        if m < 3:
            return a
        melhor, bi, bj = 0, -1, -1
        for i in range(1, m):
            p, ai = a[i - 1], a[i]
            dp, dai = d[p], d[ai]
            base = dp[ai]
            for j in range(i + 1, m + 1):
                aj, nx = a[j], a[j + 1]
                delta = dp[aj] + dai[nx] - base - d[aj][nx]
                if delta < melhor:
                    melhor, bi, bj = delta, i, j
        if bi < 0:
            return a
        return a[:bi] + a[bi:bj + 1][::-1] + a[bj + 1:]

    def _or_opt(self, a):
        d = self.d
        m = len(a) - 2
        melhor, mov = 0, None
        for k in (1, 2, 3):
            if k >= m:
                break
            for i in range(1, m - k + 2):
                ini, fim = a[i], a[i + k - 1]
                p, nx = a[i - 1], a[i + k]
                dini, dfim = d[ini], d[fim]
                rem = d[p][nx] - dini[p] - dfim[nx]
                resto = a[:i] + a[i + k:]
                for g in range(len(resto) - 1):
                    if g == i - 1:
                        continue                       # posição original
                    x, y = resto[g], resto[g + 1]
                    c1 = dini[x] + dfim[y]             # x, ini..fim, y
                    c2 = dfim[x] + dini[y]             # x, fim..ini, y
                    delta = rem + (c1 if c1 <= c2 else c2) - d[x][y]
                    if delta < melhor:
                        melhor, mov = delta, (k, i, g, c2 < c1)
        if mov is None:
            return a
        k, i, g, inv = mov
        seg = a[i:i + k]
        if inv:
            seg = seg[::-1]
        resto = a[:i] + a[i + k:]
        return resto[:g + 1] + seg + resto[g + 1:]
