from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from dotenv import load_dotenv


CONFIG_DIR_NAME = "SpotifyPowerManager"
CONFIG_FILE_NAME = "config.json"


@dataclass
class HotkeysConfig:
    play_pause: str = "ctrl+alt+space"
    next_track: str = "ctrl+alt+right"
    previous_track: str = "ctrl+alt+left"
    volume_up: str = "ctrl+alt+up"
    volume_down: str = "ctrl+alt+down"


@dataclass
class AppConfig:
    device_name: str = ""
    volume_step: int = 5
    notifications: bool = True
    hotkeys: HotkeysConfig = field(default_factory=HotkeysConfig)


def get_config_path() -> Path:
    appdata = os.getenv("APPDATA")
    if appdata:
        config_dir = Path(appdata) / CONFIG_DIR_NAME
    else:
        config_dir = Path.home() / ".spotifypowermanager"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / CONFIG_FILE_NAME


def load_env() -> None:
    load_dotenv()


def load_config() -> AppConfig:
    path = get_config_path()
    if not path.exists():
        cfg = AppConfig(device_name=os.getenv("SPOTIFY_DEVICE_NAME", ""))
        save_config(cfg)
        return cfg

    raw = json.loads(path.read_text(encoding="utf-8"))
    hotkeys_raw = raw.get("hotkeys", {})
    hotkeys = HotkeysConfig(
        play_pause=hotkeys_raw.get("play_pause", HotkeysConfig.play_pause),
        next_track=hotkeys_raw.get("next_track", HotkeysConfig.next_track),
        previous_track=hotkeys_raw.get("previous_track", HotkeysConfig.previous_track),
        volume_up=hotkeys_raw.get("volume_up", HotkeysConfig.volume_up),
        volume_down=hotkeys_raw.get("volume_down", HotkeysConfig.volume_down),
    )
    return AppConfig(
        device_name=raw.get("device_name", os.getenv("SPOTIFY_DEVICE_NAME", "")),
        volume_step=int(raw.get("volume_step", 5)),
        notifications=bool(raw.get("notifications", True)),
        hotkeys=hotkeys,
    )


def save_config(config: AppConfig) -> None:
    path = get_config_path()
    payload = asdict(config)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
