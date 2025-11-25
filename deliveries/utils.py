# deliveries/utils.py
import qrcode
import io
from django.core.files.base import ContentFile

def generate_qr_code(data):
    qr = qrcode.make(data)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
