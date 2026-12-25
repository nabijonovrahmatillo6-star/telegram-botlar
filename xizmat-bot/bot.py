"""“Soyabon” kafesi — Telegram xizmat boti (aiogram 3).

Talablar bo'yicha imkoniyatlar:
- 18-mavzudagi buyruq handler'lari: /start, /narxlar, /vaqt, /nom, /manzil,
  /ish_vaqti, /menu, /sorovnoma, /bekor (va /cancel), /help.
- Token os.getenv("BOT_TOKEN") orqali olinadi (kodda token yozilmagan).
- Reply tugmalar (KeyboardButton) — 6 ta asosiy tugma.
- URL tugma (url= bilan InlineKeyboardButton) — Google Maps xarita havolasi.
- 3 savolli inline so'rovnoma (har bir @dp.callback_query handler'ida callback.answer()).
- So'rovnoma yakunida rahmat xabari va chegirma kodi (SOYABON15).
- Telefon raqam hech qayerda so'ralmaydi va ko'rsatilmaydi.
"""

from __future__ import annotations

import asyncio
import html
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

# =============================================================================
# SOZLAMALAR (“Soyabon” kafesi)
# =============================================================================

CAFE_NAME = "Soyabon"
CAFE_DESCRIPTION = "Issiq taomlar, yangi damlangan ichimliklar va qulay muhit."
CAFE_ADDRESS = "Toshkent sh., Shayxontohur tumani, Navoiy ko'chasi, 18-uy (namuna manzil)"
CAFE_LANDMARK = "Mo'ljal: Markaziy xiyobon yonida"
CAFE_LAT = 41.321048
CAFE_LON = 69.256903
CAFE_MAP_URL = f"https://maps.google.com/?q={CAFE_LAT},{CAFE_LON}"

OPEN_HOUR = 9
CLOSE_HOUR = 22
TASHKENT_TZ = timezone(timedelta(hours=5))

SURVEY_PROMO_CODE = "SOYABON15"
SURVEY_DISCOUNT_PERCENT = 15

# Reply tugmalar matnlari
BTN_MENU = "📋 Menyu"
BTN_SURVEY = "📝 So'rovnoma"
BTN_NAME = "🏷 Nomi"
BTN_ADDRESS = "📍 Manzil"
BTN_HOURS = "⏰ Ish vaqti"
BTN_HELP = "📖 Yordam"

# Menyu ma'lumotlari (“Soyabon” kafesi)
MENU_SECTIONS: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "taom": (
        "🍽 Taomlar",
        [
            ("Toshkent oshi", "38 000 so'm"),
            ("Manti (4 dona)", "32 000 so'm"),
            ("Lag'mon", "35 000 so'm"),
            ("Mastava", "28 000 so'm"),
            ("Tovuqli lavash", "30 000 so'm"),
            ("Somsa (go'shtli)", "12 000 so'm"),
        ],
    ),
    "ichimlik": (
        "🥤 Ichimliklar",
        [
            ("Ko'k choy (choynak)", "10 000 so'm"),
            ("Qora choy (limonli)", "12 000 so'm"),
            ("Kapuchino", "24 000 so'm"),
            ("Amerikano", "20 000 so'm"),
            ("Limonad (uy usulida)", "18 000 so'm"),
            ("Ayron", "9 000 so'm"),
        ],
    ),
}

# Inline so'rovnoma variantlari
SURVEY_Q1_OPTIONS: dict[str, str] = {
    "5": "⭐ 5 — A'lo",
    "4": "🙂 4 — Yaxshi",
    "3": "😐 3 — O'rtacha",
    "2": "🙁 2 — Yaxshilash kerak",
}

SURVEY_Q2_OPTIONS: dict[str, str] = {
    "taom": "🍽 Taomlar",
    "ichimlik": "🥤 Ichimliklar",
    "ikkalasi": "✨ Ikkalasi ham",
}

SURVEY_Q3_OPTIONS: dict[str, str] = {
    "albatta": "✅ Albatta!",
    "balki": "👍 Balki",
    "oylab": "🤔 Hali o'ylab ko'raman",
}

# Foydalanuvchilarning so'rovnoma javoblari
survey_answers: dict[int, dict[str, str]] = {}

dp = Dispatcher()


# =============================================================================
# YORDAMCHI FUNKSIYALAR
# =============================================================================


def load_env_file(env_path: Path | None = None) -> None:
    """Agar mavjud bo'lsa, .env fayldan o'zgaruvchilarni yuklaydi."""
    path = env_path or (Path(__file__).resolve().parent / ".env")
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def get_open_status(now: datetime | None = None) -> tuple[bool, str]:
    """Toshkent vaqti bo'yicha ochiq/yopiq holatni qaytaradi."""
    local_now = now.astimezone(TASHKENT_TZ) if now else datetime.now(TASHKENT_TZ)
    time_str = local_now.strftime("%H:%M")
    if OPEN_HOUR <= local_now.hour < CLOSE_HOUR:
        return True, f"🟢 Hozir <b>ochiq</b> ({time_str}). {CLOSE_HOUR:02d}:00 gacha ishlaymiz."
    return False, f"🔴 Hozir <b>yopiq</b> ({time_str}). {OPEN_HOUR:02d}:00 dan ochilamiz."


def format_full_menu() -> str:
    """Barcha menyu bo'limlarini HTML matn qilib tayyorlaydi."""
    lines = [f"📋 <b>“{html.escape(CAFE_NAME)}” menyusi</b>"]
    for title, items in MENU_SECTIONS.values():
        lines.append(f"\n<b>{title}</b>")
        for name, price in items:
            lines.append(f"• {name} — <b>{price}</b>")
    return "\n".join(lines)


def format_prices_text() -> str:
    """/narxlar buyrug'i uchun narxlar ro'yxati."""
    lines = [f"💰 <b>“{html.escape(CAFE_NAME)}” narxlari:</b>"]
    for title, items in MENU_SECTIONS.values():
        lines.append(f"\n<b>{title}</b>")
        for name, price in items:
            lines.append(f"• {name} — <b>{price}</b>")
    return "\n".join(lines)


def format_survey_summary(user_id: int) -> str:
    """So'rovnoma yakunidagi rahmat va chegirma kodi matni."""
    answers = survey_answers.get(user_id, {})
    q1 = answers.get("q1", "Belgilanmagan")
    q2 = answers.get("q2", "Belgilanmagan")
    q3 = answers.get("q3", "Belgilanmagan")
    return (
        "🎉 <b>So'rovnomada qatnashganingiz uchun katta rahmat!</b>\n\n"
        "Sizning javoblaringiz:\n"
        f"1️⃣ Baho: {html.escape(q1)}\n"
        f"2️⃣ Sevimli bo'lim: {html.escape(q2)}\n"
        f"3️⃣ Tavsiya qilish: {html.escape(q3)}\n\n"
        f"🎁 <b>Sizga {SURVEY_DISCOUNT_PERCENT}% chegirma kodi:</b> "
        f"<code>{SURVEY_PROMO_CODE}</code>\n"
        "Keyingi zakazingizda ushbu kodni ko'rsating!"
    )


# =============================================================================
# KLAVIATURALAR (Reply va Inline)
# =============================================================================


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Chat pastida chiqadigan reply tugmalar (6 ta KeyboardButton)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_MENU), KeyboardButton(text=BTN_SURVEY)],
            [KeyboardButton(text=BTN_NAME), KeyboardButton(text=BTN_ADDRESS)],
            [KeyboardButton(text=BTN_HOURS), KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Kerakli bo'limni tanlang...",
    )


def map_inline_keyboard() -> InlineKeyboardMarkup:
    """Manzil uchun Google Maps URL tugmasi (url= bilan)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗺 Xaritada ochish",
                    url=CAFE_MAP_URL,
                )
            ]
        ]
    )


def survey_q1_keyboard() -> InlineKeyboardMarkup:
    """So'rovnoma 1-savoli inline tugmalari."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=f"q1:{key}")]
            for key, label in SURVEY_Q1_OPTIONS.items()
        ]
    )


def survey_q2_keyboard() -> InlineKeyboardMarkup:
    """So'rovnoma 2-savoli inline tugmalari."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=f"q2:{key}")]
            for key, label in SURVEY_Q2_OPTIONS.items()
        ]
    )


def survey_q3_keyboard() -> InlineKeyboardMarkup:
    """So'rovnoma 3-savoli inline tugmalari."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=f"q3:{key}")]
            for key, label in SURVEY_Q3_OPTIONS.items()
        ]
    )


def survey_done_keyboard() -> InlineKeyboardMarkup:
    """So'rovnoma oxiridagi tugmalar (URL tugma + qayta boshlash)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗺 Xaritada ochish",
                    url=CAFE_MAP_URL,
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔄 So'rovnomani qayta boshlash",
                    callback_data="survey:restart",
                )
            ],
        ]
    )


# =============================================================================
# 18-MAVZU BUYRUQ HANDLER'LARI
# =============================================================================


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    guest_name = html.escape(message.from_user.first_name) if message.from_user else "Mehmon"
    _, status_line = get_open_status()
    text = (
        f"Assalomu alaykum, <b>{guest_name}</b>!\n"
        f"<b>“{html.escape(CAFE_NAME)}”</b> kafesiga xush kelibsiz!\n"
        f"<i>{html.escape(CAFE_DESCRIPTION)}</i>\n\n"
        f"{status_line}\n\n"
        "Asosiy buyruqlar:\n"
        "• /narxlar — taom va ichimlik narxlari\n"
        "• /vaqt — ish vaqti\n"
        "• /nom — kafe nomi\n"
        "• /manzil — manzil va xarita\n"
        "• /menu — to'liq menyu\n"
        "• /sorovnoma — qisqa so'rovnoma va chegirma kodi"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.message(Command("narxlar"))
async def cmd_narxlar(message: Message) -> None:
    await message.answer(format_prices_text(), reply_markup=main_menu_keyboard())


@dp.message(Command("vaqt"))
async def cmd_vaqt(message: Message) -> None:
    _, status_line = get_open_status()
    text = (
        f"⏰ <b>“{html.escape(CAFE_NAME)}” ish vaqti:</b>\n"
        f"Har kuni: <b>{OPEN_HOUR:02d}:00 – {CLOSE_HOUR:02d}:00</b>\n\n"
        f"{status_line}"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.message(Command("help"))
@dp.message(F.text == BTN_HELP)
async def cmd_help(message: Message) -> None:
    text = (
        f"📖 <b>“{html.escape(CAFE_NAME)}” buyruqlar ro'yxati:</b>\n\n"
        "/start — Botni ishga tushirish\n"
        "/narxlar — Taom va ichimlik narxlari\n"
        "/vaqt — Ish vaqti va ochiq/yopiq holat\n"
        "/nom — Kafe nomi va tavsifi\n"
        "/manzil — Kafe manzili va xarita havolasi\n"
        "/ish_vaqti — Ish vaqti (qo'shimcha)\n"
        "/menu — Taomlar va ichimliklar\n"
        "/sorovnoma — Qisqa so'rovnoma va chegirma kodi\n"
        "/bekor — Joriy amalni bekor qilish\n"
        "/help — Barcha buyruqlar ro'yxati"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.message(Command("nom"))
@dp.message(F.text == BTN_NAME)
async def cmd_nom(message: Message) -> None:
    text = (
        f"🏷 <b>Kafe nomi:</b> {html.escape(CAFE_NAME)}\n"
        f"<i>{html.escape(CAFE_DESCRIPTION)}</i>"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.message(Command("manzil", "address"))
@dp.message(F.text == BTN_ADDRESS)
async def cmd_address(message: Message) -> None:
    text = (
        f"📍 <b>“{html.escape(CAFE_NAME)}” manzili:</b>\n"
        f"{html.escape(CAFE_ADDRESS)}\n"
        f"<i>{html.escape(CAFE_LANDMARK)}</i>"
    )
    await message.answer(text, reply_markup=map_inline_keyboard())


@dp.message(Command("ish_vaqti", "hours"))
@dp.message(F.text == BTN_HOURS)
async def cmd_hours(message: Message) -> None:
    _, status_line = get_open_status()
    text = (
        f"⏰ <b>“{html.escape(CAFE_NAME)}” ish vaqti:</b>\n"
        f"Har kuni: <b>{OPEN_HOUR:02d}:00 – {CLOSE_HOUR:02d}:00</b>\n\n"
        f"{status_line}"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.message(Command("menu"))
@dp.message(F.text == BTN_MENU)
async def cmd_menu(message: Message) -> None:
    await message.answer(format_full_menu(), reply_markup=main_menu_keyboard())


@dp.message(Command("bekor", "cancel"))
async def cmd_cancel(message: Message) -> None:
    if message.from_user:
        survey_answers.pop(message.from_user.id, None)
    await message.answer(
        "Bekor qilindi. Kerakli bo'limni tanlang.",
        reply_markup=main_menu_keyboard(),
    )


# =============================================================================
# INLINE SO'ROVNOMA (3 ta savol + yakunda rahmat va chegirma kodi)
# =============================================================================


@dp.message(Command("sorovnoma", "survey"))
@dp.message(F.text == BTN_SURVEY)
async def cmd_survey(message: Message) -> None:
    if message.from_user:
        survey_answers[message.from_user.id] = {}
    text = (
        "📝 <b>Qisqa so'rovnoma (1/3)</b>\n\n"
        f"“{html.escape(CAFE_NAME)}” kafesi xizmat sifatiga necha baho berasiz?\n"
        f"<i>Oxirida sizni {SURVEY_DISCOUNT_PERCENT}% chegirma kodi kutmoqda!</i>"
    )
    await message.answer(text, reply_markup=survey_q1_keyboard())


@dp.callback_query(F.data == "survey:restart")
async def cb_survey_restart(callback: CallbackQuery) -> None:
    await callback.answer("So'rovnoma qayta boshlandi!")
    survey_answers[callback.from_user.id] = {}
    text = (
        "📝 <b>Qisqa so'rovnoma (1/3)</b>\n\n"
        f"“{html.escape(CAFE_NAME)}” kafesi xizmat sifatiga necha baho berasiz?\n"
        f"<i>Oxirida sizni {SURVEY_DISCOUNT_PERCENT}% chegirma kodi kutmoqda!</i>"
    )
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=survey_q1_keyboard())


@dp.callback_query(F.data.startswith("q1:"))
async def cb_survey_q1(callback: CallbackQuery) -> None:
    key = (callback.data or "").split(":", 1)[1]
    label = SURVEY_Q1_OPTIONS.get(key)
    if not label:
        await callback.answer("Noto'g'ri tanlov.", show_alert=True)
        return

    survey_answers.setdefault(callback.from_user.id, {})["q1"] = label
    await callback.answer("Javob qabul qilindi!")

    text = (
        "📝 <b>Qisqa so'rovnoma (2/3)</b>\n\n"
        "Sizga qaysi bo'lim ko'proq yoqadi?"
    )
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=survey_q2_keyboard())


@dp.callback_query(F.data.startswith("q2:"))
async def cb_survey_q2(callback: CallbackQuery) -> None:
    key = (callback.data or "").split(":", 1)[1]
    label = SURVEY_Q2_OPTIONS.get(key)
    if not label:
        await callback.answer("Noto'g'ri tanlov.", show_alert=True)
        return

    survey_answers.setdefault(callback.from_user.id, {})["q2"] = label
    await callback.answer("Javob qabul qilindi!")

    text = (
        "📝 <b>Qisqa so'rovnoma (3/3)</b>\n\n"
        f"“{html.escape(CAFE_NAME)}” kafesini do'stlaringizga tavsiya qilasizmi?"
    )
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=survey_q3_keyboard())


@dp.callback_query(F.data.startswith("q3:"))
async def cb_survey_q3(callback: CallbackQuery) -> None:
    key = (callback.data or "").split(":", 1)[1]
    label = SURVEY_Q3_OPTIONS.get(key)
    if not label:
        await callback.answer("Noto'g'ri tanlov.", show_alert=True)
        return

    survey_answers.setdefault(callback.from_user.id, {})["q3"] = label
    await callback.answer("Rahmat! Chegirma kodingiz tayyor!")

    summary_text = format_survey_summary(callback.from_user.id)
    if isinstance(callback.message, Message):
        await callback.message.edit_text(summary_text, reply_markup=survey_done_keyboard())


@dp.message()
async def handle_fallback(message: Message) -> None:
    await message.answer(
        "Iltimos, pastdagi tugmalardan yoki /help buyrug'idan foydalaning.",
        reply_markup=main_menu_keyboard(),
    )


# =============================================================================
# ISHGA TUSHIRISH
# =============================================================================


async def set_bot_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="narxlar", description="Taom va ichimlik narxlari"),
        BotCommand(command="vaqt", description="Ish vaqti va holat"),
        BotCommand(command="nom", description="Kafe nomi va tavsifi"),
        BotCommand(command="manzil", description="Kafe manzili va xarita"),
        BotCommand(command="menu", description="Taomlar va ichimliklar"),
        BotCommand(command="sorovnoma", description="Qisqa so'rovnoma va chegirma kodi"),
        BotCommand(command="bekor", description="Joriy amalni bekor qilish"),
        BotCommand(command="help", description="Barcha buyruqlar ro'yxati"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    load_env_file()
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or token == "bu_yerga_bot_tokeningizni_yozing":
        raise SystemExit(
            "Xatolik: BOT_TOKEN topilmadi. "
            "xizmat-bot/.env faylini yarating va BOT_TOKEN=... qiymatini kiriting."
        )

    bot = Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await set_bot_commands(bot)
    logging.info("“%s” boti ishga tushdi.", CAFE_NAME)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
