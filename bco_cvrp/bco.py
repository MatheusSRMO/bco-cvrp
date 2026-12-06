"""Otimização por Colônia de Abelhas (Bee Colony Optimization, BCO) aplicada ao CVRP.

Fase construtiva (BCO de Teodorović): B abelhas partem de soluções vazias. Em cada passo de
avanço, cada abelha acrescenta NCc clientes. No retorno à colmeia, cada abelha decide se é leal à
própria solução parcial; as que não são viram seguidoras e copiam, por roleta, a solução de uma
recrutadora. Ao final, cada solução completa passa pela RVND.

Fase de melhoria (BCOi): a cada iteração, as abelhas partem de uma solução de referência e fazem
NP passos de avanço e retorno. No avanço, cada abelha retira de 50% a 100% de rho*(n-1) clientes
(vizinhos de um cliente sorteado, clientes ao acaso ou uma rota inteira), reinsere cada um por
roleta entre as 3 posições mais baratas e aplica a RVND. O retorno usa a mesma regra de lealdade e
recrutamento. A referência da iteração seguinte é a melhor solução produzida na iteração, mesmo
que pior que a melhor global (referencia="iteracao"). Depois de E iterações sem melhorar a melhor
solução da colônia, a colônia é reconstruída do zero pela fase construtiva (estagnacao=E).

Lealdade da abelha b no passo u: p_b = exp(-(O_max - O_b) / u), com O_b = (C_max - C_b) / (C_max - C_min).
Recrutamento: a seguidora escolhe a recrutadora r com probabilidade O_r / soma(O das recrutadoras).
"""
import bisect
import math
import random
import time

from .busca_local import BuscaLocal
from .construcao import AbelhaConstrutora
from .reparo import repara_frota

REFERENCIAS = ("global", "iteracao", "diferente", "populacao")


class BCO:
    def __init__(self, ins, semente=1, abelhas=10, np=3, rho=0.2, ncc=5, L=10, beta=2.0,
                 recrutamento=True, referencia="iteracao", remove_rota=True, estagnacao=100):
        if referencia not in REFERENCIAS:
            raise ValueError(f"referência desconhecida: {referencia}")
        self.ins = ins
        self.K = ins.K
        self.rnd = random.Random(semente)
        self.bl = BuscaLocal(ins, self.rnd)
        self.B = abelhas              # abelhas
        self.NP = np                  # passos de avanço e retorno por iteração (fase de melhoria)
        self.rho = rho                # fração máxima de clientes retirados em um movimento
        self.NCc = ncc                # clientes acrescentados por passo de avanço (fase construtiva)
        self.L = L                    # lista de candidatos da construção
        self.beta = beta              # peso da distância na roleta da construção
        self.recrutamento = recrutamento
        self.referencia = referencia
        self.remove_rota = remove_rota
        self.estagnacao = estagnacao  # > 0: reconstrói a colônia após tantas iterações sem melhora
        # rota além da frota: pesa mais que o custo de qualquer solução
        self.penalidade = 2 * sum(ins.d[0]) + 1
        self.ilustrar_na_iteracao = None
        self.ilustracao = None
        # estatísticas
        self.custo_inicial = None     # melhor custo da primeira colônia, antes da fase de melhoria
        self.iter = 0
        self.buscas_locais = 0
        self.recrutamentos = 0
        self.colonias = 0
        self.reparos = [0, 0]         # [tentados, bem-sucedidos]

    def valor(self, s):
        return s.custo + self.penalidade * max(0, len(s.rotas) - self.K)

    # ------------------------------------------------------------------ laço principal

    def executa(self, max_iter=10 ** 9, max_sem_melhora=10 ** 9, tempo=None, alvo=None):
        """Roda até max_iter iterações ou max_sem_melhora iterações sem melhorar a melhor solução
        (o que vier primeiro). tempo (s) e alvo (custo) são critérios extras, para a calibração e o TTT."""
        self.max_iter, self.max_sem_melhora = max_iter, max_sem_melhora
        self.limite_tempo, self.alvo = tempo, alvo
        self.t0 = time.perf_counter()
        self.melhor, self.t_melhor, self.iter_melhor, self.t_alvo = None, 0.0, 0, None
        self.historico = []           # custo da melhor solução ao fim de cada iteração
        self.historico_iter = []      # custo da melhor solução produzida em cada iteração
        self.reinicios = []           # iterações após as quais a colônia foi reconstruída
        self.melhorias_registro = []  # (tempo, iteração, custo) a cada nova melhor solução
        while True:
            if self.colonias > 0:
                self.reinicios.append(self.iter)
            self.colonias += 1
            sol = self._fase_construtiva()
            if self.custo_inicial is None:
                self.custo_inicial = self.melhor.custo
            if self._parar():
                break
            self._fase_melhoria(sol)
            if self._parar() or self.estagnacao <= 0:
                break
        self.t_total = time.perf_counter() - self.t0
        return self.melhor

    def agora(self):
        return time.perf_counter() - self.t0

    def _estourou(self):
        """Critérios que valem a qualquer momento: alvo atingido ou tempo esgotado."""
        if self.t_alvo is not None:
            return True
        return self.limite_tempo is not None and self.agora() >= self.limite_tempo

    def _parar(self):
        return (self._estourou() or self.iter >= self.max_iter
                or self.iter - self.iter_melhor >= self.max_sem_melhora)

    def _considera(self, s):
        """Guarda s se for a melhor solução até agora."""
        if self.melhor is None or self.valor(s) < self.valor(self.melhor):
            self.melhor = s.copia()
            self.t_melhor = self.agora()
            self.iter_melhor = self.iter
            self.melhorias_registro.append((self.t_melhor, self.iter, s.custo, len(s.rotas)))
            if (self.alvo is not None and self.t_alvo is None and s.custo <= self.alvo
                    and len(s.rotas) <= self.K):
                self.t_alvo = self.t_melhor

    # ------------------------------------------------------------------ fase construtiva

    def _fase_construtiva(self):
        ins, B, rnd = self.ins, self.B, self.rnd
        ab = [AbelhaConstrutora(ins, self.L) for _ in range(B)]
        u = 0
        while not ab[0].completa():
            u += 1
            for a in ab:                              # passo de avanço
                for _ in range(self.NCc):
                    if a.completa():
                        break
                    a.passo(rnd, self.beta)
            if ab[0].completa():
                break
            if self.recrutamento:                     # retorno à colmeia
                segue = self._retorno([a.custo_parcial() for a in ab], u)
                for b in range(B):
                    if segue[b] != b:
                        ab[b].copia_de(ab[segue[b]])
        sol = []
        for a in ab:
            s = a.solucao()
            self._repara(s)
            self.bl.rvnd(s)
            self.buscas_locais += 1
            self._considera(s)
            sol.append(s)
            if self._estourou():
                break
        return sol

    # ------------------------------------------------------------------ fase de melhoria

    def _fase_melhoria(self, sol):
        B, NP, valor = self.B, self.NP, self.valor
        melhor_col = min(sol, key=valor).copia()
        ref = melhor_col
        sem_melhora = 0
        while not self._parar() and (self.estagnacao <= 0 or sem_melhora < self.estagnacao):
            self.iter += 1
            if self.referencia != "populacao":
                sol = [ref.copia() for _ in range(B)]
            assin_ref = ref.assinatura() if self.referencia == "diferente" else None
            melhor_iter = None
            melhorou = False
            val_iter, custo_iter = None, None         # melhor solução produzida na iteração (para o gráfico)
            for p in range(1, NP + 1):
                for b in range(B):                    # passo de avanço
                    s = sol[b]
                    self._movimento(s, ilustrar=(b == 0 and p == 1))
                    self._considera(s)
                    vs = valor(s)
                    if val_iter is None or vs < val_iter:
                        val_iter, custo_iter = vs, s.custo
                    if vs < valor(melhor_col):
                        melhor_col = s.copia()
                        melhorou = True
                    if ((assin_ref is None or s.assinatura() != assin_ref)
                            and (melhor_iter is None or vs < valor(melhor_iter))):
                        melhor_iter = s.copia()
                    if self._estourou():
                        break
                if self._estourou():
                    break
                if self.recrutamento and (p < NP or self.referencia == "populacao"):
                    segue = self._retorno([valor(x) for x in sol], p)   # retorno à colmeia
                    sol = [sol[b] if segue[b] == b else sol[segue[b]].copia() for b in range(B)]
            self.historico.append(self.melhor.custo)
            if custo_iter is not None:
                self.historico_iter.append(custo_iter)
            sem_melhora = 0 if melhorou else sem_melhora + 1
            # referência da próxima iteração
            if self.referencia in ("iteracao", "diferente") and melhor_iter is not None:
                ref = melhor_iter
            else:
                ref = melhor_col

    def _retorno(self, c, u):
        """Retorno à colmeia: normaliza os custos, sorteia a lealdade de cada abelha e, para cada
        seguidora, sorteia a recrutadora. Devolve, para cada abelha, o índice da abelha cuja
        solução ela vai usar."""
        B, rnd = self.B, self.rnd
        mn, mx = min(c), max(c)
        O = [1.0] * B if mx == mn else [(mx - x) / (mx - mn) for x in c]
        leal = [rnd.random() < math.exp(-(1.0 - o) / u) for o in O]   # a melhor abelha (O = 1) é sempre leal
        soma = sum(o for o, l in zip(O, leal) if l)
        segue = list(range(B))
        for b in range(B):
            if leal[b]:
                continue
            r = rnd.random() * soma
            escolhida = -1
            for k in range(B):
                if not leal[k]:
                    continue
                escolhida = k
                r -= O[k]
                if r <= 0:
                    break
            segue[b] = escolhida
            self.recrutamentos += 1
        return segue

    # ------------------------------------------------------------------ movimento da abelha

    def _movimento(self, s, ilustrar=False):
        """Retira alguns clientes, reinsere cada um por roleta e aplica a RVND."""
        ins, rnd = self.ins, self.rnd
        registra = (ilustrar and self.ilustracao is None and self.ilustrar_na_iteracao is not None
                    and self.iter == self.ilustrar_na_iteracao)
        if registra:
            ilus = {"antes": [r[1:-1] for r in s.rotas], "custo_antes": s.custo}
        n_cli = ins.n - 1
        q_max = max(2, int(self.rho * n_cli + 0.5))
        q_min = max(1, (q_max + 1) // 2)
        n_rem = rnd.randint(q_min, q_max)
        estrategia = rnd.randrange(3 if self.remove_rota else 2)
        if estrategia == 2:                           # uma rota inteira, sorteada
            rem = s.rotas[rnd.randrange(len(s.rotas))][1:-1]
        elif estrategia == 0:                         # um cliente sorteado e os vizinhos mais próximos
            semente = rnd.randint(1, n_cli)
            rem = [semente] + ins.proximos[semente][:n_rem - 1]
        else:                                         # clientes ao acaso
            rem = rnd.sample(range(1, ins.n), n_rem)
        fora = set(rem)
        for r in range(len(s.rotas)):
            rota = s.rotas[r]
            nova = [v for v in rota if v not in fora]
            if len(nova) != len(rota):
                s.define(ins, r, nova)
        s.remove_vazias()
        rnd.shuffle(rem)                              # ordem de reinserção ao acaso
        if registra:
            ilus.update(estrategia=("vizinhos", "acaso", "rota")[estrategia], removidos=rem[:],
                        parcial=[r[1:-1] for r in s.rotas])
        for v in rem:
            self._insere_roleta(s, v)
        self._repara(s)
        if registra:
            ilus.update(reinserida=[r[1:-1] for r in s.rotas], custo_reinserida=s.custo)
        self.bl.rvnd(s)
        self.buscas_locais += 1
        if registra:
            ilus.update(depois=[r[1:-1] for r in s.rotas], custo_depois=s.custo)
            self.ilustracao = ilus

    def _insere_roleta(self, s, v):
        """Reinsere o cliente v numa das 3 posições mais baratas, por roleta com peso 1/(1 + delta - delta_min).
        Abrir uma rota só para v é uma das opções enquanto houver veículo livre."""
        ins = self.ins
        d, Q = ins.d, ins.Q
        qv, dv = ins.q[v], ins.d[v]
        top = [(2 * dv[0], -1, 0)] if len(s.rotas) < self.K else []
        for r, rota in enumerate(s.rotas):
            if s.cargas[r] + qv > Q:
                continue
            x = 0
            for j in range(1, len(rota)):
                y = rota[j]
                delta = dv[x] + dv[y] - d[x][y]
                if len(top) < 3 or delta < top[-1][0]:
                    bisect.insort(top, (delta, r, j))
                    if len(top) > 3:
                        top.pop()
                x = y
        if not top:                                   # não cabe em lugar nenhum: abre uma rota além da frota
            top = [(2 * dv[0], -1, 0)]
        dmin = top[0][0]
        pesos = [1.0 / (1 + t[0] - dmin) for t in top]
        r = self.rnd.random() * sum(pesos)
        escolha = top[-1]
        for t, p in zip(top, pesos):
            r -= p
            if r <= 0:
                escolha = t
                break
        _, rr, j = escolha
        if rr < 0:
            s.adiciona(ins, [0, v, 0])
        else:
            rota = s.rotas[rr]
            s.define(ins, rr, rota[:j] + [v] + rota[j:], s.cargas[rr] + qv)

    def _repara(self, s):
        if len(s.rotas) > self.K:
            self.reparos[0] += 1
            if repara_frota(self.ins, s, self.rnd):
                self.reparos[1] += 1
