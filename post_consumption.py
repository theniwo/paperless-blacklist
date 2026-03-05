#!/usr/bin/env python3
"""Compatibility entrypoint for Paperless `PAPERLESS_POST_CONSUMPTION_SCRIPT`."""

from paperless_blacklist import main


if __name__ == "__main__":
    raise SystemExit(main())
