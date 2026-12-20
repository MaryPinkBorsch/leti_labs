"""
Композиционный диагональный метод (КД) для системы Dadras.

Метод объединяет два подшага с коэффициентами симметрии s и (1-s):

  Шаг 1 -- Эйлер-Кромер на полушаге h1 = h * s  (последовательность x->y->z):
      xs = x + h1*( y - A*x + B*y*z )
      ys = y + h1*( C*y - xs*z + z )
      zs = z + h1*( D*xs*ys - E*z )

  Шаг 2 -- неявный диагональный метод (D-метод) на полушаге h2 = h*(1-s),
           неявности разрешаются цепочкой z -> y -> x (без итераций):
      z_next = ( zs + h2*D*xs*ys ) / (1 + h2*E)
      y_next = ( ys - h2*xs*z_next + h2*z_next ) / (1 - h2*C)
      x_next = ( xs + h2*y_next + h2*B*y_next*z_next ) / (1 + h2*A)

Параметр s (a[0]) задаёт долю полного шага для первой стадии.
При s = 0.5 получаем симметричную (устойчивую) композицию.
"""

import numpy as np


def composition_diagonal(X, h, a):
    """
    Один шаг композиционного диагонального метода.

    X : (3,) array_like -- состояние [x, y, z]
    h : float           -- полный шаг интегрирования
    a : (6,) array_like -- параметры [s, A, B, C, D, E]
    """
    x, y, z = X
    s = a[0]
    A = a[1]
    B = a[2]
    C = a[3]
    D = a[4]
    E = a[5]

    h1 = h * s
    h2 = h * (1.0 - s)

    # Шаг 1: Эйлер-Кромер на полушаге h1
    xs = x + h1 * (y - A * x + B * y * z)
    ys = y + h1 * (C * y - xs * z + z)
    zs = z + h1 * (D * xs * ys - E * z)

    # Шаг 2: D-метод на полушаге h2, разрешение неявностей цепочкой z -> y -> x
    z_next = (zs + h2 * D * xs * ys) / (1.0 + h2 * E)
    y_next = (ys - h2 * xs * z_next + h2 * z_next) / (1.0 - h2 * C)
    x_next = (xs + h2 * y_next + h2 * B * y_next * z_next) / (1.0 + h2 * A)

    return np.array([x_next, y_next, z_next])