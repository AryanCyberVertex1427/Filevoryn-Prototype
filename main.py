"""Filevoryn application entry point."""

import customtkinter as ctk

from ui.dashboard import FilevorynApp


def main():
    ctk.set_appearance_mode("dark")

    app = FilevorynApp()
    app.mainloop()


if __name__ == "__main__":
    main()