"""Representação de uma solução do CVRP.

Uma solução é uma lista de rotas. Cada rota é uma lista que começa e termina no depósito,
[0, c1, ..., cm, 0]; o depósito nas pontas evita testes de borda nas vizinhanças.
Junto de cada rota guardamos a carga, o custo e uma chave (hash do conteúdo), que a busca
local usa para lembrar pares de rotas já examinados.

As listas de clientes nunca são alteradas no lugar: uma rota modificada é sempre uma lista
nova. Por isso, copiar uma solução só copia as listas externas.
"""


def custo_rota(d, rota):
    return sum(d[a][b] for a, b in zip(rota, rota[1:]))


class Solucao:
    __slots__ = ("rotas", "cargas", "custos", "chaves", "custo")

    def __init__(self):
        self.rotas = []
        self.cargas = []
        self.custos = []
        self.chaves = []
        self.custo = 0

    @classmethod
    def de_listas(cls, ins, listas):
        """Monta a solução a partir de listas de clientes, sem o depósito."""
        s = cls()
        for c in listas:
            if c:
                s.adiciona(ins, [0, *c, 0])
        return s

    def adiciona(self, ins, rota):
        c = custo_rota(ins.d, rota)
        self.rotas.append(rota)
        self.cargas.append(sum(ins.q[v] for v in rota))
        self.custos.append(c)
        self.chaves.append(hash(tuple(rota)))
        self.custo += c

    def define(self, ins, r, rota, carga=None):
        """Troca a rota r por uma nova lista (a carga pode vir pronta)."""
        c = custo_rota(ins.d, rota)
        self.custo += c - self.custos[r]
        self.rotas[r] = rota
        self.cargas[r] = sum(ins.q[v] for v in rota) if carga is None else carga
        self.custos[r] = c
        self.chaves[r] = hash(tuple(rota))

    def remove_vazias(self):
        for r in range(len(self.rotas) - 1, -1, -1):
            if len(self.rotas[r]) == 2:
                self.remove(r)

    def remove(self, r):
        self.custo -= self.custos[r]
        del self.rotas[r], self.cargas[r], self.custos[r], self.chaves[r]

    def copia(self):
        s = Solucao()
        s.rotas = self.rotas[:]
        s.cargas = self.cargas[:]
        s.custos = self.custos[:]
        s.chaves = self.chaves[:]
        s.custo = self.custo
        return s

    def excesso(self, K):
        """Rotas além da frota disponível (0 quando a solução respeita os K veículos)."""
        return max(0, len(self.rotas) - K)

    def assinatura(self):
        """Identifica a solução sem depender da ordem das rotas nem do sentido de cada uma."""
        return frozenset(min(t, t[::-1]) for t in map(tuple, self.rotas))

    def verifica(self, ins):
        """Confere a solução do zero. Devolve None se estiver correta, senão a descrição do erro."""
        vezes = [0] * ins.n
        total = 0
        for r, rota in enumerate(self.rotas):
            if len(rota) < 3 or rota[0] != 0 or rota[-1] != 0:
                return f"rota {r} mal formada"
            carga = 0
            for v in rota[1:-1]:
                if not 1 <= v < ins.n:
                    return f"cliente inválido {v}"
                vezes[v] += 1
                carga += ins.q[v]
            if carga > ins.Q:
                return f"capacidade excedida na rota {r} ({carga} > {ins.Q})"
            if carga != self.cargas[r]:
                return f"carga registrada errada na rota {r}"
            c = custo_rota(ins.d, rota)
            if c != self.custos[r]:
                return f"custo registrado errado na rota {r}"
            total += c
        for v in range(1, ins.n):
            if vezes[v] != 1:
                return f"cliente {v} atendido {vezes[v]} vez(es)"
        if total != self.custo:
            return "custo total registrado errado"
        if len(self.rotas) > ins.K:
            return f"{len(self.rotas)} rotas para {ins.K} veículos"
        return None

    def formato_cvrplib(self):
        linhas = [f"Route #{k}: " + " ".join(map(str, rota[1:-1])) for k, rota in enumerate(self.rotas, 1)]
        linhas.append(f"Cost {self.custo}")
        return "\n".join(linhas) + "\n"
