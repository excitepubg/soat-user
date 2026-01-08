import os
import asyncio
from datetime import datetime
import logging
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.account import UpdateProfileRequest

# Logging sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Konfiguratsiya - Render environment variables
API_ID = int(os.environ.get('API_ID', 28030954))
API_HASH = os.environ.get('API_HASH', '4ad77a46c8ced9aed6f557742b0333ec')
PHONE_NUMBER = os.environ.get('PHONE_NUMBER', '+998906659909')
SESSION_STRING = os.environ.get('SESSION_STRING', '')


# Unicode font stillari
FONT_STYLES = [
    "0123456789:",  # Normal
    "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡:",  # Double-struck
    "０１２３４５６７８９：",  # Fullwidth
    "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗:",  # Mathematical bold
    "𝟢𝟣𝟤𝟥𝟦𝟧𝟨𝟩𝟪𝟫:",  # Mathematical sans-serif
    "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵:",  # Mathematical sans-serif bold
    "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿:",  # Mathematical monospace
    "⓪①②③④⑤⑥⑦⑧⑨:",  # Circled
    "⑴⑵⑶⑷⑸⑹⑺⑻⑼:",  # Parenthesized
    "⓿❶❷❸❹❺❻❼❽❾:",  # Negative circled
]

DIGIT_MAP = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4,
    '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    ':': 10
}

def convert_time_to_font(time_str, font_style):
    """Vaqtni berilgan font stiliga o'girish"""
    font_chars = list(font_style)
    result = []
    for char in time_str:
        if char in DIGIT_MAP:
            idx = DIGIT_MAP[char]
            if idx < len(font_chars):
                result.append(font_chars[idx])
            else:
                result.append(char)
        else:
            result.append(char)
    return ''.join(result)

def get_current_time_formatted(font_style):
    """Joriy vaqtni HH:MM formatida berilgan fontda olish"""
    current_time = datetime.now().strftime("%H:%M")
    return convert_time_to_font(current_time, font_style)

class ClockUserBot:
    def __init__(self):
        # StringSession yordamida connection
        if SESSION_STRING:
            self.client = TelegramClient(
                StringSession(SESSION_STRING), 
                API_ID, 
                API_HASH
            )
        else:
            self.client = TelegramClient('userbot_session', API_ID, API_HASH)
        
        self.original_first_name = None
        self.original_last_name = None
        self.running = False
        self.font_index = 0
        
    async def initialize(self):
        """Dastlabki sozlamalar"""
        # Avvalgi session bor-yo'qligini tekshirish
        if not SESSION_STRING:
            await self.client.start(phone=PHONE_NUMBER)
            # Yangi session string-ni olish va chop etish
            session_string = self.client.session.save()
            logger.info(f"YANGI SESSION STRING (buni SESSION_STRING environment variable sifatida saqlang):")
            logger.info(f"{session_string}")
        else:
            await self.client.start()
        
        # Asl profil ma'lumotlarini saqlash
        me = await self.client.get_me()
        self.original_first_name = me.first_name or ""
        self.original_last_name = me.last_name or ""
        
        logger.info(f"Telegram-ga ulandi: {me.username or me.phone}")
        logger.info(f"Asl ism: {self.original_first_name} {self.original_last_name or ''}")
        logger.info(f"Mavjud font stillari: {len(FONT_STYLES)}")
        
    async def update_profile_clock(self):
        """Profilni yangilash"""
        try:
            # Joriy vaqt va font
            font_style = FONT_STYLES[self.font_index % len(FONT_STYLES)]
            current_time = get_current_time_formatted(font_style)
            
            # Yangilash
            await self.client(UpdateProfileRequest(
                first_name=self.original_first_name,
                last_name=f" {current_time}"
            ))
            
            logger.info(f"Yangilandi: {self.original_first_name} {current_time} "
                       f"(Font: {self.font_index % len(FONT_STYLES) + 1}/{len(FONT_STYLES)})")
            
            self.font_index += 1
            return True
            
        except Exception as e:
            logger.error(f"Profilni yangilashda xato: {e}")
            return False
    
    async def restore_original_name(self):
        """Asl ismni tiklash"""
        if self.original_first_name is not None:
            try:
                await self.client(UpdateProfileRequest(
                    first_name=self.original_first_name,
                    last_name=self.original_last_name or ""
                ))
                logger.info(f"Asl ism tiklandi: {self.original_first_name} {self.original_last_name or ''}")
            except Exception as e:
                logger.error(f"Ismni tiklashda xato: {e}")
    
    async def run(self):
        """Asosiy ishchi loop"""
        await self.initialize()
        
        logger.info("Vaqt yangilash loop-i ishga tushdi...")
        self.running = True
        
        while self.running:
            try:
                success = await self.update_profile_clock()
                
                # Yangilash orasida 60 soniya kutish
                await asyncio.sleep(60)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Loop-da xato: {e}")
                # 60 soniya kutib qayta urinish
                await asyncio.sleep(60)
    
    async def stop(self):
        """To'xtatish"""
        logger.info("Userbot to'xtatilmoqda...")
        self.running = False
        await self.restore_original_name()
        await self.client.disconnect()
        logger.info("Userbot to'xtatildi.")

async def main():
    """Asosiy funksiya"""
    logger.info("=" * 50)
    logger.info("Telegram Real-Time Clock UserBot")
    logger.info("Render.com-da serverlashtirilgan")
    logger.info("=" * 50)
    
    userbot = ClockUserBot()
    
    try:
        await userbot.run()
    except KeyboardInterrupt:
        logger.info("Foydalanuvchi tomonidan to'xtatildi")
        await userbot.stop()
    except Exception as e:
        logger.error(f"Jiddiy xato: {e}")
        await userbot.stop()

if __name__ == "__main__":
    # Render uchun: asyncio.run() o'rniga manual boshqaruv
    loop = asyncio.get_event_loop()
    
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("Dastur to'xtatildi")
    finally:
        loop.close()