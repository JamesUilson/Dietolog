import asyncio
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import aiofiles
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery, ChatPermissions, InputMediaPhoto, BufferedInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

# .env faylidan o'qish
load_dotenv()

# Konfiguratsiya
TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID_STR = os.getenv('ADMIN_ID')
GROUP_ID = os.getenv('GROUP_ID')
CARD_NUMBER = os.getenv('CARD_NUMBER')

# Xatolarni oldini olish uchun tekshiruv
if not TOKEN:
    raise ValueError("BOT_TOKEN .env faylida topilmadi")
if not ADMIN_ID_STR:
    raise ValueError("ADMIN_ID .env faylida topilmadi")
if not ADMIN_ID_STR.isdigit():
    raise ValueError(f"ADMIN_ID raqam emas: {ADMIN_ID_STR}")

MAIN_IMAGE = "https://github.com/JamesUilson/Dietolog/blob/main/photo_2025-12-05%2007.51.42.jpeg?raw=true"
PAYMENT_IMAGE = "https://images.unsplash.com/photo-1579621970563-ebec7560ff3e?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80"
HOW_IT_WORKS_IMAGE = "https://images.unsplash.com/photo-1551288049-bebda4e38f71?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80"
ABOUT_GROUP_IMAGE = "https://images.unsplash.com/photo-1552664730-d307ca884978?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80"
SUBSCRIPTION_IMAGE = "https://images.unsplash.com/photo-1554224155-6726b3ff858f?ixlib=rb-4.0.3&auto=format&fit=crop&w=600&q=80"

ADMIN_ID = int(ADMIN_ID_STR)
PAYMENT_AMOUNT = 100000  # 30,000 so'm

# JSON fayllar
USERS_FILE = 'users.json'
PAYMENTS_FILE = 'payments.json'

print(f"🤖 Bot token uzunligi: {len(TOKEN)}")
print(f"👑 Admin ID: {ADMIN_ID}")
print(f"👥 Group ID: {GROUP_ID}")
print(f"💳 Karta raqami: {CARD_NUMBER}")

# Bot va dispatcher
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Fayllarni yuklash funksiyalari
async def load_json(file_path: str) -> dict:
    try:
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            content = await f.read()
            return json.loads(content) if content else {}
    except FileNotFoundError:
        return {}

async def save_json(file_path: str, data: dict):
    async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
        await f.write(json.dumps(data, indent=4, ensure_ascii=False))

async def load_users() -> dict:
    return await load_json(USERS_FILE)

async def save_users(users: dict):
    await save_json(USERS_FILE, users)

async def load_payments() -> dict:
    return await load_json(PAYMENTS_FILE)

async def save_payments(payments: dict):
    await save_json(PAYMENTS_FILE, payments)

# Guruh operatsiyalari funksiyalari
async def manage_group_user(user_id: int, action: str = "unban"):
    """Guruhda foydalanuvchini boshqarish"""
    try:
        if not GROUP_ID or not GROUP_ID.lstrip('-').isdigit():
            print(f"❌ Guruh ID noto'g'ri: {GROUP_ID}")
            return False
        
        group_id_int = int(GROUP_ID)
        
        if action == "kick":
            # Foydalanuvchini guruhdan chiqarish (kick)
            await bot.ban_chat_member(
                chat_id=group_id_int,
                user_id=user_id,
                until_date=datetime.now() + timedelta(seconds=30)  # 30 sekunddan so'ng ban tugaydi
            )
            print(f"✅ {user_id} guruhdan chiqarildi (kick)")
            return True
            
        elif action == "unban":
            # Avval blokdan chiqarish (agar bloklangan bo'lsa)
            try:
                await bot.unban_chat_member(
                    chat_id=group_id_int,
                    user_id=user_id,
                    only_if_banned=True
                )
            except:
                pass  # Agar bloklangan bo'lmasa, hech narsa qilmaymiz
            
            print(f"✅ {user_id} blokdan chiqarildi yoki bloklangan emas edi")
            return True
            
    except Exception as e:
        error_msg = str(e).lower()
        if "user not found" in error_msg or "user not participant" in error_msg:
            print(f"ℹ️ Foydalanuvchi {user_id} guruhda yo'q")
            return True
        elif "not enough rights" in error_msg:
            print(f"❌ Botda yetarli huquqlar yo'q (user_id: {user_id})")
        elif "chat not found" in error_msg:
            print(f"❌ Guruh topilmadi: {GROUP_ID}")
        else:
            print(f"❌ {action} amalida xato (user_id: {user_id}): {e}")
    
    return False

# Yangi dinamik link yaratish
async def create_invite_link(user_id: int, username: str = "foydalanuvchi"):
    """Yangi dinamik kirish linki yaratish"""
    try:
        if not GROUP_ID or not GROUP_ID.lstrip('-').isdigit():
            return None
        
        group_id_int = int(GROUP_ID)
        
        # Yangi link yaratish (1 kun amal qiladi, faqat 1 kishi kira oladi)
        invite_link = await bot.create_chat_invite_link(
            chat_id=group_id_int,
            expire_date=datetime.now() + timedelta(days=1),
            member_limit=1,
            name=f"Obuna uchun: {username}"
        )
        
        print(f"✅ Yangi link yaratildi: {user_id} uchun")
        return invite_link.invite_link
        
    except Exception as e:
        print(f"❌ Link yaratishda xato (user_id: {user_id}): {e}")
        return None

# Tugmalar yaratish funksiyalari
def get_main_menu() -> InlineKeyboardMarkup:
    """Asosiy menyu tugmalari"""
    keyboard = [
        [InlineKeyboardButton(text="💳 To'lov qilish", callback_data="make_payment")],
        [InlineKeyboardButton(text="ℹ️ Bot qanday ishlaydi?", callback_data="how_it_works")],
        [InlineKeyboardButton(text="👥 Guruh haqida", callback_data="about_group")],
        [InlineKeyboardButton(text="📊 Mening obunam", callback_data="my_subscription")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_admin_main_menu() -> InlineKeyboardMarkup:
    """Admin uchun asosiy menyu"""
    keyboard = [
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin_users")],
        [InlineKeyboardButton(text="💰 To'lovlar", callback_data="admin_payments")],
        [InlineKeyboardButton(text="⚙️ Sozlamalar", callback_data="admin_settings")],
        [InlineKeyboardButton(text="🔧 Boshqaruv", callback_data="admin_manage")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_admin_back_menu() -> InlineKeyboardMarkup:
    """Admin uchun ortga qaytish"""
    keyboard = [
        [InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="back_to_admin")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_payment_menu() -> InlineKeyboardMarkup:
    """To'lov menyusi tugmalari"""
    keyboard = [
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_info_menu() -> InlineKeyboardMarkup:
    """Ma'lumot menyusi tugmalari"""
    keyboard = [
        [InlineKeyboardButton(text="⬅️ Asosiy menyu", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_admin_buttons(payment_id: str) -> InlineKeyboardMarkup:
    """Admin uchun tasdiqlash tugmalari"""
    keyboard = [
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"confirm:{payment_id}"),
            InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancel:{payment_id}")
        ],
        [InlineKeyboardButton(text="📊 To'lovlar tarixi", callback_data="payment_history")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

# Start komandasi
@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_id = str(message.from_user.id)
    users = await load_users()
    
    if user_id not in users:
        users[user_id] = {
            "username": message.from_user.username or "Noma'lum",
            "full_name": message.from_user.full_name,
            "subscription_end": None,
            "in_group": False,
            "banned": False,
            "join_date": datetime.now().isoformat(),
            "reminders_sent": []
        }
        await save_users(users)
    
    # Agar admin bo'lsa, admin menyusini ko'rsat
    if message.from_user.id == ADMIN_ID:
        welcome_text = """<b>👑 Admin paneliga xush kelibsiz!</b>

Quyidagi menyulardan birini tanlang:"""
        
        try:
            await message.answer_photo(
                photo="https://github.com/JamesUilson/Dietolog/blob/main/photo_2025-12-05%2007.50.55.jpeg?raw=true",
                caption=welcome_text,
                reply_markup=get_admin_main_menu(),
                parse_mode="HTML"
            )
        except:
            await message.answer(
                text=welcome_text,
                reply_markup=get_admin_main_menu(),
                parse_mode="HTML"
            )
    else:
    # Oddiy foydalanuvchi uchun
        welcome_text = """<b>Assalomu alaykum! 🌹 Botimizga hush kelibsiz!</b>

Men <b>Makhkamova Nargiza Rakhimovna</b>, oliy toifali gastroenterolog va dietologman.

32 yildan buyon inson salomatligi, hazm va ichak tizimi, nutrisiyologiya sohasida faoliyat yuritaman. 
Hozir <b>“Piramеd”</b> klinikasi bosh shifokori va <b>“Ko‘kon Fito Reyshi”</b> MChJ rahbariman.

🔹 Dietologiya sohasida 11 yillik tajriba  
🔹 Misr, Antalya, Alma-Ata, Kiev, Malayziya va Moskvada ilmiy kurslar  
🔹 Moskva, “Ozdorovitel’nyy klub” seminar ishtirokchisi  

💚 Tajribam orqali insonlarga ziyonsiz ozish, to‘g‘ri ovqatlanish va ichakni tozalashni o‘rgataman. Agar sizda ham shu kabi muommolar bo`lsa va sizga yordam bera olsam bizning maxfiy guruhimiz aynan siz uchun. To`lov esa atiga 100ming so`mni tashkil qiladi. Bu albatda inson salomatligi oldida arzimagan pullar hisoblanadi va bu narx dasrlarimizni qadrlab ozingizni masuliyatliroq tutishingiz uchun qoyilgan. Batafsil malumot uchun quyidagi tugmalardan birini tanlang!

Quyidagi tugmalardan birini tanlang:"""

        
        try:
            await message.answer_photo(
                photo=MAIN_IMAGE,
                caption=welcome_text,
                reply_markup=get_main_menu(),
                parse_mode="HTML"
            )
        except:
            await message.answer(
                text=welcome_text,
                reply_markup=get_main_menu(),
                parse_mode="HTML"
            )

# Ortga qaytish
@dp.callback_query(lambda c: c.data == "back_to_main")
async def back_to_main(callback: CallbackQuery):
    await cmd_start(callback.message)
    await callback.answer()

#admin ortga tugmasi 
@dp.callback_query(lambda c: c.data == "back_to_admin")
async def back_to_admin(callback: CallbackQuery):
    if callback.from_user.id == ADMIN_ID:
        welcome_text = """<b>👑 Admin paneliga xush kelibsiz!</b>

Quyidagi menyulardan birini tanlang:"""
        
        try:
            await callback.message.edit_caption(
                caption=welcome_text,
                reply_markup=get_admin_main_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.answer(
                text=welcome_text,
                reply_markup=get_admin_main_menu(),
                parse_mode="HTML"
            )
        await callback.answer()
    else:
        await callback.answer("❌ Siz admin emassiz!")

# To'lov boshlash
@dp.callback_query(lambda c: c.data == "make_payment")
async def process_payment(callback: CallbackQuery):
    payment_text = f"""<b>💳 To'lov qilish</b>

To'lov miqdori: <b>{PAYMENT_AMOUNT:,} so'm</b>

Karta raqam: <code>{CARD_NUMBER}</code> 
<b>Mahkamova Nargiza</b>

<b>To'lov qilgach, chek rasmini yuboring.</b>
Chekda quyidagilar ko'rinishi kerak:
• Karta raqamingizning oxirgi 4 raqami
• To'lov summasi
• Sana va vaqt

Chekni shu yerga yuboring:"""
    
    try:
        await callback.message.edit_media(
            media=InputMediaPhoto(
                media=PAYMENT_IMAGE,  # To'lov uchun alohida rasm
                caption=payment_text,
                parse_mode="HTML"
            )
        )
        await callback.message.edit_reply_markup(reply_markup=get_payment_menu())
    except Exception as e:
        print(f"Rasm o'zgartirishda xato: {e}")
        try:
            await callback.message.edit_caption(
                caption=payment_text,
                reply_markup=get_payment_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.answer_photo(
                photo=PAYMENT_IMAGE,
                caption=payment_text,
                reply_markup=get_payment_menu(),
                parse_mode="HTML"
            )
    await callback.answer()

#admin statistika
@dp.callback_query(lambda c: c.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    users = await load_users()
    payments = await load_payments()
    
    # Statistikani hisoblash
    total_users = len(users)
    active_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                     datetime.fromisoformat(u["subscription_end"]) > datetime.now())
    expired_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                      datetime.fromisoformat(u["subscription_end"]) <= datetime.now())
    banned_users = sum(1 for u in users.values() if u.get("banned"))
    in_group_users = sum(1 for u in users.values() if u.get("in_group"))
    
    total_payments = len(payments)
    confirmed_payments = sum(1 for p in payments.values() if p.get("status") == "confirmed")
    pending_payments = sum(1 for p in payments.values() if p.get("status") == "pending")
    cancelled_payments = sum(1 for p in payments.values() if p.get("status") == "cancelled")
    
    # Oylik daromad
    monthly_income = confirmed_payments * PAYMENT_AMOUNT
    
    text = f"""<b>📊 Statistika</b>

<b>👥 Foydalanuvchilar:</b>
• Jami: {total_users}
• Faol obunalar: {active_subs}
• Tugagan obunalar: {expired_subs}
• Bloklangan: {banned_users}
• Guruhda: {in_group_users}

<b>💰 To'lovlar:</b>
• Jami: {total_payments}
• Tasdiqlangan: {confirmed_payments}
• Kutayotgan: {pending_payments}
• Bekor qilingan: {cancelled_payments}

<b>💵 Daromad:</b>
• Jami: {monthly_income:,} so'm
• O'rtacha/oy: {monthly_income:,} so'm"""
    
    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    users = await load_users()
    
    # Foydalanuvchilarni guruhlash
    active_users = []
    expired_users = []
    banned_users = []
    
    for user_id, user_data in users.items():
        if user_data.get("banned"):
            banned_users.append((user_id, user_data))
        elif user_data.get("subscription_end"):
            end_date = datetime.fromisoformat(user_data["subscription_end"])
            if end_date > datetime.now():
                active_users.append((user_id, user_data))
            else:
                expired_users.append((user_id, user_data))
    
    text = f"""<b>👥 Foydalanuvchilar ro'yxati</b>

<b>✅ Faol obunalar ({len(active_users)}):</b>"""
    
    if active_users:
        for user_id, user_data in active_users[:5]:
            end_date = datetime.fromisoformat(user_data["subscription_end"])
            days_left = (end_date - datetime.now()).days
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')}) - {days_left} kun qoldi"
        if len(active_users) > 5:
            text += f"\n• ... va yana {len(active_users) - 5} ta"
    else:
        text += "\n• Yo'q"
    
    text += f"\n\n<b>❌ Tugagan obunalar ({len(expired_users)}):</b>"
    if expired_users:
        for user_id, user_data in expired_users[:3]:
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')})"
        if len(expired_users) > 3:
            text += f"\n• ... va yana {len(expired_users) - 3} ta"
    else:
        text += "\n• Yo'q"
    
    text += f"\n\n<b>🚫 Bloklanganlar ({len(banned_users)}):</b>"
    if banned_users:
        for user_id, user_data in banned_users[:3]:
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')})"
        if len(banned_users) > 3:
            text += f"\n• ... va yana {len(banned_users) - 3} ta"
    else:
        text += "\n• Yo'q"
    
    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    await callback.answer()

#admin tolovlar
@dp.callback_query(lambda c: c.data == "admin_payments")
async def admin_payments(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    payments = await load_payments()
    
    # To'lovlarni saralash
    sorted_payments = sorted(payments.items(), key=lambda x: x[1].get("date", ""), reverse=True)
    
    text = f"""<b>💰 So'nggi to'lovlar</b>

<b>📊 Umumiy:</b>
• Jami: {len(payments)} ta
• Tasdiqlangan: {sum(1 for p in payments.values() if p.get('status') == 'confirmed')} ta
• Kutayotgan: {sum(1 for p in payments.values() if p.get('status') == 'pending')} ta
• Bekor qilingan: {sum(1 for p in payments.values() if p.get('status') == 'cancelled')} ta

<b>📅 So'nggi 5 ta to'lov:</b>"""
    
    if sorted_payments:
        for pid, payment in sorted_payments[:5]:
            date_str = payment.get("date", "")
            if date_str:
                date = datetime.fromisoformat(date_str).strftime("%d.%m.%Y %H:%M")
            else:
                date = "Noma'lum"
            
            status = payment.get("status", "unknown")
            status_emoji = {
                "confirmed": "✅",
                "cancelled": "❌",
                "pending": "🔄"
            }.get(status, "❓")
            
            amount = payment.get("amount", 0)
            name = payment.get("full_name", "Noma'lum")
            
            text += f"\n{status_emoji} {date} - {name} - {amount:,} so'm"
    else:
        text += "\n• To'lovlar yo'q"
    
    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    await callback.answer()

#admin nastroykasi
@dp.callback_query(lambda c: c.data == "admin_settings")
async def admin_settings(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    # Guruh haqida ma'lumot
    group_info = ""
    if GROUP_ID and GROUP_ID.lstrip('-').isdigit():
        try:
            chat = await bot.get_chat(int(GROUP_ID))
            members_count = await bot.get_chat_members_count(int(GROUP_ID))
            group_info = f"{chat.title}\n• A'zolar: {members_count}"
        except:
            group_info = "Ma'lumot olinmadi"
    
    text = f"""<b>⚙️ Sozlamalar</b>

<b>🔧 Bot sozlamalari:</b>
• To'lov miqdori: {PAYMENT_AMOUNT:,} so'm
• Obuna muddati: 30 kun
• Ogohlantirish kunlari: 10, 5, 3 kun

<b>👥 Guruh ma'lumotlari:</b>
• ID: {GROUP_ID or "Kiritilmagan"}
• Ma'lumot: {group_info}

<b>💳 Karta ma'lumotlari:</b>
• Raqam: {CARD_NUMBER}
• Format: 16 raqam

<b>🛡️ Xavfsizlik:</b>
• Admin ID: {ADMIN_ID}
• JSON fayllar: 2 ta"""
    
    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=get_admin_back_menu(),
            parse_mode="HTML"
        )
    await callback.answer()


#admin boshqaruvi
@dp.callback_query(lambda c: c.data == "admin_manage")
async def admin_manage(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    text = """<b>🔧 Boshqaruv paneli</b>

<b>📋 Foydalanuvchi boshqaruvi:</b>
• /unban user_id - blokdan chiqarish
• /kick user_id - guruhdan chiqarish
• /createlink user_id - yangi link yaratish
• /userinfo user_id - batafsil ma'lumot

<b>📊 Statistika:</b>
• /stats - to'liq statistika
• /users - barcha foydalanuvchilar
• /payments - barcha to'lovlar

<b>📢 Xabar yuborish:</b>
• /broadcast xabar - barchaga xabar
• /notify xabar - faol obunachilarga xabar"""

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Tekshirish", callback_data="check_now"),
            InlineKeyboardButton(text="📁 Backup", callback_data="make_backup")
        ],
        [InlineKeyboardButton(text="⬅️ Admin menyusi", callback_data="back_to_admin")]
    ])
    
    try:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    await callback.answer()

#tekshiruv va backup tugmalari
@dp.callback_query(lambda c: c.data == "check_now")
async def check_now(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    await callback.answer("✅ Tekshirish boshlandi...")
    
    # Obunalarni tekshirish
    users = await load_users()
    current_time = datetime.now()
    updated = False
    
    for user_id_str, user_data in users.items():
        if user_data.get("subscription_end"):
            end_date = datetime.fromisoformat(user_data["subscription_end"])
            days_left = (end_date - current_time).days
            
            if days_left <= 0 and user_data.get("in_group") and not user_data.get("banned"):
                user_id = int(user_id_str)
                await manage_group_user(user_id, "kick")
                user_data["in_group"] = False
                user_data["banned"] = True
                updated = True
    
    if updated:
        await save_users(users)
    
    await callback.message.answer("✅ Tekshirish tugadi!")
    await admin_manage(callback)

@dp.callback_query(lambda c: c.data == "make_backup")
async def make_backup(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # users.json backup
        users = await load_users()
        backup_file = f"backup/users_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Backup papkasini yaratish
        Path("backup").mkdir(exist_ok=True)
        
        await save_json(backup_file, users)
        
        # payments.json backup
        payments = await load_payments()
        payments_backup = f"backup/payments_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        await save_json(payments_backup, payments)
        
        await callback.answer("✅ Backup yaratildi!")
        await callback.message.answer(f"✅ Backup yaratildi:\n• {backup_file}\n• {payments_backup}")
    except Exception as e:
        await callback.answer("❌ Backupda xato!")
        await callback.message.answer(f"❌ Backupda xato: {str(e)}")


# Admin buyruqlari (komandalar) - TO'G'RI VERSIYA
@dp.message(Command("stats"))
async def stats_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    # CallbackQuery emas, to'g'ridan-to'g'ri funksiyani chaqiramiz
    users = await load_users()
    payments = await load_payments()
    
    # Statistikani hisoblash
    total_users = len(users)
    active_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                     datetime.fromisoformat(u["subscription_end"]) > datetime.now())
    expired_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                      datetime.fromisoformat(u["subscription_end"]) <= datetime.now())
    banned_users = sum(1 for u in users.values() if u.get("banned"))
    in_group_users = sum(1 for u in users.values() if u.get("in_group"))
    
    total_payments = len(payments)
    confirmed_payments = sum(1 for p in payments.values() if p.get("status") == "confirmed")
    pending_payments = sum(1 for p in payments.values() if p.get("status") == "pending")
    cancelled_payments = sum(1 for p in payments.values() if p.get("status") == "cancelled")
    
    # Oylik daromad
    monthly_income = confirmed_payments * PAYMENT_AMOUNT
    
    text = f"""<b>📊 Statistika</b>

<b>👥 Foydalanuvchilar:</b>
• Jami: {total_users}
• Faol obunalar: {active_subs}
• Tugagan obunalar: {expired_subs}
• Bloklangan: {banned_users}
• Guruhda: {in_group_users}

<b>💰 To'lovlar:</b>
• Jami: {total_payments}
• Tasdiqlangan: {confirmed_payments}
• Kutayotgan: {pending_payments}
• Bekor qilingan: {cancelled_payments}

<b>💵 Daromad:</b>
• Jami: {monthly_income:,} so'm
• O'rtacha/oy: {monthly_income:,} so'm"""
    
    await message.answer(text, parse_mode="HTML")

@dp.message(Command("broadcast"))
async def broadcast_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # /broadcast dan keyingi matnni olish
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.answer("""<b>📢 Xabar yuborish</b>

Foydalanish: /broadcast xabar matni

<b>Misol:</b>
<code>/broadcast Yangi kontent qo'shildi! Tezroq ko'rib chiqing.</code>

Yoki oddiygina xabar yozing:""")
            return
        
        broadcast_text = args[1]
        users = await load_users()
        
        sent = 0
        failed = 0
        total_users = len(users)
        
        # Progress xabarini yuborish
        progress_msg = await message.answer(f"📢 <b>Xabar yuborilmoqda...</b>\n\n👥 Jami foydalanuvchilar: {total_users}\n✅ Yuborildi: 0\n❌ Xato: 0\n⏳ Progress: 0%")
        
        current = 0
        for user_id_str, user_data in users.items():
            current += 1
            try:
                await bot.send_message(
                    chat_id=int(user_id_str),
                    text=f"📢 <b>Administrator xabarı:</b>\n\n{broadcast_text}\n\n— Bot yordamida yuborildi",
                    parse_mode="HTML"
                )
                sent += 1
                
                # Har 10ta yuborilganda progressni yangilash
                if current % 10 == 0 or current == total_users:
                    progress = int((current / total_users) * 100)
                    await progress_msg.edit_text(
                        f"📢 <b>Xabar yuborilmoqda...</b>\n\n👥 Jami foydalanuvchilar: {total_users}\n✅ Yuborildi: {sent}\n❌ Xato: {failed}\n⏳ Progress: {progress}%"
                    )
                
                await asyncio.sleep(0.05)  # Spamdan qochish uchun
                
            except Exception as e:
                failed += 1
                # Faqat ma'lum xatolarni hisoblaymiz
                error_msg = str(e).lower()
                if "chat not found" in error_msg or "user not found" in error_msg:
                    # Botni bloklagan yoki o'chirgan foydalanuvchilar
                    pass
        
        # Yakuniy natija
        await progress_msg.edit_text(
            f"✅ <b>Xabar yuborish tugadi!</b>\n\n"
            f"👥 Jami foydalanuvchilar: {total_users}\n"
            f"✅ Muvaffaqiyatli: {sent}\n"
            f"❌ Xatolik: {failed}\n"
            f"📊 Muvaffaqiyat darajasi: {int((sent/total_users)*100)}%\n\n"
            f"📝 <b>Yuborilgan xabar:</b>\n{broadcast_text[:200]}..."
        )
        
        # Log qo'shish
        print(f"📢 Broadcast yuborildi: {sent} ta foydalanuvchiga")
        
    except Exception as e:
        print(f"❌ Broadcastda xato: {e}")
        await message.answer(f"❌ Xato yuz berdi: {str(e)[:200]}")

@dp.message(Command("notify"))
async def notify_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # /notify dan keyingi matnni olish
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.answer("""<b>🔔 Faol obunachilarga xabar</b>

Foydalanish: /notify xabar matni

<b>Misol:</b>
<code>/notify Obunangiz tugashiga 5 kun qoldi. To'lovni yangilang!</code>

Yoki oddiygina xabar yozing:""")
            return
        
        notify_text = args[1]
        users = await load_users()
        
        sent = 0
        failed = 0
        active_users = []
        
        # Faol obunachilarni aniqlash
        for user_id_str, user_data in users.items():
            if user_data.get("subscription_end"):
                end_date = datetime.fromisoformat(user_data["subscription_end"])
                if end_date > datetime.now():  # Faqat faol obunachilar
                    active_users.append((user_id_str, user_data))
        
        total_active = len(active_users)
        
        if total_active == 0:
            await message.answer("❌ Faol obunachilar topilmadi!")
            return
        
        # Progress xabarini yuborish
        progress_msg = await message.answer(f"🔔 <b>Xabar yuborilmoqda...</b>\n\n👥 Faol obunachilar: {total_active}\n✅ Yuborildi: 0\n❌ Xato: 0\n⏳ Progress: 0%")
        
        current = 0
        for user_id_str, user_data in active_users:
            current += 1
            try:
                await bot.send_message(
                    chat_id=int(user_id_str),
                    text=f"🔔 <b>Eslatma (faqat faol obunachilar uchun):</b>\n\n{notify_text}\n\n— Premium bot yordamida yuborildi",
                    parse_mode="HTML"
                )
                sent += 1
                
                # Har 5ta yuborilganda progressni yangilash
                if current % 5 == 0 or current == total_active:
                    progress = int((current / total_active) * 100)
                    await progress_msg.edit_text(
                        f"🔔 <b>Xabar yuborilmoqda...</b>\n\n👥 Faol obunachilar: {total_active}\n✅ Yuborildi: {sent}\n❌ Xato: {failed}\n⏳ Progress: {progress}%"
                    )
                
                await asyncio.sleep(0.05)
                
            except Exception as e:
                failed += 1
                error_msg = str(e).lower()
                if "chat not found" in error_msg or "user not found" in error_msg:
                    pass
        
        # Yakuniy natija
        await progress_msg.edit_text(
            f"✅ <b>Xabar yuborish tugadi!</b>\n\n"
            f"👥 Faol obunachilar: {total_active}\n"
            f"✅ Muvaffaqiyatli: {sent}\n"
            f"❌ Xatolik: {failed}\n"
            f"📊 Muvaffaqiyat darajasi: {int((sent/total_active)*100)}%\n\n"
            f"📝 <b>Yuborilgan xabar:</b>\n{notify_text[:200]}..."
        )
        
        # Log qo'shish
        print(f"🔔 Notify yuborildi: {sent} ta faol obunachiga")
        
    except Exception as e:
        print(f"❌ Notifyda xato: {e}")
        await message.answer(f"❌ Xato yuz berdi: {str(e)[:200]}")

@dp.message(Command("users"))
async def users_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    users = await load_users()
    
    # Foydalanuvchilarni guruhlash
    active_users = []
    expired_users = []
    banned_users = []
    
    for user_id, user_data in users.items():
        if user_data.get("banned"):
            banned_users.append((user_id, user_data))
        elif user_data.get("subscription_end"):
            end_date = datetime.fromisoformat(user_data["subscription_end"])
            if end_date > datetime.now():
                active_users.append((user_id, user_data))
            else:
                expired_users.append((user_id, user_data))
    
    text = f"""<b>👥 Foydalanuvchilar ro'yxati</b>

<b>✅ Faol obunalar ({len(active_users)}):</b>"""
    
    if active_users:
        for user_id, user_data in active_users[:10]:  # 10 tasini ko'rsat
            end_date = datetime.fromisoformat(user_data["subscription_end"])
            days_left = (end_date - datetime.now()).days
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')}) - {days_left} kun qoldi (ID: {user_id})"
        if len(active_users) > 10:
            text += f"\n• ... va yana {len(active_users) - 10} ta"
    else:
        text += "\n• Yo'q"
    
    text += f"\n\n<b>❌ Tugagan obunalar ({len(expired_users)}):</b>"
    if expired_users:
        for user_id, user_data in expired_users[:5]:
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')}) (ID: {user_id})"
        if len(expired_users) > 5:
            text += f"\n• ... va yana {len(expired_users) - 5} ta"
    else:
        text += "\n• Yo'q"
    
    text += f"\n\n<b>🚫 Bloklanganlar ({len(banned_users)}):</b>"
    if banned_users:
        for user_id, user_data in banned_users[:5]:
            text += f"\n• {user_data.get('full_name')} (@{user_data.get('username')}) (ID: {user_id})"
        if len(banned_users) > 5:
            text += f"\n• ... va yana {len(banned_users) - 5} ta"
    else:
        text += "\n• Yo'q"
    
    await message.answer(text, parse_mode="HTML")

@dp.message(Command("payments"))
async def payments_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    payments = await load_payments()
    
    # To'lovlarni saralash
    sorted_payments = sorted(payments.items(), key=lambda x: x[1].get("date", ""), reverse=True)
    
    text = f"""<b>💰 To'lovlar statistikasi</b>

<b>📊 Umumiy:</b>
• Jami: {len(payments)} ta
• Tasdiqlangan: {sum(1 for p in payments.values() if p.get('status') == 'confirmed')} ta
• Kutayotgan: {sum(1 for p in payments.values() if p.get('status') == 'pending')} ta
• Bekor qilingan: {sum(1 for p in payments.values() if p.get('status') == 'cancelled')} ta

<b>📅 So'nggi 10 ta to'lov:</b>"""
    
    if sorted_payments:
        for pid, payment in sorted_payments[:10]:
            date_str = payment.get("date", "")
            if date_str:
                date = datetime.fromisoformat(date_str).strftime("%d.%m.%Y %H:%M")
            else:
                date = "Noma'lum"
            
            status = payment.get("status", "unknown")
            status_emoji = {
                "confirmed": "✅",
                "cancelled": "❌",
                "pending": "🔄"
            }.get(status, "❓")
            
            amount = payment.get("amount", 0)
            name = payment.get("full_name", "Noma'lum")
            user_id = payment.get("user_id", "Noma'lum")
            
            text += f"\n{status_emoji} {date} - {name} - {amount:,} so'm (ID: {user_id})"
    else:
        text += "\n• To'lovlar yo'q"
    
    await message.answer(text, parse_mode="HTML")

@dp.message(Command("broadcast"))
async def broadcast_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.answer("Foydalanish: /broadcast xabar matni")
            return
        
        broadcast_text = args[1]
        users = await load_users()
        
        sent = 0
        failed = 0
        
        await message.answer(f"📢 Xabar yuborilmoqda...\nFoydalanuvchilar: {len(users)}")
        
        for user_id_str in users.keys():
            try:
                await bot.send_message(
                    chat_id=int(user_id_str),
                    text=f"📢 <b>Eslatma:</b>\n\n{broadcast_text}",
                    parse_mode="HTML"
                )
                sent += 1
                await asyncio.sleep(0.1)  # Spamdan qochish uchun
            except:
                failed += 1
        
        await message.answer(f"✅ Xabar yuborish tugadi!\n\n✅ Yuborildi: {sent}\n❌ Yuborilmadi: {failed}")
        
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

@dp.message(Command("notify"))
async def notify_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.answer("Foydalanish: /notify xabar matni")
            return
        
        notify_text = args[1]
        users = await load_users()
        
        sent = 0
        failed = 0
        
        await message.answer("🔔 Faol obunachilarga xabar yuborilmoqda...")
        
        for user_id_str, user_data in users.items():
            if user_data.get("subscription_end"):
                end_date = datetime.fromisoformat(user_data["subscription_end"])
                if end_date > datetime.now():  # Faqat faol obunachilar
                    try:
                        await bot.send_message(
                            chat_id=int(user_id_str),
                            text=f"🔔 <b>Eslatma:</b>\n\n{notify_text}",
                            parse_mode="HTML"
                        )
                        sent += 1
                        await asyncio.sleep(0.1)
                    except:
                        failed += 1
        
        await message.answer(f"✅ Xabar yuborish tugadi!\n\n✅ Yuborildi: {sent}\n❌ Yuborilmadi: {failed}")
        
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

@dp.message(Command("users"))
async def users_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    await admin_users(CallbackQuery(message=message, data="admin_users"))

@dp.message(Command("payments"))
async def payments_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    await admin_payments(CallbackQuery(message=message, data="admin_payments"))

# Chek qabul qilish
@dp.message(lambda message: message.photo)
async def receive_receipt(message: Message):
    user_id = str(message.from_user.id)
    payments = await load_payments()
    
    # Payment ID yaratish
    payment_id = f"pay_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{user_id}"
    
    # To'lovni saqlash
    payments[payment_id] = {
        "user_id": user_id,
        "username": message.from_user.username or "Noma'lum",
        "full_name": message.from_user.full_name,
        "amount": PAYMENT_AMOUNT,
        "date": datetime.now().isoformat(),
        "status": "pending",
        "receipt_file_id": message.photo[-1].file_id
    }
    
    await save_payments(payments)
    
    # Adminlarga xabar yuborish
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    admin_text = f"""<b>🔄 Yangi to'lov!</b>

👤 <b>Foydalanuvchi:</b> {message.from_user.full_name}
📛 <b>Username:</b> @{message.from_user.username or "Noma'lum"}
🆔 <b>ID:</b> {user_id}
💰 <b>Summa:</b> {PAYMENT_AMOUNT:,} so'm
🕐 <b>Vaqt:</b> {current_time}
🎫 <b>To'lov ID:</b> <code>{payment_id}</code>

<b>Chekni tasdiqlang yoki bekor qiling:</b>"""
    
    try:
        await bot.send_photo(
            chat_id=ADMIN_ID,
            photo=message.photo[-1].file_id,
            caption=admin_text,
            reply_markup=get_admin_buttons(payment_id),
            parse_mode="HTML"
        )
        
        await message.answer("✅ Chek qabul qilindi! Adminlar to'lovni tekshirishmoqda. Tasdiqlanganidan so'ng sizga xabar beramiz.")
        
    except Exception as e:
        print(f"Adminga xabar yuborishda xato: {e}")
        await message.answer("❌ Xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.")

# Guruhga yangi a'zo qo'shilganini kuzatish
@dp.message(lambda message: message.new_chat_members)
async def new_member_handler(message: Message):
    """Yangi a'zo guruhga qo'shilganda ishlaydi"""
    try:
        for new_member in message.new_chat_members:
            user_id = new_member.id
            
            # Foydalanuvchi ma'lumotlarini olish
            users = await load_users()
            user_id_str = str(user_id)
            
            # Agar bu botning o'zi bo'lsa, o'tkazib yuborish
            if user_id == (await bot.get_me()).id:
                continue
            
            # Agar foydalanuvchi mavjud bo'lsa va faol obunasi bo'lsa
            if user_id_str in users and users[user_id_str].get("subscription_end"):
                end_date = datetime.fromisoformat(users[user_id_str]["subscription_end"])
                days_left = (end_date - datetime.now()).days
                
                if days_left > 0 and not users[user_id_str].get("banned"):
                    # Guruhdagi holatini yangilash
                    users[user_id_str]["in_group"] = True
                    await save_users(users)
                    
                    # Xush kelibsiz xabarini yuborish
                    welcome_text = f"""🎉 <b>Hush kelibsiz, {new_member.full_name}!</b>

✅ Sizning obunangiz {end_date.strftime('%Y-%m-%d')} gacha amal qiladi.
⏳ Qolgan kunlar: {days_left} kun

💚 Guruhimizda foydali kontentlar bilan tanishishingizni tilaymiz!
ℹ️ Savollar bo'lsa, guruhda so'rashingiz mumkin.

<b>Muhim eslatmalar:</b>
1. Guruh qoidalariga rioya qiling
2. Bir-biringizga hurmat bilan munosabatda bo'ling
3. Spam yubormang
4. Reklama tarqatmang

Obunangiz tugashiga qolgan kunlarni /start buyrug'i orqali ko'rishingiz mumkin."""
                    
                    await message.answer(welcome_text, parse_mode="HTML")
                    print(f"✅ Hush kelibsiz xabari yuborildi: {user_id}")
                    
                    # Foydalanuvchiga shaxsiy xabar yuborish
                    try:
                        private_message = f"""🎉 <b>Tabriklaymiz!</b>

Siz muvaffaqiyatli premium guruhimizga qo'shildingiz.

📅 <b>Obuna muddati:</b> {end_date.strftime('%Y-%m-%d')} gacha
⏳ <b>Qolgan kunlar:</b> {days_left} kun

ℹ️ <b>Eslatmalar:</b>
• Obunangiz tugashidan oldin sizga eslatma yuboriladi
• Yangi to'lov qilish orqali obunangizni uzaytirishingiz mumkin
• Savollar bo'lsa, guruhda so'rashingiz mumkin

📊 Obunangizni kuzatish uchun /start buyrug'idan foydalaning."""
                        
                        await bot.send_message(
                            chat_id=user_id,
                            text=private_message,
                            parse_mode="HTML"
                        )
                        print(f"✅ Shaxsiy xabar yuborildi: {user_id}")
                        
                    except Exception as e:
                        print(f"❌ Shaxsiy xabar yuborishda xato: {e}")
                    
                else:
                    # Agar obunasi tugagan bo'lsa
                    users[user_id_str]["banned"] = True
                    users[user_id_str]["in_group"] = False
                    await save_users(users)
                    
                    # Foydalanuvchini chiqarish
                    await manage_group_user(user_id, "kick")
                    
                    # Xabar yuborish
                    warning_text = f"""❌ <b>Ogohlantirish!</b>

{new_member.full_name} ning obunasi tugaganligi sababli guruhdan chiqarildi.

Obunangizni yangilash uchun /start buyrug'idan foydalaning."""
                    
                    await message.answer(warning_text, parse_mode="HTML")
                    print(f"❌ Obunasi tugagan foydalanuvchi chiqarildi: {user_id}")
            
            else:
                # Agar obunasi bo'lmasa
                warning_text = f"""⚠️ <b>Ogohlantirish!</b>

{new_member.full_name} da faol obuna topilmadi.

Bot orqali to'lov qilib, guruhga kirish huquqini oling: @{(await bot.get_me()).username}"""
                
                await message.answer(warning_text, parse_mode="HTML")
                
                # 10 soniyadan keyin chiqarish
                await asyncio.sleep(10)
                await manage_group_user(user_id, "kick")
                
                print(f"❌ Obunasiz foydalanuvchi chiqarildi: {user_id}")
    
    except Exception as e:
        print(f"❌ Yangi a'zo handlerida xato: {e}")

# A'zo guruhni tark etganda
@dp.message(lambda message: message.left_chat_member)
async def left_member_handler(message: Message):
    """A'zo guruhni tark etganda ishlaydi"""
    try:
        left_member = message.left_chat_member
        user_id = left_member.id
        
        # Botning o'zi bo'lsa, o'tkazib yuborish
        if user_id == (await bot.get_me()).id:
            return
        
        # Foydalanuvchi ma'lumotlarini yangilash
        users = await load_users()
        user_id_str = str(user_id)
        
        if user_id_str in users:
            users[user_id_str]["in_group"] = False
            await save_users(users)
            
            print(f"ℹ️ Foydalanuvchi guruhni tark etdi: {user_id}")
    
    except Exception as e:
        print(f"❌ Tark etgan a'zo handlerida xato: {e}")

# Admin tomonidan foydalanuvchini chiqarganida (ban)
@dp.message(lambda message: message.from_user.id == ADMIN_ID and 
           message.text and any(word in message.text.lower() for word in ["chiqar", "ban", "kick"]))
async def admin_kick_notification(message: Message):
    """Admin tomonidan foydalanuvchi chiqarilganda"""
    try:
        # Ma'noli xabar ekanligini tekshirish
        if message.reply_to_message and message.reply_to_message.from_user:
            kicked_user = message.reply_to_message.from_user
            user_id = kicked_user.id
            
            # Foydalanuvchi ma'lumotlarini yangilash
            users = await load_users()
            user_id_str = str(user_id)
            
            if user_id_str in users:
                users[user_id_str]["banned"] = True
                users[user_id_str]["in_group"] = False
                await save_users(users)
                
                # Adminga tasdiqlash xabarini yuborish
                await message.reply(f"✅ {kicked_user.full_name} guruhdan chiqarildi va bazada bloklandi.")
                print(f"✅ Admin tomonidan chiqarildi: {user_id}")
    
    except Exception as e:
        print(f"❌ Admin chiqarish handlerida xato: {e}")

        
# Admin tomonidan tasdiqlash
# Admin tomonidan tasdiqlash qismini to'liq o'zgartiramiz
@dp.callback_query(lambda c: c.data.startswith("confirm:"))
async def confirm_payment(callback: CallbackQuery):
    payment_id = callback.data.split(":")[1]
    
    payments = await load_payments()
    users = await load_users()
    
    if payment_id in payments and payments[payment_id]["status"] == "pending":
        payment = payments[payment_id]
        user_id = payment["user_id"]
        user_id_int = int(user_id)
        
        print(f"🔧 To'lovni tasdiqlash: {payment_id}, user_id: {user_id_int}")
        
        # Avval blokdan chiqarish (agar bloklangan bo'lsa)
        await manage_group_user(user_id_int, "unban")
        
        # To'lovni tasdiqlash
        payments[payment_id]["status"] = "confirmed"
        payments[payment_id]["confirmed_at"] = datetime.now().isoformat()
        payments[payment_id]["confirmed_by"] = str(callback.from_user.id)
        await save_payments(payments)
        
        # Foydalanuvchi ma'lumotlarini yangilash
        subscription_end = datetime.now() + timedelta(days=30)
        
        if user_id not in users:
            users[user_id] = {}
        
        users[user_id].update({
            "username": payment["username"],
            "full_name": payment["full_name"],
            "subscription_end": subscription_end.isoformat(),
            "in_group": True,
            "banned": False,
            "join_date": datetime.now().isoformat(),
            "reminders_sent": []
        })
        
        await save_users(users)
        print(f"✅ Foydalanuvchi ma'lumotlari yangilandi: {user_id}")
        
        # Dinamik link yaratish va yuborish
        try:
            invite_link = await create_invite_link(user_id_int, payment["username"])
            
            if invite_link:
                # HTML formatda to'g'ri link yaratish
                message_text = f"""<b>✅ To'lov tasdiqlandi!</b>

🎉 Tabriklaymiz! Sizning obunangiz muvaffaqiyatli faollashtirildi.

📅 <b>Obuna muddati:</b> {subscription_end.strftime('%Y-%m-%d')} gacha
⏳ <b>Qolgan kunlar:</b> 30 kun

🔗 <b>Sizning shaxsiy kirish linkingiz:</b>
<a href="{invite_link}">👉 Guruhga kirish uchun bosing 👈</a>

<b>Yoki bu manzilni ko'chirib oling:</b>
<code>{invite_link}</code>

⚠️ <b>Eslatmalar:</b>
• Bu link faqat siz uchun
• 24 soat ichida faol
• Faqat 1 marta ishlatish mumkin
• Hech kimga bermang
• Link muddati o'tgach, yangi to'lov qilishingiz kerak bo'ladi

ℹ️ Obunangizni kuzatish uchun /start buyrug'idan foydalangan holda ma'lumot oling."""
            else:
                message_text = f"""<b>✅ To'lov tasdiqlandi!</b>

🎉 Tabriklaymiz! Sizning obunangiz muvaffaqiyatli faollashtirildi.

📅 <b>Obuna muddati:</b> {subscription_end.strftime('%Y-%m-%d')} gacha
⏳ <b>Qolgan kunlar:</b> 30 kun

❌ <b>Link yaratishda xatolik.</b> Iltimos, admin bilan bog'laning.

ℹ️ Obunangizni kuzatish uchun /start buyrug'idan foydalangan holda ma'lumot oling."""
                
            # HTML formatda disable_web_page_preview=False qilamiz
            await bot.send_message(
                chat_id=user_id_int,
                text=message_text,
                parse_mode="HTML",
                disable_web_page_preview=False
            )
            print(f"✅ Link foydalanuvchiga yuborildi: {user_id_int}")
            
        except Exception as e:
            print(f"❌ Foydalanuvchiga xabar yuborishda xato: {e}")
            # Agar xabar yuborishda xatolik bo'lsa, alternativ xabar
            try:
                await bot.send_message(
                    chat_id=user_id_int,
                    text=f"""<b>✅ To'lov tasdiqlandi!</b>

Obunangiz {subscription_end.strftime('%Y-%m-%d')} gacha amal qiladi.

Guruh linkini olish uchun admin bilan bog'laning yoki /start buyrug'ini bosing.""",
                    parse_mode="HTML"
                )
            except:
                pass
        
        # Admin xabarini yangilash (guruhga emas, admin uchun)
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # Admin uchun tasdiqlash xabarini yuborish
        admin_notification = f"""✅ <b>To'lov tasdiqlandi</b>

👤 <b>Foydalanuvchi:</b> {payment['full_name']}
📛 <b>Username:</b> @{payment['username']}
🆔 <b>ID:</b> {user_id}
💰 <b>Summa:</b> {payment['amount']:,} so'm
🕐 <b>Vaqt:</b> {current_time}
📅 <b>Obuna tugashi:</b> {subscription_end.strftime('%Y-%m-%d')}

🔗 <b>Link yuborildi:</b> {'Ha' if invite_link else 'Yoq'}"""
        
        try:
            # Admin xabarini yangilash
            original_caption = callback.message.caption or ""
            new_caption = f"{original_caption}\n\n---\n✅ <b>Tasdiqlandi:</b> {current_time}"
            
            await callback.message.edit_caption(
                caption=new_caption,
                parse_mode="HTML"
            )
            
            # Admin ga alohida tasdiqlash xabarini yuborish
            await bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_notification,
                parse_mode="HTML"
            )
            
        except Exception as e:
            print(f"Admin xabarini yangilashda xato: {e}")
        
        await callback.answer("✅ To'lov tasdiqlandi va foydalanuvchiga link yuborildi!")
    else:
        await callback.answer("❌ To'lov topilmadi!")

# Admin tomonidan bekor qilish
@dp.callback_query(lambda c: c.data.startswith("cancel:"))
async def cancel_payment(callback: CallbackQuery):
    payment_id = callback.data.split(":")[1]
    
    payments = await load_payments()
    
    if payment_id in payments and payments[payment_id]["status"] == "pending":
        payment = payments[payment_id]
        user_id = payment["user_id"]
        
        payments[payment_id]["status"] = "cancelled"
        payments[payment_id]["cancelled_at"] = datetime.now().isoformat()
        payments[payment_id]["cancelled_by"] = str(callback.from_user.id)
        await save_payments(payments)
        
        # Foydalanuvchiga xabar
        try:
            await bot.send_message(
                chat_id=int(user_id),
                text="❌ To'lovingiz admin tomonidan bekor qilindi. Iltimos, to'g'ri chek yuboring yoki admin bilan bog'laning."
            )
        except:
            pass
        
        # Admin xabarini yangilash
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
        original_caption = callback.message.caption or ""
        new_caption = f"{original_caption}\n\n---\n❌ <b>Bekor qilindi:</b> {current_time}"
        
        try:
            await callback.message.edit_caption(
                caption=new_caption,
                parse_mode="HTML"
            )
        except:
            pass
        
        await callback.answer("❌ To'lov bekor qilindi!")
    else:
        await callback.answer("❌ To'lov topilmadi!")

# Bot qanday ishlashi haqida
@dp.callback_query(lambda c: c.data == "how_it_works")
async def how_it_works(callback: CallbackQuery):
    text = """<b>📖 Bot qanday ishlaydi?</b>

1️⃣ <b>To'lov qilish</b> tugmasini bosing
2️⃣ Karta raqamiga pul o'tkazing
3️⃣ To'lov chekini rasmini yuboring
4️⃣ Adminlar chekni tekshirib tasdiqlaydi
5️⃣ Tasdiqlanganidan so'ng shaxsiy link olasiz
6️⃣ Obunangiz 1 oy amal qiladi

⚠️ <b>Eslatmalar:</b>
• Faqat to'liq chek rasm qabul qilinadi
• Adminlar tekshiruvi 24 soat ichida
• Obuna muddati tugashidan oldin xabar olasiz
• Obuna tugaganda guruhdan chiqarilasiz
• Yangi to'lov qilsangiz, yangi link olasiz"""
    
    try:
        await callback.message.edit_media(
            media=InputMediaPhoto(
                media=HOW_IT_WORKS_IMAGE,
                caption=text,
                parse_mode="HTML"
            )
        )
        await callback.message.edit_reply_markup(reply_markup=get_info_menu())
    except Exception as e:
        print(f"Rasm o'zgartirishda xato: {e}")
        try:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.answer_photo(
                photo=HOW_IT_WORKS_IMAGE,
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
    await callback.answer()


@dp.callback_query(lambda c: c.data == "about_group")
async def about_group(callback: CallbackQuery):
    if callback.from_user.id == ADMIN_ID:
        await callback.answer("ℹ️ Bu oddiy foydalanuvchilar uchun")
        return
    
    text = """<b>👥 Premium Guruh Haqida</b>

✨ <b>Yo‘nalishlar:</b>
• Oshqozon va ichak kasalliklarini davolash  
• Parazitlarni bartaraf etish  
• Sog‘lom va ziynsiz ozish dasturlari  
• Pediatriya bo‘yicha tavsiyalar  
• Endokrinologik muammolar yuzasidan maslahatlar  
• Ichki kasalliklar bo‘yicha yo‘l-yo‘riqlar  

💚 <b>Qo‘shimcha imkoniyatlar:</b>
• Sog‘lom hayot tarzi va uzoq umr sirlaridan ma’lumotlar  
• Online darslar  
• Foydali maslahatlar  
• Shaxsiy online konsultatsiyalar  

💰 Narxi: 1 oy uchun 100000 ming so`m

🎯 <b>Maqsad:</b> Sog‘lom, quvvatli va sifatli hayot sari yo‘lda sizga yordam berish!"""

    
    try:
        await callback.message.edit_media(
            media=InputMediaPhoto(
                media=ABOUT_GROUP_IMAGE,
                caption=text,
                parse_mode="HTML"
            )
        )
        await callback.message.edit_reply_markup(reply_markup=get_info_menu())
    except Exception as e:
        print(f"Rasm o'zgartirishda xato: {e}")
        try:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.answer_photo(
                photo=ABOUT_GROUP_IMAGE,
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
    await callback.answer()

# Obunani tekshirish
@dp.callback_query(lambda c: c.data == "my_subscription")
async def my_subscription(callback: CallbackQuery):
    if callback.from_user.id == ADMIN_ID:
        await callback.answer("ℹ️ Bu oddiy foydalanuvchilar uchun")
        return
    
    user_id = str(callback.from_user.id)
    users = await load_users()
    
    if user_id in users and users[user_id].get("subscription_end"):
        end_date = datetime.fromisoformat(users[user_id]["subscription_end"])
        days_left = (end_date - datetime.now()).days
        
        if days_left > 0:
            in_group = users[user_id].get('in_group', False)
            banned = users[user_id].get('banned', False)
            status = "✅ Faol" if not banned else "❌ Bloklangan"
            
            text = f"""<b>📊 Mening obunam</b>

{status}
📅 <b>Tugash sanasi:</b> {end_date.strftime('%Y-%m-%d')}
⏳ <b>Qolgan kunlar:</b> {days_left} kun
👥 <b>Holati:</b> {'Guruhda' if in_group and not banned else 'Guruhdan chiqarilgan' if banned else 'Kirish uchun link bor'}"""
            
            if banned:
                text += f"\n\n⚠️ <b>Eslatma:</b> Sizning obunangiz tugagan. Yangi to'lov qilish orqali guruhga qayta kira olasiz."
        
        else:
            text = "❌ Sizning obunangiz tugagan. Yangi to'lov qilishingiz kerak."
    else:
        text = "ℹ️ Sizda faol obuna yo'q. 'To'lov qilish' tugmasi orqali obuna olishingiz mumkin."
    
    try:
        await callback.message.edit_media(
            media=InputMediaPhoto(
                media=SUBSCRIPTION_IMAGE,
                caption=text,
                parse_mode="HTML"
            )
        )
        await callback.message.edit_reply_markup(reply_markup=get_info_menu())
    except Exception as e:
        print(f"Rasm o'zgartirishda xato: {e}")
        try:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.answer_photo(
                photo=SUBSCRIPTION_IMAGE,
                caption=text,
                reply_markup=get_info_menu(),
                parse_mode="HTML"
            )
    await callback.answer()

# To'lovlar tarixi
@dp.callback_query(lambda c: c.data == "payment_history")
async def payment_history(callback: CallbackQuery):
    payments = await load_payments()
    
    if not payments:
        text = "📊 To'lovlar tarixi bo'sh."
    else:
        text = "<b>📊 Oxirgi 10 ta to'lov:</b>\n\n"
        sorted_payments = sorted(payments.items(), key=lambda x: x[1].get("date", ""), reverse=True)
        
        for pid, payment in sorted_payments[:10]:
            date_str = payment.get("date", "")
            if date_str:
                date = datetime.fromisoformat(date_str).strftime("%d.%m.%Y %H:%M")
            else:
                date = "Noma'lum"
            
            status = payment.get("status", "unknown")
            status_emoji = {
                "confirmed": "✅",
                "cancelled": "❌",
                "pending": "🔄"
            }.get(status, "❓")
            
            amount = payment.get("amount", 0)
            name = payment.get("full_name", "Noma'lum")
            
            text += f"{status_emoji} {date} - {name} - {amount:,} so'm\n"
    
    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()

# Obuna ogohlantirishlari va chiqarish (kick)
async def check_subscriptions():
    while True:
        try:
            users = await load_users()
            current_time = datetime.now()
            updated = False
            
            for user_id_str, user_data in users.items():
                if user_data.get("subscription_end"):
                    end_date = datetime.fromisoformat(user_data["subscription_end"])
                    days_left = (end_date - current_time).days
                    user_id = int(user_id_str)
                    
                    # Ogohlantirishlarni yuborish (10, 5, 3 kun qolganda)
                    reminders_sent = user_data.get("reminders_sent", [])
                    
                    for reminder_day in [10, 5, 3]:
                        if days_left == reminder_day and reminder_day not in reminders_sent:
                            try:
                                message = f"""<b>⚠️ Obuna eslatmasi</b>

Obunangizning muddati tugashiga {reminder_day} kun qoldi.
Tugash sanasi: {end_date.strftime('%Y-%m-%d')}

Iltimos, vaqtida to'lovni yangilang!
To'lovni yangilash uchun /start buyrug'idan foydalaning."""
                                
                                await bot.send_message(
                                    chat_id=user_id,
                                    text=message,
                                    parse_mode="HTML"
                                )
                                reminders_sent.append(reminder_day)
                                user_data["reminders_sent"] = reminders_sent
                                updated = True
                                
                                print(f"📢 Ogohlantirish yuborildi: user_id={user_id}, kunlar={reminder_day}")
                                
                                # Adminni ham ogohlantirish (faqat 3 kun qolganda)
                                if reminder_day == 3:
                                    try:
                                        await bot.send_message(
                                            chat_id=ADMIN_ID,
                                            text=f"⚠️ Foydalanuvchi @{user_data.get('username', user_id_str)} obunasi 3 kundan keyin tugaydi."
                                        )
                                    except:
                                        pass
                                
                            except Exception as e:
                                print(f"❌ Ogohlantirish yuborishda xato: {e}")
                    
                    # YANGI: Obuna muddati tugagan bo'lsa, kick qilish
                    if days_left <= 0 and user_data.get("in_group") and not user_data.get("banned"):
                        print(f"⏰ Obuna tugadi va kick qilinmoqda: user_id={user_id}")
                        
                        # Guruhdan chiqarish (kick)
                        kicked = await manage_group_user(user_id, "kick")
                        
                        if kicked:
                            user_data["in_group"] = False
                            user_data["banned"] = True
                            updated = True
                            
                            # Foydalanuvchiga xabar
                            try:
                                message = """<b>❌ Obunangiz tugadi!</b>

Sizning obunangizning muddati tugaganligi sababli guruhdan chiqarildingiz.

Yangi obuna olish uchun:
1. /start buyrug'ini bosing
2. 'To'lov qilish' tugmasini bosing
3. Yangi to'lov chekini yuboring

Yangi to'lov qilganingizdan so'ng, sizga yangi shaxsiy link yuboriladi."""
                                
                                await bot.send_message(
                                    chat_id=user_id,
                                    text=message,
                                    parse_mode="HTML"
                                )
                                print(f"✅ Foydalanuvchi chiqarildi: user_id={user_id}")
                            except Exception as e:
                                print(f"❌ Foydalanuvchiga xabar yuborishda xato: {e}")
            
            # Agar o'zgarishlar bo'lsa, faylni yangilash
            if updated:
                await save_users(users)
                print("📁 Foydalanuvchi ma'lumotlari yangilandi")
        
        except Exception as e:
            print(f"❌ Obuna tekshirishda xato: {e}")
        
        # Har 30 daqiqada tekshirish
        await asyncio.sleep(1800)

# Admin paneli
@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    users = await load_users()
    payments = await load_payments()
    
    total_users = len(users)
    active_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                     datetime.fromisoformat(u["subscription_end"]) > datetime.now())
    expired_subs = sum(1 for u in users.values() if u.get("subscription_end") and 
                      datetime.fromisoformat(u["subscription_end"]) <= datetime.now())
    banned_users = sum(1 for u in users.values() if u.get("banned"))
    
    total_payments = len(payments)
    confirmed_payments = sum(1 for p in payments.values() if p.get("status") == "confirmed")
    pending_payments = sum(1 for p in payments.values() if p.get("status") == "pending")
    
    # Guruh haqida ma'lumot
    group_info = ""
    if GROUP_ID and GROUP_ID.lstrip('-').isdigit():
        try:
            chat = await bot.get_chat(int(GROUP_ID))
            group_info = f"{chat.title}"
        except:
            group_info = "Guruh ma'lumotlari olinmadi"
    
    text = f"""<b>👑 Admin paneli</b>

<b>📊 Statistika:</b>
• Jami foydalanuvchilar: {total_users}
• Faol obunalar: {active_subs}
• Tugagan obunalar: {expired_subs}
• Bloklangan foydalanuvchilar: {banned_users}
• Jami to'lovlar: {total_payments}
• Tasdiqlangan to'lovlar: {confirmed_payments}
• Kutayotgan to'lovlar: {pending_payments}

<b>⚙️ Sozlamalar:</b>
• Guruh: {group_info}
• Guruh ID: {GROUP_ID or "Kiritilmagan"}
• To'lov miqdori: {PAYMENT_AMOUNT:,} so'm
• Karta raqami: {CARD_NUMBER}

<b>📝 Buyruqlar:</b>
• /unban user_id - foydalanuvchini blokdan chiqarish
• /kick user_id - foydalanuvchini guruhdan chiqarish
• /userinfo user_id - foydalanuvchi ma'lumotlari
• /createlink user_id - yangi link yaratish"""
    
    await message.answer(text, parse_mode="HTML")

# Foydalanuvchini blokdan chiqarish
@dp.message(Command("unban"))
async def unban_user_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Foydalanish: /unban user_id")
            return
        
        user_id = int(args[1])
        success = await manage_group_user(user_id, "unban")
        
        if success:
            # Foydalanuvchi ma'lumotlarini yangilash
            users = await load_users()
            user_id_str = str(user_id)
            
            if user_id_str in users:
                users[user_id_str]["banned"] = False
                await save_users(users)
            
            await message.answer(f"✅ Foydalanuvchi {user_id} blokdan chiqarildi.")
        else:
            await message.answer(f"❌ Foydalanuvchi {user_id} ni blokdan chiqarishda xato.")
            
    except ValueError:
        await message.answer("❌ Noto'g'ri user_id format. Raqam kiriting.")
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

# Foydalanuvchini guruhdan chiqarish (kick)
@dp.message(Command("kick"))
async def kick_user_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Foydalanish: /kick user_id")
            return
        
        user_id = int(args[1])
        success = await manage_group_user(user_id, "kick")
        
        if success:
            # Foydalanuvchi ma'lumotlarini yangilash
            users = await load_users()
            user_id_str = str(user_id)
            
            if user_id_str in users:
                users[user_id_str]["banned"] = True
                users[user_id_str]["in_group"] = False
                await save_users(users)
            
            await message.answer(f"✅ Foydalanuvchi {user_id} guruhdan chiqarildi.")
        else:
            await message.answer(f"❌ Foydalanuvchi {user_id} ni chiqarishda xato.")
            
    except ValueError:
        await message.answer("❌ Noto'g'ri user_id format. Raqam kiriting.")
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

# Yangi link yaratish (admin uchun)
@dp.message(Command("createlink"))
async def create_link_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Foydalanish: /createlink user_id")
            return
        
        user_id = int(args[1])
        
        # Foydalanuvchi ma'lumotlarini olish
        users = await load_users()
        user_id_str = str(user_id)
        
        if user_id_str in users:
            username = users[user_id_str].get("username", "foydalanuvchi")
            
            # Yangi link yaratish
            invite_link = await create_invite_link(user_id, username)
            
            if invite_link:
                # Foydalanuvchiga link yuborish (to'g'ri formatda)
                try:
                    message_text = f"""<b>🔗 Yangi kirish linki</b>

Siz uchun yangi guruh kirish linki yaratildi:

<a href="{invite_link}">👉 Guruhga kirish uchun bosing 👈</a>

<b>Yoki bu manzilni ko'chirib oling:</b>
<code>{invite_link}</code>

⚠️ <b>Eslatmalar:</b>
• Bu link faqat siz uchun
• 24 soat ichida faol
• Faqat 1 marta ishlatish mumkin
• Hech kimga bermang"""
                    
                    await bot.send_message(
                        chat_id=user_id,
                        text=message_text,
                        parse_mode="HTML",
                        disable_web_page_preview=False
                    )
                    
                    await message.answer(f"✅ Yangi link yaratildi va {user_id} foydalanuvchiga yuborildi.")
                    
                    # Admin uchun ham linkni yuborish
                    admin_message = f"""✅ Yangi link yaratildi:

👤 Foydalanuvchi: {user_id}
📛 Username: @{username}
🔗 Link: <a href="{invite_link}">Guruhga kirish</a>
📝 Ko'chirish uchun: <code>{invite_link}</code>"""
                    
                    await bot.send_message(
                        chat_id=ADMIN_ID,
                        text=admin_message,
                        parse_mode="HTML",
                        disable_web_page_preview=False
                    )
                    
                except Exception as e:
                    print(f"Foydalanuvchiga yuborishda xato: {e}")
                    await message.answer(f"✅ Yangi link yaratildi:\n\n<a href='{invite_link}'>Guruhga kirish</a>\n\nKo'chirish uchun: <code>{invite_link}</code>\n\nFoydalanuvchiga yuborishda xatolik.", parse_mode="HTML")
            else:
                await message.answer(f"❌ Link yaratishda xato.")
        else:
            await message.answer(f"❌ Foydalanuvchi {user_id} topilmadi.")
            
    except ValueError:
        await message.answer("❌ Noto'g'ri user_id format. Raqam kiriting.")
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

# Foydalanuvchi ma'lumotlari
@dp.message(Command("userinfo"))
async def user_info_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        args = message.text.split()
        if len(args) < 2:
            await message.answer("Foydalanish: /userinfo user_id")
            return
        
        user_id = args[1]
        users = await load_users()
        payments = await load_payments()
        
        if user_id in users:
            user_data = users[user_id]
            
            # To'lovlar soni
            user_payments = [p for p in payments.values() if p.get("user_id") == user_id]
            confirmed_payments = [p for p in user_payments if p.get("status") == "confirmed"]
            
            # Oxirgi to'lov sanasi
            last_payment = None
            if confirmed_payments:
                last_payment = max(confirmed_payments, key=lambda x: x.get("date", ""))
            
            text = f"""<b>👤 Foydalanuvchi ma'lumotlari</b>

🆔 <b>ID:</b> {user_id}
📛 <b>Username:</b> @{user_data.get("username", "Noma'lum")}
👤 <b>Ism:</b> {user_data.get("full_name", "Noma'lum")}
📅 <b>Qo'shilgan sana:</b> {user_data.get("join_date", "Noma'lum")}

<b>📊 Obuna ma'lumotlari:</b>
• Obuna tugashi: {user_data.get('subscription_end', "Yo'q")}
• Guruhda: {"Ha" if user_data.get('in_group') else "Yo'q"}
• Bloklangan: {"Ha" if user_data.get('banned') else "Yo'q"}

<b>💰 To'lovlar:</b>
• Jami to'lovlar: {len(user_payments)}
• Tasdiqlangan to'lovlar: {len(confirmed_payments)}"""
            
            if last_payment:
                last_date = datetime.fromisoformat(last_payment.get("date")).strftime("%Y-%m-%d %H:%M")
                text += f"\n• Oxirgi to'lov: {last_date}"
            
            await message.answer(text, parse_mode="HTML")
        else:
            await message.answer(f"❌ Foydalanuvchi {user_id} topilmadi.")
            
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)}")

# ============================================
# BACKUP FUNKSIYALARI (oxirgi qismga qo'shing)
# ============================================

# Backup fayllarini Telegram orqali yuborish
@dp.message(Command("getbackup"))
async def get_backup_command(message: Message):
    """Backup fayllarini Telegram orqali yuborish"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # Backup papkasini tekshirish
        backup_dir = Path("backup")
        if not backup_dir.exists():
            await message.answer("❌ Backup papkasi topilmadi! Avval backup yarating.")
            return
        
        # Barcha backup fayllarini topish
        user_backups = list(backup_dir.glob("users_backup_*.json"))
        payment_backups = list(backup_dir.glob("payments_backup_*.json"))
        
        if not user_backups and not payment_backups:
            await message.answer("❌ Backup fayllari topilmadi!")
            return
        
        await message.answer("📁 Backup fayllari yuborilmoqda... Iltimos, kuting.")
        
        # Oxirgi 3 ta backupni yuborish
        sent_count = 0
        
        # Users backup lari
        if user_backups:
            # Eng oxirgi 3 tasini saralash
            latest_users = sorted(user_backups, key=lambda x: x.stat().st_mtime, reverse=True)[:3]
            
            for backup_file in latest_users:
                try:
                    # Faylni o'qish
                    with open(backup_file, 'rb') as f:
                        file_content = f.read()
                    
                    # Fayl hajmini tekshirish (Telegram limiti 50MB)
                    file_size_mb = len(file_content) / (1024 * 1024)
                    
                    if file_size_mb > 45:
                        await message.answer(f"⚠️ {backup_file.name} juda katta ({file_size_mb:.1f}MB). Qisqartirilgan versiyasi yuboriladi.")
                        # Faqat oxirgi 1000 qatorni yuborish
                        with open(backup_file, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            last_lines = lines[-1000:] if len(lines) > 1000 else lines
                            file_content = ''.join(last_lines).encode('utf-8')
                    
                    # Faylni yuborish
                    await message.answer_document(
                        document=BufferedInputFile(
                            file_content,
                            filename=backup_file.name
                        ),
                        caption=f"👥 Users backup\n📅 {backup_file.name}\n📊 Fayl hajmi: {len(file_content)/1024:.1f} KB"
                    )
                    
                    sent_count += 1
                    await asyncio.sleep(1)  # Spamdan qochish uchun
                    
                except Exception as e:
                    await message.answer(f"❌ {backup_file.name} yuborishda xato: {str(e)[:100]}")
        
        # Payments backup lari
        if payment_backups:
            # Eng oxirgi 3 tasini saralash
            latest_payments = sorted(payment_backups, key=lambda x: x.stat().st_mtime, reverse=True)[:3]
            
            for backup_file in latest_payments:
                try:
                    # Faylni o'qish
                    with open(backup_file, 'rb') as f:
                        file_content = f.read()
                    
                    # Fayl hajmini tekshirish
                    file_size_mb = len(file_content) / (1024 * 1024)
                    
                    if file_size_mb > 45:
                        await message.answer(f"⚠️ {backup_file.name} juda katta ({file_size_mb:.1f}MB). Qisqartirilgan versiyasi yuboriladi.")
                        # Faqat oxirgi 1000 qatorni yuborish
                        with open(backup_file, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            last_lines = lines[-1000:] if len(lines) > 1000 else lines
                            file_content = ''.join(last_lines).encode('utf-8')
                    
                    # Faylni yuborish
                    await message.answer_document(
                        document=BufferedInputFile(
                            file_content,
                            filename=backup_file.name
                        ),
                        caption=f"💰 Payments backup\n📅 {backup_file.name}\n📊 Fayl hajmi: {len(file_content)/1024:.1f} KB"
                    )
                    
                    sent_count += 1
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    await message.answer(f"❌ {backup_file.name} yuborishda xato: {str(e)[:100]}")
        
        # Barcha backup fayllari ro'yxati
        await message.answer(
            f"✅ {sent_count} ta backup fayli yuborildi!\n\n"
            f"📁 Backuplar ro'yxati:\n"
            f"• Users backup: {len(user_backups)} ta\n"
            f"• Payments backup: {len(payment_backups)} ta\n\n"
            f"ℹ️ Fayllarni saqlash uchun Telegram da 'Save' tugmasini bosing."
        )
        
        # Log
        print(f"📤 Backup fayllari yuborildi: {sent_count} ta")
        
    except Exception as e:
        print(f"❌ Backup yuborishda xato: {e}")
        await message.answer(f"❌ Xato yuz berdi: {str(e)[:200]}")

# Barcha backup fayllarini ko'rish
@dp.message(Command("listbackup"))
async def list_backup_command(message: Message):
    """Backup fayllari ro'yxatini ko'rsatish"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        backup_dir = Path("backup")
        if not backup_dir.exists():
            await message.answer("❌ Backup papkasi topilmadi!")
            return
        
        # Barcha backup fayllarini topish
        user_backups = list(backup_dir.glob("users_backup_*.json"))
        payment_backups = list(backup_dir.glob("payments_backup_*.json"))
        
        if not user_backups and not payment_backups:
            await message.answer("📁 Backup fayllari yo'q!")
            return
        
        text = "📁 <b>Backup fayllari ro'yxati:</b>\n\n"
        
        # Users backup lari
        if user_backups:
            text += f"👥 <b>Users backup ({len(user_backups)} ta):</b>\n"
            # Eng oxirgi 5 tasini ko'rsatish
            latest_users = sorted(user_backups, key=lambda x: x.stat().st_mtime, reverse=True)[:5]
            
            for backup_file in latest_users:
                file_size_kb = backup_file.stat().st_size / 1024
                file_date = datetime.fromtimestamp(backup_file.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
                text += f"• {backup_file.name}\n  📅 {file_date} | 📊 {file_size_kb:.1f} KB\n"
            
            if len(user_backups) > 5:
                text += f"• ... va yana {len(user_backups) - 5} ta\n"
            
            text += "\n"
        
        # Payments backup lari
        if payment_backups:
            text += f"💰 <b>Payments backup ({len(payment_backups)} ta):</b>\n"
            # Eng oxirgi 5 tasini ko'rsatish
            latest_payments = sorted(payment_backups, key=lambda x: x.stat().st_mtime, reverse=True)[:5]
            
            for backup_file in latest_payments:
                file_size_kb = backup_file.stat().st_size / 1024
                file_date = datetime.fromtimestamp(backup_file.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
                text += f"• {backup_file.name}\n  📅 {file_date} | 📊 {file_size_kb:.1f} KB\n"
            
            if len(payment_backups) > 5:
                text += f"• ... va yana {len(payment_backups) - 5} ta\n"
        
        # Umumiy ma'lumot
        total_size_mb = sum(f.stat().st_size for f in user_backups + payment_backups) / (1024 * 1024)
        oldest_file = min(user_backups + payment_backups, key=lambda x: x.stat().st_mtime) if (user_backups or payment_backups) else None
        
        text += f"\n📊 <b>Umumiy ma'lumot:</b>\n"
        text += f"• Jami fayllar: {len(user_backups) + len(payment_backups)} ta\n"
        text += f"• Umumiy hajm: {total_size_mb:.1f} MB\n"
        
        if oldest_file:
            oldest_date = datetime.fromtimestamp(oldest_file.stat().st_mtime).strftime("%d.%m.%Y")
            text += f"• Eng eski backup: {oldest_date}\n"
        
        text += f"\n🔧 <b>Buyruqlar:</b>\n"
        text += f"• /getbackup - backup fayllarini olish\n"
        text += f"• /makebackup - yangi backup yaratish\n"
        text += f"• /cleanbackup - eski backup larni o'chirish\n"
        
        await message.answer(text, parse_mode="HTML")
        
    except Exception as e:
        await message.answer(f"❌ Xato: {str(e)[:200]}")

# Yangi backup yaratish (komanda orqali)
@dp.message(Command("makebackup"))
async def make_backup_command(message: Message):
    """Yangi backup yaratish"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # users.json backup
        users = await load_users()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        users_backup_file = f"backup/users_backup_{timestamp}.json"
        
        # Backup papkasini yaratish
        Path("backup").mkdir(exist_ok=True)
        
        await save_json(users_backup_file, users)
        
        # payments.json backup
        payments = await load_payments()
        payments_backup_file = f"backup/payments_backup_{timestamp}.json"
        await save_json(payments_backup_file, payments)
        
        # Backup hajmini hisoblash
        users_size_kb = Path(users_backup_file).stat().st_size / 1024
        payments_size_kb = Path(payments_backup_file).stat().st_size / 1024
        
        text = f"""✅ <b>Yangi backup yaratildi!</b>

📁 <b>Yaratilgan fayllar:</b>
• {users_backup_file}
  📊 {users_size_kb:.1f} KB | 👥 {len(users)} ta foydalanuvchi

• {payments_backup_file}
  📊 {payments_size_kb:.1f} KB | 💰 {len(payments)} ta to'lov

📈 <b>Statistika:</b>
• Faol obunachilar: {sum(1 for u in users.values() if u.get('subscription_end') and datetime.fromisoformat(u['subscription_end']) > datetime.now())}
• Tugagan obunachilar: {sum(1 for u in users.values() if u.get('subscription_end') and datetime.fromisoformat(u['subscription_end']) <= datetime.now())}
• Tasdiqlangan to'lovlar: {sum(1 for p in payments.values() if p.get('status') == 'confirmed')}

🔧 <b>Keyingi amallar:</b>
• /getbackup - backup fayllarini olish
• /listbackup - barcha backup larni ko'rish"""

        await message.answer(text, parse_mode="HTML")
        
        # Log
        print(f"✅ Yangi backup yaratildi: {timestamp}")
        
    except Exception as e:
        print(f"❌ Backup yaratishda xato: {e}")
        await message.answer(f"❌ Backup yaratishda xato: {str(e)[:200]}")

# Eski backup larni tozalash
@dp.message(Command("cleanbackup"))
async def clean_backup_command(message: Message):
    """Eski backup fayllarini o'chirish"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    
    try:
        # Faqat 7 kun oldingi backup larni saqlash
        backup_dir = Path("backup")
        if not backup_dir.exists():
            await message.answer("❌ Backup papkasi topilmadi!")
            return
        
        # Barcha backup fayllarini topish
        all_backups = list(backup_dir.glob("*_backup_*.json"))
        
        if not all_backups:
            await message.answer("❌ Backup fayllari topilmadi!")
            return
        
        # 7 kun oldingi vaqt
        cutoff_time = datetime.now() - timedelta(days=7)
        deleted_count = 0
        kept_count = 0
        
        for backup_file in all_backups:
            file_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
            
            if file_time < cutoff_time:
                # Faylni o'chirish
                backup_file.unlink()
                deleted_count += 1
            else:
                kept_count += 1
        
        text = f"""🧹 <b>Backup tozalash tugadi!</b>

📊 <b>Natijalar:</b>
• 🗑️ O'chirildi: {deleted_count} ta (7 kundan eski)
• 💾 Saqlandi: {kept_count} ta (7 kun ichidagi)

ℹ️ <b>Eslatma:</b>
• Faqat 7 kun ichidagi backup lar saqlanadi
• Kunda bir marta backup qilish tavsiya etiladi
• Muhim backup larni /getbackup orqali saqlang

🔧 <b>Buyruqlar:</b>
• /makebackup - yangi backup yaratish
• /getbackup - backup fayllarini olish
• /listbackup - barcha backup larni ko'rish"""

        await message.answer(text, parse_mode="HTML")
        
        # Log
        print(f"🧹 Backup tozalandi: {deleted_count} ta o'chirildi, {kept_count} ta saqlandi")
        
    except Exception as e:
        print(f"❌ Backup tozalashda xato: {e}")
        await message.answer(f"❌ Backup tozalashda xato: {str(e)[:200]}")


# Asosiy funksiya
async def main():
    # JSON fayllarni yaratish
    for file in [USERS_FILE, PAYMENTS_FILE]:
        if not Path(file).exists():
            await save_json(file, {})
            print(f"📄 {file} fayli yaratildi")
    
    # Backup papkasini yaratish
    Path("backup").mkdir(exist_ok=True)
    
    # Bot ma'lumotlarini ko'rsatish
    try:
        bot_info = await bot.get_me()
        print(f"\n{'='*50}")
        print(f"🤖 Bot ismiga tushdi: @{bot_info.username}")
        print(f"👑 Admin ID: {ADMIN_ID}")
        print(f"💰 To'lov miqdori: {PAYMENT_AMOUNT:,} so'm")
        print(f"💳 Karta raqami: {CARD_NUMBER}")
        print(f"👥 Guruh ID: {GROUP_ID}")
        print(f"{'='*50}")
        print("⏳ Bot ishga tushmoqda...\n")
        
        # Bot huquqlarini tekshirish
        if GROUP_ID and GROUP_ID.lstrip('-').isdigit():
            try:
                chat = await bot.get_chat(int(GROUP_ID))
                print(f"✅ Guruh topildi: {chat.title}")
                
                # Bot huquqlarini tekshirish
                member = await bot.get_chat_member(int(GROUP_ID), bot_info.id)
                if member.status == 'administrator':
                    print("✅ Bot guruhda admin")
                    
                    # Zarur huquqlarni tekshirish
                    if member.can_invite_users:
                        print("✅ Botda yangi link yaratish huquqi bor")
                    else:
                        print("❌ Botda link yaratish huquqi yo'q!")
                        
                    if member.can_restrict_members:
                        print("✅ Botda foydalanuvchilarni bloklash huquqi bor")
                    else:
                        print("❌ Botda bloklash huquqi yo'q!")
                        
                else:
                    print("❌ Bot guruhda admin emas!")
                    
            except Exception as e:
                print(f"❌ Guruhni tekshirishda xato: {e}")
        
    except Exception as e:
        print(f"❌ Bot ma'lumotlarini olishda xato: {e}")
        return
    
    # Obuna tekshiruvini parallel ishlatish
    asyncio.create_task(check_subscriptions())
    
    # Botni ishga tushirish
    try:
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Botni ishga tushirishda xato: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot to'xtatildi")
    except Exception as e:
        print(f"❌ Xato: {e}")
        import traceback
        traceback.print_exc()