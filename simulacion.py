"""Simulación biomecánica de la sesión de RCP."""
from analizadores import AnalizadorAlineacion, AnalizadorBrazos, AnalizadorEspalda, AnalizadorRitmo


def crear_simulacion():
    return Simulacion([
        AnalizadorRitmo(),
        AnalizadorBrazos(),
        AnalizadorAlineacion(),
        AnalizadorEspalda()
    ])


class Simulacion:
    def __init__(self, analizadores):
        self._analizadores = list(analizadores)
        self._muestras = {a.nombre: [] for a in self._analizadores}
        self._inicio = None
        self._fin = None
        self.validas = 0
        self.invalidas = 0
        self.ultima_valida = None

        self.historial_compresiones = []
        self.historial_ritmo = []
        self._ultimo_muestreo_grafica = -1.0

    @property
    def ritmo(self):
        return next(a for a in self._analizadores if isinstance(a, AnalizadorRitmo))

    @property
    def duracion(self):
        return 0.0 if self._inicio is None else max(0.0, self._fin - self._inicio)

    @property
    def duracion_activa(self):
        r = self.ritmo
        if r.primer_t is not None and r.ultimo_t is not None:
            return max(0.0, r.ultimo_t - r.primer_t)
        return 0.0

    def procesar(self, puntos, t):
        if self._inicio is None:
            self._inicio = t
        self._fin = t

        antes = self.ritmo.total
        resultados = [a.evaluar(puntos, t) for a in self._analizadores]

        for r in resultados:
            if r.ok is not None:
                self._muestras[r.nombre].append(r.ok)

        # Muestreo periódico de ritmo para la gráfica
        t_rel = t - self._inicio
        if t_rel - self._ultimo_muestreo_grafica >= 0.25:
            cpm_actual = self.ritmo.cpm()
            if cpm_actual is not None:
                self.historial_ritmo.append((round(t_rel, 2), round(cpm_actual, 1)))
                self._ultimo_muestreo_grafica = t_rel

        if self.ritmo.total > antes:
            self._clasificar_compresion(resultados, t)

        return resultados

    def _clasificar_compresion(self, resultados, t):
        t_rel = round(t - self._inicio, 2)
        postura_ok = all(r.ok is True for a, r in zip(self._analizadores, resultados) if a.valida_compresion)

        self.ultima_valida = postura_ok
        if postura_ok:
            self.validas += 1
        else:
            self.invalidas += 1

        cpm_momento = self.ritmo.cpm()
        amp_momento = self.ritmo.amplitudes[-1] if self.ritmo.amplitudes else None

        self.historial_compresiones.append({
            "numero": self.ritmo.total,
            "t_rel": t_rel,
            "cpm": round(cpm_momento, 1) if cpm_momento else None,
            "amplitud": round(amp_momento, 3) if amp_momento else None,
            "valida": postura_ok
        })

    def porcentaje_ok(self, nombre):
        m = self._muestras.get(nombre, [])
        return None if not m else 100.0 * sum(m) / len(m)

    def estadisticas_ritmo(self):
        cpms = [c["cpm"] for c in self.historial_compresiones if c["cpm"] is not None]
        if not cpms:
            prom = self.ritmo.cpm_promedio()
            return prom, prom, prom, (100.0 if prom and 100 <= prom <= 120 else 0.0 if prom else None)

        prom = self.ritmo.cpm_promedio() or (sum(cpms) / len(cpms))
        c_min = min(cpms)
        c_max = max(cpms)
        en_rango = sum(1 for c in cpms if 100 <= c <= 120)
        pct_ideal = (en_rango / len(cpms)) * 100.0
        return prom, c_min, c_max, pct_ideal

    def puntuacion_global(self):
        total = self.ritmo.total
        if total == 0:
            return 0

        # Ritmo (40%)
        prom, _, _, pct_ideal = self.estadisticas_ritmo()
        if prom is None:
            score_ritmo = 0.0
        else:
            diff = abs(prom - 110)
            base_ritmo = max(0.0, 100.0 - (diff * 2.5))
            score_ritmo = (base_ritmo * 0.4) + ((pct_ideal or base_ritmo) * 0.6)

        # Brazos extendidos (25%)
        pct_b = self.porcentaje_ok("Brazos")
        score_brazos = pct_b if pct_b is not None else 60.0

        # Alineación 90° (25%)
        pct_a = self.porcentaje_ok("Alineacion")
        score_ali = pct_a if pct_a is not None else 60.0

        # Espalda y pivote de cadera (10%)
        pct_e = self.porcentaje_ok("Espalda")
        score_esp = pct_e if pct_e is not None else 80.0

        puntuacion = (score_ritmo * 0.40) + (score_brazos * 0.25) + (score_ali * 0.25) + (score_esp * 0.10)
        return max(0, min(100, round(puntuacion)))

    def diagnostico(self):
        consejos = []
        total = self.ritmo.total
        if total == 0:
            return ["No se detectaron compresiones de RCP en esta sesión."]

        prom, _, _, pct_ideal = self.estadisticas_ritmo()
        pct_brazos = self.porcentaje_ok("Brazos")
        pct_ali = self.porcentaje_ok("Alineacion")
        pct_esp = self.porcentaje_ok("Espalda")

        if prom is not None:
            if prom < 100:
                consejos.append(f"Cadencia baja ({prom:.0f} CPM). Aumenta la velocidad para alcanzar 100-120 CPM.")
            elif prom > 120:
                consejos.append(f"Cadencia rápida ({prom:.0f} CPM). Reduce ligeramente para permitir la reexpansión del tórax.")
            else:
                consejos.append(f"¡Excelente cadencia ({prom:.0f} CPM)! Mantuviste el ritmo óptimo de RCP.")

        if pct_brazos is not None and pct_brazos < 75:
            consejos.append("Codos flexionados con frecuencia. Bloquea los codos a 180° para transmitir el peso del cuerpo.")

        if pct_ali is not None and pct_ali < 75:
            consejos.append("Hombros desviados de la vertical. Colócalos exactamente sobre el esternón del paciente (90°).")

        if pct_esp is not None and pct_esp < 70:
            consejos.append("Inclinación de espalda incorrecta. Pivota desde las caderas manteniendo la espalda recta.")

        tasa_valida = (self.validas / total) * 100 if total > 0 else 0
        if tasa_valida >= 80:
            consejos.append("Calidad global sobresaliente: alta efectividad en las compresiones realizadas.")

        return consejos
