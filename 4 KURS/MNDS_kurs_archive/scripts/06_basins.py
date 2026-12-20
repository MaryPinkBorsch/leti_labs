"""
Бассейны притяжения системы Dadras (C = 4.7) — ВЕКТОРИЗОВАННАЯ версия.

Все точки сетки интегрируются одновременно массивом (N, 3). Поддерживаются
все 5 методов (векторизованные реализации) + эталон 64 бит + фикс. точка.

Шаг интегрирования по умолчанию зависит от метода (H_BY_METHOD), чтобы явные
методы (Эйлер, средняя точка) не разлетались при крупном шаге. Если задать
--h явно, он используется для всех методов.

Запуск:
    python scripts/06_basins.py --method all --nx 50 --ny 50 --t_total 40 --discard 30 --bits 16 24
    python scripts/06_basins.py --method runge_kutta4 --nx 100 --ny 100 --h 5e-3 --bits 8 12 16 24 32
    python scripts/06_basins.py --method composition_diagonal --nx 80 --ny 80 --bits 16 24
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from common import OUTPUT_DIR, PARAMS_MULTISTABLE, METHOD_LABELS
from system.fixedpoint import make_quantizer_for_bits

# ---------------------------------------------------------------------------
# Настройки по умолчанию
# ---------------------------------------------------------------------------
A = PARAMS_MULTISTABLE.copy()   # C = 4.7
Z0 = 0.1
X_MIN, X_MAX = -12.0, 12.0
Y_MIN, Y_MAX = -12.0, 12.0
NX, NY = 80, 80
T_TOTAL = 60.0
DISCARD = 30.0
THR_DIV = 80.0
X_THR = 0.5
BIT_WIDTHS = [8, 12, 16, 24, 32]
MAX_ABS = np.array([30.0, 30.0, 30.0])  # запас для C=4.7; int_bits=6

# Шаги по умолчанию для каждого метода (чтобы явные методы не разлетались)
H_BY_METHOD = {
    "euler": 1e-3,
    "euler_cromer": 1e-3,
    "midpoint": 2e-3,
    "composition_diagonal": 5e-3,
    "runge_kutta4": 5e-3,
}

CLASS_RIGHT = 0
CLASS_LEFT = 1
CLASS_DIVERGE = 2
CLASS_UNDEF = 3

CLASS_NAMES = {
    CLASS_RIGHT: "аттрактор x>0 (правый)",
    CLASS_LEFT: "аттрактор x<0 (левый)",
    CLASS_DIVERGE: "расходимость",
    CLASS_UNDEF: "не определено",
}


def parse_args():
    p = argparse.ArgumentParser(
        description="Бассейны притяжения Dadras (C=4.7), векторизовано"
    )
    p.add_argument("--method", type=str, default="runge_kutta4",
                   help="метод или 'all' (по ум. runge_kutta4)")
    p.add_argument("--bits", type=int, nargs="*", default=BIT_WIDTHS,
                   help="разрядности фикс. точки; пусто -- только эталон")
    p.add_argument("--nx", type=int, default=NX)
    p.add_argument("--ny", type=int, default=NY)
    p.add_argument("--t_total", type=float, default=T_TOTAL)
    p.add_argument("--discard", type=float, default=DISCARD)
    p.add_argument("--h", type=float, default=None,
                   help="шаг; если не задан — берётся H_BY_METHOD[method]")
    p.add_argument("--z0", type=float, default=Z0)
    p.add_argument("--xmin", type=float, default=X_MIN)
    p.add_argument("--xmax", type=float, default=X_MAX)
    p.add_argument("--ymin", type=float, default=Y_MIN)
    p.add_argument("--ymax", type=float, default=Y_MAX)
    p.add_argument("--no_reference", action="store_true")
    return p.parse_args()


# ---------------------------------------------------------------------------
# Векторизованные правые части и методы (X: (N, 3))
# ---------------------------------------------------------------------------

def rhs_vec(X, a):
    x = X[:, 0]
    y = X[:, 1]
    z = X[:, 2]
    A_ = a[1]
    B_ = a[2]
    C_ = a[3]
    D_ = a[4]
    E_ = a[5]
    dx = y - A_ * x + B_ * y * z
    dy = C_ * y - x * z + z
    dz = D_ * x * y - E_ * z
    return np.stack([dx, dy, dz], axis=1)


def euler_vec(X, h, a):
    return X + h * rhs_vec(X, a)


def euler_cromer_vec(X, h, a):
    x = X[:, 0]
    y = X[:, 1]
    z = X[:, 2]
    A_ = a[1]
    B_ = a[2]
    C_ = a[3]
    D_ = a[4]
    E_ = a[5]
    x_next = x + h * (y - A_ * x + B_ * y * z)
    y_next = y + h * (C_ * y - x_next * z + z)
    z_next = z + h * (D_ * x_next * y_next - E_ * z)
    return np.stack([x_next, y_next, z_next], axis=1)


def midpoint_vec(X, h, a):
    k1 = rhs_vec(X, a)
    k2 = rhs_vec(X + 0.5 * h * k1, a)
    return X + h * k2


def composition_diagonal_vec(X, h, a):
    x = X[:, 0]
    y = X[:, 1]
    z = X[:, 2]
    s = a[0]
    A_ = a[1]
    B_ = a[2]
    C_ = a[3]
    D_ = a[4]
    E_ = a[5]
    h1 = h * s
    h2 = h * (1.0 - s)

    xs = x + h1 * (y - A_ * x + B_ * y * z)
    ys = y + h1 * (C_ * y - xs * z + z)
    zs = z + h1 * (D_ * xs * ys - E_ * z)

    z_next = (zs + h2 * D_ * xs * ys) / (1.0 + h2 * E_)
    y_next = (ys - h2 * xs * z_next + h2 * z_next) / (1.0 - h2 * C_)
    x_next = (xs + h2 * y_next + h2 * B_ * y_next * z_next) / (1.0 + h2 * A_)
    return np.stack([x_next, y_next, z_next], axis=1)


def runge_kutta4_vec(X, h, a):
    k1 = rhs_vec(X, a)
    k2 = rhs_vec(X + 0.5 * h * k1, a)
    k3 = rhs_vec(X + 0.5 * h * k2, a)
    k4 = rhs_vec(X + h * k3, a)
    return X + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


VEC_METHODS = {
    "euler": euler_vec,
    "euler_cromer": euler_cromer_vec,
    "midpoint": midpoint_vec,
    "composition_diagonal": composition_diagonal_vec,
    "runge_kutta4": runge_kutta4_vec,
}


def make_quantized_vec_step(step_vec, quantizer):
    def f(X, h, a):
        return quantizer(step_vec(X, h, a))
    return f


# ---------------------------------------------------------------------------
# Интегрирование ансамбля
# ---------------------------------------------------------------------------

def integrate_ensemble(X0_flat, step_vec, a, t_total, discard, h):
    X = X0_flat.copy()
    n_discard = int(round(discard / h))
    n_total = int(round(t_total / h))

    alive = np.ones(X.shape[0], dtype=bool)
    diverged = np.zeros(X.shape[0], dtype=bool)

    for _ in range(n_discard):
        if not alive.any():
            break
        X[alive] = step_vec(X[alive], h, a)
        bad = np.any(np.abs(X) > THR_DIV, axis=1)
        diverged |= bad
        alive &= ~bad

    for _ in range(n_total):
        if not alive.any():
            break
        X[alive] = step_vec(X[alive], h, a)
        bad = np.any(np.abs(X) > THR_DIV, axis=1)
        diverged |= bad
        alive &= ~bad

    return X, diverged


def classify(X_final, diverged):
    cls = np.full(X_final.shape[0], CLASS_UNDEF, dtype=int)
    cls[diverged] = CLASS_DIVERGE
    ok = ~diverged
    x = X_final[:, 0]
    cls[ok & (x > X_THR)] = CLASS_RIGHT
    cls[ok & (x < -X_THR)] = CLASS_LEFT
    return cls


def compute_basin_vec(step_vec, a, z0, x_grid, y_grid,
                      t_total, discard, h):
    nx = len(x_grid)
    ny = len(y_grid)
    XX, YY = np.meshgrid(x_grid, y_grid)
    X0 = np.stack([XX.ravel(), YY.ravel(),
                   np.full(XX.size, z0)], axis=1)
    Xf, div = integrate_ensemble(X0, step_vec, a, t_total, discard, h)
    return classify(Xf, div).reshape(ny, nx)


def plot_basin(grid, x_grid, y_grid, title, save_path):
    cmap = ListedColormap(["#ff007f", "#00ff00", "#7f7f7f", "#ffffff"])
    fig, ax = plt.subplots(figsize=(8, 7))
    extent = [x_grid[0], x_grid[-1], y_grid[0], y_grid[-1]]
    ax.imshow(grid, origin="lower", extent=extent,
              cmap=cmap, vmin=0, vmax=3, aspect="auto",
              interpolation="nearest")
    ax.set_xlabel("x0")
    ax.set_ylabel("y0")
    ax.set_title(title)
    ax.grid(True, alpha=0.25)
    handles = [Patch(color="#ff007f", label=CLASS_NAMES[CLASS_RIGHT]),
               Patch(color="#00ff00", label=CLASS_NAMES[CLASS_LEFT]),
               Patch(color="#7f7f7f", label=CLASS_NAMES[CLASS_DIVERGE]),
               Patch(color="#ffffff", label=CLASS_NAMES[CLASS_UNDEF])]
    ax.legend(handles=handles, loc="upper right", fontsize=9, framealpha=0.9)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  сохранено: {save_path}")


def print_stats(grid, label):
    total = grid.size
    print(f"\n  Статистика [{label}]:")
    for c in (CLASS_RIGHT, CLASS_LEFT, CLASS_DIVERGE, CLASS_UNDEF):
        print(f"    {CLASS_NAMES[c]:35s}: "
              f"{100.0 * np.sum(grid == c) / total:6.2f} %")


if __name__ == "__main__":
    args = parse_args()

    if args.method == "all":
        used_methods = list(VEC_METHODS.keys())
    elif args.method in VEC_METHODS:
        used_methods = [args.method]
    else:
        raise SystemExit(f"Неизвестный метод: {args.method}. Доступны: "
                         f"{', '.join(VEC_METHODS.keys())}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    x_grid = np.linspace(args.xmin, args.xmax, args.nx)
    y_grid = np.linspace(args.ymin, args.ymax, args.ny)

    for name in used_methods:
        step_vec = VEC_METHODS[name]
        label = METHOD_LABELS.get(name, name)
        h_used = args.h if args.h is not None else H_BY_METHOD[name]

        if not args.no_reference:
            print(f"\n=== {label}: эталон 64 бит, h={h_used:g} ===")
            t0 = time.time()
            grid_ref = compute_basin_vec(step_vec, A, args.z0,
                                         x_grid, y_grid,
                                         args.t_total, args.discard, h_used)
            print(f"  время: {time.time() - t0:.1f} с")
            out = os.path.join(OUTPUT_DIR, f"basins_{name}_64bit.png")
            plot_basin(grid_ref, x_grid, y_grid,
                       f"Бассейны (C=4.7, {label}, 64 бит, h={h_used:g}, z0={args.z0:g})",
                       out)
            print_stats(grid_ref, f"{name} 64 бит")

        for total_bits in args.bits:
            print(f"\n=== {label}: фикс. точка {total_bits} бит, h={h_used:g} ===")
            t0 = time.time()
            q = make_quantizer_for_bits(total_bits, MAX_ABS)
            step_q = make_quantized_vec_step(step_vec, q)
            grid_fp = compute_basin_vec(step_q, A, args.z0,
                                        x_grid, y_grid,
                                        args.t_total, args.discard, h_used)
            print(f"  время: {time.time() - t0:.1f} с")
            out = os.path.join(OUTPUT_DIR,
                               f"basins_{name}_{total_bits:02d}bit.png")
            plot_basin(grid_fp, x_grid, y_grid,
                       f"Бассейны (C=4.7, {label}, {total_bits} бит Q{q.int_bits}.{q.frac_bits}, "
                       f"h={h_used:g}, z0={args.z0:g})",
                       out)
            print_stats(grid_fp, f"{name} {total_bits} бит")

    print("\nГотово.")