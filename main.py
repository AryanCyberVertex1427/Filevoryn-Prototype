"""Filevoryn application entry point."""

import sqlite3
from tkinter import messagebox

import customtkinter as ctk
import pywintypes

from core import database, key_manager
from ui.dashboard import FilevorynApp


def prepare_storage():
    """Create a key only when both files are absent."""
    try:
        key_manager.load_key()
    except FileNotFoundError:
        # Only a confirmed missing database permits first-time setup.
        # Permission errors must propagate instead of implying absence.
        try:
            database.DB_PATH.lstat()
        except FileNotFoundError:
            try:
                key_manager.create_key()
            except FileExistsError:
                # Another Windows instance may have started first.
                pass
            key_manager.load_key()
        else:
            raise RuntimeError(
                "The database exists but its authentication key is missing. "
                "Restore the original key under the original Windows account. "
                "No replacement key was created."
            ) from None

    database.initialize_database()


def main():
    ctk.set_appearance_mode("dark")
    try:
        prepare_storage()
    except RuntimeError as exc:
        messagebox.showerror("Filevoryn startup stopped", str(exc))
        return 1
    except (OSError, ValueError, pywintypes.error, sqlite3.Error):
        messagebox.showerror(
            "Filevoryn startup stopped",
            "Could not open the authentication key or initialize the database. "
            "Check your Windows account and folder permissions. "
            "Do not delete the key or database."
        )
        return 1

    app = FilevorynApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
