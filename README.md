# FutTotalBot + Scout Analyzer

Proyecto unificado que combina el bot estadístico de Telegram con un panel de evaluación y registro de pronósticos.

## Componentes

- `app.py`: servidor HTTP y webhook de Telegram. `GET /` comprueba respuesta; `GET /scout` abre el analizador.
- `bot_core.py`: comandos `/start`, `/remates`, `/arco`, `/atajadas`, `/faltas`, `/jugador`, `/equipo`, `/estado`.
- `futbol_api.py`, `ingesta.py` y `futbol_db.py`: consulta autorizada de API-Football, actualización y almacenamiento SQLite.
- `scout_panel.html`: formulario de pronósticos, probabilidades implícitas, alertas básicas y seguimiento de resultados reales vs. predicciones.

## Instalación de prueba local

Requiere Python 3.11+; el proyecto utiliza únicamente librería estándar.

```sh
python -m unittest discover -s tests -v
python -m compileall -q app.py bot_core.py futbol_api.py futbol_db.py ingesta.py config.py
```

Para probar el panel sin Telegram, ejecutá un servidor de archivos:
```sh
python -m http.server 8000
```
Abrí `http://localhost:8000/scout_panel.html`.

Para el bot, configurá las variables de entorno `TELEGRAM_TOKEN`, `PUBLIC_URL`, `DB_URL` y `CLAVE_CRON` en el hosting. `API_KEY` se utiliza exclusivamente para `ingesta.py`. Ver `config.py`.

## Publicación

El servicio usa `Procfile` (`web: python app.py`). En un hosting Python con URL HTTPS pública, configurá las variables de entorno y abrí `https://TU-HOST/scout`. El bot registra el webhook si `TELEGRAM_TOKEN` y `PUBLIC_URL` están presentes.

**No se ha desplegado esta rama ni validado el funcionamiento con Telegram real.** La base `futbol.db` debe generarse con `python ingesta.py` o descargarse desde `DB_URL`, con credenciales y cobertura válidas.

## Límites conocidos y privacidad

- El panel guarda picks en `localStorage`; no sincroniza entre distintos dispositivos o navegadores. Hacé respaldos JSON o CSV.
- La importación de capturas y sincronización automática de Scout Picks **no están desarrolladas**. Usar únicamente imágenes o exportaciones compartidas voluntariamente, o una API autorizada.
- Los datos de Bet365 deben verificarse en la casa; el panel no realiza apuestas.
- Las muestras históricas no representan probabilidades futuras calibradas; el EV+ publicado no está validado.
- El código está en un repositorio público: nunca escribir credenciales, IDs sensibles o datos personales en el código.
- La aplicación original contenía nombres de archivos con espacios. Esta rama incorpora los módulos correctos con guiones bajos para que Python pueda importarlos.

## Próximas tareas

1. Validar la integración con CI y probar los comandos contra una base de ejemplo.
2. Verificar los secretos, el despliegue existente y la fuente de `futbol.db`.
3. Añadir importador de datos aportados por el usuario, deduplicación y sincronización protegida.
4. Comparar los picks con datos de terceros autorizados y calibrar probabilidades antes de mostrar señales de valor.
