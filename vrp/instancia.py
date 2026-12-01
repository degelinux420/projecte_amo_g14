"""Lectura d'instàncies de Solomon i construcció dels paràmetres del model.

Convenció de Solomon: distància euclidiana i temps de viatge = distància.
"""
from dataclasses import dataclass, field
import math


@dataclass
class Instancia:
    nom: str
    coords: dict          # node -> (x, y); el node 0 és el dipòsit
    q: dict               # demanda per client
    a: dict               # obertura de la finestra
    b: dict               # tancament de la finestra
    s: dict               # temps de servei
    Q: float              # capacitat del vehicle
    K: int                # vehicles disponibles
    H: float              # hora límit de tornada al dipòsit
    E: float = math.inf   # energia útil de la bateria
    beta: float = 1.0     # consum per unitat de distància
    c: float = 1.0        # cost per unitat de distància
    f: float = 0.0        # cost fix per vehicle
    zona_prohibida: tuple = None   # (xmin, ymin, xmax, ymax) o None
    arcs: list = field(default_factory=list)
    dist: dict = field(default_factory=dict)   # camí més curt dins l'ODD

    @property
    def clients(self):
        return [i for i in self.coords if i != 0]

    @property
    def nodes(self):
        return list(self.coords)

    def d(self, i, j):
        if self.dist:
            return self.dist[i, j]
        (x1, y1), (x2, y2) = self.coords[i], self.coords[j]
        return math.hypot(x1 - x2, y1 - y2)

    def t(self, i, j):
        return self.d(i, j)

    def e(self, i, j):
        return self.beta * self.d(i, j)


def llegir_solomon(ruta, n_clients=None):
    """Llegeix un fitxer de Solomon i en retorna els n primers clients."""
    with open(ruta) as fh:
        linies = [l.split() for l in fh if l.strip()]
    nom = linies[0][0]
    K, Q = int(linies[3][0]), float(linies[3][1])
    files = [l for l in linies if l[0].isdigit() and len(l) == 7]
    coords, q, a, b, s = {}, {}, {}, {}, {}
    for f in files:
        i = int(f[0])
        if n_clients is not None and i > n_clients:
            break
        coords[i] = (float(f[1]), float(f[2]))
        q[i], a[i], b[i], s[i] = map(float, f[3:7])
    H = b[0]
    inst = Instancia(nom=nom, coords=coords, q=q, a=a, b=b, s=s, Q=Q, K=K, H=H)
    construir_arcs(inst)
    return inst


def _segment_talla_rectangle(p, r, rect):
    """Cert si el segment p-r travessa el rectangle (Liang-Barsky)."""
    xmin, ymin, xmax, ymax = rect
    x0, y0 = p
    dx, dy = r[0] - x0, r[1] - y0
    t0, t1 = 0.0, 1.0
    for pk, qk in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        if pk == 0:
            if qk < 0:
                return False
        else:
            t = qk / pk
            if pk < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def cami_minim_odd(p, r, rect):
    """Longitud del camí més curt de p a r que no travessa l'interior del rectangle.

    Graf de visibilitat amb els 4 vèrtexs del rectangle i Dijkstra.
    Retorna (longitud, punts del camí).
    """
    eps = 1e-9
    interior = (rect[0] + eps, rect[1] + eps, rect[2] - eps, rect[3] - eps)
    punts = [p, r, (rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])]

    def visible(u, v):
        return not _segment_talla_rectangle(u, v, interior)

    n = len(punts)
    distancia = [math.inf] * n
    previ = [None] * n
    distancia[0] = 0.0
    pendents = set(range(n))
    while pendents:                               # Dijkstra (n = 6, no cal heap)
        u = min(pendents, key=lambda k: distancia[k])
        pendents.remove(u)
        if u == 1 or distancia[u] == math.inf:
            break
        for v in pendents:
            if visible(punts[u], punts[v]):
                nd = distancia[u] + math.dist(punts[u], punts[v])
                if nd < distancia[v]:
                    distancia[v], previ[v] = nd, u
    cami, k = [], 1
    while k is not None:
        cami.append(punts[k])
        k = previ[k]
    return distancia[1], cami[::-1]


def construir_arcs(inst):
    """Conjunt A i distàncies d_ij dins l'ODD.

    Sense zona prohibida, d_ij és la distància euclidiana. Amb zona, d_ij és el
    camí més curt que la rodeja (els vehicles no la poden travessar).
    """
    inst.dist = {}
    inst.camins = {}
    for i in inst.nodes:
        for j in inst.nodes:
            if i == j:
                continue
            pi, pj = inst.coords[i], inst.coords[j]
            if inst.zona_prohibida and _segment_talla_rectangle(pi, pj, inst.zona_prohibida):
                inst.dist[i, j], inst.camins[i, j] = cami_minim_odd(pi, pj, inst.zona_prohibida)
            else:
                inst.dist[i, j], inst.camins[i, j] = math.dist(pi, pj), [pi, pj]
    arcs = []
    for i in inst.nodes:
        for j in inst.nodes:
            if i == j or inst.dist[i, j] == math.inf:
                continue
            # Preprocés estàndard: si sortint de i el més aviat possible
            # s'arriba a j després que tanqui la finestra, l'arc és inútil.
            if i != 0 and j != 0 and inst.a[i] + inst.s[i] + inst.t(i, j) > inst.b[j]:
                continue
            arcs.append((i, j))
    inst.arcs = arcs
    return arcs
