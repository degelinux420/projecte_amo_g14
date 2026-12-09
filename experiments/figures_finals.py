"""Genera les taules (LaTeX) i figures de l'informe final a partir dels JSON de resultats.

Ús:  python experiments/figures_finals.py
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARREL = Path(__file__).resolve().parents[1]
RES = ARREL / "resultats"
BLAU, TARONJA = "#257de0", "#f47230"     # paleta categòrica validada (slots 1 i 2)
TEXT, TEXT2, GRAELLA = "#191919", "#666666", "#e5e5e5"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
    "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRAELLA, "grid.linewidth": 0.6, "axes.axisbelow": True,
})


def num(x, dec=1):
    """Format català: coma decimal."""
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gap(valor, ref):
    return 100 * (valor - ref) / ref


def taula_e1(e1):
    files = []
    for clau, r in e1.items():
        _, inst, esc = clau.split("|")
        optim = r["milp_estat"] == "optimal"
        ref = r["milp_cost"] if optim else min(r.get("milp_cost", math.inf), r["sa_millor"])
        marca = "" if optim else "$^\\dagger$"
        nom_esc = "base" if esc == "base" else f"bateria ($E$ = {num(r['E'])})"
        files.append(
            f"{inst} & {nom_esc} & {num(ref)}{marca} & {num(r['milp_temps_s'])} & "
            f"{num(gap(r['cw_cost'], ref))} & {num(gap(r['cw_elim_cost'], ref))} & "
            f"{num(gap(r['sa_millor'], ref))} & {num(gap(r['sa_mitjana'], ref))} & {num(r['sa_temps_mitja_s'])} \\\\")
    cos = "\n".join(files)
    return rf"""\begin{{table}}[H]
\centering
\caption{{E1: exactitud de les heurístiques amb 25 clients. Els gaps són respecte de l'òptim del MILP, en \%; el recuit simulat dona la millor i la mitjana de 5 execucions. $^\dagger$El MILP no ha demostrat l'òptim en 180 s: la referència és la millor solució coneguda, que és la del recuit simulat.}}
\label{{tab:e1}}
\small
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{llrrrrrrr}}
\toprule
 & & \multicolumn{{2}}{{c}}{{MILP}} & \multicolumn{{2}}{{c}}{{Clarke-Wright}} & \multicolumn{{3}}{{c}}{{Recuit simulat}} \\
\cmidrule(lr){{3-4}}\cmidrule(lr){{5-6}}\cmidrule(lr){{7-9}}
Instància & Escenari & Òptim & Temps (s) & Sol & + elim. & Millor & Mitjana & Temps (s) \\
\midrule
{cos}
\bottomrule
\end{{tabular}}
\end{{table}}
"""


def taula_e2(e2):
    files = []
    for clau, r in e2.items():
        _, n, esc = clau.split("|")
        cota = r.get("milp_cota")
        milp = r.get("milp_cost")
        estat = "òptim" if r["milp_estat"] == "optimal" else "límit"
        milp_txt = f"{num(milp)}" if milp is not None else "--"
        gap_milp = f"{num(r['milp_gap_pct'])}" if milp is not None else "--"
        # Mateixa definició que el gap del solver: (solució - cota) / solució
        gap_sa_cota = num(100 * (r["sa_millor"] - cota) / r["sa_millor"]) if cota else "--"
        nom_esc = "base" if esc == "base" else f"bateria ({num(r['E'])})"
        files.append(f"{n} & {nom_esc} & {r['n_binaries']} & {milp_txt} & {num(cota) if cota else '--'} & {gap_milp} & "
                     f"{num(r['milp_temps_s'])} ({estat}) & {num(r['sa_millor'])} & {gap_sa_cota} & {num(r['sa_temps_mitja_s'])} \\\\")
    cos = "\n".join(files)
    return rf"""\begin{{table}}[H]
\centering
\caption{{E2: escalabilitat (RC101). ``Gap'' és la distància a la cota inferior del solver, en \%: com més petit, més segur que la solució és bona. Límit de temps del MILP: 300 s.}}
\label{{tab:e2}}
\small
\setlength{{\tabcolsep}}{{3pt}}
\begin{{tabular}}{{rlrrrrlrrr}}
\toprule
 & & & \multicolumn{{4}}{{c}}{{MILP}} & \multicolumn{{3}}{{c}}{{Recuit simulat}} \\
\cmidrule(lr){{4-7}}\cmidrule(lr){{8-10}}
$n$ & Escenari & Binàries & Cost & Cota & Gap & Temps (s) & Millor & Gap & Temps (s) \\
\midrule
{cos}
\bottomrule
\end{{tabular}}
\end{{table}}
"""


def figura_e2(e2):
    """Diferència del recuit simulat respecte de la millor solució del MILP en 300 s."""
    ns = sorted({int(k.split("|")[1]) for k in e2})
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.axhline(0, color=TEXT2, lw=1)
    for esc, col, nom, dy in [("base", BLAU, "Escenari base", 0), ("bateria", TARONJA, "Amb bateria", 0)]:
        xs = [n for n in ns if f"E2|{n}|{esc}" in e2]
        ys = [100 * (e2[f"E2|{n}|{esc}"]["sa_millor"] - e2[f"E2|{n}|{esc}"]["milp_cost"])
              / e2[f"E2|{n}|{esc}"]["milp_cost"] for n in xs]
        ax.plot(xs, ys, "-o", color=col, lw=2, ms=5)
        ax.text(xs[-1] + 3, ys[-1], nom, color=TEXT, fontsize=8, va="center")
    ax.text(ns[0] - 3, -4.95, "per sota de 0: el recuit simulat troba una solució millor que el MILP",
            fontsize=7.5, color=TEXT2)
    ax.set_xticks(ns)
    ax.set_xlim(ns[0] - 5, ns[-1] + 30)
    ax.set_ylim(-5.3, 4)
    ax.set_xlabel("Nombre de clients")
    ax.set_ylabel("Recuit simulat vs MILP (%)")
    fig.tight_layout()
    fig.savefig(str(RES / "fig_E2_qualitat.pdf"))
    fig.savefig(str(RES / "fig_E2_qualitat.png"), dpi=150)


def figura_e3(e3):
    ordre = [120, 130, 145, 160, 180, "inf"]
    etiquetes = ["120", "130", "145", "160", "180", "∞"]
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    for zona, col, nom in [("sense_odd", BLAU, "Sense zona prohibida"), ("odd", TARONJA, "Amb zona prohibida")]:
        xs, ys, vs = [], [], []
        for k, E in enumerate(ordre):
            clau = f"E3|{zona}|{E if E != 'inf' else 'inf'}"
            r = e3.get(clau)
            if r and "cost" in r:
                xs.append(k); ys.append(r["cost"]); vs.append(r["vehicles"])
        ax.plot(xs, ys, "-o", color=col, lw=2, ms=5, label=nom)
        desplacament = 8 if zona == "odd" else -15
        for x, y, v in zip(xs, ys, vs):
            ax.annotate(f"{v}", (x, y), textcoords="offset points", xytext=(0, desplacament),
                        ha="center", fontsize=7.5, color=TEXT2)
    ax.set_xticks(range(len(ordre)))
    ax.set_xticklabels(etiquetes)
    ax.set_xlabel("Energia útil de la bateria $E$")
    ax.set_ylabel("Cost total")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    tots = [r["cost"] for r in e3.values() if "cost" in r]
    ax.set_ylim(min(tots) - 70, max(tots) + 60)
    fig.tight_layout()
    fig.savefig(str(RES / "fig_E3_bateria.pdf"))
    fig.savefig(str(RES / "fig_E3_bateria.png"), dpi=150)


def main():
    e1 = json.loads((RES / "experiments_E1.json").read_text())
    e2 = json.loads((RES / "experiments_E2.json").read_text())
    e3 = json.loads((RES / "experiments_E3.json").read_text())
    (RES / "taula_E1.tex").write_text(taula_e1(e1))
    (RES / "taula_E2.tex").write_text(taula_e2(e2))
    figura_e2(e2)
    figura_e3(e3)
    print("Taules i figures generades a", RES)


if __name__ == "__main__":
    main()
