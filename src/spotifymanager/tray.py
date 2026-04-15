from __future__ import annotations

import threading
from collections.abc import Callable

import pystray
from PIL import Image, ImageDraw


class TrayApp:
    def __init__(
        self,
        on_play_pause: Callable[[], None],
        on_next: Callable[[], None],
        on_prev: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._on_quit = on_quit
        self._icon = pystray.Icon(
            "spotify_power_manager",
            self._create_image(),
            "Spotify Power Manager",
            menu=pystray.Menu(
                pystray.MenuItem("Play/Pause", on_play_pause),
                pystray.MenuItem("Next", on_next),
                pystray.MenuItem("Previous", on_prev),
                pystray.MenuItem("Quit", self._quit),
            ),
        )
        self._thread: threading.Thread | None = None

    def _create_image(self) -> Image.Image:
        image = Image.new("RGB", (64, 64), color=(18, 18, 18))
        draw = ImageDraw.Draw(image)
        draw.ellipse((10, 10, 54, 54), fill=(30, 215, 96))
        draw.rectangle((28, 24, 42, 40), fill=(18, 18, 18))
        return image

    def _quit(self, _icon: pystray.Icon, _item: pystray.MenuItem) -> None:
        self.stop()
        self._on_quit()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            return
