"""
Классический метод Рунге-Кутты 4-го порядка для системы Dadras.

    k1 = rhs(X)
    k2 = rhs(X + (h/2) k1)
    k3 = rhs(X + (h/2) k2)
    k4 = rhs(X + h k3)
    X_next = X + (h/6)(k1 + 2 k2 + 2 k3 + k4)
"""

import numpy as np
from system.dadras import dadras_rhs


def runge_kutta4(X, h, a):
    """
    Один шаг классического метода Рунге-Кутты 4-го порядка.

    X : (3,) array_like -- состояние [x, y, z]
    h : float           -- шаг интегрирования
    a : (6,) array_like -- параметры [s, A, B, C, D, E]
    """
    X = np.asarray(X, dtype=float)
    hh = h / 2.0

    k1 = dadras_rhs(X, a)
    k2 = dadras_rhs(X + hh * k1, a)
    k3 = dadras_rhs(X + hh * k2, a)
    k4 = dadras_rhs(X + h * k3, a)

    return X + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)