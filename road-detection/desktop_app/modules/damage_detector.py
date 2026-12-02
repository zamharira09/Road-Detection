import os
from pathlib import Path
import cv2
import numpy as np

try:
    _config_dir = Path(__file__).resolve().parent.parent / ".config"
    os.environ.setdefault("YOLO_CONFIG_DIR", str(_config_dir))
    os.environ["YOLO_VERBOSE"] = "False"
    os.environ["ULTRALYTICS_OFFLINE"] = "True"
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False


class DamageDetector:
    def __init__(
        self,
        canny_low=50,
        canny_high=150,
        morph_kernel=(5, 5),
        min_area=500,
        max_area=50000,
        use_yolo=True,
        yolo_path=None,
        conf_thresh=0.30,
    ):
        self.canny_low = canny_low
        self.canny_high = canny_high
        self.morph_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, morph_kernel
        )
        self.min_area = min_area
        self.max_area = max_area
        self.conf_thresh = conf_thresh

        self.use_yolo = use_yolo and YOLO_AVAILABLE
        self.yolo_model = None

        if self.use_yolo:
            if yolo_path is None:
                default_path = Path(__file__).resolve().parent.parent / "models" / "best.pt"
                yolo_path = default_path

            yolo_path = Path(yolo_path)
            if yolo_path.exists():
                try:
                    self.yolo_model = YOLO(str(yolo_path))
                    print(f"[INFO] YOLO Model dimuat: {yolo_path.name}")
                except Exception as e:
                    print(f"[WARN] Gagal memuat model YOLO: {e}. Beralih ke metode klasik.")
                    self.use_yolo = False
            else:
                self.use_yolo = False

    def detect_edges(self, image):
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, self.canny_low, self.canny_high)
        return edges

    def find_contours(self, edge_image):
        dilated = cv2.dilate(edge_image, self.morph_kernel, iterations=2)
        closed = cv2.morphologyEx(dilated, cv2.MORPH_CLOSE, self.morph_kernel)

        contours, hierarchy = cv2.findContours(
            closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        filtered = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if self.min_area < area < self.max_area:
                filtered.append(cnt)

        return filtered, closed

    @staticmethod
    def _boxes_overlap(box_xyxy, other_boxes):
        bx1, by1, bx2, by2 = box_xyxy
        for (ox1, oy1, ox2, oy2) in other_boxes:
            if not (bx2 < ox1 or bx1 > ox2 or by2 < oy1 or by1 > oy2):
                return True
        return False

    @staticmethod
    def _is_valid_road_detection(x1, real_y1, x2, real_y2, w, h, damage_type, conf):
        box_w = max(1, x2 - x1)
        x_center_norm = (x1 + x2) / (2.0 * w)
        y_center_norm = (real_y1 + real_y2) / (2.0 * h)

        if w > h:
            in_center_lane = (0.22 <= x_center_norm <= 0.78)
            top_cutoff = 0.32 if (in_center_lane and damage_type == "lubang" and conf >= 0.38) else 0.38
        else:
            top_cutoff = 0.20

        if y_center_norm < top_cutoff or y_center_norm > 0.88:
            return False

        if real_y2 > int(h * 0.90) and box_w > int(w * 0.30):
            return False

        if damage_type == "open_manhole" and conf < 0.35:
            return False

        return True

    def _detect_muddy_potholes(self, image, yolo_pothole_coords):
        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV) if len(image.shape) == 3 else None

        roi_top = int(h * 0.36) if w > h else int(h * 0.32)
        roi_bot = int(h * 0.90)
        if roi_bot <= roi_top:
            return []

        roi = gray[roi_top:roi_bot, :]
        rh, rw = roi.shape
        blur = cv2.GaussianBlur(roi, (5, 5), 0)
        f32 = blur.astype(np.float32)

        m1 = cv2.boxFilter(f32, -1, (9, 9))
        m2 = cv2.boxFilter(f32 * f32, -1, (9, 9))
        loc_std = np.sqrt(np.maximum(0, m2 - m1 * m1))
        bg = cv2.GaussianBlur(f32, (121, 121), 0)

        smooth = (loc_std < 3.6).astype(np.uint8) * 255
        if hsv is not None:
            smooth[hsv[roi_top:roi_bot, :, 1] > 45] = 0
        smooth = cv2.morphologyEx(smooth, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        smooth = cv2.morphologyEx(smooth, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        contours, _ = cv2.findContours(smooth, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        found = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if not (1000 < area < 30000):
                continue

            x, y, bw, bh = cv2.boundingRect(cnt)
            if x < int(rw * 0.08) or (x + bw) > int(rw * 0.92) or y < int(rh * 0.04):
                continue
            ar = bw / max(1, bh)
            if ar > 5.0 or ar < 0.4:
                continue

            pool_mean = float(blur[y:y + bh, x:x + bw].mean())
            if pool_mean < 100:
                continue

            mask_pool = np.zeros((rh, rw), dtype=np.uint8)
            cv2.drawContours(mask_pool, [cnt], -1, 255, -1)
            if float(loc_std[mask_pool > 0].mean()) > 3.5:
                continue

            ex1 = max(0, x - int(bw * 0.25))
            ex2 = min(rw, x + bw + int(bw * 0.25))
            ey1 = max(0, y - max(24, int(bh * 1.2)))
            ey2 = min(rh, y + bh + int(bh * 0.22))
            fy1, fy2 = ey1 + roi_top, ey2 + roi_top

            if fy2 > int(h * 0.89) and (ex2 - ex1) > int(w * 0.30):
                continue
            if (fy1 + fy2) / (2.0 * h) > 0.86 or y <= ey1 + 6:
                continue

            if hsv is not None and float(hsv[fy1:fy2, ex1:ex2, 1].mean()) > 45:
                continue

            top_std = float(loc_std[ey1:y, ex1:ex2].mean())
            top_dark = float(((bg[ey1:y, ex1:ex2] - f32[ey1:y, ex1:ex2]) > 25).mean())
            p10_drop = pool_mean - float(np.percentile(blur[ey1:ey2, ex1:ex2], 10))

            if top_std >= 15.2 and top_dark >= 0.22 and p10_drop >= 56.0:
                box_xyxy = (ex1, fy1, ex2, fy2)
                if self._boxes_overlap(box_xyxy, yolo_pothole_coords):
                    continue

                gbw, gbh = ex2 - ex1, fy2 - fy1
                full_area = float(gbw * gbh)
                cnt_box = np.array([
                    [[ex1, fy1]], [[ex2, fy1]], [[ex2, fy2]], [[ex1, fy2]]
                ], dtype=np.int32)
                m_conf = round(min(0.85, 0.58 + min(0.25, top_dark)), 2)

                found.append((box_xyxy, {
                    "contour": cnt_box,
                    "bbox": (ex1, fy1, gbw, gbh),
                    "area": full_area,
                    "perimeter": float(2 * (gbw + gbh)),
                    "hull_area": full_area,
                    "yolo_damage_type": "lubang",
                    "yolo_confidence": m_conf,
                    "yolo_raw_class": "lubang_keruh",
                }))
        return found

    def detect_damage(self, image):
        edges = self.detect_edges(image)
        h, w = image.shape[:2]
        damage_regions = []
        yolo_boxes_coords = []
        yolo_pothole_coords = []

        if self.use_yolo and self.yolo_model is not None:
            try:
                y_offset = 0
                inference_img = image
                if h > w:
                    y_offset = int(h * 0.35)
                    inference_img = image[y_offset:h, 0:w]

                results = self.yolo_model.predict(
                    source=inference_img,
                    conf=self.conf_thresh,
                    verbose=False,
                    imgsz=640,
                )

                class_mapping = {
                    "pothole": "lubang",
                    "cracks": "retak",
                    "tidak rata": "tidak rata",
                }

                if results and len(results) > 0:
                    for box in results[0].boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        conf = float(box.conf[0])
                        cls_id = int(box.cls[0])
                        raw_cname = self.yolo_model.names.get(cls_id, "unknown")
                        damage_type = class_mapping.get(raw_cname, "lubang")

                        real_y1 = y1 + y_offset
                        real_y2 = y2 + y_offset

                        if not self._is_valid_road_detection(x1, real_y1, x2, real_y2, w, h, damage_type, conf):
                            continue

                        box_w = max(1, x2 - x1)
                        box_h = max(1, real_y2 - real_y1)
                        area = float(box_w * box_h)
                        perimeter = float(2 * (box_w + box_h))

                        cnt = np.array([
                            [[x1, real_y1]],
                            [[x2, real_y1]],
                            [[x2, real_y2]],
                            [[x1, real_y2]]
                        ], dtype=np.int32)

                        damage_regions.append({
                            "contour": cnt,
                            "bbox": (x1, real_y1, box_w, box_h),
                            "area": area,
                            "perimeter": perimeter,
                            "hull_area": area,
                            "yolo_damage_type": damage_type,
                            "yolo_confidence": conf,
                            "yolo_raw_class": raw_cname,
                        })
                        coords = (x1, real_y1, x2, real_y2)
                        yolo_boxes_coords.append(coords)
                        if damage_type == "lubang":
                            yolo_pothole_coords.append(coords)

            except Exception as e:
                print(f"[WARN] YOLO error: {e}. Fallback ke Canny.")

        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            blurred_p = cv2.GaussianBlur(gray, (7, 7), 0)
            roi_top = int(h * 0.38) if w > h else int(h * 0.15)
            roi_bottom = int(h * 0.90)
            roi_gray = blurred_p[roi_top:roi_bottom, :]

            _, bright_mask = cv2.threshold(roi_gray, 145, 255, cv2.THRESH_BINARY)
            kernel_p = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
            closed_p = cv2.morphologyEx(bright_mask, cv2.MORPH_CLOSE, kernel_p, iterations=2)
            p_contours, _ = cv2.findContours(closed_p, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            roi_h, roi_w = roi_gray.shape
            for cnt in p_contours:
                p_area = cv2.contourArea(cnt)
                if 4000 < p_area < 50000:
                    rx, ry, bw, bh = cv2.boundingRect(cnt)
                    if rx < int(roi_w * 0.05) or (rx + bw) > int(roi_w * 0.95):
                        continue
                    if ry < int(roi_h * 0.03) or (ry + bh) > int(roi_h * 0.97):
                        continue

                    gx = rx
                    gy = ry + roi_top

                    inside_mask = np.zeros(roi_gray.shape, dtype=np.uint8)
                    cv2.drawContours(inside_mask, [cnt], -1, 255, -1)
                    dilated_mask = cv2.dilate(inside_mask, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))
                    border_mask = cv2.subtract(dilated_mask, inside_mask)
                    contrast = cv2.mean(roi_gray, mask=inside_mask)[0] - cv2.mean(roi_gray, mask=border_mask)[0]

                    if contrast > 30 and not self._boxes_overlap((gx, gy, gx + bw, gy + bh), yolo_pothole_coords):
                        hull = cv2.convexHull(cnt)
                        hull_area = cv2.contourArea(hull)
                        p_perimeter = cv2.arcLength(cnt, closed=True)

                        cnt_offset = cnt.copy()
                        cnt_offset[:, :, 1] += roi_top

                        p_conf = round(min(0.92, 0.70 + (contrast / 100.0) * 0.3), 2)
                        damage_regions.append({
                            "contour": cnt_offset,
                            "bbox": (gx, gy, bw, bh),
                            "area": p_area,
                            "perimeter": p_perimeter,
                            "hull_area": hull_area,
                            "yolo_damage_type": "lubang",
                            "yolo_confidence": p_conf,
                            "yolo_raw_class": "lubang_tergenang",
                        })
                        coords = (gx, gy, gx + bw, gy + bh)
                        yolo_pothole_coords.append(coords)
                        yolo_boxes_coords.append(coords)
        except Exception:
            pass

        try:
            for box_xyxy, det in self._detect_muddy_potholes(image, yolo_pothole_coords):
                damage_regions.append(det)
                yolo_pothole_coords.append(box_xyxy)
                yolo_boxes_coords.append(box_xyxy)
        except Exception:
            pass

        try:
            contours, edge_map = self.find_contours(edges)
            min_uneven_area = 15000 if self.use_yolo else 8000
            for cnt in contours:
                x, y, bw, bh = cv2.boundingRect(cnt)
                area = cv2.contourArea(cnt)
                if area < min_uneven_area:
                    continue

                if y < int(h * 0.35) or (y + bh) > int(h * 0.92):
                    continue

                hull = cv2.convexHull(cnt)
                hull_area = cv2.contourArea(hull)
                solidity = area / hull_area if hull_area > 0 else 1.0
                extent = area / (bw * bh) if (bw * bh) > 0 else 1.0

                if solidity < 0.65 and extent < 0.50 and bw > 60 and bh > 40:
                    if not self._boxes_overlap((x, y, x + bw, y + bh), yolo_boxes_coords):
                        perimeter = cv2.arcLength(cnt, closed=True)
                        damage_regions.append({
                            "contour": cnt,
                            "bbox": (x, y, bw, bh),
                            "area": area,
                            "perimeter": perimeter,
                            "hull_area": hull_area,
                            "yolo_damage_type": "tidak_rata",
                            "yolo_confidence": round(min(0.85, 0.5 + (1 - solidity) * 0.4), 2),
                            "yolo_raw_class": "tidak_rata",
                        })
        except Exception:
            pass

        return damage_regions, edges
