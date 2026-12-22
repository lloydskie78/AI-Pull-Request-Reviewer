import sys

from .config import ConfigError, load_config
from .pipeline import run


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # piped output on Windows is cp1252, which can't print the review's emoji
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    run(cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
