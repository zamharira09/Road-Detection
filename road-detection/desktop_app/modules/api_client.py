import requests
import json
import os
from pathlib import Path
from config import API_BASE_URL, API_TIMEOUT


class APIClient:
    def __init__(self, base_url=None, timeout=None):
        self.base_url = (base_url or API_BASE_URL).rstrip("/")
        self.timeout = timeout or API_TIMEOUT
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "RoadCrackDetection/1.0",
            "Accept": "application/json",
        })

    def _request(self, method, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        kwargs.setdefault("timeout", self.timeout)
        try:
            resp = self.session.request(method, url, **kwargs)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.Timeout:
            return {"error": "Request timeout", "status": "error"}
        except requests.exceptions.ConnectionError:
            return {"error": "Connection failed", "status": "error"}
        except requests.exceptions.HTTPError as e:
            body = e.response.text if e.response is not None else ""
            status_code = e.response.status_code if e.response is not None else 0
            detail = body[:500] if body else str(e)
            return {"error": f"HTTP {status_code}: {detail}", "body": body, "status": "error"}
        except json.JSONDecodeError:
            return {"error": "Invalid response", "status": "error"}

    def create_video(self, filename, original_name, file_size, location=""):
        return self._request("POST", "upload.php", json={
            "action": "create_video",
            "filename": filename,
            "original_name": original_name,
            "file_size": file_size,
            "location": location,
        })

    def upload_detection(self, video_id, detection_data):
        return self._request("POST", "upload.php", json={
            "action": "add_detection",
            "video_id": video_id,
            **detection_data,
        })

    def upload_detections_batch(self, video_id, detections_list):
        return self._request("POST", "upload.php", json={
            "action": "batch_detections",
            "video_id": video_id,
            "detections": detections_list,
        })

    def update_video_status(self, video_id, status):
        return self._request("POST", "upload.php", json={
            "action": "update_status",
            "video_id": video_id,
            "status": status,
        })

    def update_summary(self, video_id, summary_data):
        return self._request("POST", "upload.php", json={
            "action": "update_summary",
            "video_id": video_id,
            **summary_data,
        })

    def upload_image(self, filepath, video_id, frame_number):
        if not Path(filepath).exists():
            return {"error": "File not found", "status": "error"}
        with open(filepath, "rb") as f:
            files = {"image": f}
            data = {"video_id": video_id, "frame_number": frame_number}
            return self._request("POST", "upload.php", files=files, data=data)

    def get_video_results(self, video_id):
        return self._request("GET", "get_results.php", params={"video_id": video_id})

    def get_all_videos(self):
        return self._request("GET", "get_results.php", params={"action": "list"})

    def get_stats(self):
        return self._request("GET", "get_stats.php")

    def health_check(self):
        try:
            resp = self.session.get(f"{self.base_url}/index.php", timeout=5)
            return resp.status_code == 200
        except:
            return False
