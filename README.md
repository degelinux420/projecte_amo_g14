# Projecte AMO · Grup 14 — Rutes per a vehicles autònoms de repartiment

Joel León Bou (1750060) · Gorka Sagristà Novell (1745950) · David Gómez Blanco (1749837)

## Contingut

| Ruta | Què hi ha |
| --- | --- |
| `Informe Inicial.pdf` / `.tex` | Informe inicial: problema i model matemàtic |
| `vrp/instancia.py` | Lectura d'instàncies de Solomon, zona fora de l'ODD i distàncies amb Dijkstra |
| `vrp/model.py` | Model MILP de l'informe (restriccions R1–R15) en Pyomo |
| `vrp/verificar.py` | Simulador independent que comprova si una solució és factible |
| `experiments/exemple_inicial.py` | Exemple numèric de l'informe (RC101, 25 clients, 4 escenaris) |
| `dades/` | Instàncies de Solomon (C101, R101, R201, RC101, RC201) |
| `resultats/` | Resultats en JSON i figura de rutes |

## Com executar-ho

```bash
pip install -r requirements.txt
python experiments/exemple_inicial.py            # resol els 4 escenaris (~1,5 min)
python experiments/exemple_inicial.py --nomes-figura   # només redibuixa la figura
```

El solver és HiGHS (lliure, s'instal·la amb `highspy`).

## Següents passos (fase final)

1. Escalar el model a 50–100 clients amb límit de temps.
2. Heurística constructiva (Clarke-Wright) que respecti capacitat, finestres, bateria i ODD.
3. Millora amb recuit simulat i, si hi ha temps, algorisme genètic.
4. Comparar heurístiques amb l'òptim del solver.
