"""Comprovació independent de solucions: no fa servir el model, simula les rutes."""
import math
from .instancia import _segment_talla_rectangle


def verificar(inst, rutes, tol=1e-6):
    errors = []
    visitats = [n for r in rutes for n in r[1:-1]]
    if sorted(visitats) != sorted(inst.clients):
        errors.append("No tots els clients es visiten exactament una vegada")
    if len(rutes) > inst.K:
        errors.append(f"S'utilitzen {len(rutes)} vehicles i només n'hi ha {inst.K}")
    dist_total = 0.0
    detall = []
    for r in rutes:
        if r[0] != 0 or r[-1] != 0:
            errors.append(f"La ruta {r} no comença i acaba al dipòsit")
        carrega = sum(inst.q[i] for i in r[1:-1])
        if carrega > inst.Q + tol:
            errors.append(f"Ruta {r}: càrrega {carrega} > Q = {inst.Q}")
        t, energia, dist = 0.0, 0.0, 0.0
        for i, j in zip(r[:-1], r[1:]):
            if inst.zona_prohibida:
                z = inst.zona_prohibida
                interior = (z[0] + 1e-6, z[1] + 1e-6, z[2] - 1e-6, z[3] - 1e-6)
                cami = inst.camins[i, j]
                if any(_segment_talla_rectangle(u, v, interior) for u, v in zip(cami[:-1], cami[1:])):
                    errors.append(f"Ruta {r}: el tram ({i},{j}) travessa la zona prohibida")
                llarg = sum(math.dist(u, v) for u, v in zip(cami[:-1], cami[1:]))
                if abs(llarg - inst.d(i, j)) > 1e-6:
                    errors.append(f"Ruta {r}: d({i},{j}) no coincideix amb el camí")
            t += (inst.s[i] if i != 0 else 0) + inst.t(i, j)
            energia += inst.e(i, j)
            dist += inst.d(i, j)
            if j != 0:
                t = max(t, inst.a[j])           # espera si arriba aviat
                if t > inst.b[j] + tol:
                    errors.append(f"Ruta {r}: arriba tard al client {j} ({t:.1f} > {inst.b[j]})")
        if t > inst.H + tol:
            errors.append(f"Ruta {r}: torna al dipòsit a {t:.1f} > H = {inst.H}")
        if energia > inst.E + tol:
            errors.append(f"Ruta {r}: energia {energia:.1f} > E = {inst.E:.1f}")
        dist_total += dist
        detall.append({"ruta": r, "carrega": carrega, "distancia": dist,
                       "energia": energia, "tornada": t})
    cost = inst.c * dist_total + inst.f * len(rutes)
    return {"valida": not errors, "errors": errors, "cost": cost,
            "distancia": dist_total, "vehicles": len(rutes), "detall": detall}
