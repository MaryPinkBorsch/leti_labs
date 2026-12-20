"""
Метод Эйлера-Кромера (полу-неявный / симплектический) для системы Dadras.

Последовательное обновление компонент: сначала x, затем (уже с новым x)
y, затем (с новыми x, y) z.

    x_next = x + h * f_x(x, y, z)
    y_next = y + h * f_y(x_next, y, z)
    z_next = z + h * f_z(x_next, y_next, z)
"""

import numpy as np


def euler_cromer(X, h, a):
    """
    Один шаг метода Эйлера-Кромера.

    X : (3,) array_like -- состояние [x, y, z]
    h : float           -- шаг интегрирования
    a : (6,) array_like -- параметры [s, A, B, C, D, E]
    """
    x, y, z = X
    A = a[1]
    B = a[2]
    C = a[3]
    D = a[4]
    E = a[5]

    x_next = x + h * (y - A * x + B * y * z)
    y_next = y + h * (C * y - x_next * z + z)
    z_next = z + h * (D * x_next * y_next - E * z)

    return np.array([x_next, y_next, z_next])