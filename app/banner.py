"""IOBOR AI logosu: hilal ay + IOBOR (gece mavisi geçişli) + AI (ay beyazı). Siyah zemin, mavi ve beyaz."""
import os
import sys
from rich.text import Text

HARF = {
    "I": ["██╗", "██║", "██║", "██║", "██║", "╚═╝"],
    "O": [" ██████╗ ", "██╔═══██╗", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "B": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██████╔╝", "╚═════╝ "],
    "R": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"],
    "A": [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
}
# Hilal: sağa açılan ince ay
AY = ["   ▄▄███▀ ", " ▄███▀    ", "████      ", "████      ", " ▀███▄    ", "   ▀▀███▄ "]
AY_RENK = ["#ffffff", "#f3f7ff", "#e6efff", "#d9e7ff", "#c6dbff", "#b3cfff"]
MAVI = ["#d6e8ff", "#a8cdff", "#78b2ff", "#4c94ff", "#2f7af0", "#1d5cd0"]
BEYAZ = ["#ffffff", "#f5f8ff", "#e9f0ff", "#dbe6ff", "#cbdcff", "#b8cff8"]
YILDIZ = ["  ✦", "", "    ✦", "", "  ✦", ""]

ANA = "#4c94ff"     # arayüz mavisi
AY_BEYAZ = "#eaf2ff"


def logo(console, temizle=True):
    if temizle:
        if os.name == "nt":
            os.system("cls")
        else:
            sys.stdout.write("\033[3J\033[2J\033[H")
            sys.stdout.flush()
    console.print()
    if console.width < 76:
        t = Text("  ☾ ", style=f"bold {AY_BEYAZ}")
        t.append("IOBOR", style=f"bold {ANA}")
        t.append(" AI", style="bold white")
        console.print(t)
    else:
        for i in range(6):
            t = Text("  ")
            t.append(AY[i], style=f"bold {AY_RENK[i]}")
            t.append("  ")
            t.append("".join(HARF[c][i] for c in "IOBOR"), style=f"bold {MAVI[i]}")
            t.append("    ")
            t.append("".join(HARF[c][i] for c in "AI"), style=f"bold {BEYAZ[i]}")
            t.append(YILDIZ[i], style="#9cc0ff")
            console.print(t)
    console.print()
    alt = Text("  ")
    alt.append("☾ ", style=f"bold {AY_BEYAZ}")
    alt.append("AI THAT THINKS BY MOONLIGHT", style="bold white")
    console.print(alt)
    console.print(Text("  " + "─" * min(console.width - 4, 70), style="#1d3a66"))
    console.print()
