"""Exemple numèric de l'informe inicial: Solomon RC101, 25 clients, 4 escenaris.

Executar des de l'arrel del repositori:  python experiments/exemple_inicial.py
"""
import json
import math
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ARREL))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from vrp.instancia import llegir_solomon, construir_arcs
from vrp.model import resoldre
from vrp.verificar import verificar

N_CLIENTS = 25
COST_FIX = 50.0                      # cost fix per vehicle (unitats de cost)
BATERIA = 105.0                      # energia útil E (beta = 1: 1 unitat per unitat de distància)
ZONA = (30.0, 22.0, 50.0, 32.0)      # zona fora de l'ODD (xmin, ymin, xmax, ymax)

ESCENARIS = {
    "S1": ("VRPTW base", math.inf, None),
    "S2": ("+ ODD", math.inf, ZONA),
    "S3": ("+ bateria", BATERIA, None),
    "S4": ("+ bateria + ODD", BATERIA, ZONA),
}


def instancia(E, zona):
    inst = llegir_solomon(ARREL / "dades" / "RC101.txt", N_CLIENTS)
    inst.f, inst.E, inst.zona_prohibida = COST_FIX, E, zona
    construir_arcs(inst)
    return inst


def main():
    resultats, instancies = {}, {}
    for clau, (nom, E, zona) in ESCENARIS.items():
        inst = instancia(E, zona)
        milp = resoldre(inst, temps_limit=600)
        lp = resoldre(inst, relaxacio=True)
        v = verificar(inst, milp["rutes"])
        assert v["valida"], v["errors"]
        assert abs(v["cost"] - milp["objectiu"]) < 1e-4
        gap = 100 * (milp["objectiu"] - lp["objectiu"]) / milp["objectiu"]
        resultats[clau] = {
            "escenari": nom, "estat": milp["estat"], "cost": round(milp["objectiu"], 1),
            "distancia": round(v["distancia"], 1), "vehicles": v["vehicles"],
            "cota_lp": round(lp["objectiu"], 1), "gap_lp_pct": round(gap, 1),
            "temps_s": round(milp["temps_s"], 1), "n_binaries": milp["n_binaries"],
            "n_restriccions": milp["n_restriccions"],
            "energia_max": round(max(d["energia"] for d in v["detall"]), 1),
            "rutes": milp["rutes"],
        }
        instancies[clau] = inst
        print(clau, {k: x for k, x in resultats[clau].items() if k != "rutes"}, flush=True)

    sortida = ARREL / "resultats"
    sortida.mkdir(exist_ok=True)
    (sortida / "exemple_inicial.json").write_text(json.dumps(resultats, indent=2, ensure_ascii=False))
    dibuixar(resultats, instancies, sortida / "rutes_exemple.pdf")


def dibuixar(resultats, instancies, fitxer):
    colors = ["#1b6ca8", "#d1495b", "#edae49", "#00798c", "#66a182", "#8d6a9f", "#30343f"]
    fig, eixos = plt.subplots(2, 2, figsize=(6.6, 8.4), sharex=True, sharey=True)
    for ax, (clau, res) in zip(eixos.flat, resultats.items()):
        inst = instancies[clau]
        if inst.zona_prohibida:
            x0, y0, x1, y1 = inst.zona_prohibida
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#bbbbbb",
                                   edgecolor="#555555", hatch="//", alpha=0.6, label="Fora de l'ODD"))
        for k, ruta in enumerate(res["rutes"]):
            col = colors[k % len(colors)]
            for i, j in zip(ruta[:-1], ruta[1:]):
                cami = inst.camins[i, j]
                ax.plot([p[0] for p in cami], [p[1] for p in cami], "-", color=col, lw=1.6)
        xs = [inst.coords[i][0] for i in inst.clients]
        ys = [inst.coords[i][1] for i in inst.clients]
        ax.scatter(xs, ys, s=18, color="#222222", zorder=3)
        ax.scatter(*inst.coords[0], marker="s", s=70, color="black", zorder=4)
        ax.set_title(f"{clau}: {res['escenari']}\ncost {res['cost']:.1f} · {res['vehicles']} vehicles",
                     fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlim(-3, 53)
        ax.grid(alpha=0.3)

    for ax in eixos[1]:
        ax.set_xlabel("x")
    for ax in eixos[:, 0]:
        ax.set_ylabel("y")
    from matplotlib.lines import Line2D
    llegenda = [Line2D([], [], marker="s", ls="", color="black", label="Dipòsit"),
                Line2D([], [], marker="o", ls="", ms=4, color="#222222", label="Client"),
                Rectangle((0, 0), 1, 1, facecolor="#bbbbbb", edgecolor="#555555", hatch="//",
                          alpha=0.6, label="Zona fora de l'ODD"),
                Line2D([], [], color="#555555", label="Ruta (un color per vehicle)")]
    fig.legend(handles=llegenda, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(str(fitxer), format="pdf")
    fig.savefig(str(fitxer.with_suffix(".png")), format="png", dpi=130)


def nomes_figura():
    """Redibuixa la figura a partir dels resultats desats, sense tornar a resoldre."""
    sortida = ARREL / "resultats"
    resultats = json.loads((sortida / "exemple_inicial.json").read_text())
    instancies = {c: instancia(E, z) for c, (_, E, z) in ESCENARIS.items()}
    dibuixar(resultats, instancies, sortida / "rutes_exemple.pdf")


if __name__ == "__main__":
    if "--nomes-figura" in sys.argv:
        nomes_figura()
    else:
        main()
