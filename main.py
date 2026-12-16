import os, json, zipfile, io
from aiogram import Router, F
from aiogram.types import FSInputFile
from docxtpl import DocxTemplate

router = Router()

@router.message(F.document)
async def generate_docs(message):
    file = await message.document.download_as_bytearray()
    try:
        data = json.loads(file.decode())
    except:
        await message.answer("Ошибка: файл должен быть валидным JSON.")
        return

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as zipf:
        for i, entry in enumerate(data):
            parts = entry["full_fio"].split()
            entry["short_fio"] = f"{parts}.{parts}. {parts}"
            
            doc = DocxTemplate("template_contract.docx")
            doc.render(entry)
            filename = f"contract_{i+1}.docx"
            doc.save(filename)
            zipf.write(filename)
            os.remove(filename)

    zip_buffer.seek(0)
    await message.answer_document(FSInputFile(path=zip_buffer, filename="contracts.zip"))
