import os, io, json, zipfile, asyncio, traceback

# Токен: сначала переменная окружения, потом значение ниже
TOKEN = os.getenv("BOT_TOKEN", "9214572631:AAEXnN95G5Ksj_IWFOUtNgvT62huMGO0cGM")

DATA_DIR = os.getenv("DATA_DIR", "/app/data")

def log_error(text):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "error.log"), "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass
    print(text, flush=True)

try:
    from aiogram import Bot, Dispatcher, Router, F
    from aiogram.types import BufferedInputFile
    from aiogram.filters import Command
    from docxtpl import DocxTemplate
except Exception:
    log_error("ОШИБКА ИМПОРТА:\n" + traceback.format_exc())
    raise

router = Router()

TEMPLATES = {
    "sudebnaya": "template_sudebnaya_ooo.docx",
    "prokuratura": "template_prokuratura.docx",
    "bank": "template_bank.docx",
    "psb": "template_psb_notarius.docx",
}

@router.message(Command("start"))
async def cmd_start(message):
    await message.answer(
        "Здравствуйте! Пришлите JSON-файл с данными для доверенностей.\n"
        "В каждой записи укажите document_type: bank / prokuratura / psb / sudebnaya."
    )

@router.message(F.document)
async def handle_doc(message, bot: Bot):
    buf = io.BytesIO()
    await bot.download(message.document, buf)
    buf.seek(0)
    try:
        data = json.loads(buf.getvalue().decode("utf-8"))
    except Exception:
        await message.answer("Ошибка: пришлите файл в формате JSON.")
        return
    if isinstance(data, dict):
        data = [data]

    out = io.BytesIO()
    made = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i, entry in enumerate(data, 1):
            tpath = TEMPLATES.get(entry.get("document_type", "sudebnaya"),
                                  "template_sudebnaya_ooo.docx")
            if not os.path.exists(tpath):
                log_error(f"Шаблон не найден: {tpath}")
                continue
            try:
                doc = DocxTemplate(tpath)
                fio_full = entry.get("fio_predstavitelya_polnostyu", "")
                parts = fio_full.split()
                if len(parts) >= 3:
                    entry.setdefault("short_fio", f"{parts[0]} {parts[1][0]}.{parts[2][0]}.")
                doc.render(entry)
                b = io.BytesIO()
                doc.save(b)
                b.seek(0)
                z.writestr(f"{tpath.replace('.docx', '')}_{i}.docx", b.getvalue())
                made += 1
            except Exception:
                log_error(f"Ошибка в записи {i}:\n{traceback.format_exc()}")

    if made == 0:
        await message.answer("Ни один документ не создан. Проверьте document_type и поля данных.")
        return
    out.seek(0)
    await message.answer_document(BufferedInputFile(out.getvalue(), filename="documents.zip"))

async def main():
    bot = Bot(TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    log_error("Бот запускается...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

