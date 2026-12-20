"""
Квантование чисел к фиксированной точке (fixed-point arithmetic).

Формат Qm.n: m бит на целую часть (со знаком), n бит на дробную часть,
всего m + n бит. Значение x представляется как

    x_q = round(x * 2^n) / 2^n

с ограничением диапазона целой части [-2^(m-1), 2^(m-1)-1].

Для моделирования влияния разрядности вычислений квантуется вектор
состояния после каждого шага интегрирования выбранного численного метода.
"""

import numpy as np


class FixedPointQuantizer:
    """
    Квантователь фиксированной точки с форматом Q(m, n) со знаком.

    Параметры
    ---------
    int_bits : int
        число бит на целую часть **включая знаковый бит** (>= 1).
    frac_bits : int
        число бит на дробную часть (>= 0).
    total_bits : int, optional
        если задан, то int_bits = total_bits - frac_bits.
        Удобно задавать полную разрядность, распределяя биты между
        целой и дробной частями.
    saturate : bool
        при True значения, выходящие за диапазон целой части,
        насыщаются; иначе (False) происходят переполнения (wrap-around).
    """

    def __init__(self, int_bits=15, frac_bits=16, total_bits=None, saturate=True):
        if total_bits is not None:
            int_bits = total_bits - frac_bits
        if int_bits < 1:
            raise ValueError("int_bits должно быть >= 1 (нужен знаковый бит)")
        self.int_bits = int(int_bits)
        self.frac_bits = int(frac_bits)
        self.total_bits = self.int_bits + self.frac_bits
        self.saturate = bool(saturate)

        self.scale = 2.0 ** self.frac_bits
        self.max_val = 2.0 ** (self.int_bits - 1) - 1.0
        self.min_val = -(2.0 ** (self.int_bits - 1))

    def __repr__(self):
        return (f"FixedPointQuantizer(Q{self.int_bits}.{self.frac_bits}, "
                f"total={self.total_bits} бит, saturate={self.saturate})")

    def quantize(self, values):
        """
        Квантование массива значений к сетке фиксированной точки.

        Параметры
        ---------
        values : array_like

        Возвращает
        ----------
        ndarray -- квантованные значения.
        """
        v = np.asarray(values, dtype=np.float64)
        # масштабирование и округление к ближайшему целому
        scaled = np.round(v * self.scale)

        if self.saturate:
            scaled = np.clip(scaled, self.min_val * self.scale,
                             self.max_val * self.scale)
        else:
            # переполнение по модулю (wrap): не ограничено
            pass

        return scaled / self.scale

    def __call__(self, values):
        return self.quantize(values)


def compute_integer_bits(max_abs_values):
    """
    Расчёт числа бит на целую часть (включая знаковый бит), необходимых
    для покрытия максимальных по модулю значений системы.

    Для каждой переменной требуется int_bits таких, что
    2^(int_bits-1) - 1 >= max_abs. Берётся максимальное требование по всем
    переменным (единый формат для x, y, z).

    Параметры
    ---------
    max_abs_values : array_like
        максимальные по модулю значения переменных системы (например,
        [max|x|, max|y|, max|z|]).

    Возвращает
    ----------
    int_bits : int
        минимальное число бит на целую часть (вместе со знаком).
    """
    mx = float(np.max(np.abs(max_abs_values)))
    int_bits = 1  # минимум -- знаковый бит
    while (2.0 ** (int_bits - 1) - 1.0) < mx:
        int_bits += 1
    return int_bits


def make_quantizer_for_bits(total_bits, max_abs_values, saturate=True):
    """
    Создаёт квантователь фиксированной точки для заданной полной разрядности,
    автоматически выделяя биты на целую часть по максимальным значениям системы.

    Параметры
    ---------
    total_bits : int
        полная разрядность (8, 12, 16, 24, 32 ...).
    max_abs_values : array_like
        максимальные по модулю значения переменных системы.
    saturate : bool
        насыщение при переполнении.

    Возвращает
    ----------
    FixedPointQuantizer
    """
    int_bits = compute_integer_bits(max_abs_values)
    frac_bits = total_bits - int_bits
    if frac_bits <= 0:
        raise ValueError(
            f"Полная разрядность {total_bits} бит недостаточна: на целую часть "
            f"(со знаком) нужно {int_bits} бит, на дробную ничего не остаётся."
        )
    return FixedPointQuantizer(int_bits=int_bits, frac_bits=frac_bits,
                               saturate=saturate)


def make_fixed_point_integrator(step, quantizer):
    """
    Обёртка численного метода: квантует состояние после каждого шага.

    Возвращает функцию fixed_step(X, h, a) -> X_next, где состояние
    после шага приводится к фиксированной точке заданного формата.

    Параметры
    ---------
    step : callable
        исходный метод step(X, h, a).
    quantizer : FixedPointQuantizer
        квантователь, применяемый к состоянию.
    """

    def fixed_step(X, h, a):
        X_arr = np.asarray(X, dtype=np.float64)
        X_next = step(X_arr, h, a)
        return quantizer(X_next)

    fixed_step.quantizer = quantizer
    fixed_step.base_method = step
    return fixed_step