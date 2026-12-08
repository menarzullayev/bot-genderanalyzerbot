"""Manual helper: list Gemini models for GEMINI_API_KEY. Not a pytest test; run by hand."""

import asyncio
import os

import aiohttp
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"


async def list_models() -> None:
    print("--- Mavjud Gemini Modellari Ro'yxati ---")
    if not GEMINI_API_KEY:
        print("Xatolik: GEMINI_API_KEY topilmadi!")
        return

    try:
        async with (
            aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session,
            session.get(MODELS_URL, headers={"x-goog-api-key": GEMINI_API_KEY}) as resp,
        ):
            if resp.status >= 400:
                print(f"Xatolik: HTTP {resp.status}")
                return
            payload = await resp.json()

        print(f"{'Model Nomi':<40} | {'Display Name'}")
        print("-" * 60)
        for model in payload.get("models", []):
            print(f"{model.get('name', ''):<40} | {model.get('displayName', '')}")

    except (aiohttp.ClientError, TimeoutError, ValueError) as e:
        print(f"Xatolik: {e}")


if __name__ == "__main__":
    asyncio.run(list_models())
