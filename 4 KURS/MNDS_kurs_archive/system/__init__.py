"""Система Dadras: математическое описание, правые части, Якобиан."""
from .dadras import (
    dadras_rhs,
    dadras_jacobian,
    PARAMS_SINGLE_ATTRACTOR,
    PARAMS_MULTISTABLE,
)

__all__ = [
    "dadras_rhs",
    "dadras_jacobian",
    "PARAMS_SINGLE_ATTRACTOR",
    "PARAMS_MULTISTABLE",
]