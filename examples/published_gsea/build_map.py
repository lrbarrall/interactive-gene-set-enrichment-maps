"""Compatibility entry point for the published GSEA example."""
from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parents[2] / "scripts/gsea/build_map.py"),
             run_name="__main__")
