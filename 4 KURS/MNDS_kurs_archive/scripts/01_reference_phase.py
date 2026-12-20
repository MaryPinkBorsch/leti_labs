"""
Эталонный расчёт (64-битная точность float64) системы Dadras
и построение фазовых портретов всеми пятью методами интегрирования.

Запуск:
    python scripts/01_reference_phase.py
"""

import os
import sys

# корень проекта
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from common import METHODS, METHOD_LABELS, OUTPUT_DIR, PARAMS_SINGLE_ATTRACTOR
from analysis.plotting import plot_phase_portrait

# Параметры эталонного расчёта
A = PARAMS_SINGLE_ATTRACTOR.copy()
X0 = np.array([0.1, 0.1, 0.1])
T_TOTAL = 300.0     # полное время
DISCARD = 100.0     # выброс переходного процесса
H = 1e-3            # шаг интегрирования (эталон, 64 бита)

os.makedirs(OUTPUT_DIR, exist_ok=True)

if __name__ == "__main__":
    for name, step in METHODS.items():
        print(f"Построение фазового портрета: {METHOD_LABELS[name]} ...")
        out = os.path.join(OUTPUT_DIR, f"phase_{name}.png")
        plot_phase_portrait(
            X0,
            A,
            step,
            t_total=T_TOTAL,
            h=H,
            discard_time=DISCARD,
            title=f"Dadras: {METHOD_LABELS[name]}, эталон 64 бит, h={H:g}",
            save_path=out,
            show=False,
        )
        print(f"  сохранено: {out}")
    print("Готово.")