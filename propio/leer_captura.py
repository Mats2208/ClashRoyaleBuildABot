"""Pasa capturas de pantalla por los detectores del bot, sin emulador ni juego.

Para cada imagen deja, junto a ella en la carpeta de salida:
  <nombre>_anotada.png  lo que el bot "ve": cartas, elixir, torres, tropas
  <nombre>.json         el estado leído (lo mismo que GET /api/state)

Uso (desde la raíz del repo):
  uv run python propio/leer_captura.py captura.png [otra.png ...] \
      --mazo archers,goblin_barrel,baby_dragon,cannon,knight,minipekka,musketeer,witch \
      --salida propio/salidas

Las capturas tienen que ser de 720x1280 en vertical (la resolución con la que
lee el bot); si no lo son se reescalan. Varias capturas seguidas de la misma
partida se leen en orden, así el seguimiento de cartas y tropas funciona igual
que en vivo.
"""

# Es una herramienta de terminal: imprime a propósito.
# ruff: noqa: T201

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING

import cv2

from clashroyalebuildabot.api.schemas import BattleOut, ButtonOut
from clashroyalebuildabot.bot.visualizer import Visualizer
from clashroyalebuildabot.detectors.state_reader import StateReader
from clashroyalebuildabot.game import ScreenName
from clashroyalebuildabot.game.cards import Cards

if TYPE_CHECKING:
    import numpy as np

MAZO_POR_DEFECTO = (
    "archers,goblin_barrel,baby_dragon,cannon,knight,minipekka,musketeer,witch"
)


def leer_rgb(ruta: Path) -> np.ndarray:
    bgr = cv2.imread(str(ruta), cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit(f"No pude abrir {ruta}")
    if bgr.shape[:2] != (1280, 720):
        bgr = cv2.resize(bgr, (720, 1280), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("capturas", nargs="+", type=Path)
    p.add_argument(
        "--mazo", default=MAZO_POR_DEFECTO, help="8 cartas separadas por coma"
    )
    p.add_argument("--salida", type=Path, default=Path("propio/salidas"))
    args = p.parse_args()

    cartas = [Cards.by_name(n.strip()) for n in args.mazo.split(",")]
    lector = StateReader(cartas)
    vis = Visualizer(
        save_labels=False,
        save_images=False,
        show_images=True,
        labels_dir=str(args.salida / "_labels"),
        screenshots_dir=str(args.salida / "_screens"),
    )
    args.salida.mkdir(parents=True, exist_ok=True)

    for ruta in args.capturas:
        imagen = leer_rgb(ruta)
        estado = lector.run(imagen)
        if estado is None:
            print(f"{ruta.name}: no se pudo leer")
            continue
        anotada = vis._annotate_image(imagen, estado)
        destino = args.salida / ruta.stem
        cv2.imwrite(
            f"{destino}_anotada.png", cv2.cvtColor(anotada, cv2.COLOR_RGB2BGR)
        )
        en_batalla = estado.screen == ScreenName.IN_GAME
        datos = {
            "pantalla": estado.screen.name,
            "batalla": BattleOut.of(estado).model_dump(mode="json")
            if en_batalla
            else None,
            "botones": [
                ButtonOut.of(b).model_dump(mode="json") for b in estado.buttons
            ],
        }
        Path(f"{destino}.json").write_text(
            json.dumps(datos, indent=2, ensure_ascii=False)
        )
        resumen = (
            f"elixir {estado.elixir}, mano {[c.name if c else None for c in estado.cards[1:]]}, "
            f"{len(estado.allies)} aliados, {len(estado.enemies)} enemigos"
            if en_batalla
            else f"botones {[b.name for b in estado.buttons]}"
        )
        print(f"{ruta.name}: {estado.screen.name}: {resumen}")


if __name__ == "__main__":
    main()
