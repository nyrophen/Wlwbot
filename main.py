import asyncio
from collections import defaultdict
from os import getenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = getenv("BOT_TOKEN")
TARGET_CHANNEL_ID = "@testrepostovwlw"  # Замени на ID своего канала (или "@username_kanala")
ALBUM_FLUSH_DELAY = 0.6

if not BOT_TOKEN:
    raise ValueError("Не найден BOT_TOKEN в файле .env")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

album_buffers: dict[str, list[Message]] = defaultdict(list)
album_tasks: dict[str, asyncio.Task] = {}


async def flush_album(media_group_id: str, user_chat_id: int):
    try:
        await asyncio.sleep(ALBUM_FLUSH_DELAY)
        messages = album_buffers.pop(media_group_id, [])
        album_tasks.pop(media_group_id, None)

        if not messages:
            return

        messages.sort(key=lambda m: m.message_id)

        for msg in messages:
            await bot.forward_message(
                chat_id=TARGET_CHANNEL_ID,
                from_chat_id=msg.chat.id,
                message_id=msg.message_id,
            )

        await bot.send_message(
            chat_id=user_chat_id,
            text=f"Альбом ({len(messages)} шт.) переслан в канал.",
        )
    except asyncio.CancelledError:
        raise


@dp.message(F.media_group_id & (F.photo | F.video | F.animation | F.audio | F.document))
async def handle_album_item(message: Message):
    group_id = message.media_group_id
    assert group_id is not None

    album_buffers[group_id].append(message)

    existing_task = album_tasks.get(group_id)
    if existing_task and not existing_task.done():
        existing_task.cancel()

    album_tasks[group_id] = asyncio.create_task(
        flush_album(media_group_id=group_id, user_chat_id=message.chat.id)
    )


@dp.message(F.photo | F.video | F.animation | F.voice | F.video_note | F.audio | F.document)
async def handle_single_media(message: Message):
    await bot.forward_message(
        chat_id=TARGET_CHANNEL_ID,
        from_chat_id=message.chat.id,
        message_id=message.message_id,
    )
    await message.answer("Медиапост переслан в канал.")


@dp.message()
async def handle_non_media(message: Message):
    await message.answer(
        "Принимаются только медиапосты или альбомы (фото, видео, голосовые, кружки, аудио, файлы). "
        "Обычный текст не пересылается."
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
