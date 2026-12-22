"""found 34 assembly primitives: contact-verified connector insertion."""
from .seated_detector import SeatedConfig, SeatedDetector, AssemblyState
from .primitives import CONNECTOR_PRIMITIVES, PrimitiveSpec, build_connector_manifest

__all__ = ["SeatedConfig", "SeatedDetector", "AssemblyState", "CONNECTOR_PRIMITIVES",
           "PrimitiveSpec", "build_connector_manifest"]
