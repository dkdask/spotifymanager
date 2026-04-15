from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from spotifymanager.spotify_client import SpotifyManagerClient


class PlaylistEditorGUI:
    def __init__(self, client: SpotifyManagerClient) -> None:
        self.client = client
        self.root = tk.Tk()
        self.root.title("Spotify Power Manager - Editor")
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)

        self.playlists = self.client.list_playlists()
        self.playlist_map = {self._playlist_label(p): p["id"] for p in self.playlists}
        self.current_tracks: list[dict[str, str]] = []

        self._build_ui()

    @staticmethod
    def _playlist_label(playlist: dict[str, object]) -> str:
        return f"{playlist['name']} ({playlist['tracks_total']})"

    def _build_ui(self) -> None:
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.transfer_tab = ttk.Frame(notebook)
        self.merge_tab = ttk.Frame(notebook)
        notebook.add(self.transfer_tab, text="Transfer Hub")
        notebook.add(self.merge_tab, text="Merge & Cleanup")

        self._build_transfer_tab()
        self._build_merge_tab()

    def _build_transfer_tab(self) -> None:
        top = ttk.Frame(self.transfer_tab)
        top.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(top, text="Source Playlist").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Destination Playlist").grid(row=0, column=1, sticky="w", padx=(12, 0))

        playlist_labels = list(self.playlist_map.keys())

        self.source_combo = ttk.Combobox(top, values=playlist_labels, state="readonly", width=45)
        self.dest_combo = ttk.Combobox(top, values=playlist_labels, state="readonly", width=45)
        self.source_combo.grid(row=1, column=0, sticky="we")
        self.dest_combo.grid(row=1, column=1, sticky="we", padx=(12, 0))

        if playlist_labels:
            self.source_combo.current(0)
            self.dest_combo.current(min(1, len(playlist_labels) - 1))

        controls = ttk.Frame(self.transfer_tab)
        controls.pack(fill=tk.X, padx=10, pady=(0, 8))

        ttk.Button(controls, text="Load Source Tracks", command=self._load_source_tracks).pack(side=tk.LEFT)
        ttk.Button(controls, text="Transfer Selected", command=self._transfer_selected).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="Transfer All", command=self._transfer_all).pack(side=tk.LEFT, padx=(8, 0))

        content = ttk.Frame(self.transfer_tab)
        content.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.track_listbox = tk.Listbox(content, selectmode=tk.EXTENDED)
        self.track_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.track_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.track_listbox.configure(yscrollcommand=scrollbar.set)

    def _build_merge_tab(self) -> None:
        frame = ttk.Frame(self.merge_tab)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(frame, text="Select source playlists (multi-select):").pack(anchor="w")

        self.merge_sources = tk.Listbox(frame, selectmode=tk.MULTIPLE, height=12)
        self.merge_sources.pack(fill=tk.X, pady=(6, 12))
        for label in self.playlist_map:
            self.merge_sources.insert(tk.END, label)

        ttk.Label(frame, text="Destination playlist:").pack(anchor="w")
        self.merge_dest = ttk.Combobox(frame, values=list(self.playlist_map.keys()), state="readonly", width=60)
        self.merge_dest.pack(fill=tk.X, pady=(6, 12))

        if self.playlist_map:
            self.merge_dest.current(0)

        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X)

        ttk.Button(buttons, text="Merge Selected Playlists", command=self._merge_selected).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Find Duplicates", command=self._find_duplicates).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(buttons, text="Remove Duplicates", command=self._remove_duplicates).pack(side=tk.LEFT, padx=(8, 0))

    def _selected_playlist_ids(self) -> tuple[str | None, str | None]:
        source = self.playlist_map.get(self.source_combo.get())
        destination = self.playlist_map.get(self.dest_combo.get())
        return source, destination

    def _load_source_tracks(self) -> None:
        source_id, _ = self._selected_playlist_ids()
        if not source_id:
            messagebox.showwarning("Playlist", "Select a source playlist first.")
            return

        items = self.client.playlist_tracks(source_id)
        self.current_tracks = []
        self.track_listbox.delete(0, tk.END)

        for item in items:
            track = item.get("track") or {}
            uri = track.get("uri")
            if not uri:
                continue
            artist = ", ".join(a.get("name", "") for a in track.get("artists", []))
            name = track.get("name", "Unknown")
            label = f"{name} - {artist}".strip(" -")
            self.current_tracks.append({"uri": uri, "label": label})
            self.track_listbox.insert(tk.END, label)

        messagebox.showinfo("Loaded", f"Loaded {len(self.current_tracks)} tracks.")

    def _transfer_selected(self) -> None:
        _, destination_id = self._selected_playlist_ids()
        if not destination_id:
            messagebox.showwarning("Playlist", "Select a destination playlist first.")
            return

        indexes = self.track_listbox.curselection()
        uris = [self.current_tracks[i]["uri"] for i in indexes if i < len(self.current_tracks)]
        if not uris:
            messagebox.showwarning("Selection", "Select one or more tracks first.")
            return

        added = self.client.transfer_track_uris(destination_id, uris)
        messagebox.showinfo("Transfer Complete", f"Transferred {added} selected tracks.")

    def _transfer_all(self) -> None:
        _, destination_id = self._selected_playlist_ids()
        if not destination_id:
            messagebox.showwarning("Playlist", "Select a destination playlist first.")
            return

        uris = [item["uri"] for item in self.current_tracks]
        if not uris:
            messagebox.showwarning("Tracks", "Load source tracks first.")
            return

        added = self.client.transfer_track_uris(destination_id, uris)
        messagebox.showinfo("Transfer Complete", f"Transferred {added} tracks.")

    def _merge_selected(self) -> None:
        destination_label = self.merge_dest.get()
        destination_id = self.playlist_map.get(destination_label)
        if not destination_id:
            messagebox.showwarning("Destination", "Select a destination playlist.")
            return

        selected_indices = self.merge_sources.curselection()
        source_ids = [self.playlist_map[self.merge_sources.get(i)] for i in selected_indices]
        source_ids = [sid for sid in source_ids if sid != destination_id]
        if not source_ids:
            messagebox.showwarning("Sources", "Select at least one source playlist.")
            return

        added = self.client.merge_playlists(source_ids, destination_id)
        messagebox.showinfo("Merge Complete", f"Merged {added} unique tracks.")

    def _find_duplicates(self) -> None:
        source_id, _ = self._selected_playlist_ids()
        if not source_id:
            messagebox.showwarning("Playlist", "Select a source playlist.")
            return

        duplicates = self.client.detect_duplicates(source_id)
        duplicate_count = sum(len(items) - 1 for items in duplicates.values())
        messagebox.showinfo(
            "Duplicate Report",
            f"Duplicate groups: {len(duplicates)}\nDuplicate track entries: {duplicate_count}",
        )

    def _remove_duplicates(self) -> None:
        source_id, _ = self._selected_playlist_ids()
        if not source_id:
            messagebox.showwarning("Playlist", "Select a source playlist.")
            return

        confirm = messagebox.askyesno(
            "Confirm",
            "Remove duplicate track occurrences from the selected source playlist?",
        )
        if not confirm:
            return

        removed = self.client.remove_duplicate_tracks(source_id)
        messagebox.showinfo("Cleanup Complete", f"Removed {removed} duplicate entries.")

    def run(self) -> None:
        self.root.mainloop()


def run_playlist_editor() -> int:
    client = SpotifyManagerClient()
    app = PlaylistEditorGUI(client)
    app.run()
    return 0
