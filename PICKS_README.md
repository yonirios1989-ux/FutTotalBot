# FutTotalBot · picks automáticos (versión inicial)

El motor analiza partidos programados dentro de los próximos tres días y estadísticas reales del archivo futbol.db. Por ahora genera solo líneas de **remates totales**. No ejecuta apuestas.

## Comandos

- `/picks`: ranking actual generado por GitHub Actions.
- `/calidad`: cobertura real por métrica; una estadística ausente nunca equivale a cero.

## Filtros conservadores

- Al menos 8 partidos del jugador con remates verificados y 600 minutos sumados.
- Última actuación dentro de los 35 días anteriores.
- Al menos 3 partidos con cobertura del rival y 70% de cobertura de los jugadores.
- Al menos 75% de cumplimiento histórico de la línea en la muestra observada.
- Índice de consistencia: límite inferior de Wilson unilateral aproximado al 90%, mínimo 55%. **No es una probabilidad calibrada de éxito**, y no debe utilizarse como tal.
- Máximo un candidato por jugador y dos por partido, cinco en total.
- No se incluyen cuotas y no se supone que el jugador sea titular; verificar mercado, cuota, convocatoria y alineación.
- Si no supera los filtros ninguno, el informe queda vacío.

## Generación

GitHub Actions ejecuta `Selección automática de picks estadísticos` diariamente a las 11:51 UTC (08:51 Argentina), además de poder iniciarse con `workflow_dispatch`. Usa el secreto `PITCH_API_KEY` ya existente para consultar `status=upcoming` y publica `picks.json`.

## Alertas automáticas por Telegram: configuración pendiente

Para enviar automáticamente las alertas del día desde GitHub Actions, configurar en **Settings > Secrets and variables > Actions**:

- `TELEGRAM_TOKEN`: el token existente del bot (actualmente en Render). Mantener secreto.
- `TELEGRAM_CHAT_ID`: ID numérico del chat donde se desean recibir las notificaciones. Se aceptan varios IDs separados por comas.

El workflow omite notificaciones si falta alguno de estos dos secretos o si el día no tiene candidatos aprobados. Los comandos `/picks` y `/calidad` no dependen de que la entrega automática esté configurada.

## Alcances

No se pueden calcular probabilidades predictivas o valor esperado sin una evaluación retrospectiva y sin cuotas reales de Bet365. Tampoco se sugiere confiar en estimaciones de remates concedidos de un rival cuando la cobertura es parcial. La propuesta futura consiste en medir calibración, verificar cuotas, confirmación de alineaciones y resultados de picks registrados.
