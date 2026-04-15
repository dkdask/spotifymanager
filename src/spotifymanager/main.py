from __future__ import annotations

import argparse
from typing import Sequence

from spotifymanager.app import SpotifyPowerManagerApp
from spotifymanager.config import load_config, load_env
from spotifymanager.gui import run_playlist_editor
from spotifymanager.spotify_client import SpotifyManagerClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spotifymanager", description="Spotify Power Manager")
    sub = parser.add_subparsers(dest="command")

    dup = sub.add_parser("duplicates", help="Find duplicates in a playlist")
    dup.add_argument("--playlist-id", required=True)

    transfer = sub.add_parser("transfer", help="Transfer tracks between playlists")
    transfer.add_argument("--source", required=True, help="Source playlist id")
    transfer.add_argument("--destination", required=True, help="Destination playlist id")
    transfer.add_argument("--all", action="store_true", help="Transfer all tracks")

    merge = sub.add_parser("merge", help="Merge playlists into destination")
    merge.add_argument("--destination", required=True, help="Destination playlist id")
    merge.add_argument("--sources", nargs="+", required=True, help="Source playlist ids")

    sub.add_parser("gui", help="Open dual-pane playlist editor")

    return parser


def run_duplicates(playlist_id: str) -> int:
    client = SpotifyManagerClient()
    duplicates = client.detect_duplicates(playlist_id)
    if not duplicates:
        print("No duplicates found")
        return 0

    print(f"Duplicate groups: {len(duplicates)}")
    for track_id, items in duplicates.items():
        track = (items[0].get("track") or {}).get("name", "Unknown")
        print(f"- {track} ({track_id}) x{len(items)}")
    return 0


def run_transfer(source: str, destination: str, all_tracks: bool) -> int:
    client = SpotifyManagerClient()
    count = client.transfer_tracks(source, destination, all_tracks=all_tracks)
    print(f"Transferred {count} tracks")
    return 0


def run_merge(destination: str, sources: Sequence[str]) -> int:
    client = SpotifyManagerClient()
    count = client.merge_playlists(list(sources), destination)
    print(f"Merged {count} unique tracks")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    load_env()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "duplicates":
        return run_duplicates(args.playlist_id)
    if args.command == "transfer":
        return run_transfer(args.source, args.destination, all_tracks=args.all)
    if args.command == "merge":
        return run_merge(args.destination, args.sources)
    if args.command == "gui":
        return run_playlist_editor()

    cfg = load_config()
    app = SpotifyPowerManagerApp(cfg)
    app.run()
    return 0
