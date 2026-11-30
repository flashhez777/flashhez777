#!/usr/bin/env python3
"""Backward-compatible entry point for the FLASH Fallen Silver SVG engine."""
from profile_svg_engine import enhance_svg, load_palette, main

__all__ = ["enhance_svg", "load_palette", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
