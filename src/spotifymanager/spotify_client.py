from __future__ import annotations

import os
from typing import Any

import spotipy
from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth

SCOPES = " ".join(
    [
        "user-read-playback-state",
        "user-modify-playback-state",
        "playlist-read-private",
        "playlist-read-collaborative",
        "playlist-modify-private",
        "playlist-modify-public",
    ]
)


class SpotifyManagerClient:
    def __init__(self) -> None:
        client_id = os.getenv("SPOTIFY_CLIENT_ID", "")
        client_secret = os.getenv("SPOTIFY_CLIENT_SECRET", "")
        redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

        if not client_id or not client_secret:
            raise RuntimeError(
                "Missing Spotify credentials. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env"
            )

        auth = SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope=SCOPES,
            open_browser=True,
        )
        self.sp: Spotify = spotipy.Spotify(auth_manager=auth)

    def list_devices(self) -> list[dict[str, Any]]:
        devices = self.sp.devices().get("devices", [])
        return devices

    def find_device_id_by_name(self, name: str) -> str | None:
        if not name:
            return None
        for device in self.list_devices():
            if device.get("name", "").lower() == name.lower():
                return device.get("id")
        return None

    def transfer_to_device(self, device_id: str, force_play: bool = False) -> None:
        if not device_id:
            return
        self.sp.transfer_playback(device_id=device_id, force_play=force_play)

    def current_playback(self) -> dict[str, Any] | None:
        return self.sp.current_playback()

    def toggle_play_pause(self, device_id: str | None = None) -> str:
        state = self.current_playback()
        if state and state.get("is_playing"):
            self.sp.pause_playback(device_id=device_id)
            return "Paused"
        self.sp.start_playback(device_id=device_id)
        return "Playing"

    def next_track(self, device_id: str | None = None) -> None:
        self.sp.next_track(device_id=device_id)

    def previous_track(self, device_id: str | None = None) -> None:
        self.sp.previous_track(device_id=device_id)

    def adjust_volume(self, delta: int, device_id: str | None = None) -> int:
        playback = self.current_playback() or {}
        current = playback.get("device", {}).get("volume_percent", 50)
        target = max(0, min(100, current + delta))
        self.sp.volume(target, device_id=device_id)
        return target

    def get_current_track_name(self) -> str:
        state = self.current_playback()
        if not state:
            return "No active playback"

        item = state.get("item")
        if not item:
            return "No track"

        artist = ", ".join(a.get("name", "") for a in item.get("artists", []))
        track = item.get("name", "Unknown")
        return f"{track} - {artist}".strip(" -")

    def playlist_tracks(self, playlist_id: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        offset = 0
        while True:
            page = self.sp.playlist_items(
                playlist_id,
                offset=offset,
                fields="items(track(id,name,artists(name),uri),added_at),next,total",
                additional_types=["track"],
            )
            items.extend(page.get("items", []))
            if not page.get("next"):
                break
            offset += len(page.get("items", []))
        return items

    def list_playlists(self) -> list[dict[str, Any]]:
        playlists: list[dict[str, Any]] = []
        offset = 0
        while True:
            page = self.sp.current_user_playlists(offset=offset, limit=50)
            for item in page.get("items", []):
                playlists.append(
                    {
                        "id": item.get("id", ""),
                        "name": item.get("name", "Unknown"),
                        "tracks_total": item.get("tracks", {}).get("total", 0),
                    }
                )

            if not page.get("next"):
                break
            offset += len(page.get("items", []))

        return playlists

    def detect_duplicates(self, playlist_id: str) -> dict[str, list[dict[str, Any]]]:
        seen: dict[str, list[dict[str, Any]]] = {}
        for item in self.playlist_tracks(playlist_id):
            track = item.get("track") or {}
            tid = track.get("id")
            if not tid:
                continue
            seen.setdefault(tid, []).append(item)

        return {k: v for k, v in seen.items() if len(v) > 1}

    def transfer_tracks(self, source_playlist_id: str, destination_playlist_id: str, all_tracks: bool) -> int:
        items = self.playlist_tracks(source_playlist_id)
        uris = [i.get("track", {}).get("uri") for i in items if i.get("track", {}).get("uri")]
        if not uris:
            return 0

        if not all_tracks:
            uris = uris[:50]

        added = 0
        for i in range(0, len(uris), 100):
            chunk = uris[i : i + 100]
            self.sp.playlist_add_items(destination_playlist_id, chunk)
            added += len(chunk)
        return added

    def transfer_track_uris(self, destination_playlist_id: str, uris: list[str]) -> int:
        if not uris:
            return 0

        added = 0
        for i in range(0, len(uris), 100):
            chunk = uris[i : i + 100]
            self.sp.playlist_add_items(destination_playlist_id, chunk)
            added += len(chunk)
        return added

    def remove_duplicate_tracks(self, playlist_id: str) -> int:
        duplicates_to_remove: list[dict[str, Any]] = []
        seen_positions: dict[str, list[int]] = {}
        offset = 0
        absolute_pos = 0

        while True:
            page = self.sp.playlist_items(
                playlist_id,
                offset=offset,
                fields="items(track(uri)),next,total",
                additional_types=["track"],
            )
            items = page.get("items", [])
            for item in items:
                track_uri = (item.get("track") or {}).get("uri")
                if not track_uri:
                    absolute_pos += 1
                    continue

                positions = seen_positions.setdefault(track_uri, [])
                positions.append(absolute_pos)
                absolute_pos += 1

            if not page.get("next"):
                break
            offset += len(items)

        for track_uri, positions in seen_positions.items():
            if len(positions) <= 1:
                continue
            duplicates_to_remove.append({"uri": track_uri, "positions": positions[1:]})

        removed = 0
        for i in range(0, len(duplicates_to_remove), 100):
            chunk = duplicates_to_remove[i : i + 100]
            self.sp.playlist_remove_specific_occurrences_of_items(playlist_id, chunk)
            removed += sum(len(item.get("positions", [])) for item in chunk)

        return removed

    def merge_playlists(self, source_playlist_ids: list[str], destination_playlist_id: str) -> int:
        uris: list[str] = []
        for pid in source_playlist_ids:
            items = self.playlist_tracks(pid)
            uris.extend([i.get("track", {}).get("uri") for i in items if i.get("track", {}).get("uri")])

        # Preserve order while removing duplicates.
        unique_uris = list(dict.fromkeys(uris))
        added = 0
        for i in range(0, len(unique_uris), 100):
            chunk = unique_uris[i : i + 100]
            self.sp.playlist_add_items(destination_playlist_id, chunk)
            added += len(chunk)
        return added
