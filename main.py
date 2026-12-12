"""Nada's Library

    python main.py          -> opens the app (GUI)
    python main.py --cli    -> command-line menu
    python main.py --no-intro  -> skip the entrance hall and open the catalogue directly
"""
import sys


def main():
    if "--cli" in sys.argv:
        from cli import run_cli
        run_cli()
    else:
        from gui import run_gui
        run_gui(intro="--no-intro" not in sys.argv)


if __name__ == "__main__":
    main()
