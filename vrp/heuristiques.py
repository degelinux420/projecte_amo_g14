"""Heurístiques per al VRP autònom: Clarke-Wright (construcció) i recuit simulat (millora).

Totes dues treballen amb solucions factibles: cada moviment es comprova amb
`ruta_factible`, que aplica les mateixes regles que el model (capacitat,
finestres horàries amb espera, bateria i distàncies dins l'ODD).
"""
import math
import random
import time


# ----------------------------------------------------------------------------
# Avaluació de rutes
# ----------------------------------------------------------------------------

def ruta_factible(inst, ruta):
    """ruta = llista de clients (sense el dipòsit). Retorna (factible, distància)."""
    if not ruta:
        return True, 0.0
    if sum(inst.q[i] for i in ruta) > inst.Q + 1e-9:
        return False, math.inf
    t = energia = dist = 0.0
    anterior = 0
    for j in ruta:
        d = inst.d(anterior, j)
        if d == math.inf:
            return False, math.inf
        t += (inst.s[anterior] if anterior != 0 else 0.0) + inst.t(anterior, j)
        if t > inst.b[j] + 1e-9:
            return False, math.inf
        t = max(t, inst.a[j])
        energia += inst.e(anterior, j)
        if energia > inst.E + 1e-9:
            return False, math.inf
        dist += d
        anterior = j
    d = inst.d(anterior, 0)
    t += inst.s[anterior] + inst.t(anterior, 0)
    energia += inst.e(anterior, 0)
    if d == math.inf or t > inst.H + 1e-9 or energia > inst.E + 1e-9:
        return False, math.inf
    return True, dist + d


def cost_solucio(inst, rutes):
    total = 0.0
    for r in rutes:
        ok, d = ruta_factible(inst, r)
        if not ok:
            return math.inf
        total += inst.c * d
    return total + inst.f * sum(1 for r in rutes if r)


def amb_diposit(rutes):
    """Format del verificador: [0, ..., 0]."""
    return [[0] + r + [0] for r in rutes if r]


# ----------------------------------------------------------------------------
# Clarke-Wright (versió paral·lela, només fusions final-inici per les finestres)
# ----------------------------------------------------------------------------

def clarke_wright(inst):
    t0 = time.perf_counter()
    rutes = {i: [i] for i in inst.clients}      # id de ruta -> clients
    ruta_de = {i: i for i in inst.clients}       # client -> id de ruta
    for i in inst.clients:
        if not ruta_factible(inst, [i])[0]:
            raise ValueError(f"El client {i} no es pot servir ni amb una ruta pròpia")

    estalvis = []
    for i in inst.clients:
        for j in inst.clients:
            if i != j and inst.d(i, j) < math.inf:
                s = inst.d(i, 0) + inst.d(0, j) - inst.d(i, j)
                estalvis.append((s, i, j))
    estalvis.sort(reverse=True)

    for s, i, j in estalvis:
        # Fusionar dues rutes sempre estalvia el cost fix f; amb f > 0 té sentit
        # fins i tot si l'estalvi de distància és lleugerament negatiu.
        if inst.c * s + inst.f <= 0:
            continue
        ri, rj = ruta_de[i], ruta_de[j]
        if ri == rj:
            continue
        if rutes[ri][-1] != i or rutes[rj][0] != j:
            continue
        nova = rutes[ri] + rutes[rj]
        if ruta_factible(inst, nova)[0]:
            rutes[ri] = nova
            for k in rutes[rj]:
                ruta_de[k] = ri
            del rutes[rj]

    sol = list(rutes.values())
    return {"rutes": sol, "cost": cost_solucio(inst, sol), "temps_s": time.perf_counter() - t0}


# ----------------------------------------------------------------------------
# Eliminació de rutes (cerca local)
# ----------------------------------------------------------------------------

def _millor_insercio(inst, rutes, client, excloure):
    """Millor posició factible per al client fora de la ruta `excloure`."""
    millor = (math.inf, None, None)
    for k, r in enumerate(rutes):
        if k == excloure:
            continue
        _, base = ruta_factible(inst, r)
        for pos in range(len(r) + 1):
            nova = r[:pos] + [client] + r[pos:]
            ok, d = ruta_factible(inst, nova)
            if ok and d - base < millor[0]:
                millor = (d - base, k, pos)
    return millor


def eliminar_rutes(inst, rutes):
    """Intenta buidar rutes (de la més curta a la més llarga) reinserint-ne els clients."""
    rutes = [r[:] for r in rutes if r]
    millora = True
    while millora:
        millora = False
        for k in sorted(range(len(rutes)), key=lambda k: len(rutes[k])):
            prova = [r[:] for r in rutes]
            for client in rutes[k]:
                increment, desti, pos = _millor_insercio(inst, prova, client, k)
                if desti is None:
                    break
                prova[desti] = prova[desti][:pos] + [client] + prova[desti][pos:]
            else:
                prova[k] = []
                prova = [r for r in prova if r]
                if cost_solucio(inst, prova) < cost_solucio(inst, rutes) - 1e-9:
                    rutes, millora = prova, True
                    break
    return rutes


# ----------------------------------------------------------------------------
# Recuit simulat
# ----------------------------------------------------------------------------

def _veinat(rutes, rng):
    """Proposa un moviment aleatori. Retorna (índexs de rutes tocades, rutes noves) o None."""
    no_buides = [k for k, r in enumerate(rutes) if r]
    tipus = rng.random()
    if tipus < 0.5:                                   # recol·locar un client
        a = rng.choice(no_buides)
        pos = rng.randrange(len(rutes[a]))
        client = rutes[a][pos]
        b = rng.randrange(len(rutes) + 1)             # len(rutes) = ruta nova
        nova_a = rutes[a][:pos] + rutes[a][pos + 1:]
        if b == a:
            desti = nova_a
            ins = rng.randrange(len(desti) + 1)
            return [a], [desti[:ins] + [client] + desti[ins:]]
        desti = rutes[b] if b < len(rutes) else []
        ins = rng.randrange(len(desti) + 1)
        return [a, b], [nova_a, desti[:ins] + [client] + desti[ins:]]
    if tipus < 0.8:                                   # intercanviar dos clients
        if len(no_buides) < 2:
            return None
        a, b = rng.sample(no_buides, 2)
        i, j = rng.randrange(len(rutes[a])), rng.randrange(len(rutes[b]))
        na, nb = rutes[a][:], rutes[b][:]
        na[i], nb[j] = nb[j], na[i]
        return [a, b], [na, nb]
    # 2-opt*: intercanviar les cues de dues rutes
    if len(no_buides) < 2:
        return None
    a, b = rng.sample(no_buides, 2)
    i, j = rng.randrange(len(rutes[a]) + 1), rng.randrange(len(rutes[b]) + 1)
    return [a, b], [rutes[a][:i] + rutes[b][j:], rutes[b][:j] + rutes[a][i:]]


def recuit_simulat(inst, inicial, iteracions=60000, t_inicial=None, t_final=0.05, llavor=0):
    """Recuit simulat sobre solucions factibles. Retorna la millor solució trobada."""
    rng = random.Random(llavor)
    t0 = time.perf_counter()
    rutes = [r[:] for r in inicial]
    cost_ruta = [inst.c * ruta_factible(inst, r)[1] + (inst.f if r else 0) for r in rutes]
    actual = sum(cost_ruta)
    millor, millor_rutes = actual, [r[:] for r in rutes]
    if t_inicial is None:
        t_inicial = 0.02 * actual / max(1, len(inst.clients)) * 10
    alfa = (t_final / t_inicial) ** (1.0 / iteracions)
    T = t_inicial
    acceptats = 0
    for it in range(iteracions):
        if it % 20000 == 0:
            rutes = eliminar_rutes(inst, rutes)
            cost_ruta = [inst.c * ruta_factible(inst, r)[1] + inst.f for r in rutes]
            actual = sum(cost_ruta)
            if actual < millor - 1e-9:
                millor, millor_rutes = actual, [r[:] for r in rutes]
        mov = _veinat(rutes, rng)
        T *= alfa
        if mov is None:
            continue
        idx, noves = mov
        nous_costos = []
        ok = True
        for r in noves:
            f, d = ruta_factible(inst, r)
            if not f:
                ok = False
                break
            nous_costos.append(inst.c * d + (inst.f if r else 0))
        if not ok:
            continue
        vell = sum(cost_ruta[k] if k < len(rutes) else 0.0 for k in idx)
        delta = sum(nous_costos) - vell
        if delta <= 0 or rng.random() < math.exp(-delta / T):
            for k, r, c in zip(idx, noves, nous_costos):
                if k == len(rutes):
                    rutes.append(r)
                    cost_ruta.append(c)
                else:
                    rutes[k], cost_ruta[k] = r, c
            actual += delta
            acceptats += 1
            if actual < millor - 1e-9:
                millor, millor_rutes = actual, [r[:] for r in rutes if r]
            if len(rutes) > 2 * len(inst.clients):          # neteja de rutes buides
                parells = [(r, c) for r, c in zip(rutes, cost_ruta) if r]
                rutes = [r for r, _ in parells]
                cost_ruta = [c for _, c in parells]
    millor_rutes = eliminar_rutes(inst, [r for r in millor_rutes if r])
    return {"rutes": millor_rutes, "cost": cost_solucio(inst, millor_rutes),
            "temps_s": time.perf_counter() - t0, "acceptats": acceptats}
