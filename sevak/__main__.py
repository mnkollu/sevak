"""Command line entry: `python -m sevak connect <name>` or `python -m sevak serve`."""
import sys

import uvicorn

from . import gmail_client


def main() -> None:
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "connect":
        gmail_client.connect(args[1])
        print(f"Connected Gmail account '{args[1]}'.")
    elif args == ["serve"] or not args:
        uvicorn.run("sevak.app:app", host="127.0.0.1", port=8000, reload=False)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
