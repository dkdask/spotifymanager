# Spotify Power Manager (MVP)

Spotify Power Manager is a desktop utility for heavy Spotify users who need quick control while gaming or focusing.

## Included in this MVP

- Global hotkeys for playback control
- Tray app with quick playback actions
- Non-intrusive desktop notifications
- Device lock helper (pin playback to a preferred desktop device)
- Batch playlist tools (duplicates, transfer, merge)
- Dual-pane GUI editor for transfer, merge, and duplicate cleanup

## Requirements

- Windows 10/11
- Python 3.10+
- Spotify Premium account (required for playback control)

## Setup

1. Create a Spotify app in Spotify Developer Dashboard.
2. Add redirect URI (default): `http://127.0.0.1:8888/callback`
3. Copy `.env.example` to `.env` and fill values.
4. Install package (editable mode):

```bash
pip install -e .
```

5. Run:

```bash
spotify-power-manager
```

Open GUI editor:

```bash
spotify-power-manager gui
```

## Default hotkeys

- `ctrl+alt+space`: Play / Pause
- `ctrl+alt+right`: Next track
- `ctrl+alt+left`: Previous track
- `ctrl+alt+up`: Volume up (+5)
- `ctrl+alt+down`: Volume down (-5)

You can change hotkeys in `config.json` after first run.

## Batch commands

Find duplicates in playlist:

```bash
spotify-power-manager duplicates --playlist-id <playlist_id>
```

Transfer tracks between playlists:

```bash
spotify-power-manager transfer --source <source_id> --destination <dest_id> --all
```

Merge multiple playlists into one:

```bash
spotify-power-manager merge --destination <dest_id> --sources <id1> <id2> <id3>
```

## Notes

- Spotify API does not allow true system-level audio output locking; this app enforces preferred active Spotify device through API transfer calls when commands are triggered.
- Global hotkeys may require elevated privileges depending on system policy.
