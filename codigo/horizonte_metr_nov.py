#!/usr/bin/env python3
"""
Orden 296 (4 dic 2026): el horizonte temporal de METR con la actualización del 20 de noviembre de 2026 (TH1.1 y TH2).

Es el hermano de `horizonte_metr.py` (Orden 210, que lee los resultados de TH1.1 hasta abril de 2026 y no se toca). Lee, sin
reescribir ningún número a mano, los dos ficheros de datos que METR publica con las figuras 10 y 11 de su entrada «AI R&D-relevant
model capabilities are improving rapidly and are getting harder to measure» (https://metr.org/blog/2026-11-20-q4-2026-capability-update/),
guardados en `datos/entrada/` con la fecha de la descarga (4 dic 2026):

  - Figura 10: las dos suites juntas, TH1.1 y TH2. Un punto por máquina: su fecha de salida y su horizonte del 50 % (la duración,
    medida en el tiempo que tardaría una persona, de las tareas que la máquina termina bien la mitad de las veces), con su
    intervalo del 80 % y del 95 %, y si es una máquina «de la frontera» (marca el récord en su fecha). Y la tendencia que METR
    presenta como principal: de la primera a la última máquina de la frontera, con su tiempo de duplicación (3,61 meses; IC 95 %
    de 2,08 a 4,94).
  - Figura 11: las suites por separado. Aquí solo se usa TH2 (verificable), cuya tendencia METR da aparte (1,65 meses; IC 95 %
    de 0,79 a 3,99).

Este programa NO calcula horizontes ni intervalos: los lee. Lo único que calcula es el ajuste recto del que sale el tiempo de
duplicación, para ver que sabe reproducir el de METR: log2(horizonte) = a + b × días con las máquinas de la frontera, duplicación
= 1 / b (y en meses, a 30,4375 días el mes, que es lo que METR usa: 109,963 días / 30,4375 = 3,61275). Si no lo reprodujera, el
selftest fallaría y la figura no se dibujaría. Lo que se dibuja como tendencia es la recta de METR (sus dos extremos, tal cual
vienen en el fichero), no la que sale de este ajuste; el ajuste solo comprueba que es la misma.

Mediciones independientes de la máquina (numpy, sin GPU, sin tiempos): con los mismos datos dan lo mismo en cualquier ordenador.

Uso:
    python horizonte_metr_nov.py --selftest
    python horizonte_metr_nov.py > ../datos/salidas/horizonte_metr_nov.txt
"""

# ======================= CONSTANTES =======================

ENTRADA_FIG10 = "../datos/entrada/metr-2026-11-20-figura-10-horizonte-th1-1-y-th2-2026-12-04.json"
ENTRADA_FIG11 = "../datos/entrada/metr-2026-11-20-figura-11-tendencias-por-conjunto-2026-12-04.json"
SALIDA_CSV = "../datos/salidas/horizonte_metr_nov_datos.csv"
ORIGEN_DIAS = "2019-01-01"          # los días se cuentan desde aquí (solo cambia la ordenada, no la pendiente)
DIAS_POR_MES = 30.4375              # 365,25 / 12: con él, los 109,963 días de la tendencia son los 3,61275 meses que METR escribe
SERIE_PRINCIPAL = "TH1.1 and TH2"   # la tendencia que METR presenta como principal (Figura 10)
SERIE_TH2 = "TH2 (Verifiable)"      # la de la Figura 11 que METR da aparte
TOPE_MESES = 1e-3                   # cuánto se puede separar mi duplicación (en meses) de la que METR escribe en el fichero
TOPE_R2 = 1e-4
DOBLE_METR = {SERIE_PRINCIPAL: (3.61, 2.08, 4.94), SERIE_TH2: (1.65, 0.79, 3.99)}   # lo que dice el texto de la entrada de METR
BARAJADAS, SEMILLA = 1000, 20261204 # el test nulo: cuántas veces se barajan las fechas

# ==========================================================

import argparse
import csv
import datetime as dt
import json
import platform
import sys
from pathlib import Path

import numpy as np

import horizonte_metr as H
from formato import coma, comprobar_ancho, miles

AQUI = Path(__file__).resolve().parent


# ---------------------------------------------------------------- leer

def _tabla(panel, nombre):
    return [t for t in panel["tables"] if t["name"] == nombre][0]["rows"]


def leer(ruta, serie):
    """Lee uno de los dos ficheros de METR y devuelve (modelos, tendencia) de la serie pedida.
    modelos: lista de diccionarios (modelo, fecha, frontera, p50, p50_bajo95, p50_alto95, p50_bajo80, p50_alto80) en orden de fecha.
    tendencia: lo que METR escribe: from, to (fechas), h_from, h_to (minutos), duplicacion_meses y sus extremos del 95 %, r2."""
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    panel = d["panels"][0]
    modelos = [{"modelo": r["model"], "fecha": dt.date.fromisoformat(r["released"]), "frontera": bool(r["frontier"]),
                "p50": r["horizon_minutes"], "p50_bajo95": r["horizon_minutes_low_95"], "p50_alto95": r["horizon_minutes_high_95"],
                "p50_bajo80": r["horizon_minutes_low_80"], "p50_alto80": r["horizon_minutes_high_80"]}
               for r in _tabla(panel, "models") if r["series"] == serie]
    modelos.sort(key=lambda m: m["fecha"])
    t = [r for r in _tabla(panel, "frontier trends") if r["series"] == serie][0]
    tendencia = {"from": dt.date.fromisoformat(t["from"]), "to": dt.date.fromisoformat(t["to"]),
                 "h_from": t["horizon_minutes_from"], "h_to": t["horizon_minutes_to"],
                 "meses": t["doubling_months"], "meses_bajo95": t["doubling_months_low_95"],
                 "meses_alto95": t["doubling_months_high_95"], "r2": t["r_squared"]}
    return modelos, tendencia


def dias(fecha):
    return H.dias(fecha)


def ajuste_frontera(modelos):
    """Mi ajuste recto con las máquinas de la frontera. Devuelve (duplicación en meses, pendiente, ordenada, R²)."""
    sel = [m for m in modelos if m["frontera"]]
    t = np.array([dias(m["fecha"]) for m in sel], float)
    y = np.log2([m["p50"] for m in sel])
    dup, b, a = H.ajustar(t, [m["p50"] for m in sel])
    r2 = float(np.corrcoef(t, y)[0, 1] ** 2)
    return dup / DIAS_POR_MES, b, a, r2


def lectura_independiente(ruta, serie):
    """Los horizontes del fichero leídos por otra vía (texto, sin json.loads de la estructura): {modelo: minutos}."""
    import re
    texto = Path(ruta).read_text(encoding="utf-8")
    patron = re.compile(r'"series":\s*"%s",\s*"model":\s*"([^"]+)",\s*"released":\s*"[^"]+",\s*"frontier":\s*(?:true|false),\s*"horizon_minutes":\s*([0-9.eE+-]+)' % re.escape(serie))
    return {m.group(1): float(m.group(2)) for m in patron.finditer(texto)}


# ---------------------------------------------------------------- unidades en palabras

def duracion(minutos):
    """Una duración en castellano: minutos por debajo de una hora, horas a partir de ella (siempre la misma unidad dentro de un intervalo)."""
    if minutos < 60:
        return f"{coma(minutos, 1)} min"
    return f"{coma(minutos / 60.0, 1)} h"


def con_signo(x):
    """Un número con coma decimal y su signo siempre delante: -0,01, +3,32."""
    return ('+' if x >= 0 else '') + coma(x, 2)


# ---------------------------------------------------------------- informe

def informe():
    L = []
    todos, tend = leer(AQUI / ENTRADA_FIG10, SERIE_PRINCIPAL)
    L.append("HORIZONTE TEMPORAL DE METR, 20 NOV 2026 (TH1.1 y TH2)")
    L.append("")
    L.append("Máquina, fecha, horizonte del 50 % (intervalo del 80 %")
    L.append(f"entre paréntesis), frontera. Datos de METR, Figura 10: {len(todos)} máquinas.")
    for m in todos:
        L.append(f"  {m['fecha']}  {m['modelo']:<20} {duracion(m['p50']):>20}  ({duracion(m['p50_bajo80'])} a {duracion(m['p50_alto80'])})  "
                 f"{'frontera' if m['frontera'] else 'no frontera'}")
    L.append("")
    dup, b, a, r2 = ajuste_frontera(todos)
    n = sum(1 for m in todos if m["frontera"])
    L.append(f"Tendencia que METR presenta como principal (TH1.1 + TH2, {n} máquinas de la frontera, del {tend['from']} al {tend['to']}):")
    L.append(f"  METR: se duplica cada {coma(tend['meses'], 5)} meses (IC 95 %: {coma(tend['meses_bajo95'], 5)} a {coma(tend['meses_alto95'], 5)}), R² {coma(tend['r2'], 6)};"
             f" de {coma(tend['h_from'], 3)} min a {coma(tend['h_to'], 1)} min.")
    L.append(f"  Mi ajuste recto: {coma(dup, 5)} meses ({coma(dup * DIAS_POR_MES, 3)} días), R² {coma(r2, 6)}.")
    L.append(f"  Diferencia: {coma(abs(dup - tend['meses']), 6)} meses (tope {coma(TOPE_MESES, 3)}).")
    th2, tend2 = leer(AQUI / ENTRADA_FIG11, SERIE_TH2)
    dup2, _, _, r22 = ajuste_frontera(th2)
    L.append("")
    L.append(f"Subconjunto verificable de TH2 (Figura 11; {sum(1 for m in th2 if m['frontera'])} máquinas de la frontera, del {tend2['from']} al {tend2['to']}):")
    L.append(f"  METR: se duplica cada {coma(tend2['meses'], 5)} meses (IC 95 %: {coma(tend2['meses_bajo95'], 5)} a {coma(tend2['meses_alto95'], 5)}), R² {coma(tend2['r2'], 6)}.")
    L.append(f"  Mi ajuste recto: {coma(dup2, 5)} meses, R² {coma(r22, 6)}. Diferencia: {coma(abs(dup2 - tend2['meses']), 6)} meses.")
    L.append("")
    L.append("El primero y el último punto de la Figura 10:")
    for m in (todos[0], todos[-1]):
        L.append(f"  {m['fecha']}  {m['modelo']}: {duracion(m['p50'])} (minutos: {coma(m['p50'], 2)}); intervalo del 80 %: "
                 f"{duracion(m['p50_bajo80'])} a {duracion(m['p50_alto80'])}; del 95 %: {duracion(m['p50_bajo95'])} a {duracion(m['p50_alto95'])}")
    L.append("")
    L.append(f"Máquina de cálculo: {platform.platform()}")
    L.append(f"python {platform.python_version()} · numpy {np.__version__} · sin GPU (no hay tiempos)")
    comprobar_ancho([l for l in L if not l.startswith(("  ", "Máquina", "Tendencia", "Subconjunto", "El primero"))])
    return L


def csv_datos(ruta):
    todos, _ = leer(AQUI / ENTRADA_FIG10, SERIE_PRINCIPAL)
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modelo", "fecha", "frontera", "p50_min", "p50_bajo80_min", "p50_alto80_min", "p50_bajo95_min", "p50_alto95_min"])
        for m in todos:
            w.writerow([m["modelo"], m["fecha"], int(m["frontera"]), m["p50"], m["p50_bajo80"], m["p50_alto80"], m["p50_bajo95"], m["p50_alto95"]])


# ---------------------------------------------------------------- selftest

def selftest():
    print("=== SELFTEST de horizonte_metr_nov.py ===")
    ok = True
    todos, tend = leer(AQUI / ENTRADA_FIG10, SERIE_PRINCIPAL)
    th2, tend2 = leer(AQUI / ENTRADA_FIG11, SERIE_TH2)

    # [1] NULO — con las fechas barajadas entre las máquinas de la frontera no hay tendencia: la pendiente media es casi cero y
    #     ninguna de las barajadas es tan rápida como la de verdad.
    sel = [m for m in todos if m["frontera"]]
    t = np.array([dias(m["fecha"]) for m in sel], float)
    y = np.log2([m["p50"] for m in sel])
    real = np.polyfit(t, y, 1)[0]
    rng = np.random.default_rng(SEMILLA)
    barajadas = np.array([np.polyfit(rng.permutation(t), y, 1)[0] for _ in range(BARAJADAS)])
    n1 = bool(abs(barajadas.mean()) < 0.1 * real and np.all(barajadas < real))
    print(f"[1] test nulo         con las fechas barajadas ({miles(BARAJADAS)} veces): pendiente media {con_signo(barajadas.mean() * 365)} duplicaciones al año, "
          f"la de verdad {con_signo(real * 365)}; barajadas tan rápidas como la de verdad: {int(np.sum(barajadas >= real))}: {'OK' if n1 else 'MAL'}")
    ok &= n1

    # [2] SEÑAL IMPLANTADA — unas máquinas inventadas que se duplican cada 100 días dan 100 días (y con ruido, casi).
    t0 = dt.date(2020, 1, 1)
    inv = [{"fecha": t0 + dt.timedelta(days=d), "p50": 3.0 * 2.0 ** (d / 100.0), "frontera": True} for d in range(0, 1000, 37)]
    d_inv = ajuste_frontera(inv)[0] * DIAS_POR_MES
    rng = np.random.default_rng(1)
    con_ruido = [dict(m, p50=m["p50"] * float(np.exp(rng.normal(0, 0.1)))) for m in inv]
    d_ruido = ajuste_frontera(con_ruido)[0] * DIAS_POR_MES
    n2 = bool(abs(d_inv - 100.0) < 1e-6 and abs(d_ruido - 100.0) < 5.0)
    print(f"[2] señal implantada  máquinas inventadas que se duplican cada 100 días: {coma(d_inv, 6)} días; con ruido del 10 %: {coma(d_ruido, 1)} días: {'OK' if n2 else 'MAL'}")
    ok &= n2

    # [3] INVARIANTE — (a) los horizontes leídos coinciden con los del fichero leído por otra vía; (b) mi ajuste reproduce los dos
    #     tiempos de duplicación y los dos R² que METR escribe (TH1.1+TH2 y TH2 verificable); (c) los intervalos del 80 % están
    #     dentro de los del 95 % y el punto dentro de los dos; (d) los tiempos de duplicación y sus intervalos redondean a los del
    #     texto de la entrada de METR (3,61 [2,08 a 4,94]; 1,65 [0,79 a 3,99]).
    otro = lectura_independiente(AQUI / ENTRADA_FIG10, SERIE_PRINCIPAL)
    iguales = (set(otro) == {m["modelo"] for m in todos} and all(abs(otro[m["modelo"]] - m["p50"]) < 1e-9 for m in todos) and len(todos) == len(otro))
    dup, _, _, r2 = ajuste_frontera(todos)
    dup2, _, _, r22 = ajuste_frontera(th2)
    repro = (abs(dup - tend["meses"]) < TOPE_MESES and abs(r2 - tend["r2"]) < TOPE_R2
             and abs(dup2 - tend2["meses"]) < TOPE_MESES and abs(r22 - tend2["r2"]) < TOPE_R2)
    dentro = all(m["p50_bajo95"] <= m["p50_bajo80"] <= m["p50"] <= m["p50_alto80"] <= m["p50_alto95"] for m in todos)
    texto_ok = True
    for serie, tt in ((SERIE_PRINCIPAL, tend), (SERIE_TH2, tend2)):
        d_, lo, hi = DOBLE_METR[serie]
        texto_ok &= (round(tt["meses"], 2) == d_ and round(tt["meses_bajo95"], 2) == lo and round(tt["meses_alto95"], 2) == hi)
    n3 = bool(iguales and repro and dentro and texto_ok)
    print(f"[3] invariante        {len(todos)} horizontes leídos, iguales a los del fichero por otra vía: {'sí' if iguales else 'NO'}; "
          f"mis duplicaciones {coma(dup, 5)} y {coma(dup2, 5)} meses frente a las de METR {coma(tend['meses'], 5)} y {coma(tend2['meses'], 5)} "
          f"(tope {coma(TOPE_MESES, 3)}), R² {coma(r2, 6)} y {coma(r22, 6)} frente a {coma(tend['r2'], 6)} y {coma(tend2['r2'], 6)}: {'sí' if repro else 'NO'}; "
          f"intervalos del 80 % dentro de los del 95 %: {'sí' if dentro else 'NO'}; cifras del texto de METR (3,61 y 1,65 con sus intervalos): {'sí' if texto_ok else 'NO'}: {'OK' if n3 else 'MAL'}")
    ok &= n3
    print("SELFTEST OK (3 pruebas)" if ok else "SELFTEST FALLA")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    codigo = selftest()
    if codigo or args.selftest:
        sys.exit(codigo)
    print("\n".join(informe()))
    csv_datos(AQUI / SALIDA_CSV)


if __name__ == "__main__":
    main()
