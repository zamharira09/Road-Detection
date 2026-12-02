import cv2
import numpy as np


class DamageClassifier:
    def __init__(self):
        self.labels = {
            "retak": (0, 0, 255),
            "lubang": (0, 255, 255),
            "tidak_rata": (255, 165, 0),
        }

    def classify(self, contour_data, roi_image=None):
        if "yolo_damage_type" in contour_data:
            damage_type = contour_data["yolo_damage_type"]
            confidence = contour_data["yolo_confidence"]
            area = contour_data.get("area", 0)

            severity = "ringan"
            if damage_type == "retak":
                if area > 8000:
                    severity = "berat"
                elif area > 3000:
                    severity = "sedang"
            elif damage_type == "lubang":
                if area > 10000:
                    severity = "berat"
                elif area > 3000:
                    severity = "sedang"
            else:
                if area > 15000:
                    severity = "berat"
                elif area > 5000:
                    severity = "sedang"

            return {
                "damage_type": damage_type,
                "confidence": round(confidence, 3),
                "severity": severity,
                "features": {
                    "area": round(area, 1),
                    "raw_class": contour_data.get("yolo_raw_class", damage_type),
                },
            }

        area = contour_data["area"]
        perimeter = contour_data["perimeter"]
        hull_area = contour_data["hull_area"]
        x, y, w, h = contour_data["bbox"]

        aspect_ratio = w / h if h > 0 else 1
        extent = area / (w * h) if (w * h) > 0 else 0
        solidity = area / hull_area if hull_area > 0 else 0
        circularity = (4 * np.pi * area) / (perimeter ** 2) if perimeter > 0 else 0
        compactness = perimeter ** 2 / (4 * np.pi * area) if area > 0 else 1

        damage_type = "tidak_teridentifikasi"
        confidence = 0.0
        severity = "ringan"

        is_thin = aspect_ratio > 3 or (1 / aspect_ratio) > 3
        is_round = circularity > 0.4
        is_irregular = solidity < 0.85
        is_large = area > 5000
        is_elongated = extent < 0.4 and aspect_ratio > 2

        if is_thin and solidity < 0.9 and circularity < 0.3:
            damage_type = "retak"
            confidence = min(0.7 + (1 - circularity) * 0.3, 0.95)
            if area > 3000:
                severity = "sedang"
            elif area > 8000:
                severity = "berat"

        elif is_round and area > 1000 and extent > 0.5:
            damage_type = "lubang"
            confidence = min(0.6 + circularity * 0.3 + min(area / 20000, 1) * 0.1, 0.95)
            if area > 3000:
                severity = "sedang"
            if area > 10000 or (area > 5000 and circularity > 0.6):
                severity = "berat"

        elif is_irregular and extent < 0.6 and area > 2000:
            damage_type = "tidak_rata"
            confidence = min(0.5 + (1 - solidity) * 0.3 + min(area / 30000, 1) * 0.2, 0.9)
            if area > 5000:
                severity = "sedang"
            if area > 15000:
                severity = "berat"

        elif area < self._estimate_normal_area(roi_image) * 0.3:
            damage_type = "normal"
            confidence = 0.8

        else:
            confidence = max(0.3, min(
                0.5 + (1 - solidity) * 0.2 + (1 - extent) * 0.2, 0.8
            ))

        return {
            "damage_type": damage_type,
            "confidence": round(confidence, 3),
            "severity": severity,
            "features": {
                "aspect_ratio": round(aspect_ratio, 3),
                "extent": round(extent, 3),
                "solidity": round(solidity, 3),
                "circularity": round(circularity, 3),
                "compactness": round(compactness, 3),
            },
        }

    def _estimate_normal_area(self, image):
        if image is None:
            return 10000
        return image.shape[0] * image.shape[1]

    def get_label_color(self, damage_type):
        return self.labels.get(damage_type, (128, 128, 128))

    def get_label_text(self, damage_type, confidence=None, severity=None):
        label_map = {
            "retak": "Retak",
            "lubang": "Lubang",
            "tidak_rata": "Tidak Rata",
            "normal": "Normal",
            "tidak_teridentifikasi": "?",
        }
        text = label_map.get(damage_type, "?")
        if confidence:
            text += f" ({confidence:.0%})"
        if severity and damage_type != "normal":
            text += f" [{severity}]"
        return text

    def get_severity_score(self, severity):
        scores = {"ringan": 1, "sedang": 2, "berat": 3}
        return scores.get(severity, 0)
