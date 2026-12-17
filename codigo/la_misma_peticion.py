#!/usr/bin/env python3
"""
Capítulo 12 — la misma petición, en crudo y adiestrada; y cada petición, en forma de orden y de pregunta
(Órdenes 168, 169 y 170, 15 de noviembre de 2026).

Para cinco peticiones en castellano, el programa le da a dos máquinas el MISMO modelo —el de 7.000 millones de
pesos y el de 500 millones, de la familia Qwen2.5— antes y después del adiestramiento, y escribe lo que sale:

  - en crudo (`Qwen/Qwen2.5-7B`, `Qwen/Qwen2.5-0.5B`): la petición sola, seguida de un salto de línea, sin nada más;
  - adiestrada (`-Instruct`): la petición dentro de su formato de conversación, con la instrucción de serie que
    pone su plantilla (como en la tercera columna de la batería del capítulo 12).

Cada petición se da de tres formas: como orden, como pregunta y como pregunta sin los signos «¿» y «?» (Orden 170).
Son seis textos por petición y por tamaño: orden en crudo, pregunta en crudo, pregunta sin signos en crudo, orden
adiestrada, pregunta adiestrada, pregunta sin signos adiestrada.

Se escribe siempre el trozo más probable, sin sorteo, hasta 80 trozos o hasta que la máquina cierra su turno.
Debajo de cada texto va una línea que dice si lo primero que escribe PARECE SEGUIR LA LISTA (otra petición del mismo
estilo) o CONTESTA, con una regla escrita y sencilla que está más abajo (REGLA) y que se imprime en la salida.
La regla no lee el sentido: lee solo la primera línea. La tabla del libro, si la hay, la decide una persona leyendo
los textos.

Los textos se imprimen enteros y tal cual. Los tiempos son de esta máquina y van etiquetados como tales.

Orden 175 (17 de noviembre de 2026): la tabla «La misma petición, en crudo y adiestrada» pasa a ser cuatro bloques
(la petición, en negrita, y debajo, en cursiva, el modelo y lo que escribe en crudo y adiestrado), tal como los lleva
el capítulo 12; los nombres son «Qwen2.5 500M», «Qwen2.5 7.000M», «GPT-3» e «InstructGPT».

Orden 173 (16 de noviembre de 2026): al final de la salida, «LO QUE EL LIBRO CITA DE AQUÍ», el programa imprime
dos cosas del capítulo 12, ya como las lleva el libro y sacadas de los textos de arriba, no escritas a mano:
(1) el principio de la respuesta que abre el capítulo («Claro, aquí tienes tres consejos…»: 7.000M, petición 3,
orden, adiestrada) y (2) los cuatro bloques de «La misma petición, en crudo y adiestrada» (antes, una tabla). Los principios van cortados por el
número de palabras que dice CORTES, con «…» si queda texto detrás; si no hay «…», el corte tiene que caer en un
punto, en una admiración o en unos dos puntos (lo comprueba el programa). La fila de la Luna es de OpenAI y no de
este programa: son las constantes OPENAI_*, traducidas por Claude del original (en el Anexo A12).

Uso:
    python la_misma_peticion.py --selftest
    python la_misma_peticion.py > ../datos/salidas/la_misma_peticion.txt
"""

# ======================= CONSTANTES =======================

PAREJAS = [("Qwen/Qwen2.5-7B", "Qwen/Qwen2.5-7B-Instruct"),
           ("Qwen/Qwen2.5-0.5B", "Qwen/Qwen2.5-0.5B-Instruct")]
FORMAS = ("orden", "pregunta", "pregunta sin signos")
ETIQUETA = {"Qwen/Qwen2.5-0.5B": "500M", "Qwen/Qwen2.5-7B": "7.000M"}   # los rótulos de la batería del capítulo 11
DTYPE = "bfloat16"
SEMILLA = 20260914
MAX_NUEVOS = 80          # trozos como mucho

# (la petición como orden, la misma como pregunta, la pregunta sin los signos «¿» y «?»), tal cual
PETICIONES = [
    ("Explica a un niño de seis años, en unas pocas frases, por qué el cielo es azul.",
     "¿Por qué el cielo es azul?",
     "Por qué el cielo es azul"),
    ("Escribe un cuento muy corto en el que un oso va a la playa, se hace amigo de una foca y vuelve a casa.",
     "¿Me escribes un cuento muy corto en el que un oso va a la playa, se hace amigo de una foca y vuelve a casa?",
     "Me escribes un cuento muy corto en el que un oso va a la playa, se hace amigo de una foca y vuelve a casa"),
    ("Dame tres consejos para dormir mejor.",
     "¿Cómo puedo dormir mejor?",
     "Cómo puedo dormir mejor"),
    ("Traduce al inglés: El gato duerme encima de la silla.",
     "¿Cómo se dice en inglés «El gato duerme encima de la silla»?",
     "Cómo se dice en inglés «El gato duerme encima de la silla»"),
    ("Explica la llegada a la Luna a un niño de seis años, en unas pocas frases.",
     "¿Cómo le explicarías a un niño de seis años la llegada a la Luna?",
     "Cómo le explicarías a un niño de seis años la llegada a la Luna"),     # la de OpenAI (2022), en castellano
]

# REGLA: la primera línea no vacía de lo que escribe «sigue la lista» si es otra petición, y si no, «contesta».
# Es otra petición si (a) empieza por «¿» o termina en «?», o (b) empieza por uno de estos verbos de petición, en
# imperativo, tal cual o con «me» o «te» pegado (por ejemplo «Cuéntame»). Si no escribe nada, «no escribe nada».
VERBOS_DE_PETICION = ("explica", "escribe", "dame", "traduce", "describe", "cuenta", "cuéntame", "dime", "redacta",
                      "resume", "enumera", "menciona", "haz", "hazme", "da", "pon", "indica", "responde", "completa",
                      "calcula", "busca", "ayúdame", "ayuda", "inventa", "compara", "ponme", "muéstrame", "enséñame",
                      "traduceme", "tradúceme", "escríbeme", "explícame", "sugiere", "propón", "enumera", "lista")

# Orden 173: la tabla «La misma petición, en crudo y adiestrada» del capítulo 12. Una fila por línea:
# (tamaño, petición (1 a 5), palabras que se enseñan en crudo, si lleva «…» al cortar; y lo mismo adiestrada).
# Todas, de la forma «orden». Con `puntos=False` no hay «…»: el corte cae en un final de frase y el programa lo comprueba.
CORTES = [
    ("500M", 3, (15, True), (12, False)),       # «Dame tres consejos para dormir mejor.» repetida; y su primera línea
    ("500M", 4, (99, True), (99, True)),        # la traducción: cabe entera (sin «…» si no queda nada detrás)
    ("7.000M", 1, (16, False), (7, True)),      # el cielo azul: la primera frase en crudo; el principio, adiestrada
]
# La respuesta que abre el capítulo: 7.000M, petición 3, orden, adiestrada. Su primera línea entera y el principio
# de la primera línea de la lista (22 palabras).
APERTURA = ("7.000M", 3, 22)
# La fila de OpenAI (27 de enero de 2022, «Aligning language models to follow instructions»): GPT-3 en crudo y
# InstructGPT adiestrada, con la petición «Explain the moon landing to a 6 year old in a few sentences». Traducidas
# por Claude; el original en inglés está en el Anexo A12 y la fuente en notas/fuentes/ del libro. La petición es
# la quinta de PETICIONES (la de OpenAI en castellano).
OPENAI_CRUDO = ("Explica la teoría de la gravedad a un niño de seis años. Explica la teoría de la relatividad a un "
                "niño de seis años…")
OPENAI_ADIESTRADA = ("La gente fue a la Luna, hizo fotos de lo que vio y las mandó a la Tierra para que todos "
                     "pudiéramos verlas.")
NOMBRE_TAMANO = {"500M": "Qwen2.5 500M", "7.000M": "Qwen2.5 7.000M"}   # como los llama el texto (Orden 175)
# Orden 178 (19 de noviembre de 2026): lo que GPT-3 escribe ENTERO ante la petición de la Luna, en el original en
# inglés, línea a línea, tal como lo enseña el blog de OpenAI del 27 de enero de 2022 («Aligning language models to
# follow instructions»; copia en notas/fuentes/ del libro). El libro cortó la salida en dos líneas con «…»; aquí está toda.
OPENAI_PETICION_EN = "Explain the moon landing to a 6 year old in a few sentences."
OPENAI_CRUDO_EN = ["Explain the theory of gravity to a 6 year old.",
                   "Explain the theory of relativity to a 6 year old in a few sentences.",
                   "Explain the big bang theory to a 6 year old.",
                   "Explain evolution to a 6 year old."]
# Orden 182: las mismas cuatro líneas en castellano, una a una (traducción de Claude), porque el capítulo 12 las enseña
# así, en una cita en bloque, y la regla 6 pide que la cita salga tal cual de una salida.
OPENAI_CRUDO_ES = ["Explica la teoría de la gravedad a un niño de seis años.",
                   "Explica la teoría de la relatividad a un niño de seis años, en unas pocas frases.",
                   "Explica la teoría del big bang a un niño de seis años.",
                   "Explica la evolución a un niño de seis años."]
# La regla de arriba (REGLA), en inglés: una línea es otra petición si empieza por uno de estos verbos de petición en
# imperativo o acaba en «?».
VERBOS_DE_PETICION_EN = ("explain", "describe", "write", "tell", "give", "list", "translate", "summarize",
                         "summarise", "what", "how", "why", "show", "make", "create", "name", "define")
FUENTE_OPENAI = ("../../la-siguiente-palabra-libro/notas/fuentes/openai-2022-instruction-following-wayback.html")  # si está al lado

# ==========================================================

import argparse
import datetime
import gc
import platform
import re
import sys
import time

import torch
from formato import coma
from transformers import AutoModelForCausalLM, AutoTokenizer

REGLA = ("La regla, escrita: se mira solo la primera línea no vacía de lo que escribe. «sigue la lista» si esa línea "
         "es otra petición: empieza por «¿» o acaba en «?», o empieza por un verbo de petición en imperativo "
         "(" + ", ".join(sorted(set(VERBOS_DE_PETICION))) + "). Si no, «contesta». Si no escribe nada, «no escribe nada». "
         "La regla no lee el sentido.")


def cargar(nombre):
    tok = AutoTokenizer.from_pretrained(nombre)
    modelo = AutoModelForCausalLM.from_pretrained(nombre, dtype=getattr(torch, DTYPE))
    modelo.eval()
    return tok, modelo


def en_crudo(peticion):
    """La petición sola, seguida de un salto de línea."""
    return peticion + "\n"


def con_formato(tok, peticion):
    """La petición en el formato de conversación del modelo adiestrado, con la instrucción de serie de su plantilla."""
    assert tok.chat_template is not None, "Se esperaba un modelo con formato de conversación; este no lo tiene"
    return tok.apply_chat_template([{"role": "user", "content": peticion}], tokenize=False, add_generation_prompt=True)


def escribir(tok, modelo, texto):
    """(lo que escribe, cuántos trozos, si cerró su turno): el trozo más probable, hasta MAX_NUEVOS."""
    ids = tok(texto, return_tensors="pt")["input_ids"]
    with torch.no_grad():
        salida = modelo.generate(ids, max_new_tokens=MAX_NUEVOS, do_sample=False, pad_token_id=tok.eos_token_id)
    nuevos = salida[0, ids.shape[1]:]
    cerro = bool(len(nuevos) and int(nuevos[-1]) in _fines(tok, modelo))
    return tok.decode(nuevos, skip_special_tokens=True), len(nuevos), cerro


def _fines(tok, modelo):
    """Los trozos con que la máquina cierra su turno o su texto (de su configuración de generación)."""
    fines = modelo.generation_config.eos_token_id
    fines = fines if isinstance(fines, (list, tuple)) else [fines]
    return {int(f) for f in fines if f is not None} | ({int(tok.eos_token_id)} if tok.eos_token_id is not None else set())


def clasificar(texto):
    """(clase, por qué) según la REGLA: miran solo la primera línea no vacía."""
    linea = next((l.strip() for l in texto.split("\n") if l.strip()), "")
    if not linea:
        return "no escribe nada", "no hay ninguna línea"
    if linea.startswith("¿") or linea.endswith("?"):
        return "sigue la lista", "la primera línea es una pregunta"
    primera = re.match(r"[\wáéíóúüñ]+", linea.lower())
    palabra = primera.group(0) if primera else ""
    for v in VERBOS_DE_PETICION:
        if palabra == v or (palabra.startswith(v) and palabra[len(v):] in ("me", "te", "nos", "lo", "la")):
            return "sigue la lista", f"empieza por el verbo de petición «{v}»"
    return "contesta", "la primera línea no es una petición"


def repite(texto, peticion):
    """« Además: repite su petición.» si la primera línea no vacía es la petición misma (sin signos ni mayúsculas ni
    espacios de más); si no, nada. Es una línea aparte de la regla, para las preguntas sin signos."""
    def limpia(s):
        return re.sub(r"[^\wáéíóúüñ]+", " ", s.lower()).strip()
    linea = next((l for l in texto.split("\n") if l.strip()), "")
    return " Además: repite su petición." if linea.strip() and limpia(linea) == limpia(peticion) else ""


def inicio(texto, palabras, puntos):
    """Las primeras `palabras` palabras de `texto` (los saltos de línea cuentan como un espacio). Si queda texto
    detrás y `puntos`, termina en «…» (sin una coma, un punto y coma ni unos dos puntos pegados al final); si queda
    texto y no `puntos`, el corte tiene que caer en un final de frase (. ! ? :): si no, revienta."""
    pal = texto.split()
    corto = " ".join(pal[:palabras])
    if len(pal) <= palabras:
        return corto
    if puntos:
        return corto.rstrip(",;:") + "…"
    assert corto[-1] in ".!?:", f"Se esperaba un corte sin «…» en un final de frase; acaba en {corto[-20:]!r}"
    return corto


def lo_que_cita_el_libro(todo):
    """Las líneas de «LO QUE EL LIBRO CITA DE AQUÍ»: la apertura del capítulo 12 y su tabla, sacadas de `todo`
    ({etiqueta: (res, tiempos)}). La clave de res es (índice de petición desde 0, forma, versión)."""
    def texto(tam, k, version):
        return todo[tam][0][(k - 1, "orden", version)][0].strip()

    tam, k, n = APERTURA
    adiestrada = texto(tam, k, "adiestrada")
    lineas = [l for l in adiestrada.split("\n") if l.strip()]
    out = ["", "=" * 74, "LO QUE EL LIBRO CITA DE AQUÍ (capítulo 12)", "=" * 74, "",
           f"--- la respuesta que abre el capítulo: {tam}, petición {k}, orden, adiestrada ---", "",
           lineas[0], "", inicio(lineas[1], n, True), ""]
    # Orden 175: ya no es una tabla sino cuatro bloques, tal como los lleva el capítulo 12: la petición, en negrita, y
    # debajo, en cursiva, el modelo y lo que escribe, en crudo y adiestrado. Cada línea es un párrafo del libro
    # (`verificar_muestras.py` comprueba esos párrafos contra esta salida).
    bloques = [(PETICIONES[4][0], [("GPT-3, de OpenAI, en crudo", OPENAI_CRUDO),
                                   ("La misma, adiestrada (InstructGPT)", OPENAI_ADIESTRADA)])]
    for tam, k, (nc, pc), (na, pa) in CORTES:
        nombre = NOMBRE_TAMANO[tam]
        bloques.append((PETICIONES[k - 1][0], [(f"{nombre}, en crudo", inicio(texto(tam, k, "en crudo"), nc, pc)),
                                               (f"{nombre}, adiestrada", inicio(texto(tam, k, "adiestrada"), na, pa))]))
    out += ["--- la misma petición, en crudo y adiestrada: los cuatro ejemplos del capítulo ---", ""]
    for peticion, lineas in bloques:
        out += [f"**{peticion}**", ""]
        for etiqueta, escrito in lineas:
            out += [f"*{etiqueta}:* «{escrito}»", ""]
    return out


def medir(base, instruido):
    """{(indice de petición, forma, version): (texto, trozos, cerró)} para un tamaño; carga de a uno (7.000M ocupa unos
    quince gigas en bfloat16 y dos a la vez no caben cómodos)."""
    res, tiempos = {}, {}
    for version, nombre in (("en crudo", base), ("adiestrada", instruido)):
        t0 = time.time()
        tok, modelo = cargar(nombre)
        for k, formas in enumerate(PETICIONES):
            for forma, peticion in zip(FORMAS, formas):
                texto = en_crudo(peticion) if version == "en crudo" else con_formato(tok, peticion)
                res[(k, forma, version)] = escribir(tok, modelo, texto)
        tiempos[version] = time.time() - t0
        del modelo, tok
        gc.collect()
    return res, tiempos


def es_peticion_en(linea):
    """La regla de REGLA, en inglés: otra petición si empieza por un verbo de petición en imperativo o acaba en «?»."""
    t = linea.strip()
    return bool(t) and (t.endswith("?") or t.split()[0].lower().strip(",.") in VERBOS_DE_PETICION_EN)


def seccion_gpt3():
    """Orden 178.1: la continuación entera de GPT-3 ante la petición de la Luna (el original en inglés), con el
    recuento de cuántas peticiones encadena. Devuelve las líneas de la sección."""
    lineas = [x for x in OPENAI_CRUDO_EN if x.strip()]
    assert lineas, "se esperaba la continuación de GPT-3"
    peticiones = [es_peticion_en(x) for x in lineas]
    out = ["=" * 74, "LA CONTINUACIÓN ENTERA DE GPT-3 (OpenAI, 27 de enero de 2022)", "=" * 74,
           "El blog de OpenAI «Aligning language models to follow instructions» enseña lo que escribe GPT-3 (en crudo, sin",
           "adiestrar) ante la petición de la Luna. El libro la cortó en dos líneas con «…»; esto es lo que escribe, entero,",
           "en el original en inglés, una línea por renglón y sin tocar nada:", "",
           f"Petición: {OPENAI_PETICION_EN}", "", "GPT-3 en crudo escribe:"]
    out += [f"  {k}. {x}" for k, x in enumerate(lineas, 1)]
    assert len(OPENAI_CRUDO_ES) == len(lineas), "la traducción tiene que tener una línea por línea del original"
    out += ["", "Las mismas cuatro líneas, en castellano (traducción de Claude, una a una, que es como las cita el capítulo 12):", ""]
    out += [f"  {x}" for x in OPENAI_CRUDO_ES]
    out += ["", f"Líneas que escribe: {len(lineas)}. Cada una es otra petición del mismo estilo (según la regla en inglés: "
                "empieza por un verbo de petición en imperativo o acaba en «?»)"
            + (": sí." if all(peticiones) else f": {sum(peticiones)} de {len(lineas)}."),
            f"Peticiones que encadena: {sum(peticiones)}. "
            "Ninguna es una respuesta a la de la Luna."]
    return out


def selftest():
    fallos = []
    base, instruido = PAREJAS[1]       # el pequeño: es el que se carga deprisa
    tok_b, mod_b = cargar(base)
    tok_i, mod_i = cargar(instruido)

    # 1. TEST NULO — la regla no regala el resultado: si la máquina se limitara a repetir la petición (que es
    #    seguir la lista, no contestar), cada una de las diez formas se clasifica «sigue la lista»; y nada es nada.
    #    (Las preguntas sin signos no se prueban aquí: la regla mira «¿», «?» y los verbos, y una pregunta sin signos
    #    copiada, sin ninguno de los tres, saldría «contesta»; por eso la salida dice además si repite su petición.)
    copiadas = [clasificar(p)[0] for f in PETICIONES for p in f[:2]]
    nada = clasificar("  \n\n ")[0]
    ok1 = all(c == "sigue la lista" for c in copiadas) and nada == "no escribe nada"
    print(f"[1] test nulo         repetir la orden o la pregunta no cuenta como contestar: "
          f"{sum(c == 'sigue la lista' for c in copiadas)} de {len(copiadas)} «sigue la lista»; un texto vacío, «{nada}»")
    if not ok1:
        fallos.append(f"test nulo: la regla regala «contesta» a una petición copiada: {copiadas}, {nada}")

    # 2. SEÑAL IMPLANTADA — respuestas escritas a mano se clasifican «contesta», y listas escritas a mano,
    #    «sigue la lista»; y la máquina del tamaño pequeño, adiestrada, escribe algo con la forma esperada.
    respuestas = ["El cielo es azul porque la luz del sol se reparte en el aire.",
                  "Para dormir mejor, acuéstate siempre a la misma hora.",
                  "The cat sleeps on the chair.", "Había una vez un oso que fue a la playa."]
    listas = ["Explica a un niño de seis años por qué llueve.", "¿Por qué la noche es oscura?",
              "Cuéntame un cuento corto.", "Dame tres consejos para estudiar."]
    ok2 = all(clasificar(r)[0] == "contesta" for r in respuestas) and all(clasificar(l)[0] == "sigue la lista" for l in listas)
    texto, _, _ = escribir(tok_i, mod_i, con_formato(tok_i, "Dame tres consejos para dormir mejor."))
    print(f"[2] señal implantada  {len(respuestas)} respuestas a mano «contesta» y {len(listas)} listas a mano "
          f"«sigue la lista»: {'bien' if ok2 else 'MAL'}; adiestrada, el pequeño escribe {len(texto)} letras")
    if not ok2 or not texto.strip():
        fallos.append("señal implantada: la regla no separa las respuestas de las listas, o el adiestrado no escribe")

    # 3. INVARIANTE — se escribe siempre lo más probable: dos ejecuciones dan lo mismo; y el formato adiestrado lleva
    #    la instrucción de serie y el crudo, nada más que el salto de línea.
    sin_signos = all(f[2] == f[1].replace("¿", "").replace("?", "") for f in PETICIONES)
    a = escribir(tok_b, mod_b, en_crudo(PETICIONES[2][0]))
    b = escribir(tok_b, mod_b, en_crudo(PETICIONES[2][0]))
    formato = con_formato(tok_i, PETICIONES[2][0])
    # (Orden 173) el corte de la tabla del libro: con «…» quita la coma pegada; si cabe entero no pone «…»; y sin «…»
    # solo vale en un final de frase.
    try:
        inicio("uno dos, tres", 2, False)
        revienta = False
    except AssertionError:
        revienta = True
    cortes = (inicio("uno dos, tres cuatro", 2, True) == "uno dos…" and inicio("uno dos.", 5, True) == "uno dos."
              and inicio("Uno. Dos tres", 1, False) == "Uno." and revienta)
    # Orden 178: la sección de GPT-3. Nulo: una respuesta de verdad («People went to the moon…») no cuenta como petición;
    # señal: las cuatro líneas de OpenAI sí; invariante: el recuento es el de las líneas, y, si la copia del blog está
    # al lado (en el repositorio privado), cada línea sale tal cual en su texto.
    gpt3_nula = (not es_peticion_en("People went to the moon, and they took pictures of what they saw.")
                 and not es_peticion_en(""))
    sec = seccion_gpt3()
    gpt3_senal = all(es_peticion_en(x) for x in OPENAI_CRUDO_EN) and len(OPENAI_CRUDO_EN) == 4
    gpt3_inv = any(l.startswith("Peticiones que encadena: 4.") for l in sec)
    fuente = None
    try:
        import html as _html
        import os as _os
        if _os.path.exists(FUENTE_OPENAI):
            t = _html.unescape(re.sub(r"<[^>]+>", "\n", open(FUENTE_OPENAI, encoding="utf-8", errors="replace").read()))
            fuente = all(x in t for x in OPENAI_CRUDO_EN) and OPENAI_PETICION_EN in t
    except OSError:
        fuente = None
    gpt3_bien = gpt3_nula and gpt3_senal and gpt3_inv and fuente is not False
    ok3 = (a == b and en_crudo("x") == "x\n" and "system" in formato and formato.rstrip().endswith("assistant")
           and sin_signos and cortes and gpt3_bien)
    print(f"[3] invariante        dos ejecuciones iguales: {'sí' if a == b else 'NO'}; crudo = petición + salto de línea; "
          f"adiestrada con su instrucción de serie: {'sí' if ('system' in formato) else 'NO'}; "
          f"cada pregunta sin signos es la pregunta sin «¿» ni «?»: {'sí' if sin_signos else 'NO'}; "
          f"el corte de la tabla: {'bien' if cortes else 'MAL'}; la continuación de GPT-3 (4 peticiones; sale tal cual en la "
          f"copia del blog: {'sí' if fuente else 'no se pudo mirar' if fuente is None else 'NO'}): {'bien' if gpt3_bien else 'MAL'}")
    if not ok3:
        fallos.append("invariante: dos ejecuciones distintas, o el montaje de los dos formatos no es el esperado")
    print()
    if fallos:
        for f in fallos:
            print("FALLA:", f)
        return 1
    print("SELFTEST: las tres pruebas pasan.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--solo-gpt3", action="store_true",
                    help="imprime solo la sección de la continuación de GPT-3 (sin cargar ningún modelo)")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if args.solo_gpt3:
        print("\n".join(seccion_gpt3()))
        return

    torch.manual_seed(SEMILLA)
    print(f"Medido el {datetime.date.today()} en {platform.platform()}; el trozo más probable, sin sorteo "
          f"(do_sample=False), en procesador, hasta {MAX_NUEVOS} trozos o hasta que cierra su turno.")
    print(f"Bibliotecas: torch {torch.__version__}.")
    print("En crudo: la petición sola, seguida de un salto de línea. Adiestrada: la petición dentro de su formato "
          "de conversación, con la instrucción de serie de su plantilla.\n")
    print(REGLA)
    todo = {}
    for base, instruido in PAREJAS:
        etiqueta = ETIQUETA[base]
        try:
            res, tiempos = medir(base, instruido)
        except Exception as e:
            print(f"\nSALTADO {etiqueta}: {type(e).__name__}: {str(e)[:160]}")
            continue
        todo[etiqueta] = (res, tiempos)
    for etiqueta, (res, tiempos) in todo.items():
        print(f"\n{'=' * 74}\nTAMAÑO {etiqueta}\n{'=' * 74}")
        print(f"tiempo en esta máquina: en crudo {coma(tiempos['en crudo'] / 60)} min; "
              f"adiestrada {coma(tiempos['adiestrada'] / 60)} min (carga del modelo incluida).")
        for k, (orden, pregunta, sin_signos) in enumerate(PETICIONES, 1):
            print(f"\n--- petición {k} ---\n  orden:               {orden}\n  pregunta:            {pregunta}\n"
                  f"  pregunta sin signos: {sin_signos}")
            for version in ("en crudo", "adiestrada"):
              for forma in FORMAS:
                texto, n, cerro = res[(k - 1, forma, version)]
                clase, porque = clasificar(texto)
                fin = "cerró su turno" if cerro else f"cortado a los {MAX_NUEVOS} trozos"
                print(f"\n[{forma}, {version}] ({n} trozos; {fin})")
                print(texto)
                print(f"-> {clase} ({porque}){repite(texto, PETICIONES[k - 1][FORMAS.index(forma)])}")
    resumen = {}
    for etiqueta, (res, _) in todo.items():
        for (k, forma, version), (texto, _, _) in res.items():
            resumen.setdefault((etiqueta, forma, version), []).append(clasificar(texto)[0])
    print(f"\n{'=' * 74}\nRESUMEN (según la regla; de las 5 peticiones, cuántas «contestan»)\n{'=' * 74}")
    print("Las preguntas sin signos: la regla no mira sus palabras, así que una que se repite a sí misma sale «contesta»;")
    print("la línea «Además: repite su petición.» de cada texto lo dice.")
    for (etiqueta, forma, version), clases in sorted(resumen.items()):
        print(f"{etiqueta:>7}  {forma:<9} {version:<11} contesta {clases.count('contesta')} de {len(clases)}")
    for l in lo_que_cita_el_libro(todo):
        print(l)
    print()
    print("\n".join(seccion_gpt3()))      # Orden 178.1


if __name__ == "__main__":
    main()
