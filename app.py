"""
Webapp del torneo de videojuegos.

- Lee los participantes de la hoja de Google publicada como CSV.
- Los guarda en la sesión y se actualizan con un botón.
- Genera emparejamientos aleatorios por juego. En los juegos por equipos,
  los que se inscribieron con el mismo equipo juegan juntos.

Para ejecutarla en local:  streamlit run app.py
"""
import random
from collections import Counter
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import streamlit as st

from emparejamientos import (
    clave,
    duelos,
    duelos_sin_repetir_grupo,
    formar_equipos,
    jugadores_de,
    limpiar_participantes,
    partidas_grupales,
)

# Configuración de la página
st.set_page_config(
    page_title="Press Start™ - Torneo Davante",
    page_icon=str(Path(__file__).parent / "favicon_press_start.png"),
    layout="wide",
    initial_sidebar_state=380,  # barra lateral algo más ancha por defecto (px)
)

# Logo arriba a la izquierda; con la barra lateral cerrada se ve solo el icono
st.logo(
    str(Path(__file__).parent / "logo_davante.png"),
    size="large",
    icon_image=str(Path(__file__).parent / "icono_davante.png"),
)

ZONA = ZoneInfo("Europe/Madrid")  # el servidor de Streamlit Cloud va en hora UTC
FORMATOS = ["1 vs 1", "Equipos", "Partidas grupales"]

# Formato inicial de cada juego (se puede cambiar en la barra lateral)
CONFIG_INICIAL = {
    "Counter-Strike":    {"formato": "Equipos",           "tam": 5,  "icono": ":material/my_location:"},
    "League of Legends": {"formato": "1 vs 1",            "tam": 2,  "icono": ":material/shield:"},
    "Rocket League":     {"formato": "1 vs 1",            "tam": 2,  "icono": ":material/directions_car:"},
    "Fall Guys":         {"formato": "Partidas grupales", "tam": 10, "icono": ":material/emoji_events:"},
}
TAM_POR_DEFECTO = {"Equipos": 5, "Partidas grupales": 10}
COLOR_ACENTO = "#86A3B3"  # gris acero del tema Vantage (el lima se reserva para lo principal)


def url_por_defecto() -> str:
    """Lee la URL del CSV de los secrets (Streamlit Cloud o .streamlit/secrets.toml)."""
    try:
        return st.secrets["CSV_URL"]
    except Exception:
        return ""


def ahora() -> str:
    return datetime.now(ZONA).strftime("%H:%M:%S")


def cargar_participantes(url: str):
    """Descarga el CSV y guarda los participantes en la sesión."""
    try:
        df_raw = pd.read_csv(url)
        df, duplicados = limpiar_participantes(df_raw)
    except Exception as e:
        st.session_state.error = f"No se pudo leer la hoja: {e}"
        return
    st.session_state.participantes = df
    st.session_state.duplicados = duplicados
    st.session_state.actualizado = ahora()
    st.session_state.error = None


# Texto oscuro en el botón principal: el tema no tiene opción para el color
# del texto y, por defecto, sale blanco sobre el verde (no se lee)
st.markdown(
    """<style>
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-primary"] p { color: #0A1A0C !important; }
    [data-testid="stBaseButton-primary"]:hover { background-color: #7CE284 !important; }
    </style>""",
    unsafe_allow_html=True,
)


# --- ESTADO DE LA SESIÓN ---
# st.session_state guarda datos entre interacciones: Streamlit vuelve a ejecutar
# el script entero cada vez que pulsas algo, y así no se pierde la lista.
for nombre, valor in {
    "participantes": None,
    "duplicados": 0,
    "actualizado": None,
    "error": None,
    "intentado": False,
    "resultados": {},
}.items():
    if nombre not in st.session_state:
        st.session_state[nombre] = valor

# --- SIDEBAR: DATOS Y CONFIGURACIÓN ---
st.sidebar.header("Participantes", anchor=False)

# La URL se lee solo de los Secrets: no se muestra en la página
url = url_por_defecto()
if not url:
    st.sidebar.error("Falta la URL del CSV. Añádela en Secrets como CSV_URL.")

if st.sidebar.button("Actualizar participantes", icon=":material/refresh:",
                     width="stretch", type="primary"):
    cargar_participantes(url)
elif not st.session_state.intentado and url:
    cargar_participantes(url)  # primera carga automática
st.session_state.intentado = True

if st.session_state.error:
    st.sidebar.error(st.session_state.error)
if st.session_state.actualizado:
    st.sidebar.caption(
        f"Última actualización: {st.session_state.actualizado}. "
        "Google puede tardar unos minutos en reflejar las respuestas nuevas."
    )

st.sidebar.header("Formato por juego", anchor=False)
config = {}
for juego, inicial in CONFIG_INICIAL.items():
    with st.sidebar.expander(f"{inicial['icono']} {juego}"):
        formato = st.selectbox(
            "Formato",
            FORMATOS,
            index=FORMATOS.index(inicial["formato"]),
            key=f"formato_{juego}",
        )
        tam = 2
        if formato != "1 vs 1":
            por_defecto = inicial["tam"] if formato == inicial["formato"] else TAM_POR_DEFECTO[formato]
            etiqueta = "Jugadores por equipo" if formato == "Equipos" else "Máximo de jugadores por partida"
            tam = st.number_input(etiqueta, min_value=2, max_value=100, value=por_defecto,
                                  step=1, key=f"tam_{juego}_{formato}")
        config[juego] = {"formato": formato, "tam": int(tam), "icono": inicial["icono"]}

semilla_txt = st.sidebar.text_input(
    "Código de sorteo (opcional)",
    placeholder="Vacío = sorteo al azar",
    help=(
        "Déjalo vacío para un sorteo totalmente aleatorio. "
        "Cada sorteo muestra su código: si lo escribes aquí y vuelves a generar "
        "con los mismos jugadores, salen exactamente los mismos emparejamientos. "
        "Sirve para repetir o demostrar un sorteo."
    ),
)

# --- ACERCA DE (pie de la barra lateral) ---
st.sidebar.divider()
st.sidebar.caption(
    "**Press Start™ - Torneo Davante**  \n"
    "Diseño y desarrollo: **Roberto Trobo**.  \n"
    "Python + Streamlit - [Código en GitHub](https://github.com/trobodev/torneo-davante)  \n"
    "Tema visual: [Vantage, de Hallmark](https://github.com/nutlope/hallmark) (MIT)  \n"
    "© 2026. Todos los derechos reservados."
)

# --- CABECERA ---
# En una columna para que en el móvil se adapte al ancho de la pantalla
# Título a la izquierda y descripción a la derecha, centrados en vertical
# (en el móvil las columnas se apilan: título arriba, descripción debajo)
col_titulo, col_desc = st.columns([1, 2], gap="large", vertical_alignment="center")
col_titulo.image(str(Path(__file__).parent / "titulo_press_start.png"), width="stretch")
col_desc.markdown(
    "**Torneo de videojuegos Davante.** Los participantes se validan en la puerta con el QR "
    "y aquí se sortean las partidas de cada juego: Counter-Strike, League of Legends, "
    "Rocket League y Fall Guys. Pulsa **Actualizar participantes** para cargar a los "
    "validados y genera los emparejamientos en la pestaña de cada juego."
)

df = st.session_state.participantes
if df is None:
    st.info("Todavía no hay participantes cargados. Pulsa **Actualizar participantes** en la barra lateral.")
    st.stop()

st.caption(
    f"{len(df)} participantes validados - "
    f"{st.session_state.duplicados} respuestas repetidas ignoradas (se usa la última de cada persona)"
)

columnas = st.columns(len(config) + 1)
columnas[0].metric("Participantes", len(df))
for col, (juego, cfg) in zip(columnas[1:], config.items()):
    col.metric(juego, len(jugadores_de(df, juego)))

st.divider()


# --- FUNCIONES DE PINTADO ---
def tarjetas(elementos, por_fila: int = 3):
    """Reparte elementos en filas de `por_fila` columnas. Cada elemento es (título, líneas)."""
    for inicio in range(0, len(elementos), por_fila):
        cols = st.columns(por_fila)
        for col, (titulo, lineas) in zip(cols, elementos[inicio:inicio + por_fila]):
            with col.container(border=True):
                st.markdown(f"**{titulo}**")
                for linea in lineas:
                    st.markdown(linea)


def generar(juego: str, cfg: dict, df_juego: pd.DataFrame):
    """Genera los emparejamientos de un juego y los guarda en la sesión."""
    texto = semilla_txt.strip()
    semilla = int(texto) if texto.isdigit() else random.randint(1000, 999999)
    rng = random.Random(f"{semilla}-{juego}")  # semilla distinta por juego
    jugadores = df_juego["Jugador"].tolist()

    resultado = {
        "semilla": semilla,
        "hora": ahora(),
        "formato": cfg["formato"],
        "tam": cfg["tam"],
        "jugadores": sorted(jugadores),
    }
    if cfg["formato"] == "1 vs 1":
        resultado["partidos"], resultado["descansa"] = duelos(jugadores, rng)
    elif cfg["formato"] == "Partidas grupales":
        resultado["partidas"] = partidas_grupales(jugadores, cfg["tam"], rng)
    else:
        equipos, suplentes, avisos = formar_equipos(df_juego, cfg["tam"], rng)
        partidos, descansa = duelos_sin_repetir_grupo(equipos, rng)
        resultado.update(equipos=equipos, suplentes=suplentes, avisos=avisos,
                         partidos=partidos, descansa=descansa)
    st.session_state.resultados[juego] = resultado


def tabla_resultado(juego: str, res: dict) -> pd.DataFrame:
    """Convierte el resultado en una tabla para descargarla en CSV."""
    filas = []
    if res["formato"] == "Partidas grupales":
        for i, partida in enumerate(res["partidas"], start=1):
            filas += [{"Juego": juego, "Partida": i, "Jugador": j} for j in partida]
    elif res["formato"] == "1 vs 1":
        for i, (a, b) in enumerate(res["partidos"], start=1):
            filas.append({"Juego": juego, "Partido": i, "Lado A": a, "Lado B": b})
        if res["descansa"]:
            filas.append({"Juego": juego, "Partido": "Descansa", "Lado A": res["descansa"], "Lado B": ""})
    else:
        partido_de = {}
        for i, (a, b) in enumerate(res["partidos"], start=1):
            partido_de[a] = partido_de[b] = i
        for equipo in res["equipos"]:
            for j in equipo["Miembros"]:
                filas.append({"Juego": juego, "Partido": partido_de.get(equipo["Equipo"], "Descansa"),
                              "Equipo": equipo["Equipo"], "Jugador": j,
                              "Añadido": "Sí" if j in equipo["Añadidos"] else ""})
        filas += [{"Juego": juego, "Partido": "", "Equipo": "Suplente", "Jugador": j, "Añadido": ""}
                  for j in res["suplentes"]]
    return pd.DataFrame(filas)


def mostrar_juego(juego: str, cfg: dict):
    df_juego = jugadores_de(df, juego)
    detalle = "" if cfg["formato"] == "1 vs 1" else f" (máx. {cfg['tam']})" if cfg["formato"] == "Partidas grupales" \
        else f" ({cfg['tam']} vs {cfg['tam']})"
    st.subheader(juego, anchor=False)
    st.caption(f"{cfg['formato']}{detalle}")
    st.write(f"**{len(df_juego)}** jugadores apuntados.")

    if cfg["formato"] == "Equipos":
        con_equipo_sin_juego = df[(df["Equipo"].map(clave) != "") & ~df.index.isin(df_juego.index)]
        if not con_equipo_sin_juego.empty:
            st.warning(
                "Estas personas pusieron equipo pero no marcaron este juego, así que no entran: "
                + ", ".join(con_equipo_sin_juego["Jugador"])
            )

    minimo = 2 * cfg["tam"] if cfg["formato"] == "Equipos" else 2
    if len(df_juego) < minimo:
        st.info(f"Hacen falta al menos {minimo} jugadores para generar emparejamientos.")
        return

    if st.button("Generar emparejamientos", icon=":material/shuffle:", key=f"generar_{juego}"):
        generar(juego, cfg, df_juego)

    res = st.session_state.resultados.get(juego)
    if res is None:
        return

    st.caption(f"Generado a las {res['hora']} - Código de sorteo: **{res['semilla']}**")
    if res["formato"] != cfg["formato"] or res["tam"] != cfg["tam"]:
        st.warning("Has cambiado el formato desde que se generaron. Vuelve a pulsar «Generar emparejamientos» para aplicarlo.")
    if res["jugadores"] != sorted(df_juego["Jugador"]):
        st.warning("La lista de jugadores ha cambiado desde que se generaron. Vuelve a pulsar «Generar emparejamientos» si quieres incluir los cambios.")

    if res["formato"] == "1 vs 1":
        tarjetas([(f"Partido {i}", [f"{a}  :gray[vs]  {b}"]) for i, (a, b) in enumerate(res["partidos"], start=1)])
        if res["descansa"]:
            st.info(f"**{res['descansa']}** pasa directamente a la siguiente ronda (número impar).")

    elif res["formato"] == "Partidas grupales":
        tarjetas([(f"Partida {i} - {len(p)} jugadores", [", ".join(p)])
                  for i, p in enumerate(res["partidas"], start=1)])

    else:
        for aviso in res["avisos"]:
            st.warning(aviso)
        miembros = {e["Equipo"]: e for e in res["equipos"]}

        def lineas_equipo(nombre):
            equipo = miembros[nombre]
            return [f"- {j}{' :gray[(añadido)]' if j in equipo['Añadidos'] else ''}" for j in equipo["Miembros"]]

        st.subheader("Partidos", anchor=False)
        for i, (a, b) in enumerate(res["partidos"], start=1):
            with st.container(border=True):
                st.markdown(f"**Partido {i}:** {a}  :gray[vs]  {b}")
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(f"*{a}*")
                    st.markdown("\n".join(lineas_equipo(a)))
                with col_b:
                    st.markdown(f"*{b}*")
                    st.markdown("\n".join(lineas_equipo(b)))
        if res["descansa"]:
            st.info(f"**{res['descansa']}** pasa directamente a la siguiente ronda (número impar de equipos).")
            st.markdown("\n".join(lineas_equipo(res["descansa"])))
        st.caption("(añadido) = jugador sin equipo que se ha sumado para completar.")
        if res["suplentes"]:
            st.warning("Suplentes (no llegan a formar equipo): " + ", ".join(res["suplentes"]))

    csv = tabla_resultado(juego, res).to_csv(index=False, sep=";").encode("utf-8-sig")
    st.download_button(
        "Descargar emparejamientos (CSV)",
        icon=":material/download:",
        data=csv,
        file_name=f"emparejamientos_{clave(juego).replace(' ', '_')}.csv",
        mime="text/csv",
        key=f"descargar_{juego}",
    )


def forma_mas_comun(nombres) -> str:
    """De todas las formas de escribir un equipo, la que más se repite."""
    return Counter(" ".join(str(n).split()) for n in nombres).most_common(1)[0][0]


# --- PESTAÑAS ---
pestanas = st.tabs([":material/group: Participantes"] + [f"{cfg['icono']} {juego}" for juego, cfg in config.items()])

with pestanas[0]:
    conteo = pd.DataFrame(
        [{"Juego": juego, "Jugadores": len(jugadores_de(df, juego))} for juego in config]
    )
    c1, c2 = st.columns([2, 3])
    with c1:
        fig = px.bar(conteo.sort_values("Jugadores"), x="Jugadores", y="Juego", orientation="h",
                     text="Jugadores", title="Jugadores por juego")
        fig.update_traces(marker_color=COLOR_ACENTO)
        fig.update_layout(height=320, showlegend=False, plot_bgcolor="rgba(0,0,0,0)",
                          paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")
    with c2:
        busqueda = st.text_input("Buscar participante", placeholder="Nombre o apellido",
                                 icon=":material/search:")
        tabla = df.assign(Juegos=df["Juegos"].map(", ".join))[["Jugador", "Clase", "Juegos", "Equipo"]]
        if busqueda:
            tabla = tabla[tabla["Jugador"].map(clave).str.contains(clave(busqueda), regex=False)]
        st.dataframe(tabla, width="stretch", hide_index=True, height=320)

    equipos = df[df["Equipo"].map(clave) != ""]
    if not equipos.empty:
        st.subheader("Equipos inscritos", anchor=False)
        resumen = (equipos.assign(K=equipos["Equipo"].map(clave))
                   .groupby("K").agg(Equipo=("Equipo", forma_mas_comun), Jugadores=("Jugador", ", ".join),
                                     Total=("Jugador", "count"))
                   .reset_index(drop=True))
        st.dataframe(resumen, width="stretch", hide_index=True)

for pestana, (juego, cfg) in zip(pestanas[1:], config.items()):
    with pestana:
        mostrar_juego(juego, cfg)
