"""
Оценка старшего показателя Ляпунова системы Dadras
методом Бенеттина (интегратор RK4, 64-бит).

Рассчитываются полный спектр показателей и старший lambda_1
для двух наборов параметров:
  * PARAMS_SINGLE_ATTRACTOR -- один аттрактор (C = 3.0);
  * PARAMS_MULTISTABLE      -- мультистабильный случай (C = 4.7).

Запуск:
    python scripts/03_lyapunov.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from system.dadras import PARAMS_SINGLE_ATTRACTOR, PARAMS_MULTISTABLE
from analysis.lyapunov import lyapunov_exponents

X0 = np.array([0.1, 0.1, 0.1])
T_TOTAL = 1500.0
H = 1e-3


def report(label, a):
    lambdas = lyapunov_exponents(X0, a, t_total=T_TOTAL, h=H)
    print(f"\n=== {label} ===")
    print("Параметры [s, A, B, C, D, E] =", a)
    print("Спектр показателей Ляпунова:")
    for i, lam in enumerate(lambdas, start=1):
        print(f"  lambda_{i} = {lam:.6f}")
    print(f"Старший показатель lambda_1 = {lambdas[0]:.6f}")
    print(f"Сумма показателей (div > 0?) = {lambdas.sum():.6f}")
    return lambdas


if __name__ == "__main__":
    l1 = report("Случай одного аттрактора (C = 3.0)", PARAMS_SINGLE_ATTRACTOR)
    l2 = report("Мультистабильный случай (C = 4.7)", PARAMS_MULTISTABLE)