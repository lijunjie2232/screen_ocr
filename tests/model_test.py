import base64
import httpx
import asyncio
import json


async def test_model_async(image_path, model_name="glm-ocr:q8_0"):
    # 1. Read and encode the image
    with open(image_path, "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode("utf-8")

    # 2. Define endpoint and payload
    url = "http://127.0.0.1:11434/v1/chat/completions"
    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": f"data:image/png;base64,{encoded_image}",
                    },
                    {"type": "text", "text": "Text Recognition:"},
                ],
                "stream": False,
            }
        ],
    }

    # 3. Send request asynchronously
    async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            print("Model Response:")
            print(result["choices"][0]["message"]["content"])

        except httpx.HTTPStatusError as e:
            print(f"Server Error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            print(f"An error occurred: {e}")


if __name__ == "__main__":
    asyncio.run(test_model_async("tests/test.png"))
