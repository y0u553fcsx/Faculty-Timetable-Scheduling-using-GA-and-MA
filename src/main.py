"""Entry point required by the brief: starts the Streamlit GUI (src/app.py).

Run from the project folder with:  python src/main.py
"""
import os
import sys

from streamlit.web import cli as stcli

if __name__ == "__main__":
    app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
    sys.argv = ["streamlit", "run", app]
    sys.exit(stcli.main())
