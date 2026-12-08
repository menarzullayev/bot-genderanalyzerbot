import asyncio
import sys

from gender_analyzer.infrastructure.observability.cli import run_cli
from gender_analyzer.infrastructure.observability.logging import configure_logging
from gender_analyzer.modules.analysis.application.analyzer import GEMINI_API_KEY, Analyzer
from gender_analyzer.modules.analysis.infrastructure.gemini_client import GeminiClient
from gender_analyzer.modules.reporting.application.reporter import reporter
from gender_analyzer.modules.scraping.application.scraper import scraper

analyzer = Analyzer(GeminiClient(GEMINI_API_KEY or ""))


async def main() -> None:
    print("=== Telegram Gender Analyzer Bot ===")

    chat_input = input("Analiz qilinadigan kanal yoki guruh username/linkini kiriting: ")  # noqa: ASYNC250 - interactive start-up prompt, before the event loop does work
    if not chat_input:
        print("Xatolik: Link kiritilmadi.")
        return

    # Yagona sessiya ochish
    async with scraper.app:
        # 1. A'zolarni yig'ish
        print("\n[1/3] A'zolar ro'yxati yig'ilmoqda...")
        chat_id, chat_title = await scraper.collect_members(chat_input)

        if not chat_id:
            print("Xatolik: Kanal ma'lumotlarini olib bo'lmadi.")
            return

        # 2. AI Tahlil
        print(f"\n[2/3] Gemini AI yordamida jinsni aniqlash boshlandi... ({chat_title})")
        await analyzer.analyze_chat_members(chat_id)

        # 3. Hisobot tayyorlash
        print("\n[3/3] Hisobot va grafiklar tayyorlanmoqda...")
        text_report, img_path = reporter.generate_report(chat_id, chat_title)  # type: ignore[arg-type]  # title may be None

        print("\n" + "=" * 30)
        print(text_report)
        print("=" * 30)
        print(f"\nDiagramma saqlandi: {img_path}")
        print("\nIsh yakunlandi!")


def _cli(argv: list[str]) -> int:
    configure_logging()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTo'xtatildi.")
    except Exception as e:
        print(f"\nKutilmagan xatolik: {e}")
    return 0


if __name__ == "__main__":  # pragma: no cover - entry guard; run_cli is tested through _cli
    sys.exit(run_cli(_cli, sys.argv[1:]))
