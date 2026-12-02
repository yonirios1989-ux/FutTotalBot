# Publicar FutTotalBot + Scout Analyzer en Koyeb

El panel se puede publicar **sin credenciales**. Telegram se habilita después, cuando la configuración esté completa.

## Paso 1: servicio web

1. Ingresar a https://app.koyeb.com/ y elegir **Create Web Service** (o buscar un servicio FutTotalBot ya existente).
2. Conectar GitHub y seleccionar el repositorio `yonirios1989-ux/FutTotalBot`, rama `main`.
3. Elegir **Buildpack** y configurar el comando de inicio `python app.py`. `Procfile` contiene el mismo comando.
4. Exponer el puerto que Koyeb entregue mediante `PORT`; la app ya lee esa variable.
5. Seleccionar una instancia apropiada. Verificar precios antes de confirmar.
6. Publicar y abrir `https://TU_DOMINIO_KOYEB/scout`.

### Comprobación mínima

- La ruta `/` responde con texto de diagnóstico.
- `/scout` abre el panel de picks.
- La publicación del panel **no** confirma el funcionamiento del bot de Telegram.

## Paso 2: habilitar Telegram con Secrets

Configurar estas variables **en Koyeb, jamás en GitHub ni en el chat**:

| Variable | Para qué sirve | Requerida |
| --- | --- | --- |
| `TELEGRAM_TOKEN` | Token BotFather | Telegram |
| `PUBLIC_URL` | URL pública HTTPS del servicio, sin barra final | Telegram |
| `CLAVE_CRON` | Clave aleatoria larga para proteger rutas administrativas y webhook | Telegram |
| `CHATS_PERMITIDOS` | IDs de chats autorizados separados por coma | Recomendada para bot privado |
| `DB_URL` | URL de descarga de `futbol.db` | Para estadísticas del bot |
| `API_KEY` | Token API-Football | Solo ingesta, no es necesario para el servicio de consultas |
| `GITHUB_TOKEN` | Lectura autenticada si DB_URL exige autenticación | Solo cuando aplique |

Con `PUBLIC_URL`, `TELEGRAM_TOKEN` y `CLAVE_CRON`, al iniciar el servidor se intentará registrar el webhook de Telegram. Si el servicio entra en suspensión por inactividad, la recepción de webhooks puede retrasarse: revisar límites del plan.

No pegar tokens ni contraseñas en tickets, commits, capturas o mensajes.

## Paso 3: base de datos

Este repositorio no contiene un archivo `futbol.db` confirmado para producción. La app puede mostrar el panel sin ese archivo, pero los comandos estadísticos requieren datos.

- Generar la base ejecutando `python ingesta.py` en un entorno con `API_KEY` válida y cobertura confirmada.
- Guardarla en almacenamiento duradero y suministrar una `DB_URL` HTTPS estable.
- **No** confiar en que el disco temporal de un servicio web conserve la base luego de reiniciar o escalar.
- Verificar fecha del último partido con `/estado`.
- No dar por hecho que hay una tarea diaria: el proyecto trae validación CI, **no** automatización de ingesta activa.

## Datos de Scout Analyzer

- Los registros se guardan en el navegador del dispositivo (localStorage), no en un servidor.
- Usar **Respaldo JSON** periódicamente; CSV para análisis.
- Si se borra el almacenamiento local o se cambia de navegador, los registros no aparecerán hasta importarlos.
- Las estadísticas declaradas de Scout Picks se transcriben manualmente, no hay integración oficial automática.

## Código y pruebas

```sh
python -m unittest discover -s tests -v
python app.py
```

El segundo comando puede iniciar el panel web incluso sin Telegram. Para la publicación definitiva, validar que la ejecución CI de la rama principal esté en verde.
