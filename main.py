import os, io, json, zipfile, asyncio

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import BufferedInputFile
from aiogram.filters import Command
from docxtpl import DocxTemplate

# Токен: сначала берём из переменной окружения, если нет — впишите сюда вручную
TOKEN = os.getenv("BOT_TOKEN", "СЮДА_ВСТАВЬТЕ_ВАШ_ТОКЕН")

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
        "Здравствуйте! Я бот для заполнения доверенностей.\n\n"
        "Пришлите JSON-файл с данными. В каждой записи укажите:\n"
        "- document_type: bank / prokuratura / psb / sudebnaya\n"
        "- остальные поля — ФИО, паспорт, реквизиты и т.д.\n\n"
        "В ответ получите ZIP с готовыми документами."
    )

@router.message(F.document)
async def handle_doc(message, bot):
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
            tpath = TEMPLATES.get(
                entry.get("document_type", "sudebnaya"),
                "template_sudebnaya_ooo.docx"
            )
            try:
                doc = DocxTemplate(tpath)
            except FileNotFoundError:
                continue
            # сокращённое ФИО из полного
            fio_full = entry.get("fio_predstavitelya_polnostyu", "")
            parts = fio_full.split()
            if len(parts) >= 3:
                entry.setdefault("short_fio", f"{parts[0]} {parts[1][0]}.{parts[2][0]}.")
            doc.render(entry)
            b = io.BytesIO()
            doc.save(b)
            b.seek(0)
            z.writestr(f"{tpath.replace('.docx','')}_{i}.docx", b.getvalue())
            made += 1

    if made == 0:
        await message.answer("Не удалось создать ни одного документа. Проверьте поля document_type.")
        return
    out.seek(0)
    await message.answer_document(
        BufferedInputFile(out.getvalue(), filename="documents.zip")
    )

async def main():
    bot = Bot(TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
