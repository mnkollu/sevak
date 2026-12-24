"""Command line entry:
  python -m sevak connect <name>          connect a Gmail account
  python -m sevak connect-outlook <name>  connect a Hotmail/Outlook account
  python -m sevak serve                   start the app
"""
import sys
import threading
import webbrowser

import uvicorn

from . import gmail_client, outlook_client


def main() -> None:
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "connect":
        gmail_client.connect(args[1])
        print(f"Connected Gmail account '{args[1]}'.")
    elif len(args) == 2 and args[0] == "connect-outlook":
        outlook_client.connect(args[1])
        print(f"Connected Outlook account '{args[1]}'.")
    elif args == ["serve"] or not args:
        url = "http://127.0.0.1:8000"
        print(f"Sevak is running at {url} (press Ctrl+C to stop)")
        threading.Timer(1.5, webbrowser.open, args=[url]).start()
        uvicorn.run("sevak.app:app", host="127.0.0.1", port=8000, reload=False)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
