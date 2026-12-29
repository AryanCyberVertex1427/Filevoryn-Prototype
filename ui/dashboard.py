"""Filevoryn desktop dashboard."""

import tkinter as tk
import customtkinter as ctk
from pathlib import Path
from PIL import Image, ImageTk
from tkinter import filedialog, messagebox
from core.verifier import (
    FileResult,
    register_file,
    verify_file,
    register_file_detailed,
    verify_file_detailed,
)
from concurrent.futures import ThreadPoolExecutor
import sqlite3
from contextlib import closing
from core.database import DB_PATH
from core.key_manager import load_key
BASE_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = BASE_DIR / "assets" / "logo.png"

BACKGROUND = "#050607"
ACCENT = "#00DEFF"
TEXT = "#FFFFFF"
SECONDARY = "#9CA3AF"


class FilevorynApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.is_processing = False
        self.title("Filevoryn | File Integrity Verification")
        self.wm_iconbitmap(str(BASE_DIR / "assets" / "shield.ico"))
        with Image.open(BASE_DIR / "assets" / "shield.png") as mark:
            self.brand_mark = ctk.CTkImage(light_image=mark.copy(), dark_image=mark.copy(), size=(38, 38))
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.configure(fg_color=BACKGROUND)

        self.create_interface()
        self.after(2000, self.show_dashboard)

    def create_interface(self):
        """Fit the approved splash artwork without stretching or cropping."""
        canvas = self.container = tk.Canvas(
            self, bg="black", borderwidth=0, highlightthickness=0
        )
        canvas.place(x=0, y=0, relwidth=1, relheight=1)
        try:
            with Image.open(BASE_DIR / "assets" / "filevoryn-halo.png") as source:
                artwork = source.convert("RGB")
        except OSError:
            tk.Label(canvas, text="Filevoryn", font=("Segoe UI", 34, "bold"),
                     bg="black", fg=ACCENT).place(relx=.5, rely=.5, anchor="center")
            return

        item = canvas.create_image(0, 0, anchor="n")

        def draw_intro(event):
            width, height = event.width, event.height
            if min(width, height) < 2:
                return
            scale = min(width / artwork.width, height / artwork.height)
            size = (max(1, round(artwork.width * scale)),
                    max(1, round(artwork.height * scale)))
            frame = artwork.resize(size, Image.Resampling.LANCZOS)
            self._intro_photo = ImageTk.PhotoImage(frame, master=canvas)
            canvas.coords(item, width // 2, (height - size[1]) // 2)
            canvas.itemconfigure(item, image=self._intro_photo)

        canvas.bind("<Configure>", draw_intro)

    def show_dashboard(self):
        """Display the main Filevoryn dashboard."""

        self.container.destroy()
        self._intro_photo = None

        self.dashboard = ctk.CTkFrame(
            self,
            fg_color=BACKGROUND,
            corner_radius=0
        )
        self.dashboard.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

        # Header
        self.header = ctk.CTkFrame(
            self.dashboard,
            fg_color="transparent"
        )
        self.header.pack(fill="x")

        self.brand = ctk.CTkLabel(
            self.header,
            image=self.brand_mark, compound="left", text="  Filevoryn",
            font=("Segoe UI", 32, "bold"),
            text_color=TEXT
        )
        self.brand.pack(side="left")

        self.privacy_label = ctk.CTkLabel(
            self.header,
            text="Local only",
            font=("Segoe UI", 15),
            text_color=ACCENT
        )
        self.privacy_label.pack(side="right")

        # Divider
        self.divider = ctk.CTkFrame(
            self.dashboard,
            height=1,
            fg_color=BACKGROUND
        )
        self.divider.pack(fill="x", pady=20)

        # Dashboard title
        self.title_frame = ctk.CTkFrame(
            self.dashboard,
            fg_color="transparent"
        )
        self.title_frame.pack(fill="x")

        self.page_title = ctk.CTkLabel(
            self.title_frame,
            text="File integrity",
            font=("Segoe UI", 30, "bold"),
            text_color=TEXT
        )
        self.page_title.pack(side="left")

        self.dashboard_version = ctk.CTkLabel(
            self.title_frame,
            text="Prototype v0.1.0",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.dashboard_version.pack(side="right")

        # Main dashboard layout
        self.content = ctk.CTkFrame(
            self.dashboard,
            fg_color="transparent"
        )
        self.content.pack(
            fill="both",
            expand=True,
            pady=25
        )

        self.content.grid_columnconfigure(0, weight=3)
        self.content.grid_columnconfigure(1, weight=2)
        self.content.grid_rowconfigure(0, weight=1)

        self.left_panel = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        self.left_panel.grid(
            row=0, column=0,
            sticky="nsew",
            padx=(0, 12)
        )

        self.right_panel = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )
        self.right_panel.grid(
            row=0, column=1,
            sticky="nsew",
            padx=(12, 0)
        )

        # Selected file card
        self.selected_file = None

        self.file_card = ctk.CTkFrame(
            self.left_panel,
            fg_color="#111417",
            corner_radius=16,
            border_width=1,
            border_color="#303438"
        )
        self.file_card.pack(fill="x", pady=(0, 20))

        self.file_heading = ctk.CTkLabel(
            self.file_card,
            text="Selected file",
            font=("Segoe UI", 23, "bold"),
            text_color=TEXT
        )
        self.file_heading.pack(
            anchor="w",
            padx=24,
            pady=(20, 15)
        )

        self.file_row = ctk.CTkFrame(
            self.file_card,
            fg_color="transparent"
        )
        self.file_row.pack(
            fill="x",
            padx=24,
            pady=(0, 25)
        )

        self.select_button = ctk.CTkButton(
            self.file_row,
            text="Select file",
            width=140,
            height=44,
            corner_radius=10,
            fg_color="transparent",
            hover_color="#10343B",
            border_width=2,
            border_color=ACCENT,
            text_color=TEXT,
            font=("Segoe UI", 16, "bold"),
            command=self.select_file
        )
        self.select_button.pack(side="right")

        self.file_info = ctk.CTkFrame(
            self.file_row,
            fg_color="transparent"
        )
        self.file_info.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.file_name = ctk.CTkLabel(
            self.file_info,
            text="No file selected",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT
        )
        self.file_name.pack(anchor="w")

        self.file_details = ctk.CTkLabel(
            self.file_info,
            text="Choose a file to begin",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.file_details.pack(anchor="w")
        self.actions = ctk.CTkFrame(
            self.left_panel,
            fg_color="transparent"
        )
        self.actions.pack(fill="x", pady=(0, 20))

        self.actions.grid_columnconfigure(0, weight=1)
        self.actions.grid_columnconfigure(1, weight=1)

        self.register_button = ctk.CTkButton(
            self.actions,
            text="Register file",
            command=self.register_selected_file,
            height=50,
            corner_radius=10,
            fg_color="transparent",
            border_color=ACCENT,
            border_width=2,
            text_color=TEXT,
            hover_color="#123039",
            font=("Segoe UI", 16, "bold")
        )
        self.register_button.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8)
        )

        self.verify_button = ctk.CTkButton(
            self.actions,
            text="Verify integrity",
            command=self.verify_selected_file,
            height=50,
            corner_radius=10,
            fg_color=ACCENT,
            hover_color="#00BDD8",
            text_color="#050607",
            font=("Segoe UI", 16, "bold")
        )
        self.verify_button.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(8, 0)
        )
        self.result_card = ctk.CTkFrame(
            self.left_panel,
            fg_color="#111417",
            border_color="#303438",
            border_width=1,
            corner_radius=15
        )
        self.result_card.pack(
            fill="x",
            pady=(0, 20)
        )

        self.result_heading = ctk.CTkLabel(
            self.result_card,
            text="Verification result",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT
        )
        self.result_heading.pack(
            anchor="w",
            padx=22,
            pady=(18, 8)
        )

        self.result_status = ctk.CTkLabel(
            self.result_card,
            text="Awaiting verification",
            font=("Segoe UI", 21, "bold"),
            text_color=SECONDARY
        )
        self.result_status.pack(
            anchor="w",
            padx=22,
            pady=(0, 5)
        )

        self.result_message = ctk.CTkLabel(
            self.result_card,
            text="Register or verify a file to see the result.",
            font=("Segoe UI", 14),
            text_color=SECONDARY,
            wraplength=400,
            justify="left"
        )
        self.result_message.pack(
            anchor="w",
            padx=22,
            pady=(0, 20)
        )
        self.hash_frame = ctk.CTkFrame(
            self.result_card,
            fg_color="transparent"
        )
        self.hash_frame.pack(
            fill="x",
            padx=22,
            pady=(0, 18)
        )

        self.hash_labels = {}
        self.copy_buttons = {}

        for key, title in (
            ("original", "Original SHA-256"),
            ("current", "Current SHA-256"),
        ):
            row = ctk.CTkFrame(
                self.hash_frame,
                fg_color="transparent"
            )
            row.pack(fill="x", pady=(0, 6))

            heading = ctk.CTkLabel(
                row,
                text=title,
                font=("Segoe UI", 12, "bold"),
                text_color=SECONDARY
            )
            heading.pack(side="left")

            button = ctk.CTkButton(
                row,
                text="Copy",
                width=65,
                height=25,
                corner_radius=7,
                fg_color="#19262B",
                hover_color="#243D45",
                text_color=ACCENT,
                font=("Segoe UI", 12, "bold"),
                state="disabled"
            )
            button.pack(side="right")

            label = ctk.CTkLabel(
                self.hash_frame,
                text="Not available",
                font=("Consolas", 12),
                text_color=SECONDARY,
                anchor="w",
                justify="left",
                wraplength=480
            )
            label.pack(
                fill="x",
                pady=(0, 8)
            )

            self.hash_labels[key] = label
            self.copy_buttons[key] = button

        self.security_card = ctk.CTkFrame(
            self.right_panel,
            fg_color="#111417",
            border_color="#303438",
            border_width=1,
            corner_radius=15
        )
        self.security_card.pack(
            fill="x",
            pady=(0, 20)
        )

        self.security_heading = ctk.CTkLabel(
            self.security_card,
            text="Security status",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT
        )
        self.security_heading.pack(
            anchor="w",
            padx=22,
            pady=(18, 15)
        )

        self.key_status = ctk.CTkLabel(
            self.security_card,
            text="Authentication key • Checking...",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.key_status.pack(
            anchor="w",
            padx=22,
            pady=6
        )

        self.database_status = ctk.CTkLabel(
            self.security_card,
            text="Local database • Checking...",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.database_status.pack(
            anchor="w",
            padx=22,
            pady=6
        )

        self.baseline_status = ctk.CTkLabel(
            self.security_card,
            text="Baseline authentication • Pending",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.baseline_status.pack(
            anchor="w",
            padx=22,
            pady=(6, 20)
        )
        self.statistics_card = ctk.CTkFrame(
            self.right_panel,
            fg_color="#111417",
            border_color="#303438",
            border_width=1,
            corner_radius=15
        )
        self.statistics_card.pack(
            fill="x",
            pady=(0, 20)
        )

        self.statistics_heading = ctk.CTkLabel(
            self.statistics_card,
            text="Registered files",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT
        )
        self.statistics_heading.pack(
            anchor="w",
            padx=22,
            pady=(18, 5)
        )

        self.registered_count = ctk.CTkLabel(
            self.statistics_card,
            text="—",
            font=("Segoe UI", 36, "bold"),
            text_color=ACCENT
        )
        self.registered_count.pack(
            anchor="w",
            padx=22,
            pady=(0, 5)
        )

        self.statistics_description = ctk.CTkLabel(
            self.statistics_card,
            text="File fingerprints stored locally",
            font=("Segoe UI", 14),
            text_color=SECONDARY
        )
        self.statistics_description.pack(
            anchor="w",
            padx=22,
            pady=(0, 20)
        )

        self._install_waves()
        self.after(100, self.check_security_status)

    def _install_waves(self):
        """Paint only the open areas. CustomTkinter frames have solid backings."""
        try:
            with Image.open(BASE_DIR / "assets" / "filevoryn-waves.png") as source:
                self._waves = source.convert("RGB")
        except OSError:
            return  # Keep the plain dashboard if the optional art is missing.

        self._tiles = [tk.Label(self, bd=0, highlightthickness=0,
                                padx=0, pady=0, bg=BACKGROUND) for _ in range(3)]
        self._wave_job = None
        for widget in (self.dashboard, self.brand, self.privacy_label,
                       self.page_title, self.dashboard_version,
                       self.result_card, self.statistics_card, self.content):
            widget.bind("<Configure>", self._queue_waves)
        self._queue_waves()

    def _queue_waves(self, event=None):
        if self._wave_job is not None:
            self.after_cancel(self._wave_job)
        for tile in self._tiles:
            tile.place_forget()
        self._wave_job = self.after(75, self._paint_waves)

    def _paint_waves(self):
        self._wave_job = None
        width, height = self.winfo_width(), self.winfo_height()
        def bounds(widget):
            x = widget.winfo_rootx() - self.winfo_rootx()
            y = widget.winfo_rooty() - self.winfo_rooty()
            return x, y, x + widget.winfo_width(), y + widget.winfo_height()

        # All coordinates are real screen pixels, including on high-DPI Windows.
        left = max(bounds(self.brand)[2], bounds(self.page_title)[2]) + 8
        right = min(bounds(self.privacy_label)[0], bounds(self.dashboard_version)[0]) - 8
        top = bounds(self.content)[1]
        _, _, edge, bottom = bounds(self.result_card)
        start = bounds(self.statistics_card)[3] + 4
        if top < 10 or width < 10:
            return
        self._wave_photos = []
        def show(index, pixels, x, y):
            photo = ImageTk.PhotoImage(pixels, master=self)
            self._wave_photos.append(photo)
            tile = self._tiles[index]
            tile.configure(image=photo)
            tile.place(x=x, y=y, width=photo.width(), height=photo.height())
            tile.lift()

        w, h = self._waves.size
        if right > left + 40:
            upper = self._waves.crop((int(.12*w), 0, int(.93*w), int(.25*h)))
            show(0, upper.resize((right-left, top), Image.Resampling.LANCZOS), left, 0)
        if start >= height or start < top:
            return
        lower = self._waves.crop((0, int(.55*h), w, h)).resize(
            (width, height-start), Image.Resampling.LANCZOS)
        split = min(width, max(0, edge + 4))
        if split < width:
            show(1, lower.crop((split, 0, width, height-start)), split, start)
        y = max(start, bottom + 4)
        if y < height and split:
            show(2, lower.crop((0, y-start, split, height-start)), 0, y)

    def select_file(self):
        """Allow the user to select a local file."""

        file_path = filedialog.askopenfilename(
            parent=self,
            title="Select a file for integrity verification",
            filetypes=[("All files", "*.*")]
        )

        if not file_path:
            return

        path = Path(file_path)

        try:
            file_size = path.stat().st_size

        except OSError:
            messagebox.showerror(
                "File access error",
                "Unable to access the selected file.",
                parent=self
            )
            return

        self.selected_file = path
        self.update_fingerprints()
        self.baseline_status.configure(
            text="Baseline authentication • Pending",
            text_color=SECONDARY
        )
        self.result_status.configure(
            text="Awaiting verification",
            text_color=SECONDARY
        )

        self.result_message.configure(
            text="Register or verify a file to see the result."
        )
        self.refresh_file_details(path, file_size)

    def refresh_file_details(self, path: Path, file_size: int | None = None):
        """Refresh the selected file's name, size and type."""

        if file_size is None:
            try:
                file_size = path.stat().st_size
            except OSError:
                self.file_details.configure(
                    text="File details unavailable"
                )
                return

        if file_size < 1024:
            size_text = f"{file_size} B"

        elif file_size < 1024 ** 2:
            size_text = f"{file_size / 1024:.2f} KB"

        elif file_size < 1024 ** 3:
            size_text = f"{file_size / 1024 ** 2:.2f} MB"

        else:
            size_text = f"{file_size / 1024 ** 3:.2f} GB"

        extension = path.suffix.lstrip(".").upper()
        file_type = f"{extension} file" if extension else "File"

        display_name = path.name

        if len(display_name) > 28:
            display_name = (
                display_name[:15] + "..." + display_name[-10:]
            )

        self.file_name.configure(
            text=display_name
        )

        self.file_details.configure(
            text=f"{size_text}  •  {file_type}"
        )           

    def register_selected_file(self):
        """Register the selected file."""

        self.start_operation(register_file_detailed)

    def verify_selected_file(self):
        """Verify the selected file."""

        self.start_operation(verify_file_detailed)

    def start_operation(self, operation):
        """Run a file operation in the background."""

        if self.is_processing:
            return

        if self.selected_file is None:
            messagebox.showwarning(
                "No file selected",
                "Please select a file first.",
                parent=self
            )
            return

        self.is_processing = True
        self.update_fingerprints()
        self.select_button.configure(state="disabled")
        self.register_button.configure(state="disabled")
        self.verify_button.configure(state="disabled")

        try:
            future = self.executor.submit(
                operation,
                self.selected_file
            )
        except RuntimeError:
            self.is_processing = False
            self.select_button.configure(state="normal")
            self.register_button.configure(state="normal")
            self.verify_button.configure(state="normal")

            messagebox.showerror(
                "Operation failed",
                "Unable to start the operation.",
                parent=self
            )
            return

        self.after(100, self.check_operation, future)

    def check_operation(self, future):
        """Check whether the background operation has finished."""

        if not future.done():
            self.after(100, self.check_operation, future)
            return

        self.is_processing = False

        self.select_button.configure(state="normal")
        self.register_button.configure(state="normal")
        self.verify_button.configure(state="normal")

        try:
            result = future.result()

        except Exception:
            messagebox.showerror(
                "Operation failed",
                "An unexpected error occurred while processing the file.",
                parent=self
            )
            return

        self.latest_result: FileResult = result

        self.display_result(result.status)
        self.update_fingerprints(result)
        if self.selected_file is not None:
            self.refresh_file_details(self.selected_file)
        if result.status == "REGISTERED":
            self.check_security_status()
    def display_result(self, result):
        """Display the result of a file operation."""

        green = "#4ADE80"
        red = "#FF5C70"
        amber = "#FBBF24"

        results = {
            "REGISTERED": (
                "Registered",
                "File fingerprint registered successfully.",
                green
            ),
            "UNCHANGED": (
                "Unchanged",
                "The file matches its registered fingerprint.",
                green
            ),
            "MODIFIED": (
                "Modified",
                "The file has changed since registration.",
                red
            ),
            "ALREADY_REGISTERED": (
                "Already registered",
                "This file already has a registered fingerprint.",
                amber
            ),
            "NOT_REGISTERED": (
                "Not registered",
                "Register this file before verifying its integrity.",
                amber
            ),
            "FILE_NOT_FOUND": (
                "File not found",
                "The selected file is no longer available.",
                red
            ),
            "ACCESS_DENIED": (
                "Access denied",
                "Filevoryn cannot access this file.",
                red
            ),
            "FILE_ERROR": (
                "File error",
                "Unable to read the selected file.",
                red
            ),
            "DATABASE_ERROR": (
                "Database error",
                "Unable to access the local database.",
                red
            ),
            "KEY_UNAVAILABLE": (
                "Key unavailable",
                "The authentication key could not be loaded.",
                red
            ),
            "BASELINE_AUTHENTICATION_FAILED": (
                "Authentication failed",
                "The stored fingerprint could not be authenticated.",
                red
            )
        }

        status, message, colour = results.get(
            result,
            (
                "Operation failed",
                "An unexpected result was received.",
                red
            )
        )

        self.result_status.configure(
            text=status,
            text_color=colour
        )

        self.result_message.configure(
            text=message
        )        
        if result in ("UNCHANGED", "MODIFIED"):
            self.baseline_status.configure(
                text="Baseline authentication • Verified",
                text_color=green
            )

        elif result == "BASELINE_AUTHENTICATION_FAILED":
            self.baseline_status.configure(
                text="Baseline authentication • Failed",
                text_color=red
            )

        elif result == "NOT_REGISTERED":
            self.baseline_status.configure(
                text="Baseline authentication • No baseline",
                text_color=amber
            )

        else:
            self.baseline_status.configure(
                text="Baseline authentication • Pending",
                text_color=SECONDARY
            )
    def update_fingerprints(self, result: FileResult | None = None):
        """Display available SHA-256 fingerprints."""

        green = "#4ADE80"
        red = "#FF5C70"

        values = {
            "original": result.original_hash if result else None,
            "current": result.current_hash if result else None,
        }

        for key, value in values.items():
            label = self.hash_labels[key]
            button = self.copy_buttons[key]

            if value is None:
                label.configure(
                    text="Not available",
                    text_color=SECONDARY
                )
                button.configure(
                    text="Copy",
                    state="disabled",
                    command=None
                )
                continue

            colour = ACCENT

            if result is not None:
                if result.status == "UNCHANGED":
                    colour = green
                elif result.status == "MODIFIED":
                    if key == "current":
                        colour = red

            label.configure(
                text=value,
                text_color=colour
            )

            button.configure(
                text="Copy",
                state="normal",
                command=lambda digest=value: self.copy_fingerprint(
                    digest
                )
            )

    def copy_fingerprint(self, fingerprint: str):
        """Copy a valid SHA-256 fingerprint to the clipboard."""

        if len(fingerprint) != 64 or any(
            char not in "0123456789abcdefABCDEF"
            for char in fingerprint
        ):
            return

        try:
            self.clipboard_clear()
            self.clipboard_append(fingerprint)

        except Exception:
            messagebox.showerror(
                "Copy failed",
                "Unable to copy the fingerprint.",
                parent=self
            )
            return

        messagebox.showinfo(
            "Fingerprint copied",
            "SHA-256 fingerprint copied to clipboard.",
            parent=self
        )

    def check_security_status(self):
        """Check authentication key and database availability."""

        green = "#4ADE80"
        red = "#FF5C70"

        try:
            key = load_key()

            if len(key) != 32:
                raise ValueError("Invalid key length")

            self.key_status.configure(
                text="Authentication key • Available",
                text_color=green
            )

        except Exception:
            self.key_status.configure(
                text="Authentication key • Unavailable",
                text_color=red
            )

        try:
            database_uri = DB_PATH.as_uri() + "?mode=ro"

            with closing(
                sqlite3.connect(database_uri, uri=True)
            ) as conn:
                                count = conn.execute(
                    "SELECT COUNT(*) FROM baselines"
                ).fetchone()[0]

            self.registered_count.configure(
                    text=str(count),
                    text_color=ACCENT
                )

            self.database_status.configure(
                text="Local database • Connected",
                text_color=green
            )

        except sqlite3.Error:
            self.registered_count.configure(
                text="—",
                text_color=SECONDARY
            )
            self.database_status.configure(
                text="Local database • Unavailable",
                text_color=red
            )        