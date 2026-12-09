"""Model MILP de l'informe inicial (restriccions R1-R15) implementat en Pyomo."""
import math
import time
import pyomo.environ as pyo


def construir_model(inst, relaxacio=False):
    m = pyo.ConcreteModel(name=f"VRP autonom - {inst.nom}")
    C = inst.clients
    A = inst.arcs
    m.A = pyo.Set(initialize=A, dimen=2)
    m.C = pyo.Set(initialize=C)

    domini = pyo.UnitInterval if relaxacio else pyo.Binary
    m.x = pyo.Var(m.A, domain=domini)
    m.u = pyo.Var(m.C, bounds=lambda m, i: (inst.q[i], inst.Q))           # R5
    bateria = inst.E < math.inf
    if bateria:
        m.y = pyo.Var(m.C, bounds=(0, inst.E))                               # R9
    m.tau = pyo.Var(m.C, bounds=lambda m, i: (inst.a[i], inst.b[i]))      # R12

    surt = {i: [j for (k, j) in A if k == i] for i in inst.nodes}
    entra = {j: [i for (i, k) in A if k == j] for j in inst.nodes}
    arcs_clients = [(i, j) for (i, j) in A if i != 0 and j != 0]

    # Funció objectiu (FO)
    m.obj = pyo.Objective(
        expr=sum(inst.c * inst.d(i, j) * m.x[i, j] for (i, j) in A)
        + inst.f * sum(m.x[0, j] for j in surt[0]),
        sense=pyo.minimize)

    # R1-R2: visita única
    m.R1 = pyo.Constraint(m.C, rule=lambda m, i: sum(m.x[i, j] for j in surt[i]) == 1)
    m.R2 = pyo.Constraint(m.C, rule=lambda m, j: sum(m.x[i, j] for i in entra[j]) == 1)
    # R3: flota limitada
    m.R3 = pyo.Constraint(expr=sum(m.x[0, j] for j in surt[0]) <= inst.K)

    # R4: capacitat i eliminació de subcicles
    m.R4 = pyo.Constraint(arcs_clients, rule=lambda m, i, j:
                          m.u[j] >= m.u[i] + inst.q[j] - inst.Q * (1 - m.x[i, j]))

    # R6-R8: bateria (només si E és finita)
    if bateria:
        E = inst.E
        m.R6 = pyo.Constraint(surt[0], rule=lambda m, j: m.y[j] >= inst.e(0, j) * m.x[0, j])
        m.R7 = pyo.Constraint(arcs_clients, rule=lambda m, i, j:
                              m.y[j] >= m.y[i] + inst.e(i, j) - (E + inst.e(i, j)) * (1 - m.x[i, j]))
        m.R8 = pyo.Constraint(entra[0], rule=lambda m, i: m.y[i] + inst.e(i, 0) * m.x[i, 0] <= E)

    # R10-R13: finestres horàries (els vehicles surten a t = 0)
    def M(i, j):
        return max(0.0, inst.b[i] + inst.s[i] + inst.t(i, j) - inst.a[j])
    m.R10 = pyo.Constraint(surt[0], rule=lambda m, j: m.tau[j] >= inst.t(0, j) * m.x[0, j])
    m.R11 = pyo.Constraint(arcs_clients, rule=lambda m, i, j:
                           m.tau[j] >= m.tau[i] + inst.s[i] + inst.t(i, j) - M(i, j) * (1 - m.x[i, j]))
    m.R13 = pyo.Constraint(entra[0], rule=lambda m, i:
                           m.tau[i] + inst.s[i] + inst.t(i, 0) * m.x[i, 0] <= inst.H)
    # R14 (ODD) ja és dins del conjunt A; R15 és el domini de x.
    return m


def resoldre(inst, temps_limit=300, relaxacio=False):
    m = construir_model(inst, relaxacio=relaxacio)
    solver = pyo.SolverFactory("appsi_highs")
    solver.config.time_limit = temps_limit
    # En aquesta versió de Pyomo, config.time_limit no arriba a HiGHS; cal passar-lo com a opció.
    solver.highs_options = {"time_limit": float(temps_limit)}
    t0 = time.perf_counter()
    res = solver.solve(m, load_solutions=False)
    temps = time.perf_counter() - t0
    estat = str(res.solver.termination_condition)
    sortida = {"estat": estat, "temps_s": temps, "n_binaries": len(inst.arcs),
               "n_restriccions": sum(1 for _ in m.component_data_objects(pyo.Constraint, active=True))}
    if len(res.solution) > 0 or estat in ("optimal", "maxTimeLimit"):
        try:
            m.solutions.load_from(res)
        except Exception:
            return sortida
        sortida["objectiu"] = pyo.value(m.obj)
        sortida["cota"] = res.problem.lower_bound
        if not relaxacio:
            sortida["rutes"] = extreure_rutes(inst, m)
    return sortida


def extreure_rutes(inst, m):
    seguent = {i: j for (i, j) in inst.arcs if pyo.value(m.x[i, j]) > 0.5}
    rutes = []
    for j0 in [j for (i, j) in inst.arcs if i == 0 and pyo.value(m.x[0, j]) > 0.5]:
        ruta, node = [0, j0], j0
        while node != 0:
            node = seguent[node]
            ruta.append(node)
        rutes.append(ruta)
    return rutes
