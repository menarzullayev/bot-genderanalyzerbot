import asyncio
import json
import os
from typing import Any, Protocol

from dotenv import load_dotenv

from gender_analyzer.infrastructure.database import db
from gender_analyzer.resilience.retry import external_retry

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 50))


class JsonGenerator(Protocol):
    async def generate_json(self, model: str, prompt: str) -> str: ...


@external_retry()
async def _generate(client: JsonGenerator, model: str, prompt: str) -> str:
    """One Gemini call. GeminiError.status 503/429 and network errors are retried (0008.81)."""
    text: str = await client.generate_json(model, prompt)
    return text


class Analyzer:
    def __init__(self, client: JsonGenerator) -> None:
        self.client = client
        self.model_name = "gemini-3.1-flash-lite-preview"

    async def analyze_chat_members(self, chat_id: int) -> None:
        """Hali tahlil qilinmagan a'zolarni paketlab AI ga yuborish"""
        members = db.get_unanalyzed_members(chat_id)
        if not members:
            print("Tahlil qilinmagan yangi a'zolar topilmadi.")
            return

        print(f"Jami {len(members)} ta a'zo tahlil qilinishi kerak.")

        # Batching
        for i in range(0, len(members), BATCH_SIZE):
            batch = members[i : i + BATCH_SIZE]
            await self._process_batch(chat_id, batch)
            print(f"Progress: {min(i + BATCH_SIZE, len(members))}/{len(members)}")
            # RPM limitidan oshib ketmaslik uchun 4 soniya kutamiz
            await asyncio.sleep(4)

    async def _process_batch(self, chat_id: int, batch: list[Any]) -> None:
        """Bitta paketni tahlil qilish (503/429 va tarmoq xatolarida external_retry qayta uradi)"""
        prompt_data = []
        for m in batch:
            prompt_data.append(
                {"uid": m[0], "first": m[1] or "", "last": m[2] or "", "user": m[3] or ""}
            )

        prompt = f"""
        Analyze the following list of Telegram users and determine their gender based on their Name, Surname, and Username.
        Consider cultural contexts. Categories: 'Male', 'Female', or 'Unknown'.
        Input Data: {json.dumps(prompt_data)}
        Return ONLY a JSON object where the key is the 'uid' and the value is the gender.
        """

        try:
            text = await _generate(self.client, self.model_name, prompt)
            results = json.loads(text)
            for user_id, gender in results.items():
                db.update_gender(int(user_id), chat_id, gender)
        except Exception as e:
            print(f"AI tahlilida xatolik: {e}")
