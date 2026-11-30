"""Guía visual animada de RCP estilo Anime 2D HD (110 CPM) con biomecánica AHA/ERC."""
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


class GuiaAnimadaRCP:
    def __init__(self, cpm=110):
        self.cpm = cpm
        self.frames = []
        self._cargar_assets()
        self._cargar_fuentes()

    def _cargar_assets(self):
        for i in range(1, 5):
            path = os.path.join(ASSETS_DIR, f"anime_cpr_frame_{i}.png")
            if os.path.exists(path):
                img = cv2.imread(path)
                if img is not None:
                    self.frames.append(img)
        if len(self.frames) == 4:
            self.H_spr, self.W_spr = self.frames[0].shape[:2]
            self.bg_color = tuple(int(c) for c in self.frames[0][10, 10]) # BGR
        else:
            self.H_spr, self.W_spr = 400, 320
            self.bg_color = (42, 25, 18)

    def _cargar_fuentes(self):
        self.f_title = None
        self.f_badge_big = None
        self.f_card_bold = None
        self.f_card_med = None
        self.f_sub = None
        self.f_tech = None
        self.f_num_big = None
        self.f_nano = None

        rutas_bold = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        rutas_reg = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]

        for rb, rr in zip(rutas_bold, rutas_reg):
            try:
                self.f_title = ImageFont.truetype(rb, 18)
                self.f_badge_big = ImageFont.truetype(rb, 16)
                self.f_card_bold = ImageFont.truetype(rb, 15)
                self.f_card_med = ImageFont.truetype(rr, 13)
                self.f_sub = ImageFont.truetype(rr, 12)
                self.f_tech = ImageFont.truetype(rb, 12)
                self.f_num_big = ImageFont.truetype(rb, 22)
                self.f_nano = ImageFont.truetype(rb, 11)
                break
            except Exception:
                continue

        if self.f_title is None:
            default = ImageFont.load_default()
            self.f_title = self.f_badge_big = self.f_card_bold = default
            self.f_card_med = self.f_sub = self.f_tech = self.f_num_big = self.f_nano = default

    def generar_frame(self, ancho, alto, t, datos_usuario=None):
        """Genera un frame animado 2D estilo anime a 110 CPM con HUD biomecánico."""
        T = 60.0 / self.cpm
        fase = (t % T) / T
        prof_norm = (1.0 - math.cos(2 * math.pi * fase)) / 2.0
        prof_cm = prof_norm * 5.5

        # 1. Canvas base oscuro a juego con la ilustración
        canvas = np.zeros((alto, ancho, 3), dtype=np.uint8)
        canvas[:] = self.bg_color

        # 2. Selección del frame anime nítido según la fase (estilo animación 2D clásica)
        # 4 frames que capturan la compresión y descompresión con proporciones humanas perfectas
        if len(self.frames) == 4:
            # fase 0.00 - 0.25: Frame 1 (Recoil completo / 0 cm)
            # fase 0.25 - 0.50: Frame 2 (Compresión en descenso / 3 cm)
            # fase 0.50 - 0.75: Frame 3 (Compresión máxima óptima / 5-6 cm)
            # fase 0.75 - 1.00: Frame 4 (Ascenso / reexpansión)
            idx = int(fase * 4.0) % 4
            frame_actual = self.frames[idx]

            # Escala dinámica que se adapta a cualquier tamaño de ventana
            scale = min((ancho * 0.92) / self.W_spr, (alto * 0.72) / self.H_spr)
            nw = max(10, int(self.W_spr * scale))
            nh = max(10, int(self.H_spr * scale))
            sprite_scaled = cv2.resize(frame_actual, (nw, nh), interpolation=cv2.INTER_LANCZOS4)

            offset_x = (ancho - nw) // 2
            offset_y = max(86, int(alto * 0.15))
            if offset_y + nh > alto - 90:
                offset_y = max(70, alto - 90 - nh)

            canvas[offset_y:offset_y+nh, offset_x:offset_x+nw] = sprite_scaled
        else:
            nw, nh = ancho, alto
            offset_x, offset_y = 0, 0
            scale = 1.0
            idx = 0

        # Convertir a PIL para capas gráficas vectoriales y tipografía HD
        img_rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
        draw = ImageDraw.Draw(img_pil)

        C_VERDE = (46, 213, 115)
        C_CIAN = (80, 210, 255)
        C_AMARILLO = (255, 205, 50)

        # 3. Guías técnicas biomecánicas (Plomada 90° y Codos 180°)
        if len(self.frames) == 4 and scale > 0.3:
            # Eje vertical del brazo en el sprite anime (alineado al centro del brazo vertical)
            x_arm = offset_x + int(218 * scale)

            if idx == 0:
                y_h, y_m = 160, 290
            elif idx == 1:
                y_h, y_m = 180, 300
            elif idx == 2: # idx == 2 (máxima compresión 5-6 cm)
                y_h, y_m = 205, 312
            else: # idx == 3
                y_h, y_m = 175, 295

            y_manos = offset_y + int(y_m * scale)
            y_hombro = offset_y + int(y_h * scale)
            y_codo = (y_hombro + y_manos) // 2

            # Línea guía punteada vertical de 90°
            for gy in range(int(y_hombro + 14), int(y_manos - 14), 12):
                draw.line([(x_arm, gy), (x_arm, gy + 6)], fill=C_VERDE, width=2)

            # Placa / badge para 90° Vertical (a la izquierda del brazo para despejar la vista del paciente)
            txt_vert = "90° Vertical"
            bbox_vert = draw.textbbox((x_arm - 96, y_hombro + 4), txt_vert, font=self.f_tech)
            draw.rounded_rectangle([bbox_vert[0] - 4, bbox_vert[1] - 2, bbox_vert[2] + 4, bbox_vert[3] + 2],
                                   radius=4, fill=(16, 22, 34), outline=C_VERDE, width=1)
            draw.text((x_arm - 96, y_hombro + 4), txt_vert, font=self.f_tech, fill=C_VERDE)

            # Placa / badge para 180° Codos Rectos
            txt_codo = "180° Codos Rectos"
            bbox_codo = draw.textbbox((x_arm - 128, y_codo - 6), txt_codo, font=self.f_tech)
            draw.rounded_rectangle([bbox_codo[0] - 4, bbox_codo[1] - 2, bbox_codo[2] + 4, bbox_codo[3] + 2],
                                   radius=4, fill=(16, 22, 34), outline=C_CIAN, width=1)
            draw.text((x_arm - 128, y_codo - 6), txt_codo, font=self.f_tech, fill=C_CIAN)
            draw.ellipse([x_arm - 4, y_codo - 4, x_arm + 4, y_codo + 4], fill=C_CIAN)

            # Efecto visual de impacto / onda de choque anime al comprimir a 5-6 cm
            if idx == 2:
                r_shock = 28
                draw.ellipse([x_arm - r_shock, y_manos - r_shock // 2,
                              x_arm + r_shock, y_manos + r_shock // 2],
                             outline=C_VERDE, width=2)

        # 4. Medidor de Profundidad (HUD lateral de alta visibilidad)
        cw = min(130, int(ancho * 0.23))
        cx = ancho - cw - 16
        cy_top = max(90, int(alto * 0.13))
        cy_bot = min(cy_top + 250, alto - 140)

        if cw > 90 and cy_bot > cy_top + 160:
            draw.rounded_rectangle([cx, cy_top, cx + cw, cy_bot],
                                   radius=10, fill=(20, 26, 38), outline=(46, 62, 86), width=1)
            draw.text((cx + 10, cy_top + 10), "PROFUNDIDAD", font=self.f_nano, fill=(160, 185, 215))

            col_num = C_VERDE if (5.0 <= prof_cm <= 6.0) else (C_AMARILLO if prof_cm > 2.5 else (235, 240, 250))
            draw.text((cx + 10, cy_top + 25), f"{prof_cm:.1f} cm", font=self.f_num_big, fill=col_num)

            bx_g = cx + 20
            by_top = cy_top + 62
            by_bot = cy_bot - 42
            bar_h = by_bot - by_top

            draw.rounded_rectangle([bx_g - 5, by_top, bx_g + 5, by_bot],
                                   radius=4, fill=(14, 18, 26), outline=(36, 48, 66), width=1)

            z_y1 = int(by_top + bar_h * (5.0 / 6.5))
            z_y2 = int(by_top + bar_h * (6.0 / 6.5))
            draw.rounded_rectangle([bx_g - 5, z_y1, bx_g + 5, z_y2], radius=2, fill=C_VERDE)

            pill_x1 = bx_g + 14
            pill_y1 = z_y1 - 7
            pill_x2 = cx + cw - 8
            pill_y2 = z_y2 + 7
            draw.rounded_rectangle([pill_x1, pill_y1, pill_x2, pill_y2],
                                   radius=5, fill=(22, 56, 38), outline=C_VERDE, width=1)
            draw.text((pill_x1 + 4, pill_y1 + 2), "META AHA", font=self.f_nano, fill=C_VERDE)
            draw.text((pill_x1 + 4, pill_y1 + 14), "5-6 cm", font=self.f_tech, fill=(255, 255, 255))

            draw.line([(bx_g - 10, by_top), (bx_g - 6, by_top)], fill=(80, 100, 130), width=1)
            draw.text((bx_g - 24, by_top - 6), "0", font=self.f_nano, fill=(140, 160, 185))
            mid_y = int(by_top + bar_h * (3.0 / 6.5))
            draw.line([(bx_g - 10, mid_y), (bx_g - 6, mid_y)], fill=(80, 100, 130), width=1)
            draw.text((bx_g - 24, mid_y - 6), "3", font=self.f_nano, fill=(140, 160, 185))

            cy_cur = int(by_top + bar_h * min(1.0, prof_cm / 6.5))
            draw.polygon([(bx_g - 12, cy_cur), (bx_g - 6, cy_cur - 4), (bx_g - 6, cy_cur + 4)], fill=col_num)
            draw.ellipse([bx_g - 4, cy_cur - 4, bx_g + 4, cy_cur + 4], fill=col_num, outline=(255, 255, 255), width=1)

            if 5.0 <= prof_cm <= 6.0:
                txt_estado = "META OPTIMA"
                col_estado = C_VERDE
                bg_estado = (24, 52, 38)
            elif prof_cm < 5.0:
                txt_estado = "BAJA 5-6 CM"
                col_estado = C_AMARILLO
                bg_estado = (48, 44, 24)
            else:
                txt_estado = "MUY PROFUNDO"
                col_estado = (255, 100, 80)
                bg_estado = (54, 26, 26)

            draw.rounded_rectangle([cx + 8, cy_bot - 32, cx + cw - 8, cy_bot - 10],
                                   radius=4, fill=bg_estado, outline=col_estado, width=1)
            draw.text((cx + 12, cy_bot - 27), txt_estado, font=self.f_nano, fill=col_estado)

        # 5. Encabezado y badge de fase
        draw.rectangle([0, 0, ancho, 80], fill=(20, 26, 38))
        draw.line([(0, 80), (ancho, 80)], fill=(36, 46, 66), width=1)

        r_cor = int(14 + 4 * (1.0 - prof_norm))
        draw.ellipse([26 - r_cor // 2, 40 - r_cor // 2,
                      26 + r_cor // 2, 40 + r_cor // 2], fill=(235, 55, 65))

        draw.text((48, 14), "GUÍA OFICIAL RCP (ANIME 2D)", font=self.f_title, fill=(245, 248, 255))
        draw.text((48, 42), f"Meta: {self.cpm} CPM • AHA / ERC", font=self.f_sub, fill=(160, 185, 215))

        if fase < 0.50:
            txt_accion = "↓ ¡COMPRIME!"
            txt_meta = "Profundidad: 5 a 6 cm"
            col_accion = C_AMARILLO
        else:
            txt_accion = "↑ ¡LIBERA!"
            txt_meta = "Reexpansión del tórax"
            col_accion = C_CIAN

        bw = min(200, int(ancho * 0.35))
        bx = ancho - bw - 14
        draw.rounded_rectangle([bx, 10, bx + bw, 70],
                               radius=8, fill=(26, 34, 48), outline=col_accion, width=2)
        draw.text((bx + 12, 14), txt_accion, font=self.f_badge_big, fill=col_accion)
        draw.text((bx + 12, 40), txt_meta, font=self.f_sub, fill=(210, 225, 240))

        # 6. Panel inferior de instrucción y telemetría en tiempo real
        y_card = alto - 124
        y_card_bot = alto - 42
        draw.rounded_rectangle([16, y_card, ancho - 16, y_card_bot],
                               radius=8, fill=(20, 26, 38), outline=(42, 56, 78), width=1)

        if datos_usuario and datos_usuario.get("activo"):
            cpm_usr = datos_usuario.get("cpm")
            if cpm_usr:
                diff = cpm_usr - self.cpm
                if abs(diff) <= 10:
                    txt_sync = "¡RITMO ÓPTIMO!"
                    col_sync = C_VERDE
                elif diff < -10:
                    txt_sync = "MÁS RÁPIDO"
                    col_sync = C_AMARILLO
                else:
                    txt_sync = "MÁS LENTO"
                    col_sync = (255, 110, 70)

                draw.text((28, y_card + 12), f"Tu Ritmo: {cpm_usr:.0f} CPM  (Meta: {self.cpm})",
                          font=self.f_card_bold, fill=(255, 255, 255))
                draw.text((ancho - 170, y_card + 12), txt_sync, font=self.f_card_bold, fill=col_sync)
            else:
                draw.text((28, y_card + 12), "Comienza a comprimir...", font=self.f_card_bold, fill=(210, 220, 230))

            b_ok = datos_usuario.get("brazos_ok")
            a_ok = datos_usuario.get("alineacion_ok")
            b_txt = "Brazos: 180° (OK)" if b_ok is not False else "Brazos: ¡Flexionados!"
            b_col = C_VERDE if b_ok is not False else (255, 90, 80)
            a_txt = "Alineación: 90° (OK)" if a_ok is not False else "Alineación: ¡Desviada!"
            a_col = C_VERDE if a_ok is not False else (255, 90, 80)

            draw.text((28, y_card + 44), b_txt, font=self.f_card_med, fill=b_col)
            draw.text((180, y_card + 44), a_txt, font=self.f_card_med, fill=a_col)

            val = datos_usuario.get("validas", 0)
            tot = datos_usuario.get("total", 0)
            draw.text((ancho - 170, y_card + 44), f"Válidas: {val}/{tot}", font=self.f_card_med, fill=(210, 225, 240))
        else:
            draw.text((28, y_card + 12), "Sigue el compás de la animación a 110 CPM",
                      font=self.f_card_bold, fill=(245, 248, 255))
            draw.text((28, y_card + 44), "Centro del pecho (esternón) • Brazos rectos 180° • 90° con la víctima",
                      font=self.f_card_med, fill=(170, 190, 215))

        out_np = np.array(img_pil)
        return cv2.cvtColor(out_np, cv2.COLOR_RGB2BGR)
