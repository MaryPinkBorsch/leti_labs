"""
Численные методы интегрирования системы Dadras.

Каждый метод имеет сигнатуру:

    X_next = step(X, h, a)

где X_next, X -- (3,) ndarray, h -- шаг, a -- параметры [s, A, B, C, D, E].
"""

import numpy as np
from .euler import euler
from .euler_cromer import euler_cromer
from .midpoint import midpoint
from .composition_diagonal import composition_diagonal
from .runge_kutta4 import runge_kutta4

__all__ = [
    "euler",
    "euler_cromer",
    "midpoint",
    "composition_diagonal",
    "runge_kutta4",
]