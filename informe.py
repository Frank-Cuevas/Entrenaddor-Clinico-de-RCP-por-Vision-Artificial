"""Informe final de la sesión de entrenamiento de RCP."""
from datetime import datetime


class Informe:
    def __init__(self, simulacion):
        self._sim = simulacion

    def datos(self):
        s, r = self._sim, self._sim.ritmo
        total = r.total
        prom, c_min, c_max, pct_ideal = s.estadisticas_ritmo()
        dur_tot = s.duracion
        dur_act = s.duracion_activa
        validas = s.validas
        invalidas = s.invalidas
        tasa_valida = (validas / total * 100.0) if total > 0 else 0.0
        puntuacion = s.puntuacion_global() if total > 0 else 0
        diagnostico = s.diagnostico()
        amp_prom = (sum(r.amplitudes) / len(r.amplitudes)) if r.amplitudes else None

        if total == 0:
            nivel = "SIN REGISTRO"
        elif puntuacion >= 85:
            nivel = "EXCELENTE"
        elif puntuacion >= 70:
            nivel = "BUENO"
        elif puntuacion >= 50:
            nivel = "REGULAR"
        else:
            nivel = "NECESITA MEJORAR"

        return {
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "duracion_total_s": dur_tot,
            "duracion_activa_s": dur_act,
            "total_compresiones": total,
            "validas": validas,
            "invalidas": invalidas,
            "tasa_valida": tasa_valida,
            "cpm_promedio": prom,
            "cpm_min": c_min,
            "cpm_max": c_max,
            "pct_ritmo_ideal": pct_ideal,
            "pct_brazos": s.porcentaje_ok("Brazos"),
            "pct_alineacion": s.porcentaje_ok("Alineacion"),
            "pct_espalda": s.porcentaje_ok("Espalda"),
            "amplitud_media": amp_prom,
            "puntuacion": puntuacion,
            "nivel": nivel,
            "diagnostico": diagnostico,
            "historial_compresiones": s.historial_compresiones,
            "historial_ritmo": s.historial_ritmo
        }

    def texto(self):
        d = self.datos()

        def fmt_min_seg(s):
            m = int(s // 60)
            seg = int(s % 60)
            return f"{m}m {seg:02d}s ({s:.1f}s)" if m > 0 else f"{seg}s"

        if d["total_compresiones"] == 0:
            return "\n".join([
                "=" * 60,
                "            INFORME DE ENTRENAMIENTO DE RCP",
                "=" * 60,
                f" Fecha y Hora:           {d['fecha']}",
                f" Duración de sesión:     {fmt_min_seg(d['duracion_total_s'])}",
                "-" * 60,
                " ESTADO: NO SE REGISTRARON COMPRESIONES",
                "-" * 60,
                "  Compresiones detectadas: 0",
                "  Ritmo promedio:         Sin datos",
                "-" * 60,
                " GUÍA PARA TU PRÓXIMA SESIÓN:",
                "  1. Coloca la cámara de lado (perfil) para ver hombro, codo y muñeca.",
                "  2. Presiona 'S' para iniciar con la cuenta regresiva de 5 segundos.",
                "  3. Arrodíllate junto a una almohada o maniquí en el suelo.",
                "  4. Mantén los codos rectos (180°) y presiona al compás de la guía (110 CPM).",
                "=" * 60,
                " Nota: Sistema de práctica educativa. No reemplaza un curso certificado de RCP.",
                "=" * 60
            ])

        lineas = [
            "=" * 60,
            "            INFORME DE ENTRENAMIENTO DE RCP",
            "=" * 60,
            f" Fecha y Hora:           {d['fecha']}",
            f" Duración Total:         {fmt_min_seg(d['duracion_total_s'])}",
            f" Tiempo Activo de RCP:   {fmt_min_seg(d['duracion_activa_s'])}",
            "-" * 60,
            " CALIFICACIÓN GLOBAL:",
            f"  Puntuación Técnica:    {d['puntuacion']} / 100  [{d['nivel']}]",
            "-" * 60,
            " RESUMEN DE COMPRESIONES:",
            f"  Total detectadas:      {d['total_compresiones']}",
            f"  Compresiones válidas:  {d['validas']} ({d['tasa_valida']:.1f}%)",
            f"  Con fallos de postura: {d['invalidas']}",
            "-" * 60,
            " ANÁLISIS DE RITMO Y VELOCIDAD (Meta: 100 - 120 CPM):",
            f"  Ritmo Promedio:        " + (f"{d['cpm_promedio']:.1f} CPM" if d['cpm_promedio'] else "Sin datos"),
            f"  Ritmo Mínimo:          " + (f"{d['cpm_min']:.1f} CPM" if d['cpm_min'] else "Sin datos"),
            f"  Ritmo Máximo:          " + (f"{d['cpm_max']:.1f} CPM" if d['cpm_max'] else "Sin datos"),
            f"  En Rango Óptimo:       " + (f"{d['pct_ritmo_ideal']:.1f}% de las compresiones" if d['pct_ritmo_ideal'] is not None else "Sin datos"),
            "-" * 60,
            " ANÁLISIS DE TÉCNICA Y POSTURA:",
            f"  Brazos extendidos:     " + (f"{d['pct_brazos']:.1f}% del tiempo" if d['pct_brazos'] is not None else "Sin datos"),
            f"  Hombros alineados 90°: " + (f"{d['pct_alineacion']:.1f}% del tiempo" if d['pct_alineacion'] is not None else "Sin datos"),
        ]
        if d['pct_espalda'] is not None:
            lineas.append(f"  Espalda y pivote:      {d['pct_espalda']:.1f}% del tiempo")
        if d['amplitud_media'] is not None:
            lineas.append(f"  Amplitud relativa:     {d['amplitud_media']:.2f} (referencia visual hombro)")

        lineas.extend([
            "-" * 60,
            " DIAGNÓSTICO Y RECOMENDACIONES:",
        ])
        for idx, consejo in enumerate(d["diagnostico"], 1):
            lineas.append(f"  {idx}. {consejo}")

        lineas.extend([
            "=" * 60,
            " Nota: Sistema de práctica educativa. No reemplaza un curso certificado de RCP.",
            "=" * 60
        ])
        return "\n".join(lineas)

    def guardar(self, ruta="informe_rcp.txt"):
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(self.texto() + "\n")
