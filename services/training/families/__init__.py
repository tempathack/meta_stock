"""Family package — importing it fires every ``@register_family`` decorator.

Order matters only when a family has a hard dependency on another family's
registration. All of ours are independent.
"""

from services.training.families.base import FamilyRegistry

# Register family discover() functions by importing each module. Soft-guarded
# imports inside each module skip variants whose libraries aren't installed.
from services.training.families import sklearn_family  # noqa: F401
from services.training.families import boosting_family  # noqa: F401
from services.training.families import sktime_classical_family  # noqa: F401
from services.training.families import sktime_ml_family  # noqa: F401


__all__ = ["FamilyRegistry"]
