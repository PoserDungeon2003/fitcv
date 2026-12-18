"""fitcv - count workout reps and check form with pose estimation."""
from .counter import RepCounter
from .exercises import EXERCISES, Exercise, FormCheck

__all__ = ["RepCounter", "EXERCISES", "Exercise", "FormCheck"]
__version__ = "0.1.0a1"
