import sys

from core.application import HarnessApplication


def main() -> int:
    app = HarnessApplication()
    return app.run(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
