"""
Эталонные бифуркационные диаграммы системы Dadras (64-бит float64)
при варьировании параметра C (param_index=3) для всех пяти методов.

Диапазон параметра C и прочие настройки задаются аргументами командной строки.

Примеры запуска:
    python scripts/02_reference_bifurcation.py
    python scripts/02_reference_bifurcation.py --cmin 4.0 --cmax 6.0 --suffix 4_6
    python scripts/02_reference_bifurcation.py --cmin 4.0 --cmax 6.0 --npoints 800 --thin 2
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from common import METHODS, OUTPUT_DIR, PARAMS_SINGLE_ATTRACTOR, METHOD_LABELS
from analysis.plotting import bifurcation_diagram


def parse_args():
    p = argparse.ArgumentParser(
        description="Бифуркационные диаграммы системы Dadras (все методы)"
    )
    p.add_argument("--cmin", type=float, default=3.0,
                   help="нижняя граница параметра C (по ум. 3.0)")
    p.add_argument("--cmax", type=float, default=5.5,
                   help="верхняя граница параметра C (по ум. 5.5)")
    p.add_argument("--npoints", type=int, default=500,
                   help="число значений параметра C (по ум. 500)")
    p.add_argument("--h", type=float, default=1e-3,
                   help="шаг интегрирования (по ум. 1e-3)")
    p.add_argument("--n_transient", type=int, default=5000,
                   help="шагов транзиента (по ум. 5000)")
    p.add_argument("--n_pts", type=int, default=4000,
                   help="шагов для снятия локальных максимумов (по ум. 4000)")
    p.add_argument("--thin", type=int, default=20,
                   help="прореживание максимумов (по ум. 20)")
    p.add_argument("--suffix", type=str, default="",
                   help="суффикс к именам выходных файлов (например: 4_6)")
    p.add_argument("--method", type=str, default="all",
                   help="конкретный метод (или 'all' для всех)")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()

    # Осмысленный диапазон C и сетка
    C_MIN, C_MAX, N_POINTS = args.cmin, args.cmax, args.npoints
    C_grid = np.linspace(C_MIN, C_MAX, N_POINTS)

    # Выбираем методы для обработки
    if args.method == "all":
        used_methods = METHODS
    elif args.method in METHODS:
        used_methods = {args.method: METHODS[args.method]}
    else:
        raise SystemExit(f"Неизвестный метод: {args.method}. Доступны: "
                         f"{', '.join(METHODS.keys())}")

    for name, step in used_methods.items():
        print(f"Бифуркационная диаграмма: {METHOD_LABELS[name]} "
              f"[C={C_MIN}..{C_MAX}, {N_POINTS} точек] ...")
        if args.suffix:
            fname = f"bifurcation_{name}_{args.suffix}.png"
        else:
            fname = f"bifurcation_{name}.png"
        out = os.path.join(OUTPUT_DIR, fname)
        bifurcation_diagram(
            PARAMS_SINGLE_ATTRACTOR,
            param_index=3,
            param_values=C_grid,
            step=step,
            h=args.h,
            n_transient=args.n_transient,
            n_pts=args.n_pts,
            thin=args.thin,
            xlabel="C",
            save_path=out,
            show=False,
        )
        print(f"  сохранено: {out}")
    print("Готово.")