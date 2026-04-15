from __future__ import annotations

from collections.abc import Callable

import keyboard


class GlobalHotkeyController:
    def __init__(self) -> None:
        self._registered: list[str] = []

    def bind(self, hotkey: str, callback: Callable[[], None]) -> None:
        keyboard.add_hotkey(hotkey, callback)
        self._registered.append(hotkey)

    def run_forever(self) -> None:
        keyboard.wait()

    def stop(self) -> None:
        for key in self._registered:
            keyboard.remove_hotkey(key)
        self._registered.clear()
