"""Dashboard clínico en alta definición (HD) para el debriefing final de RCP."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# Paleta oscura clínica de alto contraste
BG_APP = (11, 16, 27)
BG_HEADER = (17, 24, 39)
BG_CARD = (19, 27, 43)
BORDER_CARD = (35, 48, 74)
BORDER_SUBTLE = (29, 40, 62)

TXT_PRIMARY = (242, 246, 252)
TXT_SECONDARY = (155, 174, 200)
TXT_MUTED = (102, 120, 148)

C_VERDE = (46, 213, 115)
C_VERDE_BG = (20, 54, 42)
C_AMARILLO = (255, 198, 56)
C_AMARILLO_BG = (58, 46, 20)
C_NARANJA = (255, 138, 60)
C_NARANJA_BG = (58, 34, 20)
C_ROJO = (248, 81, 73)
C_ROJO_BG = (58, 24, 28)
C_CIAN = (76, 201, 240)
C_CIAN_BG = (20, 48, 66)


class DashboardRCP:
    def __init__(self):
        self._cargar_fuentes()

    def _cargar_fuentes(self):
        rutas_reg = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
        rutas_bold = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        self.f_hero = None

        for rr, rb in zip(rutas_reg, rutas_bold):
            try:
                self.f_hero = ImageFont.truetype(rb, 21)
                self.f_title = ImageFont.truetype(rb, 15)
                self.f_kpi = ImageFont.truetype(rb, 18)
                self.f_bold = ImageFont.truetype(rb, 13)
                self.f_med = ImageFont.truetype(rr, 13)
                self.f_sm = ImageFont.truetype(rr, 11)
                self.f_sm_bold = ImageFont.truetype(rb, 11)
                self.f_score = ImageFont.truetype(rb, 28)
                break
            except Exception:
                continue

        if self.f_hero is None:
            d = ImageFont.load_default()
            self.f_hero = self.f_title = self.f_kpi = self.f_bold = d
            self.f_med = self.f_sm = self.f_sm_bold = self.f_score = d

    def generar_imagen(self, informe, ancho=1280, alto=720):
        """Genera un reporte clínico nítido y fácil de leer en alta resolución (1280x720)."""
        datos = informe.datos()

        img = Image.new("RGB", (ancho, alto), BG_APP)
        draw = ImageDraw.Draw(img)

        # 1. Cabecera
        self._dibujar_header(draw, datos, ancho)

        # 2. Fila superior: 3 paneles equilibrados
        y_top = 84
        h_top = 286
        self._panel_calidad(img, draw, datos, x=28, y=y_top, w=304, h=h_top)
        self._panel_metricas(draw, datos, x=348, y=y_top, w=300, h=h_top)
        self._panel_grafica(draw, datos, x=664, y=y_top, w=588, h=h_top)

        # 3. Panel inferior: Diagnóstico claro y accionable
        self._panel_debriefing(draw, datos, x=28, y=386, w=ancho - 56, h=268)

        # 4. Barra de comandos inferior
        self._dibujar_barra_inferior(draw, ancho, alto)

        return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

    def _dibujar_header(self, draw, datos, ancho):
        draw.rectangle([0, 0, ancho, 68], fill=BG_HEADER)
        draw.line([(0, 68), (ancho, 68)], fill=BORDER_CARD, width=2)

        # Icono médico dentro de insignia redondeada
        draw.rounded_rectangle([26, 15, 64, 53], radius=8, fill=(46, 22, 28), outline=(120, 42, 48), width=1)
        cx, cy = 45, 34
        draw.rectangle([cx - 3, cy - 11, cx + 3, cy + 11], fill=C_ROJO)
        draw.rectangle([cx - 11, cy - 3, cx + 11, cy + 3], fill=C_ROJO)

        titulo = "REPORTE DE EVALUACIÓN DE RCP"
        draw.text((78, 13), titulo, font=self.f_hero, fill=TXT_PRIMARY)
        tw = int(draw.textlength(titulo, font=self.f_hero))
        self._pill(draw, 78 + tw + 12, 16, "QCPR", self.f_sm_bold, C_CIAN, C_CIAN_BG, C_CIAN)

        draw.text((78, 41), "Estándar AHA 2020 / ERC 2021  •  Soporte Vital Básico (Adulto)",
                  font=self.f_sm, fill=TXT_SECONDARY)

        # Metadatos alineados a la derecha
        dur_tot = self._fmt_tiempo(datos["duracion_total_s"])
        dur_act = self._fmt_tiempo(datos["duracion_activa_s"])
        meta1 = f"Fecha: {datos['fecha']}   |   Auditoría de Técnica"
        meta2 = f"Duración total: {dur_tot}   •   Tiempo activo: {dur_act}"
        self._text_right(draw, ancho - 28, 16, meta1, self.f_sm, TXT_SECONDARY)
        self._text_right(draw, ancho - 28, 37, meta2, self.f_sm_bold, TXT_PRIMARY)

    def _panel_calidad(self, img, draw, datos, x, y, w, h):
        self._card(draw, x, y, w, h, "ÍNDICE DE CALIDAD GLOBAL")

        score = datos["puntuacion"]
        total = datos["total_compresiones"]

        if total == 0:
            col_score, bg_badge = TXT_MUTED, (28, 36, 52)
            badge_txt, sub_txt = "SIN REGISTRO", "Realiza una práctica"
            pct_ring = 0
        elif score >= 85:
            col_score, bg_badge = C_VERDE, C_VERDE_BG
            badge_txt, sub_txt = "EXCELENTE", "Técnica sobresaliente"
            pct_ring = score
        elif score >= 70:
            col_score, bg_badge = C_AMARILLO, C_AMARILLO_BG
            badge_txt, sub_txt = "BUENO", "Buen desempeño general"
            pct_ring = score
        elif score >= 50:
            col_score, bg_badge = C_NARANJA, C_NARANJA_BG
            badge_txt, sub_txt = "REGULAR", "Aspectos por corregir"
            pct_ring = score
        else:
            col_score, bg_badge = C_ROJO, C_ROJO_BG
            badge_txt, sub_txt = "A MEJORAR", "Requiere más práctica"
            pct_ring = score

        # Anillo circular anti-aliased (2x supersampling)
        self._dibujar_anillo_score(img, x + 68, y + 92, radio=40, grosor=9,
                                   porcentaje=pct_ring, color=col_score, total=total)

        # Estado y descripción a la derecha del anillo
        rx = x + 124
        self._pill(draw, rx, y + 64, badge_txt, self.f_sm_bold, col_score, bg_badge, col_score)
        draw.text((rx, y + 92), sub_txt, font=self.f_med, fill=TXT_PRIMARY)
        draw.text((rx, y + 111), "Meta recomendada: ≥ 85%", font=self.f_sm, fill=TXT_MUTED)

        # Barras de desglose
        metricas = [
            ("Cadencia (100-120 CPM)", datos.get("pct_ritmo_ideal")),
            ("Brazos rectos (180°)", datos.get("pct_brazos")),
            ("Alineación vertical (90°)", datos.get("pct_alineacion")),
            ("Espalda y pivote", datos.get("pct_espalda")),
        ]
        by = y + 150
        for nombre, pct_val in metricas:
            if total == 0 or pct_val is None:
                pct = 0
                col = TXT_MUTED
                val_str = "s/d"
            else:
                pct = int(round(pct_val))
                col = C_VERDE if pct >= 75 else (C_AMARILLO if pct >= 50 else C_ROJO)
                val_str = f"{pct}%"

            draw.text((x + 18, by), nombre, font=self.f_sm, fill=TXT_SECONDARY)
            self._text_right(draw, x + w - 18, by, val_str, self.f_sm_bold, col)

            draw.rounded_rectangle([x + 18, by + 16, x + w - 18, by + 22], radius=3, fill=(30, 40, 58))
            if total > 0 and pct_val is not None and pct > 0:
                fill_w = max(6, int((w - 36) * (min(100, pct) / 100.0)))
                draw.rounded_rectangle([x + 18, by + 16, x + 18 + fill_w, by + 22], radius=3, fill=col)
            by += 32

    def _dibujar_anillo_score(self, img, cx, cy, radio, grosor, porcentaje, color, total):
        escala = 2
        tam = (radio + grosor + 4) * 2
        parche = Image.new("RGBA", (tam * escala, tam * escala), (0, 0, 0, 0))
        pd = ImageDraw.Draw(parche)

        m = (grosor + 4) * escala
        box = [m, m, tam * escala - m, tam * escala - m]
        pd.arc(box, start=0, end=360, fill=(32, 43, 64, 255), width=grosor * escala)

        if total > 0 and porcentaje > 0:
            ang = max(4.0, (min(100, porcentaje) / 100.0) * 360.0)
            pd.arc(box, start=-90, end=-90 + ang, fill=color + (255,), width=grosor * escala)

        parche = parche.resize((tam, tam), Image.Resampling.LANCZOS)
        img.paste(parche, (cx - tam // 2, cy - tam // 2), parche)

        # Número centrado dentro del anillo
        draw = ImageDraw.Draw(img)
        txt = "--" if total == 0 else f"{porcentaje}%"
        font_num = self.f_score if len(txt) <= 3 else self.f_kpi
        bbox = draw.textbbox((0, 0), txt, font=font_num)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw // 2 - bbox[0], cy - th // 2 - bbox[1]), txt, font=font_num, fill=color)

    def _panel_metricas(self, draw, datos, x, y, w, h):
        self._card(draw, x, y, w, h, "MÉTRICAS DE LA SESIÓN")

        total = datos["total_compresiones"]
        validas = datos["validas"]
        tasa = datos["tasa_valida"]
        prom = datos["cpm_promedio"]
        c_min, c_max = datos["cpm_min"], datos["cpm_max"]
        amp = datos.get("amplitud_media")
        pct_ideal = datos.get("pct_ritmo_ideal")

        col_val = C_VERDE if tasa >= 75 else (C_AMARILLO if tasa >= 45 else C_ROJO)
        col_prom = C_VERDE if (prom and 100 <= prom <= 120) else C_AMARILLO

        if amp is None:
            amp_val, amp_sub, amp_col = "5 - 6 cm", "Guía estándar", TXT_SECONDARY
        elif amp >= 0.08:
            amp_val, amp_sub, amp_col = "Adecuada", f"{amp:.2f} u. rel.", C_VERDE
        else:
            amp_val, amp_sub, amp_col = "Superficial", f"{amp:.2f} u. rel.", C_AMARILLO

        kpis = [
            ("Compresiones totales",
             f"{total}" if total > 0 else "0",
             f"{validas} válidas ({tasa:.0f}%)" if total > 0 else "Sin actividad",
             col_val if total > 0 else TXT_MUTED),

            ("Cadencia promedio",
             f"{prom:.0f} CPM" if prom else "Sin datos",
             "Meta: 100 - 120 CPM",
             col_prom if prom else TXT_MUTED),

            ("Rango registrado",
             f"{c_min:.0f} – {c_max:.0f} CPM" if c_min and c_max else "Sin datos",
             f"{pct_ideal:.0f}% en meta" if total > 0 and pct_ideal is not None else "En meta: s/d",
             C_CIAN if total > 0 else TXT_MUTED),

            ("Profundidad estimada",
             amp_val,
             amp_sub,
             amp_col),
        ]

        ky = y + 48
        for idx, (label, val, sub, col) in enumerate(kpis):
            draw.text((x + 18, ky), label, font=self.f_sm, fill=TXT_SECONDARY)
            draw.text((x + 18, ky + 15), val, font=self.f_kpi, fill=TXT_PRIMARY)
            self._text_right(draw, x + w - 18, ky + 18, sub, self.f_sm_bold, col)
            if idx < len(kpis) - 1:
                draw.line([(x + 18, ky + 46), (x + w - 18, ky + 46)], fill=BORDER_SUBTLE, width=1)
            ky += 57

    def _panel_grafica(self, draw, datos, x, y, w, h):
        self._card(draw, x, y, w, h, "RITMO EN EL TIEMPO (CPM)")

        # Leyenda limpia en la esquina superior derecha
        leg_x = x + w - 255
        leg_y = y + 16
        draw.rectangle([leg_x, leg_y + 2, leg_x + 10, leg_y + 12], fill=(24, 62, 46), outline=C_VERDE)
        draw.text((leg_x + 15, leg_y), "Meta 100-120", font=self.f_sm, fill=TXT_SECONDARY)

        draw.ellipse([leg_x + 102, leg_y + 3, leg_x + 110, leg_y + 11], fill=C_VERDE)
        draw.text((leg_x + 115, leg_y), "Válida", font=self.f_sm, fill=TXT_SECONDARY)

        draw.ellipse([leg_x + 160, leg_y + 3, leg_x + 168, leg_y + 11], fill=C_ROJO)
        draw.text((leg_x + 173, leg_y), "Fallo postura", font=self.f_sm, fill=TXT_SECONDARY)

        gx1, gy1 = x + 48, y + 48
        gx2, gy2 = x + w - 22, y + h - 36
        cpm_min_eje, cpm_max_eje = 40.0, 160.0

        def cpm_y(c):
            c_clamp = max(cpm_min_eje, min(cpm_max_eje, c))
            return int(gy2 - ((c_clamp - cpm_min_eje) / (cpm_max_eje - cpm_min_eje)) * (gy2 - gy1))

        # Franja verde zona meta (100-120 CPM)
        draw.rectangle([gx1, cpm_y(120), gx2, cpm_y(100)], fill=(20, 50, 40))
        draw.line([(gx1, cpm_y(110)), (gx2, cpm_y(110))], fill=(46, 213, 115), width=1)

        # Rejilla horizontal
        for c in [60, 80, 100, 120, 140]:
            py = cpm_y(c)
            col_grid = (36, 72, 56) if c in (100, 120) else BORDER_SUBTLE
            draw.line([(gx1, py), (gx2, py)], fill=col_grid, width=1)
            self._text_right(draw, gx1 - 8, py - 6, str(c), self.f_sm, TXT_MUTED)

        # Ejes
        draw.line([(gx1, gy1), (gx1, gy2), (gx2, gy2)], fill=(58, 76, 104), width=1)

        puntos_ritmo = datos.get("historial_ritmo", [])
        total = datos.get("total_compresiones", 0)

        if len(puntos_ritmo) >= 2 and total > 0:
            t_max = max(puntos_ritmo[-1][0], datos["duracion_total_s"], 5.0)

            def t_x(t):
                norm = max(0.0, min(1.0, t / t_max))
                return int(gx1 + norm * (gx2 - gx1))

            # Marcas de tiempo en eje X
            for frac in (0.0, 0.5, 1.0):
                tx = int(gx1 + frac * (gx2 - gx1))
                draw.line([(tx, gy2), (tx, gy2 + 4)], fill=(58, 76, 104), width=1)
                lbl = f"{int(round(t_max * frac))}s"
                if frac == 0.0:
                    draw.text((tx, gy2 + 8), lbl, font=self.f_sm, fill=TXT_MUTED)
                elif frac == 1.0:
                    self._text_right(draw, tx, gy2 + 8, f"{lbl} (Tiempo)", self.f_sm, TXT_MUTED)
                else:
                    tw = draw.textlength(lbl, font=self.f_sm)
                    draw.text((tx - tw / 2, gy2 + 8), lbl, font=self.f_sm, fill=TXT_MUTED)

            pts_curva = [(t_x(t), cpm_y(c)) for t, c in puntos_ritmo]
            draw.line(pts_curva, fill=C_AMARILLO, width=2)

            for c in datos.get("historial_compresiones", []):
                if c.get("cpm") is not None:
                    px = t_x(c["t_rel"])
                    py = cpm_y(c["cpm"])
                    col_p = C_VERDE if c.get("valida") else C_ROJO
                    draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col_p, outline=BG_CARD, width=1)
        else:
            msg = "Sin compresiones registradas en esta sesión"
            mw = draw.textlength(msg, font=self.f_med)
            draw.text(((gx1 + gx2 - mw) // 2, (gy1 + gy2) // 2 - 8), msg, font=self.f_med, fill=TXT_MUTED)

    def _panel_debriefing(self, draw, datos, x, y, w, h):
        self._card(draw, x, y, w, h, "DIAGNÓSTICO Y RECOMENDACIONES")

        total = datos.get("total_compresiones", 0)
        if total == 0:
            items = [
                ("ESTADO", C_AMARILLO, C_AMARILLO_BG, "Sesión sin actividad",
                 "No se detectaron compresiones. Asegúrate de estar visible de perfil."),
                ("CÁMARA", C_CIAN, C_CIAN_BG, "Encuadre recomendado",
                 "Ubica la cámara de lado para ver hombro, codo, muñeca y cadera."),
                ("INICIO", C_CIAN, C_CIAN_BG, "Cómo comenzar",
                 "Presiona 'S' para iniciar la cuenta regresiva de 5 segundos y arrodíllate junto al maniquí."),
                ("META AHA", C_VERDE, C_VERDE_BG, "Técnica oficial",
                 "Mantén codos bloqueados (180°), hombros sobre las manos (90°) y ritmo de 100-120 CPM."),
            ]
        else:
            prom = datos.get("cpm_promedio")
            pct_b = datos.get("pct_brazos")
            pct_a = datos.get("pct_alineacion")
            pct_e = datos.get("pct_espalda")
            items = []

            if prom is not None:
                if 100 <= prom <= 120:
                    items.append(("ÓPTIMO", C_VERDE, C_VERDE_BG, "Cadencia ideal",
                                  f"Promedio de {prom:.0f} CPM dentro del rango AHA/ERC (100-120 CPM)."))
                elif prom < 100:
                    items.append(("ACELERAR", C_AMARILLO, C_AMARILLO_BG, "Ritmo bajo",
                                  f"Promedio de {prom:.0f} CPM (<100). Sigue el metrónomo a 110 BPM para mejorar el flujo sanguíneo."))
                else:
                    items.append(("FRENAR", C_AMARILLO, C_AMARILLO_BG, "Ritmo muy rápido",
                                  f"Promedio de {prom:.0f} CPM (>120). Reduce un poco para permitir la reexpansión del tórax."))

            if pct_b is not None:
                if pct_b >= 80:
                    items.append(("ÓPTIMO", C_VERDE, C_VERDE_BG, "Brazos extendidos",
                                  f"Codos rectos el {pct_b:.0f}% del tiempo; buena transmisión del peso corporal sin fatiga."))
                else:
                    items.append(("POSTURA", C_ROJO, C_ROJO_BG, "Flexión de codos",
                                  f"Doblaste los codos el {100 - pct_b:.0f}% del tiempo. Bloquéalos a 180° al comprimir."))

            if pct_a is not None:
                if pct_a >= 80:
                    items.append(("ÓPTIMO", C_VERDE, C_VERDE_BG, "Alineación a 90°",
                                  f"Hombros verticales sobre las manos el {pct_a:.0f}% del tiempo."))
                else:
                    items.append(("POSTURA", C_ROJO, C_ROJO_BG, "Hombros desviados",
                                  f"Solo {pct_a:.0f}% alineado. Adelanta el torso hasta quedar perpendicular al pecho."))

            if pct_e is not None:
                if pct_e >= 75:
                    items.append(("ÓPTIMO", C_VERDE, C_VERDE_BG, "Pivote de espalda",
                                  f"Buena postura lumbar ({pct_e:.0f}% del tiempo), pivotando desde la cadera."))
                else:
                    items.append(("MEJORAR", C_AMARILLO, C_AMARILLO_BG, "Inclinación de espalda",
                                  f"Postura irregular ({pct_e:.0f}%). Pivota desde las caderas con la espalda recta."))

            items.append(("CONSEJO", C_CIAN, C_CIAN_BG, "Relevo en RCP real",
                          "Rota de reanimador cada 2 minutos para mantener una profundidad constante de 5 a 6 cm."))

        hy = y + 48
        max_desc_x = x + w - 20
        for tag, col, bg, titulo, desc in items[:5]:
            # Fondo sutil por fila
            draw.rounded_rectangle([x + 16, hy, x + w - 16, hy + 36], radius=6, fill=(23, 32, 50))
            self._pill(draw, x + 26, hy + 8, tag, self.f_sm_bold, col, bg, col, ancho_fijo=76)

            tx_tit = x + 114
            draw.text((tx_tit, hy + 9), f"{titulo}:", font=self.f_bold, fill=TXT_PRIMARY)
            tw = int(draw.textlength(f"{titulo}:", font=self.f_bold))
            tx_desc = tx_tit + tw + 8
            desc_fit = self._ajustar_texto(draw, desc, self.f_med, max_desc_x - tx_desc)
            draw.text((tx_desc, hy + 9), desc_fit, font=self.f_med, fill=TXT_SECONDARY)
            hy += 42

    def _dibujar_barra_inferior(self, draw, ancho, alto):
        y0 = alto - 48
        draw.rectangle([0, y0, ancho, alto], fill=(15, 20, 31))
        draw.line([(0, y0), (ancho, y0)], fill=BORDER_CARD, width=1)

        self._pill(draw, 28, y0 + 12, "[G] Guardar (PNG + TXT)", self.f_bold, C_CIAN, C_CIAN_BG, (45, 110, 140))
        self._pill(draw, 232, y0 + 12, "[R] Nueva Práctica", self.f_bold, C_VERDE, C_VERDE_BG, (42, 115, 76))
        self._pill(draw, 404, y0 + 12, "[Q / ESC] Salir", self.f_bold, C_ROJO, C_ROJO_BG, (130, 52, 52))

        self._text_right(draw, ancho - 28, y0 + 17,
                         "Sistema educativo de entrenamiento en RCP  •  No reemplaza certificación oficial",
                         self.f_sm, TXT_MUTED)

    def _card(self, draw, x, y, w, h, titulo):
        draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=BG_CARD, outline=BORDER_CARD, width=1)
        draw.text((x + 18, y + 14), titulo, font=self.f_bold, fill=TXT_SECONDARY)
        draw.line([(x + 18, y + 38), (x + w - 18, y + 38)], fill=BORDER_SUBTLE, width=1)

    def _pill(self, draw, x, y, texto, font, col_txt, col_bg, col_borde, ancho_fijo=None):
        tw = int(draw.textlength(texto, font=font))
        pw = ancho_fijo if ancho_fijo else tw + 16
        ph = 21
        draw.rounded_rectangle([x, y, x + pw, y + ph], radius=5, fill=col_bg, outline=col_borde, width=1)
        tx = x + (pw - tw) // 2
        draw.text((tx, y + 3), texto, font=font, fill=col_txt)

    def _text_right(self, draw, x_right, y, texto, font, color):
        tw = draw.textlength(texto, font=font)
        draw.text((x_right - tw, y), texto, font=font, fill=color)

    def _ajustar_texto(self, draw, texto, font, max_w):
        if draw.textlength(texto, font=font) <= max_w:
            return texto
        recortado = texto
        while len(recortado) > 3 and draw.textlength(recortado + "...", font=font) > max_w:
            recortado = recortado[:-1]
        return recortado.rstrip() + "..."

    def _fmt_tiempo(self, s):
        m = int(s // 60)
        seg = int(s % 60)
        return f"{m}m {seg:02d}s" if m > 0 else f"{seg}s"
