"""Funciones geométricas para análisis postural en RCP."""
import math


def angulo(a, b, c):
    """Ángulo en grados en el punto b, formado por los vectores b->a y b->c."""
    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 == 0 or n2 == 0:
        return 0.0
    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def distancia(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def inclinacion_horizontal(a, b):
    """Ángulo en grados de la línea a -> b respecto al plano horizontal (suelo)."""
    dx = abs(b[0] - a[0])
    dy = abs(b[1] - a[1])
    return math.degrees(math.atan2(dy, dx)) if (dx > 0 or dy > 0) else 0.0
