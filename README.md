# Optimització de rutes per a vehicles autònoms de repartiment

Projecte de l'assignatura **Ajust de Models d'Optimització** (Grau en Enginyeria de Dades, UAB) · **Grup 14**

Joel León Bou (1750060) · Gorka Sagristà Novell (1745950) · David Gómez Blanco (1749837)

## De què va

Una empresa té un dipòsit i una flota de vehicles autònoms elèctrics que han de repartir paquets a un conjunt de clients. Volem decidir quins vehicles surten i en quin ordre visita cadascun els seus clients, de manera que el cost total sigui mínim.

El model té en compte el que fa diferent un vehicle autònom d'una furgoneta amb conductor:

- **Bateria limitada:** cada ruta ha de tornar al dipòsit abans d'esgotar l'energia.
- **Zona de circulació permesa (ODD):** el vehicle no pot passar per certes zones i les ha de rodejar.
- **Capacitat i finestres horàries:** cada vehicle porta una càrrega màxima i cada client s'ha de servir dins el seu horari.

## Com ho resolem

- **Model exacte:** programació lineal entera mixta (MILP), implementada en **Pyomo** i resolta amb el solver lliure **HiGHS**.
- **Heurístiques:** Clarke-Wright per construir una solució i un **recuit simulat** amb eliminació de rutes per millorar-la.
- **Verificador:** totes les solucions es comproven amb un simulador independent del model.

## Resultats principals

- Amb 25 clients, el recuit simulat troba la millor solució coneguda en els 10 casos provats.
- El MILP és la millor opció fins a uns 50 clients. A partir de 75, el recuit simulat l'iguala o el millora en uns segons, quan el solver ja no acaba en 300 s.
- La bateria és la restricció que més encareix el servei (fins a un 12,5% amb 100 clients), i el seu efecte creix quan es combina amb l'ODD.

## Estructura

```
Informe Inicial.pdf / .tex   Primera entrega: problema i model matemàtic
Informe Final.pdf / .tex     Entrega final: model, implementació i resultats
vrp/                         Instàncies, model Pyomo, heurístiques i verificador
experiments/                 Scripts dels experiments i de les figures
dades/                       Instàncies de Solomon
resultats/                   Resultats (JSON), taules i figures
```

## Com executar-ho

```bash
pip install -r requirements.txt
python experiments/exemple_inicial.py          # exemple de l'informe inicial (~1,5 min)
python experiments/experiments_finals.py E1    # exactitud, 25 clients
python experiments/experiments_finals.py E2    # escalabilitat, 25-100 clients (~35 min)
python experiments/experiments_finals.py E3    # sensibilitat a la bateria i a l'ODD
python experiments/figures_finals.py           # taules i figures de l'informe final
```

## Entregues

- **Informe inicial** (problema i model matemàtic): 3 de desembre de 2026
- **Projecte final** (implementació i resultats): 10 de desembre de 2026
