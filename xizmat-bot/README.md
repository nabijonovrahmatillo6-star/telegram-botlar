# xizmat-bot — “Soyabon” kafesi Telegram boti

`aiogram` 3 yordamida yozilgan “Soyabon” kafesi xizmat boti (18-mavzu va 19-mavzu talablari birgalikda bajarilgan).

## Talablar bajarilishi

### 18-mavzu
- Buyruqlar: `/start`, `/narxlar`, `/vaqt` va qo‘shimcha buyruqlar (`/nom`, `/manzil`, `/ish_vaqti`, `/menu`, `/sorovnoma`, `/bekor`, `/help`).
- Token `os.getenv("BOT_TOKEN")` orqali olinadi; kodda token yozilmagan.
- `.env` fayli `.gitignore` ga kiritilgan va GitHub’ga yuklanmagan.
- `set_my_commands()` orqali Telegram **Menu** tugmasiga buyruqlar ro‘yxati qo‘shilgan.

### 19-mavzu
- **Reply tugmalar (`KeyboardButton`)**: 6 ta asosiy tugma (`📋 Menyu`, `📝 So'rovnoma`, `🏷 Nomi`, `📍 Manzil`, `⏰ Ish vaqti`, `📖 Yordam`).
- **URL tugma (`url=`)**: Google Maps xarita havolasi (`InlineKeyboardButton(..., url=...)`).
- **Inline so‘rovnoma**: 3 ta inline savol (`1/3`, `2/3`, `3/3`), har bir `@dp.callback_query` handler’ida `await callback.answer()` chaqiriladi.
- **So‘rovnoma oxiri**: rahmat xabari, javoblar xulosasi va **`SOYABON15`** (15% chegirma kodi).
- Telefon raqam hech qayerda so‘ralmaydi va ko‘rsatilmaydi.

## Ishga tushirish

```powershell
cd xizmat-bot
pip install -r requirements.txt
Copy-Item .env.example .env
# .env ichiga BOT_TOKEN=... qiymatini yozing
python bot.py
```

## Skrinshotlar

### 18-mavzu (2 ta skrinshot)
1. Telegram chatida `/start` javobi va o‘zingiz o‘ylab topgan buyruq (masalan `/nom` yoki `/narxlar`) javobi ko‘rinsin.
2. Shu chatda **Menu** tugmasi bosilgan, buyruqlar ro‘yxati ochilgan va tepada bot logotipi ko‘rinsin.

### 19-mavzu (3 ta skrinshot)
1. `/start` yuborilganda chat pastida reply tugmalar ko‘rinsin.
2. `📝 So'rovnoma` bosilganda 1-savol (`1/3`) inline tugmalari bilan ko‘rinsin.
3. 3 ta savolga javob berilgach rahmat xabari va **`SOYABON15`** chegirma kodi ko‘rinsin.
