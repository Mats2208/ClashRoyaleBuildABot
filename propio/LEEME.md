# Clash Royale bot — nuestro fork

Fork de [Pbatch/ClashRoyaleBuildABot](https://github.com/Pbatch/ClashRoyaleBuildABot) (MIT) en
[Mats2208/ClashRoyaleBuildABot](https://github.com/Mats2208/ClashRoyaleBuildABot). Todo lo nuestro
va en `propio/`, así el código de arriba se actualiza sin choques:

```bash
git fetch upstream && git merge upstream/main
```

Propuesta de mejoras: [PROPUESTA.md](PROPUESTA.md).

## Estado (2026-12-20)

| Qué | Estado |
|---|---|
| Fork + clon en `PROYECTOS/clash-royale-bot` (remoto `upstream` = Pbatch) | listo |
| Dependencias (`uv sync --extra dev`), 534 pruebas | pasan |
| ADB y los 13 modelos (`uv run python main.py install`) | en `platform-tools/` y `models/` (ignorados por git) |
| Emulador `clash`: Android 14 + Google Play, 720x1280, 4 núcleos, 4 GB, WHPX | creado y probado |
| SDK + JDK portables, sin Android Studio | `%LOCALAPPDATA%\Android\Sdk` y `%LOCALAPPDATA%\Android\jdk` |
| Clash Royale en el emulador | **falta**: iniciar sesión en Google y descargarlo (pasos abajo) |
| Primera partida con el bot | falta |

## Lo que falta hacer a mano (una sola vez)

1. Abrir el emulador: `propio\iniciar_emulador.cmd` (o ya está abierto).
2. En la Play Store del emulador, iniciar sesión con la cuenta de Google **descartable** e instalar Clash Royale.
3. Abrir el juego, hacer el tutorial y poner el idioma en **inglés** (Settings → Language). El bot lee los botones en inglés.
4. Vincular la cuenta de Supercell descartable si querés conservarla.
5. Armar en el juego el mazo que va a usar el bot. El de fábrica es:
   archers, goblin_barrel, baby_dragon, cannon, knight, minipekka, musketeer, witch.
   Si usás otro, cambialo en la web del bot (Settings → deck). Las cartas sin acción propia usan una genérica.

## Arrancar el bot

```bash
cd C:/Users/mateo/PROYECTOS/clash-royale-bot
uv run python main.py            # abre la web en http://127.0.0.1:8000
```

En la web: Start. Para probar sin arriesgar copas, jugar contra el **Training Camp** (Battle → Training
Camp) o una batalla amistosa del clan. `auto_start_game` (Settings) hace que entre solo a la siguiente
batalla.

Con Claude Code mirando y manejando el bot (una vez):

```bash
claude mcp add --transport http --scope user clash-royale http://127.0.0.1:8000/mcp
```

## Entender qué ve el bot sin jugar

```bash
uv run python propio/leer_captura.py captura.png [mas.png ...] --salida propio/salidas
```

Deja `<captura>_anotada.png` (cartas, elixir, torres, tropas con su casilla) y `<captura>.json` (lo mismo
que `GET /api/state`). Una captura del emulador: `platform-tools/adb.exe exec-out screencap -p > x.png`.
Para juntar muchas mientras juega: `visuals.save_images: true` (quedan en `debug/`).

## Cómo funciona (resumen)

Cada paso, hasta 10 por segundo en batalla (`bot/bot.py`, `MAX_FPS = 10`):

1. **Captura**: un servidor Java chico que el bot levanta en el Android (`jpeg_server/`) manda la
   pantalla en JPEG, mucho más rápido que `adb screencap`.
2. **Lectura** (`detectors/state_reader.py`), todo en CPU con OpenVINO:
   - pantalla: batalla si se leen reloj y elixir; fuera de batalla, un YOLO26n detecta botones;
   - cartas: una red chica las convierte en vectores y las compara con el arte de tu mazo; recuerda la rotación;
   - tropas: MobileNetV4 que da, para cada casilla del tablero de 18x32, la probabilidad de cada unidad;
     `unit_tracker.py` las sigue entre cuadros (asignación húngara, velocidad, aguanta cuadros perdidos);
   - vida de torres, reloj y elixir: redes de dígitos sobre los números del juego, con filtros (una torre no se cura);
   - mazo rival: `opponent_deck.py` anota las cartas que va viendo.
3. **Decisión**: para cada carta lista y cada casilla válida se crea una `Action`; `calculate_score`
   devuelve una lista y gana la mayor (se compara elemento por elemento). Solo juega si el primer número > 0.
   Las de fábrica son reglas simples: defender al centro del lado con enemigos, puente con 10 de elixir,
   hechizo si pega a varios. O una `Policy` propia, o `policy: external` y decide otro programa por HTTP/MCP.
4. **Jugada**: toca la carta y la casilla; no juega otra hasta ver que la carta salió de la mano o bajó el
   elixir (o pasa `play_action`, 1 s).

Mapas útiles: casillas en `docs/bot-development.md` (0,0 abajo a la izquierda; filas 0-14 son tu mitad),
estadísticas de todas las cartas y unidades en `clashroyalebuildabot/data/game_data.json`
(o `GET /api/units/{nombre}?level=11`).

## Riesgo

Automatizar Clash Royale va contra los términos de Supercell: usar solo cuentas descartables.
