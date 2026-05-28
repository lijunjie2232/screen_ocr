import base64
import io
from typing import Optional

import httpx
from PIL import Image


class OCRClient:
    def __init__(self, server_url: str = "http://localhost:11434"):
        self.server_url = server_url.rstrip("/")
        self.timeout = 120.0

    def set_server_url(self, server_url: str):
        self.server_url = server_url.rstrip("/")

    def check_connection(self) -> bool:
        try:
            response = httpx.get(f"{self.server_url}/health", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False

    def _image_to_base64(self, image: Image.Image) -> str:
        max_size = 4096
        if image.width > max_size or image.height > max_size:
            ratio = min(max_size / image.width, max_size / image.height)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _pil_to_bytes(self, image: Image.Image) -> bytes:
        max_size = 4096
        if image.width > max_size or image.height > max_size:
            ratio = min(max_size / image.width, max_size / image.height)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    async def recognize_text_async(self, image: Image.Image) -> str:
        base64_image = self._image_to_base64(image)

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.server_url}/completion",
                json={
                    "prompt": "[img-0]Extract all text from this image",
                    "images": [base64_image],
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("content", "")

    def recognize_text(self, image: Image.Image) -> str:
        base64_image = self._image_to_base64(image)

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.server_url}/completion",
                json={
                    "prompt": "[img-0]Extract all text from this image",
                    "images": [base64_image],
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("content", "")
