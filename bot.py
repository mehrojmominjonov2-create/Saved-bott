import os,re,html,glob,shutil,asyncio,tempfile,uuid
import yt_dlp
from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart,Command
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import FSInputFile,InlineKeyboardMarkup,InlineKeyboardButton,ReplyKeyboardMarkup,KeyboardButton
LOCAL=os.getenv("LOCAL_API")
MAX=(1990 if LOCAL else 49)*1024*1024
ADM="admin.txt"
URL=re.compile(r"https?://\S+")
SEM=asyncio.Semaphore(3)
LINKS={}
SES=AiohttpSession(api=TelegramAPIServer.from_base(LOCAL,is_local=True),timeout=1800) if LOCAL else AiohttpSession(timeout=300)
bot=Bot(os.getenv("BOT_TOKEN") or "9192761828:AAGptRg7q2avdaQ-owP4XLcKGA5R7bP-Jpk",session=SES,default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp=Dispatcher()
KB=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📖 Yo'riqnoma")]],resize_keyboard=True)
def dl(url,audio,d):
    o={"outtmpl":d+"/%(id)s.%(ext)s","quiet":True,"noplaylist":True,"merge_output_format":"mp4"}
    if os.path.exists("cookies.txt"):o["cookiefile"]="cookies.txt"
    lim=MAX*0.93
    if audio:
        o["format"]="bestaudio/best"
        q=192
        if not LOCAL:
            with yt_dlp.YoutubeDL(o) as y:i=y.extract_info(url,download=False)
            du=i.get("duration") or 0
            q=next((k for k in (192,128,96,64,48,32) if not du or du*k*125<=lim),0)
            if not q:raise RuntimeError("Juda uzun: audio ham 50 MB dan katta.")
        o["postprocessors"]=[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":str(q)}]
    else:
        f="bv*[height<=1080]+ba/b[height<=1080]"
        if not LOCAL:
            f=None;big=False
            for h in (1080,720,480,360,240,144):
                g="bv*[height<=%d]+ba/b[height<=%d]"%(h,h)
                try:
                    with yt_dlp.YoutubeDL({**o,"format":g}) as y:i=y.extract_info(url,download=False)
                except Exception:
                    continue
                rf=i.get("requested_formats") or [i]
                sz=sum((x.get("filesize") or x.get("filesize_approx") or 0) for x in rf)
                if sz<=lim:
                    f=g;break
                big=True
            if not f:
                if big:raise RuntimeError("Video juda uzun: eng past sifatda ham 50 MB dan katta. Videodagi 🎵 Audio tugmasini ishlating.")
                f="b"
        o["format"]=f
    with yt_dlp.YoutubeDL(o) as y:
        i=y.extract_info(url,download=True)
    fl=glob.glob(d+"/*")
    return (fl[0] if fl else None),(i.get("title") or "")
def srch(q):
    with yt_dlp.YoutubeDL({"quiet":True,"extract_flat":True}) as y:
        r=y.extract_info("ytsearch5:"+q,download=False)
    return [(e["title"],e["id"]) for e in r["entries"] if e.get("id")]
async def job(m,url,audio):
    s=await m.answer("⏳ Yuklanmoqda...")
    try:
        async with SEM:
            with tempfile.TemporaryDirectory() as d:
                f,t=await asyncio.to_thread(dl,url,audio,d)
                if not f:raise RuntimeError("yo'q")
                if os.path.getsize(f)>MAX:
                    await m.answer("❌ Fayl %d MB dan katta."%(MAX>>20));return
                t=html.escape(t[:200])
                ext=f.rsplit(".",1)[-1].lower()
                if audio:
                    await m.answer_audio(FSInputFile(f),title=t)
                elif ext in("jpg","jpeg","png","webp"):
                    await m.answer_photo(FSInputFile(f))
                else:
                    k=uuid.uuid4().hex[:8];LINKS[k]=url
                    b=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎵 Audio (mp3)",callback_data="a:"+k)]])
                    await m.answer_video(FSInputFile(f),caption=t,reply_markup=b)
    except Exception as e:
        er=str(e);print(er)
        w="❌ Yuklab bo'lmadi.\n<code>"+html.escape(er[-250:])+"</code>"
        if "instagram" in url and any(x in er.lower() for x in("login","cookie","rate","private","empty media","not available")):
            w+="\n\n🍪 Instagram login talab qilmoqda. Adminlik: /admin, keyin cookies.txt faylini shu botga yuboring."
        await m.answer(w)
    finally:
        try:await s.delete()
        except Exception:pass
@dp.message(CommandStart())
async def start(m):
    n=html.escape(m.from_user.full_name)
    await m.answer(f"📥 <b>MEDIA SAVER</b>\n\nAssalomu alaykum, <b>{n}</b>! 👋\nHavolani yuboring — videoni tez va sifatli yuklab beraman.\n\n<blockquote>▶️ <b>YouTube</b> — video (1080p gacha) va audio\n📸 <b>Instagram</b> — reels, post, video\n🎵 <b>TikTok</b> — suv belgisiz video\n📌 <b>Pinterest</b> — video va rasm</blockquote>\n\n🎵 Videodan audio ajratib beraman!\n🔎 Qo'shiq nomini yozsangiz — qidirib topaman.",reply_markup=KB)
def isadm(m):
    return os.path.exists(ADM) and open(ADM).read().strip()==str(m.from_user.id)
@dp.message(Command("admin"))
async def adm(m):
    if not os.path.exists(ADM):
        open(ADM,"w").write(str(m.from_user.id));await m.answer("✅ Siz admin bo'ldingiz. Endi cookies.txt yuboring.")
    else:
        await m.answer("✅ Siz adminsiz." if isadm(m) else "Admin allaqachon tayinlangan.")
@dp.message(F.document)
async def doc(m):
    if not isadm(m) or not (m.document.file_name or "").lower().endswith(".txt"):return
    f=await bot.get_file(m.document.file_id)
    if LOCAL:shutil.copy(f.file_path,"cookies.txt")
    else:await bot.download_file(f.file_path,"cookies.txt")
    await m.answer("✅ cookies.txt saqlandi. Instagram havolasini qayta yuboring.")
@dp.message(F.text=="📖 Yo'riqnoma")
async def guide(m):
    await m.answer("📖 <b>Yo'riqnoma</b>\n\n1. Havolani yuboring — video keladi.\n2. Videodagi «🎵 Audio» tugmasi — mp3 beradi.\n3. Qo'shiq nomini yozing — natijalardan tanlang.\n\nLimit: %d MB.\n\n🍪 Instagram ishlamasa: /admin yozing, so'ng cookies.txt faylini botga yuboring."%(MAX>>20))
@dp.message(F.text)
async def text(m):
    u=URL.search(m.text)
    if u:
        await job(m,u.group(0),False);return
    try:
        r=await asyncio.to_thread(srch,m.text)
    except Exception:
        r=[]
    if not r:
        await m.answer("❌ Hech narsa topilmadi.");return
    b=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎵 "+t[:55],callback_data="s:"+i)] for t,i in r])
    await m.answer("🔎 Natijalar:",reply_markup=b)
@dp.callback_query(F.data.startswith("a:"))
async def cba(c):
    await c.answer()
    u=LINKS.get(c.data[2:])
    if not u:
        await c.message.answer("❌ Havola eskirgan, qayta yuboring.");return
    await job(c.message,u,True)
@dp.callback_query(F.data.startswith("s:"))
async def cbs(c):
    await c.answer()
    await job(c.message,"https://www.youtube.com/watch?v="+c.data[2:],True)
async def main():
    await dp.start_polling(bot)
asyncio.run(main())
