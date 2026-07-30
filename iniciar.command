#!/bin/bash
# Doble click en este archivo (macOS) para abrir el panel del DJ Personal.
cd "$(dirname "$0")"
source venv/bin/activate
python web_app.py &
sleep 1.5
open "http://127.0.0.1:5005"
wait
