"""Experiments de la fase final.

E1 Exactitud      25 clients, 5 instàncies de Solomon, escenaris base i bateria:
                  MILP (òptim o millor cota) vs Clarke-Wright vs recuit simulat.
E2 Escalabilitat  RC101 amb 25, 50, 75 i 100 clients, escenaris base i bateria:
                  MILP amb límit de temps vs heurístiques.
E3 Sensibilitat   RC101 amb 100 clients: cost i vehicles segons la bateria E,
                  amb i sense zona fora de l'ODD (recuit simulat, 4 execucions per nivell).

Els resultats es desen a resultats/experiments_<bloc>.json a mesura que s'obtenen;
si l'script s'interromp, en tornar-lo a executar continua on s'havia quedat.

Ús:  python experiments/experiments_finals.py [E1] [E2] [E3]
"""
import json
import math
import statistics
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ARREL))

from vrp.instancia import llegir_solomon, construir_arcs
from vrp.model import resoldre
from vrp.heuristiques import (clarke_wright, recuit_simulat, eliminar_rutes,
                              cost_solucio, ruta_factible, amb_diposit)
from vrp.verificar import verificar

COST_FIX = 50.0
LLAVORS = range(5)
RESULTATS = ARREL / "resultats"
FITXER = None   # resultats/experiments_<bloc>.json, un fitxer per bloc


def carregar():
    return json.loads(FITXER.read_text()) if FITXER.exists() else {}


def desar(res):
    RESULTATS.mkdir(exist_ok=True)
    FITXER.write_text(json.dumps(res, indent=1, ensure_ascii=False))


def instancia(nom, n, E=math.inf, zona=None):
    inst = llegir_solomon(ARREL / "dades" / f"{nom}.txt", n)
    inst.f, inst.E, inst.zona_prohibida = COST_FIX, E, zona
    construir_arcs(inst)
    return inst


def bateria_per(inst, rutes_base):
    """E = 85% de la ruta més llarga de la solució base, sense deixar cap client inaccessible."""
    llarga = max(ruta_factible(inst, r)[1] for r in rutes_base)
    anada_tornada = max(inst.d(0, i) + inst.d(i, 0) for i in inst.clients)
    return round(max(0.85 * llarga, 1.02 * anada_tornada), 1)


def heuristiques(inst, iteracions):
    cw = clarke_wright(inst)
    elim = eliminar_rutes(inst, cw["rutes"])
    sa = []
    for s in LLAVORS:
        r = recuit_simulat(inst, cw["rutes"], iteracions=iteracions, t_inicial=50, llavor=s)
        v = verificar(inst, amb_diposit(r["rutes"]))
        assert v["valida"], v["errors"]
        sa.append(r)
    millor = min(sa, key=lambda r: r["cost"])
    return {
        "cw_cost": round(cw["cost"], 2), "cw_vehicles": len(cw["rutes"]), "cw_temps_s": round(cw["temps_s"], 3),
        "cw_elim_cost": round(cost_solucio(inst, elim), 2),
        "sa_costos": [round(r["cost"], 2) for r in sa],
        "sa_millor": round(millor["cost"], 2), "sa_mitjana": round(statistics.mean(r["cost"] for r in sa), 2),
        "sa_vehicles": len(millor["rutes"]), "sa_temps_mitja_s": round(statistics.mean(r["temps_s"] for r in sa), 2),
        "sa_rutes": millor["rutes"],
    }


def milp(inst, limit):
    r = resoldre(inst, temps_limit=limit)
    sortida = {"milp_estat": r["estat"], "milp_temps_s": round(r["temps_s"], 1),
               "n_binaries": r["n_binaries"], "n_restriccions": r["n_restriccions"]}
    if "objectiu" in r:
        v = verificar(inst, r["rutes"])
        assert v["valida"], v["errors"]
        sortida.update({"milp_cost": round(r["objectiu"], 2), "milp_cota": round(r["cota"], 2),
                        "milp_gap_pct": round(100 * (r["objectiu"] - r["cota"]) / r["objectiu"], 2),
                        "milp_vehicles": len(r["rutes"])})
    return sortida


def e1(res):
    for nom in ["C101", "R101", "R201", "RC101", "RC201"]:
        base = instancia(nom, 25)
        clau = f"E1|{nom}|base"
        if clau not in res:
            res[clau] = {**milp(base, 180), **heuristiques(base, 200_000)}
            desar(res); print(clau, {k: v for k, v in res[clau].items() if k != "sa_rutes"}, flush=True)
        E = bateria_per(base, res[clau]["sa_rutes"])
        clau_b = f"E1|{nom}|bateria"
        if clau_b not in res:
            inst = instancia(nom, 25, E=E)
            res[clau_b] = {"E": E, **milp(inst, 180), **heuristiques(inst, 200_000)}
            desar(res); print(clau_b, {k: v for k, v in res[clau_b].items() if k != "sa_rutes"}, flush=True)


def e2(res):
    for n in [25, 50, 75, 100]:
        base = instancia("RC101", n)
        it = 200_000 * n // 25
        clau = f"E2|{n}|base"
        if clau not in res:
            res[clau] = {**milp(base, 300), **heuristiques(base, it)}
            desar(res); print(clau, {k: v for k, v in res[clau].items() if k != "sa_rutes"}, flush=True)
        E = bateria_per(base, res[clau]["sa_rutes"])
        clau_b = f"E2|{n}|bateria"
        if clau_b not in res:
            inst = instancia("RC101", n, E=E)
            res[clau_b] = {"E": E, **milp(inst, 300), **heuristiques(inst, it)}
            desar(res); print(clau_b, {k: v for k, v in res[clau_b].items() if k != "sa_rutes"}, flush=True)


ZONA_100 = (32.0, 17.0, 48.0, 24.0)   # sense cap client a dins en la instància de 100 clients


def e3(res):
    """Sensibilitat a la bateria i a l'ODD amb 100 clients (recuit simulat).

    Una configuració més restrictiva (bateria més petita o amb zona prohibida) té un
    conjunt factible més petit i distàncies més llargues, així que les seves solucions
    són factibles, i no més cares, en les configuracions menys restrictives. Per
    respectar aquesta propietat malgrat el soroll de l'heurística, cada configuració
    arrenca de Clarke-Wright (3 llavors) i també de la millor solució de cada
    configuració més restrictiva ja resolta.
    """
    bateries = [120, 130, 145, 160, 180, math.inf]
    configs = [(ZONA_100, E) for E in bateries] + [(None, E) for E in bateries]
    millors = {}                                   # (zona?, E) -> rutes
    for zona, E in configs:
        clau = f"E3|{'odd' if zona else 'sense_odd'}|{E}"
        inst = instancia("RC101", 100, E=E, zona=zona)
        try:
            cw = clarke_wright(inst)
        except ValueError as err:          # algun client no és accessible amb aquesta bateria
            res[clau] = {"E": E, "zona": zona is not None, "infactible": str(err)}
            desar(res); print(clau, res[clau], flush=True)
            continue
        mes_restrictives = [r for (z2, E2), r in millors.items()
                            if E2 <= E and (z2 or zona is None) and (z2, E2) != (zona is not None, E)]
        inicials = [cw["rutes"]] * 3
        if mes_restrictives:
            inicials.append(min(mes_restrictives, key=lambda r: cost_solucio(inst, r)))
        sa = [recuit_simulat(inst, ini, iteracions=1_000_000, t_inicial=50, llavor=s)
              for s, ini in enumerate(inicials)]
        millor = min(sa, key=lambda r: r["cost"])
        v = verificar(inst, amb_diposit(millor["rutes"]))
        assert v["valida"], v["errors"]
        millors[(zona is not None, E)] = millor["rutes"]
        res[clau] = {"E": None if E == math.inf else E, "zona": zona is not None,
                     "cost": round(millor["cost"], 2), "distancia": round(v["distancia"], 2),
                     "vehicles": v["vehicles"], "costos_execucions": [round(r["cost"], 2) for r in sa],
                     "arrenca_de_mes_restrictiva": bool(mes_restrictives)}
        desar(res); print(clau, res[clau], flush=True)


if __name__ == "__main__":
    for b in sys.argv[1:] or ["E1", "E2", "E3"]:
        FITXER = RESULTATS / f"experiments_{b}.json"
        {"E1": e1, "E2": e2, "E3": e3}[b](carregar())
