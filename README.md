# Press Start™ - Torneo Davante

Webapp de emparejamientos para el torneo de videojuegos del Instituto Davante. Lee a los participantes que se validan en la puerta con un Google Form y genera los sorteos de cada juego.

**App:** [torneo-davante.streamlit.app](https://torneo-davante.streamlit.app)

![Captura de la app](captura.png)

## Funcionalidades

- Carga de participantes desde una hoja de Google publicada como CSV, con un botón para actualizar.
- Respuestas repetidas: se queda la más reciente de cada persona, según la marca temporal.
- Tres formatos configurables por juego: 1 vs 1, equipos y partidas grupales.
- Equipos: agrupa a quienes escriben el mismo nombre (sin distinguir mayúsculas, tildes ni espacios), completa los equipos incompletos con jugadores sueltos y evita que se enfrenten dos partes de un mismo grupo.
- Código de sorteo para repetir exactamente un emparejamiento.
- Descarga de los emparejamientos en CSV.

## Cómo funciona

```
Google Form (QR en la puerta)
  -> Hoja de cálculo de Google
  -> Pestaña "Publica" (sin teléfono ni correo), publicada como CSV
  -> App en Streamlit Community Cloud
```

## Estructura

| Archivo | Contenido |
| --- | --- |
| `app.py` | Interfaz de la app |
| `emparejamientos.py` | Lógica: limpieza de datos y emparejamientos |
| `requirements.txt` | Dependencias |
| `.streamlit/config.toml` | Tema visual |
| `*.png` | Logos, título y captura |

## Puesta en marcha

### 1. Preparar la hoja

En una pestaña nueva llamada `Publica`, copia solo las columnas que necesita la app:

```
=QUERY('Respuestas de formulario 1'!A:H; "select A, B, C, F, G, H"; 1)
```

Publica esa pestaña en **Archivo > Compartir > Publicar en la web**, en formato **CSV**, y copia la URL.

### 2. Ejecutar en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

La URL del CSV se lee de `.streamlit/secrets.toml`, que no se sube al repositorio:

```toml
CSV_URL = "https://docs.google.com/spreadsheets/d/e/.../pub?gid=...&single=true&output=csv"
```

### 3. Desplegar en Streamlit Community Cloud

1. En [share.streamlit.io](https://share.streamlit.io), crea una app a partir de este repositorio con `app.py` como archivo principal.
2. En **Advanced settings > Secrets**, añade la línea `CSV_URL` anterior.
3. Tras cambiar `emparejamientos.py` o `config.toml`, reinicia la app desde **Manage app > Reboot app**.

## Tecnologías

Python, Streamlit, pandas y Plotly.

## Créditos

- Tema visual basado en [Vantage](https://github.com/nutlope/hallmark), de Hallmark (licencia MIT).
- Fuente [Geologica](https://fonts.google.com/specimen/Geologica) (SIL Open Font License).
- Logotipo de Davante: propiedad del Instituto Davante.

## Autor

Diseño y desarrollo: **Roberto Trobo** - [github.com/trobodev](https://github.com/trobodev)

© 2026. Todos los derechos reservados.
