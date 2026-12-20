"""
Мини-скрипт: обоснование выбора разрядности фиксированной точки.

По эталонной (64-бит, float64) траектории системы Dadras находятся
максимальные по модулю значения переменных. Для каждой переменной
вычисляется минимальное число бит на целую часть (включая знаковый бит),
необходимое для их покрытия. Далее для каждой полной разрядности N
показывается распределение: целая часть + знак (int_bits) и дробная часть
(N - int_bits).

Эти данные используются в курсовой работе для обоснования, почему выбрано
именно такое выделение бит.

Запуск:
    python scripts/05_bitwidth_justification.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from system.dadras import PARAMS_SINGLE_ATTRACTOR
from system.fixedpoint import compute_integer_bits
from analysis.plotting import integrate
from integrators import runge_kutta4

X0 = np.array([0.1, 0.1, 0.1])
A = PARAMS_SINGLE_ATTRACTOR.copy()

# Полные разрядности
BIT_WIDTHS = [8, 12, 16, 24, 32]


def main():
    # Эталонная траектория для определения амплитуд
    t, traj = integrate(X0, A, runge_kutta4,
                        t_total=200.0, h=5e-3, discard_time=100.0)
    max_abs = np.max(np.abs(traj), axis=1)
    names = ["x", "y", "z"]

    print("=" * 72)
    print("ОБОСНОВАНИЕ ВЫБОРА РАЗРЯДНОСТИ ФИКСИРОВАННОЙ ТОЧКИ")
    print("Система Dadras, параметры [s,A,B,C,D,E] =", A)
    print("=" * 72)

    print("\n1) Максимальные значения переменных (эталон, 64 бит):")
    print(f"{'перем.':7s} {'max|.|':>10s} {'бит на целую(с знаком)':>22s}")
    req = []
    for n, mv in zip(names, max_abs):
        b = compute_integer_bits([mv])
        req.append(b)
        # диапазон coverage
        span = 2.0 ** (b - 1) - 1.0
        print(f"{n:7s} {mv:10.3f} {b:22d}  (покрытие до {-span:.0f}..{span:.0f})")

    int_bits = max(req)
    print(f"\n   Требуется бит на целую часть (общий формат): {int_bits}")
    print(f"   Обоснование: 2^{int_bits - 1} = {2 ** (int_bits - 1)} >= max|x| = "
          f"{max_abs.max():.2f} (наибольшее по всем переменным)")

    print("\n2) Распределение бит по полным разрядностям:")
    print(f"{'полная N':>9s} {'целая+знак':>10s} {'дробная':>8s} {'шаг квант. 2^-n':>16s}"
          f" {'формат Qm.n':>12s}")
    for N in BIT_WIDTHS:
        if N <= int_bits:
            print(f"{N:>9d} {'---':>10s} {'---':>8s} {'(недостаточно)':>16s} {'---':>12s}")
            continue
        fb = N - int_bits
        print(f"{N:>9d} {int_bits:>10d} {fb:>8d} {2 ** -fb:>16.4g} "
              f"{'Q%d.%d' % (int_bits, fb):>12s}")

    print("\n" + "=" * 72)
    print("Вывод: при полной разрядности N фиксировано {0} бит на целую часть".format(
        int_bits))
    print("и знак, оставшиеся N - {0} бит идут на дробную часть. ".format(int_bits))
    print("Чем меньше дробных бит, тем крупнее шаг квантования 2^-n,")
    print("что и приводит к росту ошибок при малых разрядностях.")
    print("=" * 72)


if __name__ == "__main__":
    main()