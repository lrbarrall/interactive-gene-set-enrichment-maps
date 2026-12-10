"""Local preview: concise Python API for self-contained enrichment maps."""
__version__ = "0.3.1a11"
from .api import MapResult, build_map
__all__ = ["MapResult", "build_map", "__version__"]

build_interactive_enrichment_map = build_map

from .importer import import_results
__all__.append("import_results")
