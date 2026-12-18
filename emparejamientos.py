"""
Lógica del torneo: limpieza de los datos de la hoja y generación de emparejamientos.

Este módulo NO usa Streamlit a propósito: así se puede probar por separado
(por ejemplo, desde la terminal) y la app solo se encarga de la interfaz.
"""
import math
import random
from collections import Counter
import unicodedata

import pandas as pd

# Columnas que la app necesita y palabras clave para encontrarlas en la hoja.
# Se buscan por "contiene", así que da igual que la cabecera sea "Clase (salón)"
# o "Categorías (juegos)".
COLUMNAS = {
    "Nombre": ("nombre",),
    "Apellido": ("apellido",),
    "Clase": ("clase", "curso"),
    "Juegos": ("categor", "juego"),
    "Equipo": ("equipo",),
    "Marca": ("marca temporal", "timestamp"),
}
OBLIGATORIAS = {"Nombre", "Juegos"}


def nombre_bonito(texto: str) -> str:
    """Arregla nombres escritos todo en minúsculas o todo en mayúsculas.

    "  mario " -> "Mario", "CANO" -> "Cano"; "María José" se queda igual.
    """
    texto = " ".join(str(texto).split())
    if texto and (texto.islower() or texto.isupper()):
        return texto.title()
    return texto


def clave(texto) -> str:
    """Normaliza un texto para compararlo: sin tildes, minúsculas y espacios simples.

    "  Los  Pingüinos " -> "los pinguinos"
    """
    if texto is None or (isinstance(texto, float) and math.isnan(texto)):
        return ""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().split())


def normalizar_juego(texto: str) -> str:
    """Unifica las distintas formas de escribir cada juego."""
    low = clave(texto)
    if not low:
        return ""
    if "counter" in low or low in ("cs", "cs2", "csgo", "cs:go"):
        return "Counter-Strike"
    if "league of legends" in low or low == "lol":
        return "League of Legends"
    if "rocket" in low:
        return "Rocket League"
    if "fall guys" in low or "fallguys" in low:
        return "Fall Guys"
    return str(texto).strip()


def separar_juegos(texto) -> list:
    """'League of Legends, Counter-Strike' -> ['Counter-Strike', 'League of Legends']"""
    partes = str(texto).split(",")
    return sorted({normalizar_juego(p) for p in partes if clave(p)})


def detectar_columnas(df: pd.DataFrame):
    """Devuelve {columna_original: nombre_interno} y la lista de columnas que faltan."""
    renombrar = {}
    for destino, palabras in COLUMNAS.items():
        for col in df.columns:
            if col in renombrar:
                continue
            if any(p in clave(col) for p in palabras):
                renombrar[col] = destino
                break
    faltan = [c for c in COLUMNAS if c not in renombrar.values()]
    return renombrar, faltan


def limpiar_participantes(df_raw: pd.DataFrame):
    """Convierte el CSV de la hoja en una tabla limpia de participantes únicos.

    Devuelve (tabla, número_de_respuestas_duplicadas_descartadas).
    Si alguien rellenó el formulario varias veces, se queda la ÚLTIMA respuesta
    (el formulario añade las filas en orden cronológico).
    """
    renombrar, faltan = detectar_columnas(df_raw)
    if OBLIGATORIAS & set(faltan):
        raise ValueError(
            f"No encuentro las columnas {sorted(OBLIGATORIAS & set(faltan))} en la hoja. "
            f"Columnas recibidas: {list(df_raw.columns)}"
        )

    df = df_raw.rename(columns=renombrar)[list(renombrar.values())].copy()
    for col in COLUMNAS:
        if col not in df.columns:
            df[col] = ""

    df = df.fillna("")
    for col in COLUMNAS:
        df[col] = df[col].astype(str).str.strip()

    df = df[df["Nombre"] != ""].copy()
    df["Clave"] = df["Nombre"].map(clave) + "|" + df["Apellido"].map(clave)

    # Si hay marca temporal, se ordena por hora: así "la última respuesta" es la
    # más reciente aunque alguien haya pegado filas desordenadas en la hoja.
    # dayfirst=True porque Google usa el formato español 18/12/2026 13:15:00.
    # kind="stable" respeta el orden original de las filas sin hora.
    if (df["Marca"] != "").any():
        df["_hora"] = pd.to_datetime(df["Marca"], dayfirst=True, errors="coerce")
        df = df.sort_values("_hora", kind="stable", na_position="first")

    total = len(df)
    df = df.drop_duplicates(subset="Clave", keep="last")
    duplicados = total - len(df)

    df["Juegos"] = df["Juegos"].map(separar_juegos)
    df["Jugador"] = (df["Nombre"].map(nombre_bonito) + " " + df["Apellido"].map(nombre_bonito)).str.strip()

    columnas = ["Jugador", "Nombre", "Apellido", "Clase", "Juegos", "Equipo", "Clave"]
    return df[columnas].reset_index(drop=True), duplicados


def jugadores_de(df: pd.DataFrame, juego: str) -> pd.DataFrame:
    """Filas de los participantes que marcaron ese juego."""
    return df[df["Juegos"].map(lambda juegos: juego in juegos)]


# ---------------------------------------------------------------------------
# Emparejamientos
# ---------------------------------------------------------------------------

def duelos(participantes, rng: random.Random):
    """Empareja de dos en dos al azar (sirve para jugadores o para equipos).

    Devuelve (lista_de_partidos, quien_descansa). Si el número es impar,
    el último pasa directamente a la siguiente ronda.
    """
    lista = list(participantes)
    rng.shuffle(lista)
    partidos = [(lista[i], lista[i + 1]) for i in range(0, len(lista) - 1, 2)]
    descansa = lista[-1] if len(lista) % 2 else None
    return partidos, descansa


def duelos_sin_repetir_grupo(equipos, rng: random.Random, intentos: int = 200):
    """Como duelos(), pero evita que se enfrenten dos equipos del mismo grupo
    (por ejemplo "Los Pros" contra "Los Pros (2)").

    Prueba varios sorteos y se queda con el primero sin choques. Si no hay
    ninguno posible (por ejemplo, solo hay dos equipos y son del mismo grupo),
    se queda con el que tenga menos. Como usa el mismo `rng`, el código de
    sorteo sigue repitiendo exactamente el mismo resultado.
    """
    grupo_de = {e["Equipo"]: e.get("Grupo") for e in equipos}
    nombres = [e["Equipo"] for e in equipos]

    def choques(partidos):
        return sum(1 for a, b in partidos if grupo_de[a] and grupo_de[a] == grupo_de[b])

    mejor = None
    for _ in range(intentos):
        partidos, descansa = duelos(nombres, rng)
        n = choques(partidos)
        if mejor is None or n < mejor[0]:
            mejor = (n, partidos, descansa)
        if n == 0:
            break
    return mejor[1], mejor[2]


def partidas_grupales(jugadores, maximo: int, rng: random.Random):
    """Reparte a los jugadores en partidas de como mucho `maximo` personas.

    Las partidas quedan equilibradas: con 23 jugadores y máximo 10 salen
    3 partidas de 8, 8 y 7 (en vez de 10, 10 y 3).
    """
    lista = list(jugadores)
    rng.shuffle(lista)
    if not lista:
        return []
    num_partidas = math.ceil(len(lista) / maximo)
    partidas = [[] for _ in range(num_partidas)]
    for i, jugador in enumerate(lista):
        partidas[i % num_partidas].append(jugador)
    return partidas


def formar_equipos(df_juego: pd.DataFrame, tam: int, rng: random.Random):
    """Forma equipos de `tam` jugadores priorizando los equipos inscritos.

    1. Los que escribieron el mismo nombre de equipo van juntos. Se compara sin
       tildes, mayúsculas ni espacios de más ("Los Pros" = "los  pros"), y se
       muestra la forma de escribirlo que más se repite.
    2. Si un equipo tiene más de `tam` jugadores, se divide.
    3. Los equipos incompletos se completan con jugadores sin equipo, empezando
       por los que están más cerca de completarse.
    4. Con el resto de jugadores sueltos se forman equipos aleatorios.
    5. Los que sobran quedan como suplentes.

    Devuelve (equipos, suplentes, avisos). Cada equipo es un diccionario:
    {"Equipo": nombre, "Miembros": [...], "Añadidos": [...], "Origen": texto}
    """
    avisos = []
    grupos = {}  # clave del equipo -> {"nombre": nombre original, "miembros": [...]}
    solos = []

    for _, fila in df_juego.iterrows():
        k = clave(fila["Equipo"])
        if k:
            grupo = grupos.setdefault(k, {"formas": Counter(), "miembros": []})
            grupo["formas"][" ".join(fila["Equipo"].split())] += 1
            grupo["miembros"].append(fila["Jugador"])
        else:
            solos.append(fila["Jugador"])

    equipos = []
    for grupo in grupos.values():
        # Nombre a mostrar: la forma de escribirlo que más se repite
        grupo["nombre"] = grupo["formas"].most_common(1)[0][0]
        miembros = grupo["miembros"]
        rng.shuffle(miembros)
        if len(miembros) > tam:
            avisos.append(
                f"«{grupo['nombre']}» tiene {len(miembros)} jugadores (máximo {tam}): "
                f"se ha dividido en varios equipos."
            )
        trozos = [miembros[i:i + tam] for i in range(0, len(miembros), tam)]
        for n, trozo in enumerate(trozos, start=1):
            nombre = grupo["nombre"] if n == 1 else f"{grupo['nombre']} ({n})"
            equipos.append({"Equipo": nombre, "Miembros": trozo, "Añadidos": [],
                            "Origen": "Inscrito", "Grupo": clave(grupo["nombre"])})

    rng.shuffle(solos)

    # Completar equipos incompletos (primero los que tienen más miembros)
    for equipo in sorted(equipos, key=lambda e: -len(e["Miembros"])):
        while len(equipo["Miembros"]) < tam and solos:
            jugador = solos.pop()
            equipo["Miembros"].append(jugador)
            equipo["Añadidos"].append(jugador)
            equipo["Origen"] = "Inscrito + completado"

    # Equipos aleatorios con los jugadores sueltos que quedan
    n = 1
    while len(solos) >= tam:
        miembros = [solos.pop() for _ in range(tam)]
        equipos.append({"Equipo": f"Equipo aleatorio {n}", "Miembros": miembros,
                        "Añadidos": [], "Origen": "Aleatorio", "Grupo": None})
        n += 1

    suplentes = solos

    for equipo in equipos:
        if len(equipo["Miembros"]) < tam:
            avisos.append(f"«{equipo['Equipo']}» está incompleto ({len(equipo['Miembros'])}/{tam}).")

    return equipos, suplentes, avisos
