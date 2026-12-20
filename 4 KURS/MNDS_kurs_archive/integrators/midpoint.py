"""
Явный метод средней точки (метод Рунге-Кутты 2-го порядка) для системы Dadras.

    k1 = rhs(X)
    X_mid = X + (h/2) * k1
    k2 = rhs(X_mid)
    X_next = X + h * k2
"""

import numpy as np
from system.dadras import dadras_rhs


def midpoint(X, h, a):
    """
    Один шаг явного метода средней точки.

    X : (3,) array_like -- состояние [x, y, z]
    h : float           -- шаг интегрирования
    a : (6,) array_like -- параметры [s, A, B, C, D, E]
    """
    X = np.asarray(X, dtype=float)
    k1 = dadras_rhs(X, a)
    X_mid = X + (h / 2.0) * k1
    k2 = dadras_rhs(X_mid, a)
    return X + h * k2