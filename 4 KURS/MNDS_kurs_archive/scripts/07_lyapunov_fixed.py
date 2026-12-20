"""
Оценка старшего показателя Ляпунова системы Dadras при различных
разрядностях фиксированной точки.

Для эталона (64 бит, float64) и для фиксированной точки (8, 12, 16, 24, 32)
вычисляется полный спектр показателей Ляпунова методом Бенеттина с
ортогонализацией Грама-Шмидта. Интегрирование расширенной системы
(X, M) выполняется классическим RK4; после каждого шага состояние X
(и матрица M) квантуется к сетке фиксированной точки.

Вывод:
  * таблица lambda_1 (и полный спектр) для 64 бит и каждой разрядности;
  * график lambda_1 vs разрядность -> output/lyapunov_vs_bits.png;
  * текстовый отчёт -> output/lyapunov_report.txt.

Запуск:
    python scripts/07_lyapunov_fixed.py
    python scripts/07_lyapunov_fixed.py --bits 8 12 16 24 32
    python scripts/07_lyapunov_fixed.py --t_total 1500 --h 1e-3
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import matplotlib.pyplot as plt

from common import OUTPUT_DIR
from system.dadras import (
    dadras_rhs,
    dadras_jacobian,
    PARAMS_SINGLE_ATTRACTOR,
    PARAMS_MULTISTABLE,
)
from system.fixedpoint import make_quantizer_for_bits

# ---------------------------------------------------------------------------
# Настройки по умолчанию
# ---------------------------------------------------------------------------
X0 = np.array([0.1, 0.1, 0.1])
T_TOTAL = 1500.0
H = 1e-3
ORTHO_EVERY = 1
BIT_WIDTHS = [8, 12, 16, 24, 32]
MAX_ABS = np.array([30.0, 30.0, 30.0])  # запас; int_bits=6 (Q6.x)


def parse_args():
    p = argparse.ArgumentParser(
        description="Старший показатель Ляпунова Dadras: эталон и фикс. точка"
    )
    p.add_argument("--bits", type=int, nargs="*", default=BIT_WIDTHS,
                   help="разрядности фикс. точки (по ум. 8 12 16 24 32)")
    p.add_argument("--t_total", type=float, default=T_TOTAL)
    p.add_argument("--h", type=float, default=H)
    p.add_argument("--ortho_every", type=int, default=ORTHO_EVERY)
    p.add_argument("--params", type=str, default="single",
                   choices=["single", "multi"],
                   help="набор параметров: single (C=3.0) или multi (C=4.7)")
    return p.parse_args()


# ---------------------------------------------------------------------------
# Расширенная система: dX/dt = f(X), dM/dt = J(X) M
# ---------------------------------------------------------------------------

def extended_rhs(Z, a):
    X = Z[:3]
    M = Z[3:].reshape(3, 3)
    dX = dadras_rhs(X, a)
    J = dadras_jacobian(X, a)
    dM = J @ M
    return np.concatenate([dX, dM.ravel()])


def rk4_step(Z, a, h):
    k1 = extended_rhs(Z, a)
    k2 = extended_rhs(Z + 0.5 * h * k1, a)
    k3 = extended_rhs(Z + 0.5 * h * k2, a)
    k4 = extended_rhs(Z + h * k3, a)
    return Z + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def lyapunov_exponents_fixed(X0, a, t_total, h,
                             quantizer=None, ortho_every=1):
    """
    Полный спектр показателей Ляпунова методом Бенеттина.
    Если quantizer задан — состояние X и матрица M квантуются после
    каждого шага RK4.
    """
    n = 3
    X = np.array(X0, dtype=float)
    M = np.eye(n)
    Z = np.concatenate([X, M.ravel()])

    log_sum = np.zeros(n)
    n_steps = int(round(t_total / h))

    for k in range(n_steps):
        Z = rk4_step(Z, a, h)

        if quantizer is not None:
            Z = quantizer(Z)

        if (k % ortho_every) == 0:
            X = Z[:3]
            M = Z[3:].reshape(n, n)
            for j in range(n):
                v = M[:, j]
                for i in range(j):
                    v = v - np.dot(M[:, i], v) * M[:, i]
                norm = np.linalg.norm(v)
                log_sum[j] += np.log(norm + 1e-300)
                if norm > 0:
                    v /= norm
                M[:, j] = v
            Z[3:] = M.ravel()

    t = n_steps * h
    return log_sum / t


def report(label, lambdas):
    print(f"\n=== {label} ===")
    for i, lam in enumerate(lambdas, start=1):
        print(f"  lambda_{i} = {lam:.6f}")
    print(f"  lambda_1 (старший) = {lambdas[0]:.6f}")
    print(f"  сумма = {lambdas.sum():.6f}")
    return lambdas[0]


if __name__ == "__main__":
    args = parse_args()

    if args.params == "single":
        A = PARAMS_SINGLE_ATTRACTOR.copy()
        params_label = "C = 3.0 (один аттрактор)"
    else:
        A = PARAMS_MULTISTABLE.copy()
        params_label = "C = 4.7 (мультистабильный)"

    print(f"Параметры: {params_label}")
    print(f"T_TOTAL = {args.t_total}, h = {args.h}")
    print(f"Разрядности: {args.bits}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    results = []  # (bits_or_None, lambda_1, full_spectrum)

    # ---------- Эталон 64 бит ----------
    print("\n" + "=" * 70)
    print("ЭТАЛОН 64 БИТ (float64)")
    print("=" * 70)
    lam_ref = lyapunov_exponents_fixed(
        X0, A, args.t_total, args.h,
        quantizer=None, ortho_every=args.ortho_every)
    l1_ref = report("64 бит (эталон)", lam_ref)
    results.append((64, l1_ref, lam_ref))

    # ---------- Фиксированная точка ----------
    for total_bits in args.bits:
        print("\n" + "=" * 70)
        print(f"ФИКСИРОВАННАЯ ТОЧКА: {total_bits} бит")
        print("=" * 70)
        q = make_quantizer_for_bits(total_bits, MAX_ABS)
        print(f"Формат: Q{q.int_bits}.{q.frac_bits} "
              f"(шаг квантования 2^-{q.frac_bits} = "
              f"{2.0 ** -q.frac_bits:.3e})")
        lam = lyapunov_exponents_fixed(
            X0, A, args.t_total, args.h,
            quantizer=q, ortho_every=args.ortho_every)
        l1 = report(f"{total_bits} бит (Q{q.int_bits}.{q.frac_bits})", lam)
        results.append((total_bits, l1, lam))

    # # ---------- Сводная таблица ----------
    # print("\n" + "=" * 70)
    # print("СВОДНАЯ ТАБЛИЦА: lambda_1 vs разрядность")
    # print("=" * 70)
    # print(f"{'разрядность':>12s} {'lambda_1':>12s} {'lambda_2':>12s} "
    #       f"{'lambda_3':>12s} {'сумма':>12s}")
    # for bits, l1, lam in results:
    #     bstr = "64 (эталон)" if bits == 64 else f"{bits} бит"
    #     print(f"{bstr:>12s} {lam[0]:12.6f} {lam[1]:12.6f} "
    #           f"{lam[2]:12.6f} {lam.sum():12.6f}")

    #     # ---------- График lambda_1 vs bits (категориальная ось) ----------
    # # Сортируем по разрядности, но 64 бит ставим в конец как «эталон»
    # results_sorted = sorted(results, key=lambda r: (r[0] == 64, r[0]))
    # labels = ["64\n(эталон)" if r[0] == 64 else str(r[0]) for r in results_sorted]
    # l1_vals = [r[1] for r in results_sorted]
    # x = np.arange(len(labels))

    # fig, ax = plt.subplots(figsize=(8, 5))
    # ax.plot(x, l1_vals, "o-", color="#ff007f", lw=2, ms=9, zorder=3)

    # # подписи значений над точками
    # for xi, yi in zip(x, l1_vals):
    #     ax.annotate(f"{yi:.3f}", (xi, yi),
    #                 textcoords="offset points", xytext=(0, 10),
    #                 ha="center", fontsize=9)

    # # линия эталона
    # ax.axhline(l1_ref, color="0.5", ls="--", lw=1,
    #            label=f"эталон 64 бит: λ₁ = {l1_ref:.4f}")
    # ax.set_ylim(-0.05, max(l1_vals) * 1.25)
    # ax.legend(fontsize=8, loc="upper left")

    # # зоны
    # ax.axvspan(-0.5, 1.5, color="#fdd", alpha=0.35,
    #            label="вырождение (λ₁ = 0)")
    # ax.axvspan(1.5, 2.5, color="#fefa00", alpha=0.45,
    #            label="шум квантования")
    # ax.axvspan(2.5, len(labels) - 0.5, color="#00ff00", alpha=0.35,
    #            label="совпадение с эталоном")

    # ax.set_xticks(x)
    # ax.set_xticklabels(labels)
    # ax.set_xlabel("полная разрядность, бит")
    # ax.set_ylabel("старший показатель Ляпунова λ₁")
    # ax.set_title(f"Dadras ({params_label}): λ₁ vs разрядность")
    # ax.grid(True, alpha=0.3, axis="y")
    # ax.legend(fontsize=8, loc="upper right")
    # plt.tight_layout()
    # out_png = os.path.join(OUTPUT_DIR, "lyapunov_vs_bits.png")
    # plt.savefig(out_png, dpi=150, bbox_inches="tight")
    # plt.close(fig)
    # print(f"\nСохранено: {out_png}")
        # ---------- Сводная таблица ----------
    print("\n" + "=" * 70)
    print("СВОДНАЯ ТАБЛИЦА: lambda_1 vs разрядность")
    print("=" * 70)
    print(f"{'разрядность':>12s} {'lambda_1':>12s} {'lambda_2':>12s} "
          f"{'lambda_3':>12s} {'сумма':>12s}")
    for bits, l1, lam in results:
        bstr = "64 (эталон)" if bits == 64 else f"{bits} бит"
        print(f"{bstr:>12s} {lam[0]:12.6f} {lam[1]:12.6f} "
              f"{lam[2]:12.6f} {lam.sum():12.6f}")

    # ---------- График lambda_1 vs bits (категориальная ось) ----------
    results_sorted = sorted(results, key=lambda r: (r[0] == 64, r[0]))
    labels = ["64\n(эталон)" if r[0] == 64 else str(r[0]) for r in results_sorted]
    l1_vals = [r[1] for r in results_sorted]
    x = np.arange(len(labels))

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(x, l1_vals, "o-", color="#ff007f", lw=2, ms=9, zorder=3)

    # подписи значений: для верхних точек — снизу, чтобы не лезли в легенду/край
    ymax = max(l1_vals) if l1_vals else 1.0
    for xi, yi in zip(x, l1_vals):
        dy = -18 if yi > 0.9 * ymax else 10
        ax.annotate(f"{yi:.3f}", (xi, yi),
                    textcoords="offset points", xytext=(0, dy),
                    ha="center", fontsize=9)

    # линия эталона
    ax.axhline(l1_ref, color="0.5", ls="--", lw=1,
               label=f"эталон 64 бит: λ₁ = {l1_ref:.4f}")

    # зоны
    ax.axvspan(-0.5, 1.5, color="#fdd", alpha=0.35,
               label="вырождение (λ₁ = 0)")
    ax.axvspan(1.5, 2.5, color="#fefa00", alpha=0.45,
               label="шум квантования")
    ax.axvspan(2.5, len(labels) - 0.5, color="#00ff00", alpha=0.35,
               label="совпадение с эталоном")

    # --- правка: запас сверху и легенда в свободном месте ---
    ax.set_ylim(-0.05, ymax * 1.25)
    ax.legend(fontsize=8, loc="upper left", framealpha=0.9)
    # ---------------------------------------------------------

    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlabel("полная разрядность, бит")
    ax.set_ylabel("старший показатель Ляпунова λ₁")
    ax.set_title(f"Dadras ({params_label}): λ₁ vs разрядность")
    ax.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()
    out_png = os.path.join(OUTPUT_DIR, "lyapunov_vs_bits.png")
    plt.savefig(out_png, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"\nСохранено: {out_png}")

    # ---------- Текстовый отчёт ----------
    out_txt = os.path.join(OUTPUT_DIR, "lyapunov_report.txt")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write(f"Dadras, {params_label}\n")
        f.write(f"T_TOTAL={args.t_total}, h={args.h}\n\n")
        f.write(f"{'разрядность':>12s} {'lambda_1':>12s} "
                f"{'lambda_2':>12s} {'lambda_3':>12s} {'сумма':>12s}\n")
        for bits, l1, lam in results:
            bstr = "64 (эталон)" if bits == 64 else f"{bits} бит"
            f.write(f"{bstr:>12s} {lam[0]:12.6f} {lam[1]:12.6f} "
                    f"{lam[2]:12.6f} {lam.sum():12.6f}\n")
    print(f"Сохранено: {out_txt}")

    print("\nГотово.")