from __future__ import annotations

import tkinter as tk

from .ui import VPLOApp


def run() -> None:
    root = tk.Tk()
    VPLOApp(root)
    root.mainloop()


if __name__ == "__main__":
    run()
