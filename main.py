"""Entry point.   python main.py          interactive console
                  python main.py demo     scripted walk-through of every feature
                  python main.py --fresh  start with a new data file"""
import argparse
import os

from parksmart.app import build_context
from parksmart.controllers import ParkSmartController
from parksmart.persistence import Database
from parksmart.seed import ACCOUNTS, seed
from parksmart.services import ConsoleNotifier
from parksmart.views import ConsoleView

DATA_FILE = os.path.join("data", "parksmart.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="ParkSmart prototype")
    parser.add_argument("mode", nargs="?", default="run", choices=["run", "demo"])
    parser.add_argument("--fresh", action="store_true", help="delete the saved data first")
    args = parser.parse_args()

    if args.mode == "demo":
        from demo import run_demo
        run_demo()
        return
    if args.fresh and os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    ctx = build_context(db=Database.open(DATA_FILE), notifier=ConsoleNotifier())
    seed(ctx)
    ctx.db.save()
    print("Demo accounts:")
    for email, password, label in ACCOUNTS:
        print(f"  {email:18} / {password:11} {label}")
    try:
        ConsoleView(ParkSmartController(ctx)).run()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
