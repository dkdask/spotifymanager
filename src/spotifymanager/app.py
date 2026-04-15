from __future__ import annotations

from threading import Event

from spotifymanager.config import AppConfig
from spotifymanager.hotkeys import GlobalHotkeyController
from spotifymanager.notifier import Notifier
from spotifymanager.spotify_client import SpotifyManagerClient
from spotifymanager.tray import TrayApp


class SpotifyPowerManagerApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.client = SpotifyManagerClient()
        self.notifier = Notifier(enabled=config.notifications)
        self.hotkeys = GlobalHotkeyController()
        self._stop_event = Event()
        self._locked_device_id: str | None = None

        self.tray = TrayApp(
            on_play_pause=self.play_pause,
            on_next=self.next_track,
            on_prev=self.previous_track,
            on_quit=self.stop,
        )

    def _ensure_device_lock(self) -> str | None:
        if not self.config.device_name:
            return None

        device_id = self.client.find_device_id_by_name(self.config.device_name)
        if not device_id:
            self.notifier.show("Spotify Power Manager", f"Device not found: {self.config.device_name}")
            return None

        if device_id != self._locked_device_id:
            self.client.transfer_to_device(device_id, force_play=False)
            self._locked_device_id = device_id
        return device_id

    def play_pause(self) -> None:
        device_id = self._ensure_device_lock()
        state = self.client.toggle_play_pause(device_id=device_id)
        track = self.client.get_current_track_name()
        self.notifier.show("Spotify", f"{state}: {track}")

    def next_track(self) -> None:
        device_id = self._ensure_device_lock()
        self.client.next_track(device_id=device_id)
        self.notifier.show("Spotify", f"Next: {self.client.get_current_track_name()}")

    def previous_track(self) -> None:
        device_id = self._ensure_device_lock()
        self.client.previous_track(device_id=device_id)
        self.notifier.show("Spotify", f"Previous: {self.client.get_current_track_name()}")

    def volume_up(self) -> None:
        device_id = self._ensure_device_lock()
        volume = self.client.adjust_volume(delta=self.config.volume_step, device_id=device_id)
        self.notifier.show("Spotify", f"Volume: {volume}%")

    def volume_down(self) -> None:
        device_id = self._ensure_device_lock()
        volume = self.client.adjust_volume(delta=-self.config.volume_step, device_id=device_id)
        self.notifier.show("Spotify", f"Volume: {volume}%")

    def _bind_hotkeys(self) -> None:
        hk = self.config.hotkeys
        self.hotkeys.bind(hk.play_pause, self.play_pause)
        self.hotkeys.bind(hk.next_track, self.next_track)
        self.hotkeys.bind(hk.previous_track, self.previous_track)
        self.hotkeys.bind(hk.volume_up, self.volume_up)
        self.hotkeys.bind(hk.volume_down, self.volume_down)

    def run(self) -> None:
        self._bind_hotkeys()
        self.tray.start()
        self.notifier.show("Spotify Power Manager", "Running in tray")
        self.hotkeys.run_forever()

    def stop(self) -> None:
        self.hotkeys.stop()
        self.tray.stop()
        self._stop_event.set()
