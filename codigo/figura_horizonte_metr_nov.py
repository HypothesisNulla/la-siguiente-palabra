#!/usr/bin/env python3
"""
Orden 296 (4 dic 2026): «Tareas cada vez más largas», rehecha con los datos de METR de noviembre de 2026. Solo para que Carlos la vea
antes de decidir si entra en el libro: no se toca el manuscrito. La figura de la Orden 210/212 (`figura_horizonte_metr.py`, datos de TH1.1
hasta abril de 2026) se queda como está.

Los datos son los de `horizonte_metr_nov.py` (que lee los ficheros de las figuras 10 y 11 de la entrada de METR del 20 de noviembre de
2026, guardados en `datos/entrada/`): nada se escribe a mano. En horizontal, la fecha de salida de cada máquina; en vertical, la tarea
más larga que termina bien la mitad de las veces, medida en lo que le costaría a una persona, en escala logarítmica, con las marcas en
palabras (10 minutos, 1 hora, una jornada, una semana de trabajo). Cada punto lleva su intervalo del 80 % (el del 95 % de las últimas
máquinas llega a cientos de horas y estiraría el eje; se dice en el pie).

La suite es la que METR presenta como principal: TH1.1 y TH2 juntas (Figura 10). Los puntos llenos son las máquinas de la frontera (las
que marcan el récord en su fecha, con las que METR ajusta su tendencia); los huecos, las que no la marcan y no entran en la recta. La
recta es la de METR, no una ajustada aquí: sus dos extremos, tal cual vienen en el fichero (de la primera a la última máquina de la
frontera). `horizonte_metr_nov.py` comprueba que un ajuste recto con esas máquinas da la misma recta (3,61275 meses por duplicación).

Dos versiones, para que elija Carlos:
  A  ningún punto con nombre; el pie dice qué máquina es el primero y la fecha del último.
  B  solo el primero y el último con su nombre. (El pie no repite los nombres.)
Ningún otro nombre de máquina ni de empresa en la figura. Grises y sin leyenda.

Uso:
    python figura_horizonte_metr_nov.py --selftest
    python figura_horizonte_metr_nov.py
"""

# ======================= CONSTANTES =======================

DESTINO = {"A": "../figuras/horizonte_metr-nov-A.png", "B": "../figuras/horizonte_metr-nov-B.png"}
COPIA = {"A": "../../Claude outputs/reforma-nov/epilogo/ver/horizonte_metr-nov-A.png",
         "B": "../../Claude outputs/reforma-nov/epilogo/ver/horizonte_metr-nov-B.png"}
ALTO = 5.3                      # pulgadas
TITULO = "Tareas cada vez más largas"
SUBTITULO = ("Cada punto es una máquina, por la fecha en que salió. Más arriba, la tarea\n"
             "más larga que termina bien la mitad de las veces, medida en lo que le\n"
             "costaría a una persona. Datos de METR, noviembre de 2026.")
ETIQUETA_Y = "la tarea más larga que termina"
FLECHA_Y = "más capaz"
# Las marcas del eje vertical: lo que dura la tarea para una persona, en minutos, en su sitio exacto de la escala.
MARCAS_Y = ((10.0, "una tarea de\n10 minutos"), (60.0, "de 1 hora"), (480.0, "de una jornada\n(8 horas)"),
            (2400.0, "de una semana de\ntrabajo (40 horas)"))
LIMITE_Y = (3.0, 45000.0)       # minutos (arriba queda sitio para el rótulo del último punto en la versión B)
LIMITE_X = ("2024-03-01", "2026-12-31")      # las marcas de la escala horizontal (MARCAS_X) se definen debajo, con las fechas ya importadas
ROTULO_PRIMERO = "GPT-4o,\nmayo de 2024"
ROTULO_ULTIMO = "Claude Opus 5.5,\nseptiembre de 2026"
# dónde va cada rótulo de la versión B respecto a su punto: (sistema, desplazamiento x, y, alineación horizontal, vertical): en «puntos», desplazamiento en puntos de pantalla;
# en «datos», x en días desde el punto e y en minutos.
# Se colocaron a la vista: pegados a su punto y lejos de los vecinos.
POSICION_PRIMERO = ("puntos", 4, 8, "left", "bottom")
POSICION_ULTIMO = ("datos", 12, 17000.0, "right", "bottom")   # encima de las barras de los dos últimos puntos, acabando donde acaba el último
PIE = {"A": ("La primera máquina, de mayo de 2024, es GPT-4o; la última, de septiembre de 2026. Las barras son el intervalo del\n"
             "80 %. Los puntos huecos no marcaron récord y no entran en la recta, que es la tendencia de METR: la tarea se\n"
             "duplica cada 3,6 meses (entre 2,1 y 4,9, con 95 % de confianza)."),
       "B": ("Las barras son el intervalo del 80 %. Los puntos huecos no marcaron récord y no entran en la recta, que es la\n"
             "tendencia de METR: la tarea se duplica cada 3,6 meses (entre 2,1 y 4,9, con 95 % de confianza).")}

# ==========================================================

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np

import horizonte_metr as H
import horizonte_metr_nov as N
from infografia import COLOR, GRIS, Lienzo

AQUI = Path(__file__).resolve().parent
MARCAS_X = ((dt.date(2024, 7, 1), "jul 2024"), (dt.date(2025, 1, 1), "ene 2025"), (dt.date(2025, 7, 1), "jul 2025"),
            (dt.date(2026, 1, 1), "ene 2026"), (dt.date(2026, 7, 1), "jul 2026"))
EJE = [0.31, 0.135, 0.62, 0.645]     # posición del eje dentro de la figura: izquierda, abajo, ancho, alto


def cargar():
    modelos, tend = N.leer(AQUI / N.ENTRADA_FIG10, N.SERIE_PRINCIPAL)
    return {"modelos": modelos, "tendencia": tend}


def dibujar(datos, version, paleta, ruta):
    """Dibuja la figura (version «A» o «B»). Devuelve (eje, info): info = {'puntos': [(modelo, días, minutos)],
    'recta': (días0, días1, minutos0, minutos1), 'rotulos': [textos con nombre en el eje]}."""
    assert version in ("A", "B")
    modelos, tend = datos["modelos"], datos["tendencia"]
    L = Lienzo(TITULO, SUBTITULO, paleta, alto=ALTO)
    p = L.p
    ax = L.fig.add_axes(EJE)
    t0, t1 = H.dias(tend["from"]), H.dias(tend["to"])
    ax.plot([t0, t1], [tend["h_from"], tend["h_to"]], color=p.suave, linewidth=0.8, zorder=2, solid_capstyle="butt")
    puntos, rotulos = [], []
    for m in modelos:
        t = H.dias(m["fecha"])
        ax.plot([t, t], [m["p50_bajo80"], m["p50_alto80"]], color=p.suave, linewidth=0.6, zorder=3, solid_capstyle="butt")
        lleno = m["frontera"]
        ax.plot([t], [m["p50"]], "o", color=p.tinta, markersize=4.4, markerfacecolor=p.tinta if lleno else "white",
                markeredgecolor=p.tinta, markeredgewidth=0.7, zorder=4)
        puntos.append((m["modelo"], t, m["p50"]))
    if version == "B":
        for m, texto, (sistema, dx, dy, ha, va) in ((modelos[0], ROTULO_PRIMERO, POSICION_PRIMERO), (modelos[-1], ROTULO_ULTIMO, POSICION_ULTIMO)):
            t = H.dias(m["fecha"])
            if sistema == "puntos":
                ax.annotate(texto, xy=(t, m["p50"]), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                            fontsize=7.2, color=p.tinta, linespacing=1.15, zorder=5)
            else:
                ax.text(t + dx, dy, texto, ha=ha, va=va, fontsize=7.2, color=p.tinta, linespacing=1.15, zorder=5)
            rotulos.append(texto)
    ax.set_yscale("log")
    ax.set_ylim(*LIMITE_Y)
    ax.set_xlim(H.dias(dt.date.fromisoformat(LIMITE_X[0])), H.dias(dt.date.fromisoformat(LIMITE_X[1])))
    ax.set_xticks([H.dias(f) for f, _ in MARCAS_X])
    ax.set_xticklabels([s for _, s in MARCAS_X], fontsize=6.4, color=p.tinta)
    ax.set_yticks([v for v, _ in MARCAS_Y])
    ax.set_yticklabels([s for _, s in MARCAS_Y], fontsize=6.8, color=p.tinta, linespacing=1.1)
    ax.minorticks_off()
    ax.tick_params(axis="both", length=2.5, width=0.5, color=p.suave)
    ax.grid(axis="y", color=p.neutro, linewidth=0.4, zorder=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_linewidth(0.6)
        ax.spines[lado].set_color(p.suave)
    # el rótulo del eje vertical y la flecha hacia arriba (en coordenadas de la figura)
    y_medio = EJE[1] + EJE[3] / 2
    L.fig.text(0.040, y_medio, ETIQUETA_Y, rotation=90, ha="center", va="center", fontsize=7.4, color=p.tinta)
    ax.annotate("", xy=(0.085, y_medio + 0.20), xytext=(0.085, y_medio - 0.20), xycoords="figure fraction",
                arrowprops=dict(arrowstyle="-|>", color=p.suave, linewidth=0.9, mutation_scale=8), annotation_clip=False)
    L.fig.text(0.112, y_medio, FLECHA_Y, rotation=90, ha="center", va="center", fontsize=7.0, color=p.suave)
    # el pie (lo que iría debajo de la figura en el libro): aquí, para que Carlos lo vea con ella
    pie = L.fig.text(0.04, 0.012, PIE[version], ha="left", va="bottom", fontsize=6.2, color=p.suave, linespacing=1.3)
    pie.set_gid("pie")
    L.guardar(ruta)
    return ax, {"puntos": puntos, "recta": (t0, t1, tend["h_from"], tend["h_to"]), "rotulos": rotulos}


# ---------------------------------------------------------------- selftest

def _es_gris(c):
    r, g, b = c[:3]
    return abs(r - g) < 1e-6 and abs(g - b) < 1e-6


def _recta(ax):
    return [ln for ln in ax.lines if len(ln.get_xdata()) == 2 and ln.get_linestyle() == "-" and ln.get_marker() == "None"
            and ln.get_xdata()[0] != ln.get_xdata()[1]][0]


def selftest():
    print("=== SELFTEST de figura_horizonte_metr_nov.py ===")
    ok = True
    datos = cargar()
    modelos, tend = datos["modelos"], datos["tendencia"]

    # [1] NULO — con unos datos sin tendencia (todos los horizontes iguales y la recta entre dos valores iguales) la recta dibujada es horizontal.
    planos = {"modelos": [dict(m, p50=30.0, p50_bajo80=20.0, p50_alto80=45.0, p50_bajo95=10.0, p50_alto95=90.0) for m in modelos],
              "tendencia": dict(tend, h_from=30.0, h_to=30.0)}
    ax, info = dibujar(planos, "A", GRIS, "/dev/null")
    y = np.asarray(_recta(ax).get_ydata(), float)
    n1 = bool(abs(y[1] / y[0] - 1.0) < 1e-9)
    print(f"[1] test nulo         con datos sin tendencia, la recta sube {y[1] / y[0] - 1:.1e} entre sus dos extremos: {'OK' if n1 else 'MAL'}")
    ok &= n1

    # [2] SEÑAL IMPLANTADA — una recta inventada que se duplica cada 100 días se dibuja duplicándose cada 100 días.
    d0 = dt.date(2024, 6, 1)
    inv = dict(tend, **{"from": d0, "to": d0 + dt.timedelta(days=700), "h_from": 8.0, "h_to": 8.0 * 2.0 ** 7})
    ax, info = dibujar({"modelos": modelos, "tendencia": inv}, "A", GRIS, "/dev/null")
    x, y = np.asarray(_recta(ax).get_xdata(), float), np.asarray(_recta(ax).get_ydata(), float)
    dup_dibujada = (x[1] - x[0]) / np.log2(y[1] / y[0])
    n2 = bool(abs(dup_dibujada - 100.0) < 1e-6)
    print(f"[2] señal implantada  datos que se duplican cada 100 días: la recta dibujada se duplica cada {dup_dibujada:.6f} días: {'OK' if n2 else 'MAL'}")
    ok &= n2

    # [3] INVARIANTE — los puntos dibujados son las 15 máquinas del fichero de METR, con sus valores sin retocar (llenos los de la
    #     frontera, huecos los demás); la recta tiene los dos extremos de METR (fechas y minutos) y es la misma que el ajuste de
    #     `horizonte_metr_nov.py` (3,61275 meses); las marcas del eje están donde les toca y dicen lo que dicen; sin leyenda; todo en
    #     gris; las dos paletas se dibujan; la versión A no lleva ningún nombre de máquina en el eje y su pie nombra solo la primera;
    #     la versión B lleva solo el primero y el último y su pie no lleva nombres; ningún nombre de empresa en ninguna.
    from matplotlib.colors import to_rgba
    resultados = {}
    for v in ("A", "B"):
        dibujar(datos, v, COLOR, "/dev/null")
        resultados[v] = dibujar(datos, v, GRIS, "/dev/null")
    ax, info = resultados["A"]
    puntos = {mod: (t, val) for mod, t, val in info["puntos"]}
    iguales = (len(puntos) == len(modelos) and all(abs(puntos[m["modelo"]][1] - m["p50"]) < 1e-12 and puntos[m["modelo"]][0] == H.dias(m["fecha"]) for m in modelos))
    llenos = sum(1 for ln in ax.lines if ln.get_marker() == "o" and ln.get_markerfacecolor() != "white")
    huecos = sum(1 for ln in ax.lines if ln.get_marker() == "o" and ln.get_markerfacecolor() == "white")
    llenos_ok = llenos == sum(1 for m in modelos if m["frontera"]) and huecos == sum(1 for m in modelos if not m["frontera"])
    r = info["recta"]
    extremos_ok = (r[0] == H.dias(tend["from"]) and r[1] == H.dias(tend["to"]) and r[2] == tend["h_from"] and r[3] == tend["h_to"])
    dup_meses, _, _, _ = N.ajuste_frontera(modelos)
    dup_recta = (r[1] - r[0]) / np.log2(r[3] / r[2]) / N.DIAS_POR_MES
    misma_recta = abs(dup_recta - tend["meses"]) < N.TOPE_MESES and abs(dup_meses - dup_recta) < N.TOPE_MESES
    marcas_ok = (np.allclose(ax.get_yticks(), [v for v, _ in MARCAS_Y], rtol=1e-9)
                 and [t.get_text() for t in ax.get_yticklabels()] == [s_ for _, s_ in MARCAS_Y] and ax.get_yscale() == "log")
    sin_leyenda = all(resultados[v][0].get_legend() is None for v in ("A", "B"))
    colores = []
    for ln in ax.lines:
        for c in (ln.get_color(), ln.get_markerfacecolor(), ln.get_markeredgecolor()):
            if isinstance(c, str) and c in ("none", "None"):
                continue
            colores.append(to_rgba(c))
    grises = all(_es_gris(c) for c in colores)
    nombres_modelos = [m["modelo"] for m in modelos]
    empresas = ("OpenAI", "Anthropic", "Google", "Meta", "DeepMind", "xAI", "Mistral", "DeepSeek")

    def textos(v, solo_pie=None):
        axv = resultados[v][0]
        todos = [t for t in axv.texts] + list(axv.figure.texts)
        pie = [t.get_text() for t in todos if t.get_gid() == "pie"]
        resto = [t.get_text() for t in todos if t.get_gid() != "pie"]
        return pie, resto

    pie_a, resto_a = textos("A")
    pie_b, resto_b = textos("B")
    import re
    # «Claude Opus 5» está dentro de «Claude Opus 5.5»: un nombre cuenta solo si no le sigue un dígito ni un punto
    con_nombre = lambda lista: [n for n in nombres_modelos if any(re.search(re.escape(n) + r"(?![\d.])", t) for t in lista)]
    a_ok = (con_nombre(resto_a) == [] and con_nombre(pie_a) == [modelos[0]["modelo"]] and len(resultados["A"][1]["rotulos"]) == 0)
    b_ok = (len(resultados["B"][1]["rotulos"]) == 2 and ROTULO_PRIMERO.startswith(modelos[0]["modelo"]) and ROTULO_ULTIMO.startswith(modelos[-1]["modelo"])
            and set(con_nombre(resto_b)) == {modelos[0]["modelo"], modelos[-1]["modelo"]} and con_nombre(pie_b) == [])
    sin_empresas = not any(e in t for e in empresas for t in resto_a + pie_a + resto_b + pie_b)
    n3 = bool(iguales and llenos_ok and extremos_ok and misma_recta and marcas_ok and sin_leyenda and grises and a_ok and b_ok and sin_empresas)
    print(f"[3] invariante        {len(puntos)} puntos = las {len(modelos)} máquinas del fichero, con sus valores: {'sí' if iguales else 'NO'}; "
          f"llenos y huecos como en el fichero ({llenos} y {huecos}): {'sí' if llenos_ok else 'NO'}; recta con los extremos de METR: {'sí' if extremos_ok else 'NO'}; "
          f"duplicación de la recta {coma(dup_recta, 5)} meses = METR {coma(tend['meses'], 5)} = mi ajuste {coma(dup_meses, 5)}: {'sí' if misma_recta else 'NO'}; "
          f"marcas del eje en su sitio y con su texto: {'sí' if marcas_ok else 'NO'}; sin leyenda: {'sí' if sin_leyenda else 'NO'}; todo en gris: {'sí' if grises else 'NO'}; "
          f"versión A sin nombres en la figura y con el primero en el pie: {'sí' if a_ok else 'NO'}; versión B con el primero y el último y nadie más: {'sí' if b_ok else 'NO'}; "
          f"sin nombres de empresa: {'sí' if sin_empresas else 'NO'}: {'OK' if n3 else 'MAL'}")
    ok &= n3
    print("SELFTEST OK (3 pruebas)" if ok else "SELFTEST FALLA")
    return 0 if ok else 1


from formato import coma  # noqa: E402  (al final: solo lo usa el selftest)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    codigo = selftest()
    if codigo or args.selftest:
        sys.exit(codigo)
    datos = cargar()
    for v in ("A", "B"):
        dibujar(datos, v, GRIS, str(AQUI / DESTINO[v]))
        print(f"escrita {DESTINO[v]}")
        copia = (AQUI / COPIA[v]).resolve()
        copia.parent.mkdir(parents=True, exist_ok=True)
        dibujar(datos, v, GRIS, str(copia))
        print(f"escrita {copia}")


if __name__ == "__main__":
    main()
