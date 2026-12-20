# Propuesta: cómo mejorar el bot

## Diagnóstico

El bot **ve bien y juega mal**. La lectura de pantalla es lo fuerte del proyecto (tropas por casilla con
seguimiento y velocidad, vida exacta de torres, reloj, elixir, mazo rival), pero las decisiones son tres
reglas fijas:

- *Defensa*: si hay enemigos en tu mitad, jugar en el centro (8,9) o (9,9) del lado con más.
- *Puente*: con 10 de elixir, al puente del lado de la torre enemiga más débil.
- *Hechizo*: donde pegue a varias unidades.

Lo que el bot **ya tiene y no usa** (revisado en `actions/`, `bot/plays.py`, `bot/policy.py`):

| Dato | Dónde está | Uso actual |
|---|---|---|
| Qué enemigo es (gigante, montapuercos, esbirros…) | `state.enemies[i].unit` | solo se cuentan, no importa cuál |
| Velocidad de cada tropa | `unit_tracker.py` | nada |
| Estadísticas de 110 unidades: vida, daño, alcance, ¿ataca aire?, ¿vuela?, ¿solo edificios? | `data/game_data.json` | nada |
| Reloj y elixir doble/triple | `state.timer`, `elixir_rate` | nada ("no action uses the timer yet") |
| Cartas del rival vistas | `opponent_deck.py` | nada |
| Siguiente carta en la mano | `state.cards[0]` | nada |

Con eso solo, sin entrenar nada, se puede escribir un cerebro mucho mejor.

## Plan por fases

### Fase 1 — Medir antes de tocar (1-2 sesiones)

Sin números no sabemos si una mejora mejora.

- Jugar 5-10 partidas con el bot de fábrica en **Training Camp** (no se pierden copas) con
  `save_images: true` y `save_labels: true`.
- `propio/medir.py` *(a escribir)*: lee los registros de `debug/` y saca, por partida, resultado y coronas,
  vida de torres propias y enemigas, cartas jugadas por minuto, elixir desperdiciado (segundos a 10/10),
  jugadas que no se confirmaron y aciertos de lectura (revisando a mano 50 capturas con `leer_captura.py`).
- Resultado: una tabla base para comparar cada cambio.

### Fase 2 — Un cerebro táctico propio (el salto grande)

Una `Policy` nueva en `propio/politica_tactica.py` que mira la mano entera y el tablero, usando las
estadísticas del juego en vez de reglas por carta. Así sirve para **cualquier mazo** sin escribir una
acción por carta.

1. **Amenazas por carril**: para cada enemigo de tu mitad o cerca del puente, estimar cuándo llega a tu
   torre (distancia ÷ velocidad del tracker) y cuánto daño hace (DPS × vida). Se suman por carril.
2. **Contra correcto**: elegir la carta que mejor responde a esa amenaza con las estadísticas:
   - aire → algo que `attacks_air`;
   - enjambre → daño en área (`area_damage_radius`) o hechizo;
   - tanque que `targets_only_buildings` → estructura en el centro para tirarlo de carril, o mucho DPS (mini P.E.K.K.A);
   - valor de la jugada = elixir del rival que neutralizás − elixir que gastás.
3. **Ubicación**: casillas calculadas, no fijas. Contra un tanque, unas casillas delante de su camino para
   que lo frenen las torres; contra tropas a distancia, encima; edificios al centro, a 3-4 casillas del río.
4. **Ataque y ritmo**:
   - empujar cuando el rival acaba de gastar mucho (su elixir se estima con las cartas que jugó y el tiempo);
   - no quedarse en 10/10;
   - tanque atrás y apoyo detrás cuando cruza;
   - en elixir doble, más agresivo; en el último minuto, todo a la torre más dañada.
5. **Ciclo**: saber qué carta viene (`cards[0]`) y no gastar el único contraaéreo si el rival tiene aire sin jugar.

Se compara contra la tabla de la Fase 1, en las mismas condiciones.

### Fase 3 — Banco de pruebas sin emulador

- Guardar partidas reales (capturas + estado + jugada) y volver a pasarlas por la política para ver qué
  habría hecho, como prueba de regresión. `leer_captura.py` ya es el primer paso.
- Opcional: conectar la política a un simulador (`RoyaleGym`, pip, motor en Rust) para jugar miles de
  partidas en minutos y ajustar sus parámetros (pesos de amenaza, umbrales) con búsqueda automática.

### Fase 4 — Cerebro aprendido (investigación)

- Usar este bot como "ojos y manos" y enchufar como "cerebro" un modelo entrenado (FirstLight_CR,
  RoyaleFish) con `policy: external`.
- Problema conocido: esos modelos esperan el estado exacto del simulador (vida de cada tropa, niveles,
  ticks) y nosotros solo vemos tipo + casilla. Hay que traducir y aceptar pérdida; probar primero offline
  con partidas grabadas.
- Alternativa más realista: imitación con nuestras propias grabaciones del Training Camp más repeticiones
  públicas.

### Fase 5 — Claude como entrenador, no como jugador

Claude jugando cuadro a cuadro es lento (varios segundos por jugada). Mejor:

- Claude mira cada partida por MCP (resumen de `medir.py` + capturas clave) **entre partidas**;
- y ajusta los parámetros de la política táctica (agresividad, umbrales, preferencias por mazo rival)
  para la siguiente.
- El bot juega rápido y Claude razona lento, cada uno a su ritmo.

## Mejoras operativas chicas

- `propio/iniciar.cmd`: emulador + espera a que arranque + bot en un solo paso.
- Avisar al celular (JARVIS) cuando termina una tanda de partidas, con el resumen.
- Mantener lo nuestro en `propio/` y traer cambios de arriba con `git merge upstream/main`;
  lo que sirva a todos (por ejemplo el lector de capturas) se puede mandar como PR a Pbatch.

## Orden sugerido

1. Instalar Clash Royale en el emulador y jugar contra Training Camp con el bot de fábrica (ver LEEME).
2. Fase 1, para tener la línea base.
3. Fase 2, por partes: primero el contra correcto (lo que más se nota), después la ubicación y el ataque.
4. Fases 3-5 según resultados.

Riesgo de baneo: usar solo cuentas descartables y preferir Training Camp y amistosas mientras se prueba.
