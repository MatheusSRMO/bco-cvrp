"""Abelha da fase construtiva do BCO.

A abelha monta a solução cliente a cliente. Em cada movimento construtivo, olha os L clientes
ainda não visitados mais próximos do último cliente que cabem no veículo e escolhe um por roleta,
com peso (1 / (1 + distância))^beta. Quando nenhum cabe, fecha a rota e abre outra no depósito.
"""
from .solucao import Solucao


class AbelhaConstrutora:
    __slots__ = ("ins", "L", "fechadas", "atual", "visitado", "restantes", "carga", "custo", "ultimo")

    def __init__(self, ins, L):
        self.ins = ins
        self.L = L
        self.fechadas = []                 # rotas prontas (listas de clientes)
        self.atual = []                    # rota em construção
        self.visitado = [False] * ins.n
        self.restantes = ins.n - 1
        self.carga = 0
        self.custo = 0                     # rotas fechadas + rota atual até o último cliente
        self.ultimo = 0

    def copia_de(self, outra):
        """A seguidora passa a ter a mesma solução parcial da recrutadora."""
        self.fechadas = outra.fechadas[:]  # as rotas fechadas não mudam mais; dá para compartilhar
        self.atual = outra.atual[:]
        self.visitado = outra.visitado[:]
        self.restantes = outra.restantes
        self.carga = outra.carga
        self.custo = outra.custo
        self.ultimo = outra.ultimo

    def completa(self):
        return self.restantes == 0

    def custo_parcial(self):
        """Custo usado no retorno à colmeia: rotas fechadas e rota atual, com a volta ao depósito."""
        return self.custo + self.ins.d[self.ultimo][0]

    def passo(self, rnd, beta):
        cand = self._candidatos(self.ultimo)
        if not cand:
            self._fecha_rota()
            cand = self._candidatos(0)
        du = self.ins.d[self.ultimo]
        pesos = [(1.0 / (1 + du[v])) ** beta for v in cand]
        r = rnd.random() * sum(pesos)
        escolhido = cand[-1]
        for v, p in zip(cand, pesos):
            r -= p
            if r <= 0:
                escolhido = v
                break
        ins = self.ins
        self.atual.append(escolhido)
        self.visitado[escolhido] = True
        self.restantes -= 1
        self.carga += ins.q[escolhido]
        self.custo += du[escolhido]
        self.ultimo = escolhido
        if self.restantes == 0:
            self._fecha_rota()

    def _candidatos(self, de):
        ins = self.ins
        folga = ins.Q - self.carga
        visitado, q, L = self.visitado, ins.q, self.L
        cand = []
        for v in ins.proximos[de]:
            if not visitado[v] and q[v] <= folga:
                cand.append(v)
                if len(cand) == L:
                    break
        return cand

    def _fecha_rota(self):
        if self.atual:
            self.custo += self.ins.d[self.ultimo][0]
            self.fechadas.append(self.atual)
        self.atual = []
        self.carga = 0
        self.ultimo = 0

    def solucao(self):
        return Solucao.de_listas(self.ins, self.fechadas)
