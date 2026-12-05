"""Tkinter GUI for the Faculty Timetabling application.

Must let the user: enter parameters, choose GA or MA, watch progress,
see the timetable and metrics, compare both algorithms, and export results.
"""

import tkinter as tk


def run_app():
    """Open the main window."""
    root = tk.Tk()
    root.title("Faculty Timetabling - GA / MA")
    root.geometry("900x600")
    tk.Label(root, text="Faculty Timetabling (Project 12)",
             font=("Arial", 16)).pack(pady=20)
    # TODO: parameter inputs, algorithm choice, progress view, results, compare, export
    root.mainloop()
