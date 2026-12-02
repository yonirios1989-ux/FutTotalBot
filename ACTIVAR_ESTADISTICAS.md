# Activar estadísticas reales

El bot responde en Telegram, pero necesita `futbol.db`. La base se construye en GitHub Actions y Render la descarga por HTTPS.

## 1. Crear un secreto en GitHub

En el repositorio `yonirios1989-ux/FutTotalBot` abrir **Settings → Secrets and variables → Actions → New repository secret**.

- Nombre exacto: `API_FOOTBALL_KEY`
- Valor: clave privada de API-Football obtenida de https://www.api-football.com/
- **Nunca** poner la clave en el código, en Render si no es necesario, ni en el chat.

Confirmar cobertura y cuota disponibles en el proveedor antes de ejecutar ingesta.

## 2. Lanzar una carga de prueba

Abrir **Actions → Ingesta de estadísticas de fútbol → Run workflow**, rama `main`.

- Para empezar, usar **dias = 3** y **liga = en** (Premier League) para consumir menos llamadas.
- Si el proveedor no tiene datos compatibles o falta la clave, la tarea informará un error en lugar de publicar una base vacía.
- No lanzar repetidamente la tarea si la cuota del proveedor es baja.
- Luego se puede ejecutar para **todas** las ligas y ampliar la ventana; el límite diario del código es 100 solicitudes menos una reserva de 5.

El workflow verifica la integridad SQLite y solo publica `futbol.db` si hay registros estadísticos reales. Se ejecuta automáticamente cada día a las 10:17 UTC, siempre que GitHub Actions y el proveedor estén disponibles. La programación no garantiza ejecución puntual.

## 3. Conectar la base a Render

En **Render → FutTotalBot → Environment**, agregar:

```
DB_URL=https://raw.githubusercontent.com/yonirios1989-ux/FutTotalBot/main/futbol.db
```

Guardar y desplegar. El servicio actualiza la base al arrancar y la reconsulta según su período de caché. Usar `/estado` en Telegram para ver la fecha del último partido.

La URL pública es de solo lectura y contiene **datos deportivos públicos**, no claves ni apuestas del usuario.

## Comportamiento

- La base se construye incrementalmente y GitHub conserva el fichero en `main`.
- Si la cuota diaria se agota, se posponen partidos pendientes.
- Si una liga carece de estadísticas de jugadores, puede registrar partidos sin filas útiles.
- GitHub Actions puede producir commits automáticos sobre `main`; esto también puede disparar un nuevo despliegue de Render si está configurado con autodeploy.
- Render Free puede suspenderse por inactividad y retrasar respuestas de Telegram.

## Diagnóstico

Si `/estado` dice que no hay base, comprobar este orden:
1. ¿La acción terminó con éxito?
2. ¿Aparece `futbol.db` en `main`?
3. ¿`DB_URL` está configurado exactamente como se muestra arriba?
4. ¿Los logs de Render indican descarga de la base?
5. ¿El bot informa partidos procesados y jugadores mayores que cero?

Si hay error de autorización o respuesta de la API, revisar primero la clave y el plan. No cargar datos de muestra como si fueran reales.
