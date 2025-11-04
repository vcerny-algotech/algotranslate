from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Request, Header, Form, FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from datetime import datetime

from ad_authorization import get_current_user
from dotenv import load_dotenv, find_dotenv
import os
import io
import mimetypes
import uvicorn

_ = load_dotenv(find_dotenv())

import deepl

translator=deepl.Translator(auth_key=os.getenv('DEEPL_API_KEY'))
app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Specify allowed origins, or use ["*"] for all
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods including OPTIONS
    allow_headers=["*"],  # Allow all headers
)
# DEEPL_API_URL="https://api.deepl.com/v2"

@app.post("/api/translate/document")
async def upload_document(
    user = Depends(get_current_user),
    target_lang: str = Form(...),
    source_lang: str = Form(None),
    file: UploadFile = File(None),
    glossary_id: str = Form(None),
    formality: str = Form(None),
    output_format: str = Form(None)
):
    print(f"Translation made by: {user}, file_size: {file.size}, target_lang: {target_lang}")
    # Prepare the input and output files for translation
    input_file = file.file  # File-like object for the uploaded file
    output_file = io.BytesIO()  # In-memory bytes buffer for the translated file

    # Create a temporary file with the original filename
    file_suffix=file.filename[file.filename.rfind('.'):]
    with NamedTemporaryFile(suffix=file_suffix) as temp_file:
        temp_file.write(input_file.read())  # Copy content from input_file
        temp_file.seek(0)  # Reset file pointer
        temp_file.name = file.filename

        try:
            # Perform the document translation
            document_status = translator.translate_document(
                temp_file,
                output_file,
                target_lang=target_lang,
                source_lang=source_lang,
                glossary=glossary_id,
                formality=formality,
                output_format=output_format
            )
            print(f"Translation: {document_status.status}, billed chars: {document_status.billed_characters}")
            # Write this also to usage_log.csv
            with open('usage_log.csv', 'a') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"{timestamp},{user},{file.filename},{file.size},{target_lang},{document_status.billed_characters}\n")
        except deepl.DocumentTranslationException as error:
            # Handle exceptions related to document translation
            document_id = error.document_handle.document_id
            document_key = error.document_handle.document_key
            error = {
                "error": f"Document translation failed: {str(error)}",
                "document_id": document_id,
                "document_key": document_key
            }
            print(error)
            raise HTTPException(status_code=400, detail=error["error"])
        except deepl.DeepLException as error:
            # Handle other DeepL exceptions
            print(f"An error occurred: {error}")
            raise HTTPException(status_code=400, detail=str(error))

    # Reset the buffer position to the beginning
    output_file.seek(0)

    # Determine the media type of the translated file
    if output_format:
        ext = '.' + output_format.lstrip('.')
    else:
        ext = os.path.splitext(file.filename)[1]
    media_type = mimetypes.guess_type('file' + ext)[0] or "application/octet-stream"

    # Set the filename for the translated file
    translated_filename = f"translated_{file.filename}"
    safe_filename = quote(translated_filename)

    # Return the translated document as a streaming response
    response = StreamingResponse(output_file, media_type=media_type)
    response.headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{safe_filename}"
    return response

def main():
    uvicorn.run(
        "server:app",
        reload=True,
        loop="asyncio",
        host="127.0.0.1",
        port=8000
    )