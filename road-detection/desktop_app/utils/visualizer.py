import cv2
import numpy as np
from modules.classifier import DamageClassifier


class Visualizer:
    def __init__(self):
        self.classifier = DamageClassifier()

    def draw_detections(self, image, damage_regions, classifications):
        result = image.copy()

        for region, cls in zip(damage_regions, classifications):
            x, y, w, h = region["bbox"]
            damage_type = cls["damage_type"]
            raw_class = cls.get("features", {}).get("raw_class", damage_type)
            conf = cls.get("confidence", 0)

            if raw_class == "pothole" or damage_type == "lubang":
                color = (255, 105, 0)
                label_name = f"pothole {conf:.2f}"
            elif raw_class == "cracks" or damage_type == "retak":
                color = (0, 0, 255)
                label_name = f"cracks {conf:.2f}"
            elif raw_class == "open_manhole":
                color = (0, 165, 255)
                label_name = f"open_manhole {conf:.2f}"
            else:
                color = self.classifier.get_label_color(damage_type)
                label_name = f"{damage_type} {conf:.2f}"

            cv2.rectangle(result, (x, y), (x + w, y + h), color, 3)

            (tw, th), _ = cv2.getTextSize(label_name, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            y_badge = max(th + 10, y)
            cv2.rectangle(
                result,
                (x, y_badge - th - 8),
                (x + tw + 8, y_badge),
                color,
                -1,
            )
            cv2.putText(
                result,
                label_name,
                (x + 4, y_badge - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

        return result

    def draw_info_panel(self, image, video_info, detection_count):
        h, w = image.shape[:2]
        panel = np.zeros((60, w, 3), dtype=np.uint8)
        panel[:] = (30, 30, 30)

        texts = [
            f"Frame: {video_info.get('frame_number', '-')}",
            f"Kerusakan: {detection_count}",
            f"Waktu: {video_info.get('timestamp', 0):.1f}s",
        ]

        for i, text in enumerate(texts):
            cv2.putText(
                panel,
                text,
                (10 + i * (w // 3), 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (200, 200, 200),
                1,
            )

        return np.vstack([panel, image])

    def create_legend(self, width=200, height=180):
        legend = np.ones((height, width, 3), dtype=np.uint8) * 255
        items = [
            ("Retak", (0, 0, 255)),
            ("Lubang", (0, 255, 255)),
            ("Tidak Rata", (255, 165, 0)),
            ("Normal", (0, 255, 0)),
        ]

        y = 20
        for label, color in items:
            cv2.rectangle(legend, (10, y - 5), (30, y + 10), color, -1)
            cv2.putText(
                legend,
                label,
                (40, y + 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 0, 0),
                1,
            )
            y += 30

        return legend

    def draw_summary(self, image, summary):
        h, w = image.shape[:2]
        overlay = image.copy()

        stats_y = h - 120
        cv2.rectangle(overlay, (10, stats_y), (300, h - 10), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.3, image, 0.7, 0, image)

        y_offset = stats_y + 20
        for key, val, color in [
            ("Retak", summary.get("retak", 0), (0, 0, 255)),
            ("Lubang", summary.get("lubang", 0), (0, 255, 255)),
            ("Tidak Rata", summary.get("tidak_rata", 0), (255, 165, 0)),
        ]:
            cv2.putText(
                image,
                f"{key}: {val}",
                (20, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )
            y_offset += 25

        return image
