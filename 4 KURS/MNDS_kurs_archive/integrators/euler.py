"""
Метод Эйлера (явный) для системы Dadras.

    X_next = X + h * rhs(X)
"""

import numpy as np
from system.dadras import dadras_rhs


def euler(X, h, a):
    """
    Один шаг явного метода Эйлера.

    X       : (3,) array_like -- состояние [x, y, z]
    h       : float           -- шаг интегрирования
    a       : (6,) array_like -- параметры [s, A, B, C, D, E]
    """
    X = np.asarray(X, dtype=float)
    return X + h * dadras_rhs(X, a)