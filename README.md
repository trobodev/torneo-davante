# 🎮 Torneo de videojuegos: emparejamientos

Webapp en Python (Streamlit) que lee los participantes validados desde una hoja de Google
(alimentada por un Google Form con QR) y genera emparejamientos aleatorios por juego.

| Juego | Formato por defecto |
|---|---|
| 🔫 Counter-Strike | Equipos 5 vs 5 |
| 🧙 League of Legends | 1 vs 1 |
| 🚗 Rocket League | 1 vs 1 |
| 👑 Fall Guys | Partidas grupales (máx. 10) |

Los formatos y tamaños se pueden cambiar desde la barra lateral.

## Funcionalidades

- **Lectura de la hoja** publicada como CSV, con un botón para actualizar.
- **Duplicados**: si alguien rellena el formulario varias veces, se usa su última respuesta.
- **1 vs 1**: parejas aleatorias. Si el número es impar, uno pasa directamente.
- **Partidas grupales**: partidas equilibradas (23 jugadores con máximo 10 → 8 + 8 + 7).
- **Equipos**: los que escriben el mismo nombre de equipo juegan juntos (sin distinguir
  mayúsculas, tildes ni espacios). Los equipos incompletos se completan con jugadores sin
  equipo, el resto forma equipos aleatorios y los que sobran quedan como suplentes.
- **Semilla** opcional para repetir exactamente el mismo sorteo.
- Descarga de los emparejamientos en CSV.

## Estructura

```
app.py               Interfaz (Streamlit)
emparejamientos.py   Lógica: limpieza de datos y emparejamientos
requirements.txt     Dependencias
.streamlit/secrets.toml.example   Plantilla para la URL del CSV
```

## Preparar la hoja de Google

1. Crea una pestaña `Publica` con solo las columnas necesarias (sin teléfono ni correo):
   `=QUERY(Form_Responses!A:H; "select B, C, F, G, H"; 1)`
2. **Archivo → Compartir → Publicar en la web**, elige la pestaña `Publica` y el formato
   **CSV**. Deja desmarcado "Restringir el acceso".
3. Copia la URL (termina en `output=csv`).

## Ejecutar en local

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # y pega tu URL
streamlit run app.py
```

## Desplegar en Streamlit Community Cloud

1. Sube este repo a GitHub (sin `secrets.toml`, ya está en `.gitignore`).
2. Entra en <https://share.streamlit.io> con tu cuenta de GitHub → **Create app**.
3. Elige el repo, la rama `main` y el archivo `app.py`.
4. En **Advanced settings → Secrets** pega:
   `CSV_URL = "tu_url_del_csv"`
5. **Deploy**. Tendrás un enlace público del tipo `https://<nombre>.streamlit.app`.
