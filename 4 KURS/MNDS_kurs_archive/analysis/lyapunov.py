"""
Оценка старшего показателя Ляпунова для системы Dadras
методом Бенеттина (Benettin) с ортогонализацией Грама-Шмидта.

Идея:
  1) Интегрируем основную траекторию X(t).
  2) Параллельно интегрируем линеаризованную систему
         dM/dt = J(X(t)) * M,   где M -- матрица (3x3) векторов отклонений.
  3) Периодически ортогонализируем столбцы M (Грам-Шмидт), накапливая
     логарифмы норм, из которых затем получаем спектр показателей.

Как старшая (и полная) система (X, M) размерности 12 интегрируется
классическим методом Рунге-Кутты 4-го порядка. Это стандартный подход:
для оценки показателя Ляпунова используется достаточно точный эталонный
интегратор (обычно RK4), а не тот же грубый метод, что и в исследуемом
эксперименте по разрядности.
"""

import numpy as np
from system.dadras import dadras_rhs, dadras_jacobian


def _extended_rhs(Z, a):
    """Правая часть расширенной системы [X; M_flat(9)].

    dX/dt = f(X)
    dM/dt = J(X) * M
    """
    X = Z[:3]
    M = Z[3:].reshape(3, 3)
    dX = dadras_rhs(X, a)
    J = dadras_jacobian(X, a)
    dM = J @ M
    return np.concatenate([dX, dM.ravel()])


def _rk4_step(Z, a, h):
    """Один шаг классического RK4 для расширенной системы."""
    k1 = _extended_rhs(Z, a)
    k2 = _extended_rhs(Z + (h / 2.0) * k1, a)
    k3 = _extended_rhs(Z + (h / 2.0) * k2, a)
    k4 = _extended_rhs(Z + h * k3, a)
    return Z + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def lyapunov_exponents(X0, a, t_total, h, ortho_every=1):
    """
    Полный спектр показателей Ляпунова методом Бенеттина.

    Параметры
    ---------
    X0 : (3,) array_like
        начальное состояние.
    a : (6,) array_like
        параметры [s, A, B, C, D, E].
    t_total : float
        полное время интегрирования.
    h : float
        шаг интегрирования.
    ortho_every : int
        переортогонализация каждые ortho_every шагов (по ум. 1).

    Возвращает
    ----------
    lambdas : (3,) ndarray
        показатели Ляпунова (lambda_1 >= lambda_2 >= lambda_3).
    """
    n = 3
    X = np.array(X0, dtype=float)
    M = np.eye(n)
    Z = np.concatenate([X, M.ravel()])

    log_sum = np.zeros(n)
    n_steps = int(round(t_total / h))

    for k in range(n_steps):
        Z = _rk4_step(Z, a, h)

        if (k % ortho_every) == 0:
            X = Z[:3]
            M = Z[3:].reshape(n, n)
            # Ортогонализация Грама-Шмидта по столбцам
            for j in range(n):
                v = M[:, j]
                # проекция на уже обработанные столбцы
                for i in range(j):
                    v = v - np.dot(M[:, i], v) * M[:, i]
                norm = np.linalg.norm(v)
                log_sum[j] += np.log(norm + 1e-300)
                if norm > 0:
                    v /= norm
                M[:, j] = v
            Z[3:] = M.ravel()

    t = n_steps * h
    lambdas = log_sum / t
    return lambdas


def largest_lyapunov_exponent(X0, a, t_total, h, ortho_every=1):
    """
    Старший (максимальный) показатель Ляпунова -- первый элемент спектра.
    """
    lambdas = lyapunov_exponents(X0, a, t_total, h, ortho_every)
    return lambdas[0], lambdas