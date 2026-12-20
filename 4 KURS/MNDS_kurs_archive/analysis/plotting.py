"""
Вспомогательные функции для интегрирования траекторий системы Dadras
и построения графиков (фазовые портреты, бифуркационные диаграммы).
"""

import numpy as np
import matplotlib.pyplot as plt


def integrate(X0, a, step, t_total, h, discard_time=0.0):
    """
    Интегрирование траектории выбранным методом.

    Параметры
    ---------
    X0 : (3,) array_like
        начальное состояние.
    a : (6,) array_like
        параметры [s, A, B, C, D, E].
    step : callable
        функция одного шага step(X, h, a) -> X_next.
    t_total : float
        полное время интегрирования.
    h : float
        шаг интегрирования.
    discard_time : float
        начальный отрезок траектории, который отбрасывается
        (для выхода на аттрактор).

    Возвращает
    ----------
    t : (N,) ndarray
    traj : (3, N) ndarray   -- строки соответствуют x, y, z.
    """
    X = np.array(X0, dtype=float)
    n_discard = int(round(discard_time / h))
    n_total = int(round(t_total / h))

    # Предварительный прогон (отброс переходного процесса)
    for _ in range(n_discard):
        X = step(X, h, a)

    n = max(n_total - n_discard, 1)
    traj = np.zeros((3, n))
    t = np.zeros(n)
    time = discard_time
    for i in range(n):
        traj[:, i] = X
        t[i] = time
        X = step(X, h, a)
        time += h
    return t, traj


# ---------------------------------------------------------------------------
# Фазовые портреты
# ---------------------------------------------------------------------------


def plot_phase_portrait(
    X0,
    a,
    step,
    t_total,
    h,
    discard_time=100.0,
    title=None,
    save_path=None,
    show=True,
):
    """
    Построение фазового портрета: проекции на плоскости (x,y), (x,z), (y,z)
    и 3D-вид.

    Параметры
    ---------
    ... аналогично integrate ...
    """
    _, traj = integrate(X0, a, step, t_total, h, discard_time)
    x, y, z = traj[0], traj[1], traj[2]

    fig = plt.figure(figsize=(12, 10))
    if title is not None:
        fig.suptitle(title, fontsize=14)

    # 3D
    ax3d = fig.add_subplot(2, 2, 1, projection="3d")
    ax3d.plot(x[::1], y[::1], z[::1], lw=0.5, color="navy")
    ax3d.set_xlabel("x")
    ax3d.set_ylabel("y")
    ax3d.set_zlabel("z")
    ax3d.set_title("3D")

    # проекции
    plots = [(x, y, "x", "y"), (x, z, "x", "z"), (y, z, "y", "z")]
    for idx, (u, v, lu, lv) in enumerate(plots, start=2):
        ax = fig.add_subplot(2, 2, idx)
        ax.plot(u[::1], v[::1], lw=0.5, color="crimson")
        ax.set_xlabel(lu)
        ax.set_ylabel(lv)

    plt.tight_layout()
    if save_path is not None:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    return fig


# ---------------------------------------------------------------------------
# Бифуркационные диаграммы
# ---------------------------------------------------------------------------


def bifurcation_diagram(
    a_fixed,
    param_index,
    param_values,
    step,
    h,
    n_transient,
    n_pts,
    n_init=None,
    thin=4,
    thr=90.0,
    xlabel=None,
    save_path=None,
    show=True,
):
    """
    Бифуркационная диаграмма по локальным максимумам переменной x.

    Логика соответствует эталонному MATLAB-коду:
      1) Первые n_transient шагов (транзиент) отбрасываются, чтобы система
         вышла на аттрактор;
      2) Далее на n_pts шагах ловятся локальные максимумы переменной x
         (момент, когда x начинает убывать после роста);
      3) Для разреженности записывается каждый `thin`-й максимум
         (в эталоне thin = 4);
      4) Если амплитуда превосходит порог `thr`, расчёт считается
         расходящимся и точки для этого параметра отбрасываются.

    Параметры
    ---------
    a_fixed : (6,) array_like
        базовый вектор параметров [s, A, B, C, D, E].
    param_index : int
        индекс варьируемого параметра (0..5). Например, 3 для C.
    param_values : (N,) array_like
        сетка значений варьируемого параметра.
    step : callable
        метод интегрирования.
    h : float
        шаг интегрирования.
    n_transient : int
        число шагов переходного процесса.
    n_pts : int
        число шагов для снятия локальных максимумов после транзиента.
    n_init : int|None
        число стартовых шагов для выхода на аттрактор до выборки
        (не используется, зарезервировано для обратной совместимости).
    thin : int
        шаг прореживания максимумов (каждый thin-й максимум, по ум. 4).
    thr : float
        порог расходимости по |x| (по ум. 90).
    xlabel : str|None
        подпись горизонтальной оси.
    save_path : str|None
        путь для сохранения изображения.
    show : bool
        показывать ли график (plt.show).

    Возвращает
    ----------
    p_grid, x_vals : массивы точек (значения параметра и локальные
                     максимумы x) для дальнейшей обработки.
    """
    p_grid = []
    x_vals = []

    X0 = np.array([0.1, 0.1, 0.1])
    for p in param_values:
        a = a_fixed.copy()
        a[param_index] = p
        X = X0.copy()

        # 1. Транзиент
        for _ in range(n_transient):
            X = step(X, h, a)

        # после транзиента проверяем на расходимость
        if abs(X[0]) > thr:
            continue

        # 2. Снятие локальных максимумов x
        x_prev = X[0]
        cnt = 0
        for _ in range(n_pts):
            X = step(X, h, a)
            if abs(X[0]) > thr:      # расходимость
                break
            if X[0] < x_prev:        # зафиксировали максимум на x_prev
                cnt += 1
                if cnt % thin == 0:  # прореживание
                    p_grid.append(p)
                    x_vals.append(x_prev)
            x_prev = X[0]

    p_grid = np.array(p_grid)
    x_vals = np.array(x_vals)

    # 3. Построение точками
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.plot(p_grid, x_vals, ".", markersize=1.0, color="#402060")
    ax.set_ylabel("x_max")
    ax.set_xlabel(xlabel if xlabel else f"a[{param_index}]")
    ax.set_title("Бифуркационная диаграмма (локальные максимумы x)")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if save_path is not None:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    return p_grid, x_vals