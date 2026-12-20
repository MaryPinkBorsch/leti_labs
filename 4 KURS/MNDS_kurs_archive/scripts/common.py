"""
Общие настройки для сценариев: добавление корня проекта в sys.path,
именования методов интегрирования.
"""

import os
import sys

# Проверка: корень проекта -- текущая папка, содержащая папки system/, integrators/
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Импорты становятся доступными после добавления корня
from integrators import (  # noqa: E402
    euler,
    euler_cromer,
    midpoint,
    composition_diagonal,
    runge_kutta4,
)
from system.dadras import (  # noqa: E402
    PARAMS_SINGLE_ATTRACTOR,
    PARAMS_MULTISTABLE,
)

OUTPUT_DIR = os.path.join(ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Словарь методов: имя -> функция шага
METHODS = {
    "euler": euler,
    "euler_cromer": euler_cromer,
    "midpoint": midpoint,
    "composition_diagonal": composition_diagonal,
    "runge_kutta4": runge_kutta4,
}

# Человекочитаемые названия для подписей
METHOD_LABELS = {
    "euler": "Метод Эйлера",
    "euler_cromer": "Метод Эйлера-Кромера",
    "midpoint": "Явный метод средней точки",
    "composition_diagonal": "Композиционный диагональный (КД)",
    "runge_kutta4": "Метод Рунге-Кутты 4-го порядка",
}