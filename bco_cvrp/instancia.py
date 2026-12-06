"""Leitura das instâncias do CVRP no formato da CVRPLIB (TSPLIB estendido).

O vértice 0 é o depósito e os clientes são 1..n-1 (o nó k do arquivo vira k-1).
A distância é a euclidiana arredondada para o inteiro mais próximo (EUC_2D da TSPLIB).
"""
import math
import re
from pathlib import Path


class Instancia:
    def __init__(self, nome, capacidade, demanda, x, y, frota, otimo):
        self.nome = nome
        self.n = len(demanda)          # vértices, contando o depósito
        self.Q = capacidade            # capacidade de cada veículo
        self.q = demanda               # q[v]: demanda do vértice v (q[0] = 0)
        self.x = x
        self.y = y
        self.K = frota                 # número de veículos disponíveis (o k do nome)
        self.otimo = otimo             # custo ótimo publicado (-1 se não houver)
        n = self.n
        self.d = [[int(math.sqrt((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2) + 0.5) for j in range(n)]
                  for i in range(n)]
        d = self.d
        # para cada vértice, os clientes do mais perto ao mais longe
        self.proximos = [sorted((v for v in range(1, n) if v != i), key=lambda v, i=i: (d[i][v], v))
                         for i in range(n)]

    @property
    def clientes(self):
        return self.n - 1

    @classmethod
    def ler(cls, caminho_vrp, caminho_sol=None):
        caminho_vrp = Path(caminho_vrp)
        nome = caminho_vrp.stem
        dim = cap = None
        deposito = 1
        x = y = dem = None
        secao = ""
        for bruta in caminho_vrp.read_text(encoding="utf-8").splitlines():
            linha = bruta.strip()
            if not linha:
                continue
            if linha.startswith("EOF"):
                break
            if linha.endswith("SECTION"):
                secao = linha
                if x is None:
                    x, y, dem = [0.0] * dim, [0.0] * dim, [0] * dim
                continue
            if ":" in linha and not (linha[0].isdigit() or linha[0] == "-"):
                chave, valor = (t.strip() for t in linha.split(":", 1))
                chave = chave.upper()
                if chave == "NAME":
                    nome = valor
                elif chave == "DIMENSION":
                    dim = int(valor)
                elif chave == "CAPACITY":
                    cap = int(valor)
                elif chave == "EDGE_WEIGHT_TYPE" and valor != "EUC_2D":
                    raise ValueError(f"só EUC_2D é aceito: {valor}")
                continue
            p = linha.split()
            if secao == "NODE_COORD_SECTION":
                i = int(p[0]) - 1
                x[i], y[i] = float(p[1]), float(p[2])
            elif secao == "DEMAND_SECTION":
                dem[int(p[0]) - 1] = int(p[1])
            elif secao == "DEPOT_SECTION":
                v = int(p[0])
                if v > 0:
                    deposito = v
        if deposito != 1 or dem[0] != 0:
            raise ValueError("o depósito precisa ser o nó 1, com demanda 0")
        m = re.search(r"-k(\d+)", nome)
        frota = int(m.group(1)) if m else -(-sum(dem) // cap)
        otimo = -1
        if caminho_sol is None:
            caminho_sol = solucao_padrao(caminho_vrp)
        if caminho_sol is not None and Path(caminho_sol).exists():
            for linha in Path(caminho_sol).read_text(encoding="utf-8").splitlines():
                t = linha.strip()
                if t.lower().startswith("cost"):
                    otimo = round(float(t[4:].strip()))
        return cls(nome, cap, dem, x, y, frota, otimo)

    def ler_rotas(self, caminho_sol):
        """Rotas de um arquivo .sol da CVRPLIB (clientes numerados de 1 a n-1)."""
        rotas = []
        for linha in Path(caminho_sol).read_text(encoding="utf-8").splitlines():
            t = linha.strip()
            if t.startswith("Route"):
                rotas.append([int(v) for v in t.split(":", 1)[1].split()])
        return rotas


def solucao_padrao(caminho_vrp):
    """instancias/A/Instances/A-n32-k5.vrp -> instancias/A/Solutions/A-n32-k5.sol"""
    caminho_vrp = Path(caminho_vrp)
    pasta = caminho_vrp.parent
    if pasta.name == "Instances":
        return pasta.parent / "Solutions" / (caminho_vrp.stem + ".sol")
    return caminho_vrp.with_suffix(".sol")
