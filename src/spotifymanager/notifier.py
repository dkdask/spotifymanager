from __future__ import annotations

from plyer import notification


class Notifier:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def show(self, title: str, message: str) -> None:
        if not self.enabled:
            return
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="Spotify Power Manager",
                timeout=2,
            )
        except Exception:
            # Notification failure should never break playback controls.
            return
