"""Model wrappers and 21-checkpoint registry for CV8508."""

from src.models.base import BaseModelWrapper, ModelSpec
from src.models.registry import MODEL_SPECS, list_models, load_model

__all__ = ["BaseModelWrapper", "ModelSpec", "MODEL_SPECS", "list_models", "load_model"]
