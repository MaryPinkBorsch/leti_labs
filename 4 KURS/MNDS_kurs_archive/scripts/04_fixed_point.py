"""
Вычислительные эксперименты с фиксированной точкой (fixed-point arithmetic).

Для каждой полной разрядности (8, 12, 16, 24, 32 бита) автоматически
выделяется фиксированное число бит на целую часть + знак, достаточное для
покрытия максимальных значений системы (обоснование выводится отдельным
мини-скриптом). Оставшиеся биты идут на дробную часть. Состояние квантуется
после каждого шага интегрирования.

Для каждого метода, каждой разрядности и нескольких шагов интегрирования
строится фазовый портрет (проекция x-y), на который **наложен эталонный** (64-бит
float64) портрет того же метода и шага для визуального сравнения.

Запуск:
    python scripts/04_fixed_point.py
    python scripts/04_fixed_point.py --method runge_kutta4
    python scripts/04_fixed_point.py --bits 16 32
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import matplotlib.pyplot as plt

from common import METHODS, OUTPUT_DIR, PARAMS_SINGLE_ATTRACTOR, METHOD_LABELS
from system.fixedpoint import make_quantizer_for_bits, make_fixed_point_integrator
from analysis.plotting import integrate

# ---------------------------------------------------------------------------
# Настройки по умолчанию
# ---------------------------------------------------------------------------
X0 = np.array([0.1, 0.1, 0.1])
A = PARAMS_SINGLE_ATTRACTOR.copy()

# Различные шаги интегрирования, для которых строится фазовый портрет
H_STEPS = [1e-2, 1e-3, 5e-4]

# Время интегрирования и отбрасывание переходного процесса
T_TOTAL = 120.0
DISCARD = 30.0

# Полные разрядности для расчёта
BIT_WIDTHS = [8, 12, 16, 24, 32]


def parse_args():
    p = argparse.ArgumentParser(description="Эксперименты с фиксированной точкой")
    p.add_argument("--method", type=str, default="all",
                   help="конкретный метод или 'all'")
    p.add_argument("--bits", type=int, nargs="+", default=BIT_WIDTHS,
                   help="полные разрядности (по ум. 8 12 16 24 32)")
    p.add_argument("--steps", type=float, nargs="+", default=H_STEPS,
                   help="шаги интегрирования (по ум. 1e-2 1e-3 5e-4)")
    p.add_argument("--minimal", action="store_true",
                   help="быстрый прогон (меньше методов/шагов) для проверки")
    return p.parse_args()


def max_abs_values_of_system(X0, a, step, t_total, h, discard):
    """
    Возвращает максимальные по модулю значения переменных системы
    по эталонной (64-бит) траектории. Используется для обоснования выбора
    числа бит на целую часть.
    """
    t, traj = integrate(X0, a, step, t_total, h, discard)
    return np.max(np.abs(traj), axis=1)


def justification_report(max_abs):
    """
    Печатает обоснование выбора бит на целую часть по максимальным значениям.
    """
    print("\n" + "=" * 70)
    print("ОБОСНОВАНИЕ РАЗРЯДНОСТИ (по максимальным значениям системы)")
    print("=" * 70)
    names = ["x", "y", "z"]
    print(f"{'перем.':7s} {'max|.|':>10s} {'бит(целая+знак)':>16s}")
    req_bits = []
    for n, mval in zip(names, max_abs):
        # сколько бит нужно, чтобы 2^(b-1)-1 >= mval
        b = 1
        while (2.0 ** (b - 1) - 1.0) < mval:
            b += 1
        req_bits.append(b)
        print(f"{n:7s} {mval:10.3f} {b:16d}")
    int_bits = max(req_bits)
    print(f"\nМинимально необходимо бит на целую часть (со знаком): {int_bits}")
    print("Далее для каждой полной разрядности N берём:")
    print("  целая часть + знак = %d бит, дробная часть = N - %d бит" % (int_bits, int_bits))
    print("  Пример обоснования для курсовой: '2^(%d) >= max|x| = %.2f, поэтому "
          "%d бит целой части достаточно'" % (int_bits - 1, max_abs.max(), int_bits))
    print("=" * 70 + "\n")
    return int_bits


def plot_comparison(name, step, bit_widths, h_steps, int_bits, out_dir,
                    max_abs):
    """
    Для одного метода и каждой разрядности строит ОТДЕЛЬНЫЙ график (плот),
    внутри которого три подграфика — по одному на каждый шаг интегрирования.

    На каждом подграфике тонкой линией показан эталон (64 бит, тот же шаг),
    красными точками -- результат фиксированной точки.
    """
    for total_bits in bit_widths:
        q = make_quantizer_for_bits(total_bits, max_abs)
        fixed_step = make_fixed_point_integrator(step, q)

        ncols = len(h_steps)
        fig, axes = plt.subplots(1, ncols, figsize=(4.5 * ncols, 4.2),
                                 squeeze=False)
        fig.suptitle(
            f"Фазовые портреты (x-y): {METHOD_LABELS[name]}, "
            f"{total_bits} бит (Q{q.int_bits}.{q.frac_bits}). "
            f"Красные точки — фикс. точка; серый — эталон (64 бит)",
            fontsize=12)

        for j, h in enumerate(h_steps):
            ax = axes[0][j]

            # эталон (64 бит, тот же метод и шаг)
            _, ref = integrate(X0, A, step, T_TOTAL, h, DISCARD)
            # результат фиксированной точки
            _, fp = integrate(X0, A, fixed_step, T_TOTAL, h, DISCARD)

            # эталон -- тонкая серая линия
            ax.plot(ref[0], ref[1], "-", lw=0.6, color="0.75", alpha=0.8,
                    label="эталон (64 бит)")
            # результат фикс. точки
            ax.plot(fp[0], fp[1], ".", markersize=1.2, color="#d62728",
                    alpha=0.9, label=f"{total_bits} бит")
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"h={h:g}", fontsize=11)

        handles, labels = axes[0][0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=10,
                   bbox_to_anchor=(0.5, -0.02))
        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        out = os.path.join(out_dir, f"fixedpoint_{name}_{total_bits:02d}bit.png")
        plt.savefig(out, dpi=130, bbox_inches="tight")
        plt.close(fig)
        print(f"  сохранено: {out}  "
              f"({len(h_steps)} шагов)")


if __name__ == "__main__":
    args = parse_args()

    # Выбор методов
    if args.method == "all":
        used_methods = METHODS
    elif args.method in METHODS:
        used_methods = {args.method: METHODS[args.method]}
    else:
        raise SystemExit(f"Неизвестный метод: {args.method}. Доступны: "
                         f"{', '.join(METHODS.keys())}")

    if args.minimal:
        used_methods = {k: v for k, v in used_methods.items()}
        args.bits = [16, 32]
        args.steps = [1e-2]

    bit_widths = list(args.bits)
    h_steps = list(args.steps)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ---------- Мини-скрипт: обоснование разрядности ----------
    # За основу берём эталонный метод RK4 (самый точный) с малым шагом
    from integrators import runge_kutta4
    max_abs_global = max_abs_values_of_system(
        X0, A, runge_kutta4, t_total=200.0, h=5e-3, discard=100.0)
    justification_report(max_abs_global)

    # ---------- Основной прогон ----------
    for name, step in used_methods.items():
        print(f"\n=== Метод: {METHOD_LABELS[name]} ===")
        plot_comparison(name, step, bit_widths, h_steps, None, OUTPUT_DIR,
                        max_abs_global)

    print("\nГотово.")