import asyncio
import os

from dotenv import load_dotenv
from pyrogram import Client
from pyrogram.errors import FloodWait

from gender_analyzer.infrastructure.database import db

load_dotenv()

API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
SESSION_NAME = os.getenv("SESSION_NAME", "gender_analyzer_session")


class Scraper:
    def __init__(self) -> None:
        self.app = Client(
            SESSION_NAME,
            api_id=API_ID,
            api_hash=API_HASH,
            workdir=".",
            no_updates=True,  # Fon xabarlarini o'chirib qo'yamiz
        )

    async def collect_members(self, chat_identifier: str) -> tuple[int | None, str | None]:
        """Kanal yoki guruh a'zolarini yig'ish"""
        try:
            # chat_identifier'ni tozalash (agar t.me link bo'lsa)
            clean_id = chat_identifier.replace("https://t.me/", "").replace("t.me/", "")

            chat = await self.app.get_chat(clean_id)
            # Chat | None: a missing chat raises here, as it did before typing.
            chat_id = chat.id  # type: ignore[union-attr]
            print(f"Skenaralash boshlandi: {chat.title} ({chat_id})")  # type: ignore[union-attr]

            count = 0
            async for member in self.app.get_chat_members(chat_id):  # type: ignore[arg-type]  # pyrogram stub
                user = member.user
                if not user or user.is_bot:
                    continue

                db.add_or_update_member(
                    user_id=user.id,
                    chat_id=chat_id,  # type: ignore[arg-type]  # chat_id is set above
                    first_name=user.first_name,
                    last_name=user.last_name,
                    username=user.username,
                    is_deleted=bool(user.is_deleted),
                )
                count += 1
                if count % 100 == 0:
                    print(f"{count} ta a'zo yozildi...")

            return chat_id, chat.title  # type: ignore[union-attr]

        except FloodWait as e:
            print(f"FloodWait: {e.value} soniya kutilmoqda...")
            await asyncio.sleep(e.value)  # type: ignore[arg-type]  # FloodWait.value is typed Optional
            return await self.collect_members(chat_identifier)
        except Exception as e:
            print(f"Skraperda xatolik: {e}")
            return None, None


scraper = Scraper()
