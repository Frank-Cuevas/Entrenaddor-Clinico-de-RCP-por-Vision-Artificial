"""Analizadores clínicos de la técnica oficial de RCP (AHA / ERC)."""
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

from geometria import angulo, distancia, inclinacion_horizontal


@dataclass
class Resultado:
    nombre: str
    ok: bool | None          # None = sin datos o fuera de encuadre
    mensaje: str
    valor: float | None = None


class Analizador(ABC):
    nombre = "Analizador"
    valida_compresion = False

    @abstractmethod
    def evaluar(self, puntos: dict, t: float) -> Resultado:
        """puntos: dict con 'hombro', 'codo', 'muneca' y opcionalmente 'cadera'."""


class AnalizadorBrazos(Analizador):
    """Verifica codos extendidos a 180° (mínimo 160° para evitar fatiga muscular)."""
    nombre = "Brazos"
    valida_compresion = True

    def __init__(self, angulo_min=160.0):
        self._angulo_min = angulo_min

    def evaluar(self, puntos, t):
        a = angulo(puntos["hombro"], puntos["codo"], puntos["muneca"])
        if a >= self._angulo_min:
            return Resultado(self.nombre, True, "Brazos rectos (180 deg)", a)
        return Resultado(self.nombre, False, "Estira mas los codos", a)


class AnalizadorAlineacion(Analizador):
    """Verifica hombros directamente sobre las manos (perpendicular a 90°)."""
    nombre = "Alineacion"
    valida_compresion = True

    def __init__(self, tolerancia=0.25):
        self._tolerancia = tolerancia

    def evaluar(self, puntos, t):
        h, m = puntos["hombro"], puntos["muneca"]
        largo = distancia(h, m)
        if largo == 0:
            return Resultado(self.nombre, None, "Sin datos")
        desvio = abs(h[0] - m[0]) / largo
        if desvio <= self._tolerancia:
            return Resultado(self.nombre, True, "Hombros a 90 deg sobre manos", desvio)
        return Resultado(self.nombre, False, "Coloca hombros sobre las manos", desvio)


class AnalizadorEspalda(Analizador):
    """Verifica la postura de la espalda y el pivote desde la cadera."""
    nombre = "Espalda"
    valida_compresion = False

    def __init__(self, min_ang=30.0, max_ang=78.0):
        self._min_ang = min_ang
        self._max_ang = max_ang

    def evaluar(self, puntos, t):
        cadera = puntos.get("cadera")
        if cadera is None:
            return Resultado(self.nombre, None, "Cadera fuera de encuadre")

        hombro = puntos["hombro"]
        theta = inclinacion_horizontal(cadera, hombro)

        if theta > self._max_ang:
            return Resultado(self.nombre, False, "Inclinacion insuficiente (apoya el peso)", theta)
        elif theta < self._min_ang:
            return Resultado(self.nombre, False, "Espalda muy inclinada", theta)
        return Resultado(self.nombre, True, "Espalda recta y pivote OK", theta)


class AnalizadorRitmo(Analizador):
    """Detecta compresiones reales por desplazamiento vertical del hombro a 100-120 CPM."""
    nombre = "Ritmo"

    def __init__(self, cpm_min=100, cpm_max=120, ventana=10.0, pausa=3.0,
                 umbral=0.035, amplitud_min=0.05, dur_min=0.18, dur_max=1.2):
        self._cpm_min, self._cpm_max = cpm_min, cpm_max
        self._ventana, self._pausa = ventana, pausa
        self._umbral = umbral
        self._amplitud_min = amplitud_min
        self._dur_min = dur_min
        self._dur_max = dur_max

        self._tiempos = deque()
        self._y = None
        self._fase = "arriba"
        self._ref = None
        self._tope = None
        self._t_inicio_bajada = None
        self.total = 0
        self.amplitudes = []
        self.primer_t = None
        self.ultimo_t = None

    def evaluar(self, puntos, t):
        h, m = puntos["hombro"], puntos["muneca"]
        largo = distancia(h, m)
        if largo == 0:
            return Resultado(self.nombre, None, "Comienza las compresiones")

        # Filtro estricto: Manos deben estar dirigidas hacia abajo al suelo/esternón
        if m[1] <= h[1] + 0.45 * largo:
            self._fase = "arriba"
            self._t_inicio_bajada = None
            return Resultado(self.nombre, None, "Colocate en postura de RCP")

        y_bruta = h[1]
        self._y = y_bruta if self._y is None else 0.5 * y_bruta + 0.5 * self._y
        if self._ref is None:
            self._ref = self._tope = self._y

        self._actualizar_fase(self._y, largo, t)

        if self._tiempos and t - self._tiempos[-1] > self._pausa:
            self._tiempos.clear()
        while self._tiempos and t - self._tiempos[0] > self._ventana:
            self._tiempos.popleft()

        cpm = self.cpm()
        if cpm is None:
            return Resultado(self.nombre, None, "Comienza las compresiones")
        if cpm < self._cpm_min:
            return Resultado(self.nombre, False, "Mas rapido", cpm)
        if cpm > self._cpm_max:
            return Resultado(self.nombre, False, "Mas lento", cpm)
        return Resultado(self.nombre, True, "Ritmo correcto", cpm)

    def _actualizar_fase(self, y, largo, t):
        umbral = self._umbral * largo

        if self._fase == "arriba":
            if y < self._ref:
                self._ref = y
            else:
                self._ref = 0.96 * self._ref + 0.04 * y

            if y - self._ref > umbral:
                self._tope = self._ref
                self._fase = "abajo"
                self._ref = y
                self._t_inicio_bajada = t
        else:
            if self._t_inicio_bajada is not None and (t - self._t_inicio_bajada) > self._dur_max:
                self._fase = "arriba"
                self._ref = y
                self._t_inicio_bajada = None
                return

            self._ref = max(self._ref, y)
            if self._ref - y > umbral:
                dur_ciclo = (t - self._t_inicio_bajada) if self._t_inicio_bajada is not None else 0.0
                amplitud = (self._ref - self._tope) / largo

                if amplitud >= self._amplitud_min and (self._dur_min <= dur_ciclo <= self._dur_max):
                    self._registrar(t, amplitud)

                self._fase = "arriba"
                self._ref = y
                self._t_inicio_bajada = None

    def _registrar(self, t, amplitud):
        self.total += 1
        self.amplitudes.append(amplitud)
        self._tiempos.append(t)
        self.primer_t = t if self.primer_t is None else self.primer_t
        self.ultimo_t = t

    def cpm(self):
        if len(self._tiempos) < 4:
            return None
        dur = self._tiempos[-1] - self._tiempos[0]
        return (len(self._tiempos) - 1) / dur * 60 if dur > 0 else None

    def cpm_promedio(self):
        if self.total < 2 or self.ultimo_t == self.primer_t:
            return None
        return (self.total - 1) / (self.ultimo_t - self.primer_t) * 60


if __name__ == "__main__":
    print("Módulo de analizadores clínicos de RCP (AHA/ERC). Para ejecutar el sistema use main.py")
