"""aiogram 3 bot handler’lari (`/start <token>` hisobni bog‘lash)."""

from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message

from bot.api_client import confirm_telegram_link

router = Router()


@router.message(CommandStart(deep_link=True))
async def handle_start_deep_link(message: Message, command: CommandObject) -> None:
    """`/start <token>` deep-link orqali foydalanuvchi hisobini backend’da bog‘laydi."""
    token = (command.args or "").strip()
    if not token:
        await message.answer(
            "Salom! Hisobingizni bog‘lash uchun NavbatGo’dan olingan maxsus havola orqali kiring."
        )
        return

    ok, status_code = await confirm_telegram_link(token=token, chat_id=message.chat.id)
    if ok:
        await message.answer(
            "✅ Hisobingiz bog‘landi! Endi navbatlaringiz haqida xabar olasiz."
        )
    elif status_code == 404:
        await message.answer(
            "❌ Bog‘lash havolasi yaroqsiz yoki eskirgan. Iltimos, yangi havola oling."
        )
    elif status_code == 409:
        await message.answer(
            "⚠️ Bu Telegram hisobi allaqachon boshqa akkauntga bog‘langan."
        )
    else:
        await message.answer(
            "⚠️ Server bilan bog‘lanishda xatolik yuz berdi. Birozdan so‘ng qayta urinib ko‘ring."
        )


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    """Oddiy `/start` buyrug‘iga qisqa yo‘riqnoma qaytaradi."""
    await message.answer(
        "👋 NavbatGo botiga xush kelibsiz!\n\n"
        "Navbatlar haqida xabarnoma olish uchun ilovada /api/v1/telegram/link "
        "orqali maxsus havola olib, shu havolani bosing."
    )
