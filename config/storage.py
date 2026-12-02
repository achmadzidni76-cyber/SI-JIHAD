import io
import mimetypes
import os
import posixpath
import uuid

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.db import connection
from django.http import Http404, HttpResponse
from django.utils import timezone
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps, UnidentifiedImageError


MAX_UPLOAD_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def process_uploaded_image(uploaded_file, prefix='avatars', max_size=(512, 512), square=True):
    """Validate, EXIF-orient, resize, and optimize an uploaded image into JPEG ContentFile."""
    if not uploaded_file:
        return None
    if getattr(uploaded_file, 'size', 0) > MAX_UPLOAD_IMAGE_BYTES:
        raise ValueError("Ukuran foto maksimal 5 MB.")

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                alpha = img.split()[-1] if 'A' in img.mode else None
                background.paste(img, mask=alpha)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            if square:
                img = ImageOps.fit(img, max_size, method=Image.Resampling.LANCZOS)
            else:
                img.thumbnail(max_size, method=Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            img.save(buf, format='JPEG', quality=86, optimize=True)
            buf.seek(0)
    except (UnidentifiedImageError, OSError):
        raise ValueError("File yang diunggah harus berupa gambar valid (JPG, PNG, atau WEBP).")

    safe_prefix = (prefix or 'uploads').strip('/')
    filename = f"{safe_prefix}_{uuid.uuid4().hex[:16]}.jpg"
    return ContentFile(buf.getvalue(), name=filename)


@deconstructible
class DatabaseMediaStorage(Storage):
    """Store uploaded media in DB (serverless-safe on Vercel) with local disk fallback."""

    TABLE_NAME = 'sijihad_media_blobs'

    def __init__(self, location=None, base_url=None):
        self._fs = FileSystemStorage(
            location=location or settings.MEDIA_ROOT,
            base_url=base_url or settings.MEDIA_URL,
        )

    def _normalize_name(self, name):
        clean = posixpath.normpath((name or '').replace('\\', '/')).lstrip('/')
        if clean.startswith('..') or '/../' in clean or clean == '.':
            raise ValueError("Path media tidak valid.")
        return clean

    def _ensure_table(self):
        vendor = connection.vendor
        if vendor == 'postgresql':
            blob_type = 'BYTEA'
            dt_type = 'TIMESTAMP'
        elif vendor == 'mysql':
            blob_type = 'LONGBLOB'
            dt_type = 'DATETIME'
        else:
            blob_type = 'BLOB'
            dt_type = 'DATETIME'

        sql = f"""
            CREATE TABLE IF NOT EXISTS {self.TABLE_NAME} (
                file_name VARCHAR(255) PRIMARY KEY,
                content_type VARCHAR(120) NOT NULL,
                file_size INTEGER NOT NULL,
                data {blob_type} NOT NULL,
                updated_at {dt_type} NOT NULL
            )
        """
        with connection.cursor() as cursor:
            cursor.execute(sql)

    def get_valid_name(self, name):
        return self._fs.get_valid_name(name)

    def get_available_name(self, name, max_length=None):
        clean = self._normalize_name(name)
        directory, filename = posixpath.split(clean)
        stem, ext = posixpath.splitext(filename)
        if not self.exists(clean):
            candidate = clean
        else:
            candidate = posixpath.join(directory, f"{stem}_{uuid.uuid4().hex[:8]}{ext}").lstrip('/')
        if max_length and len(candidate) > max_length:
            overflow = len(candidate) - max_length
            short_stem = stem[: max(1, len(stem) - overflow - 9)]
            candidate = posixpath.join(directory, f"{short_stem}_{uuid.uuid4().hex[:8]}{ext}").lstrip('/')
        return candidate

    def _save(self, name, content):
        clean = self._normalize_name(name)
        if hasattr(content, 'seek'):
            content.seek(0)
        raw_bytes = content.read()
        if isinstance(raw_bytes, str):
            raw_bytes = raw_bytes.encode('utf-8')

        content_type = getattr(content, 'content_type', None) or mimetypes.guess_type(clean)[0] or 'application/octet-stream'
        file_size = len(raw_bytes)
        now = timezone.now().replace(tzinfo=None)

        self._ensure_table()
        vendor = connection.vendor
        with connection.cursor() as cursor:
            if vendor == 'mysql':
                cursor.execute(
                    f"""
                    INSERT INTO {self.TABLE_NAME} (file_name, content_type, file_size, data, updated_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        content_type = VALUES(content_type),
                        file_size = VALUES(file_size),
                        data = VALUES(data),
                        updated_at = VALUES(updated_at)
                    """,
                    [clean, content_type, file_size, raw_bytes, now],
                )
            else:
                cursor.execute(
                    f"""
                    INSERT INTO {self.TABLE_NAME} (file_name, content_type, file_size, data, updated_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (file_name) DO UPDATE SET
                        content_type = EXCLUDED.content_type,
                        file_size = EXCLUDED.file_size,
                        data = EXCLUDED.data,
                        updated_at = EXCLUDED.updated_at
                    """,
                    [clean, content_type, file_size, raw_bytes, now],
                )

        if not getattr(settings, 'IS_VERCEL', False):
            try:
                if self._fs.exists(clean):
                    self._fs.delete(clean)
                self._fs.save(clean, ContentFile(raw_bytes))
            except OSError:
                pass

        return clean

    def _get_blob_row(self, name):
        clean = self._normalize_name(name)
        try:
            self._ensure_table()
            with connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT content_type, file_size, data FROM {self.TABLE_NAME} WHERE file_name = %s",
                    [clean],
                )
                return cursor.fetchone()
        except Exception:
            return None

    def _open(self, name, mode='rb'):
        clean = self._normalize_name(name)
        row = self._get_blob_row(clean)
        if row:
            return ContentFile(bytes(row[2]), name=clean)
        if self._fs.exists(clean):
            return self._fs.open(clean, mode=mode)
        raise FileNotFoundError(f"Media file not found: {clean}")

    def exists(self, name):
        if not name:
            return False
        clean = self._normalize_name(name)
        try:
            self._ensure_table()
            with connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT 1 FROM {self.TABLE_NAME} WHERE file_name = %s",
                    [clean],
                )
                if cursor.fetchone():
                    return True
        except Exception:
            pass
        return self._fs.exists(clean)

    def delete(self, name):
        if not name:
            return
        clean = self._normalize_name(name)
        try:
            self._ensure_table()
            with connection.cursor() as cursor:
                cursor.execute(f"DELETE FROM {self.TABLE_NAME} WHERE file_name = %s", [clean])
        except Exception:
            pass
        if self._fs.exists(clean):
            try:
                self._fs.delete(clean)
            except OSError:
                pass

    def size(self, name):
        clean = self._normalize_name(name)
        row = self._get_blob_row(clean)
        if row:
            return int(row[1])
        return self._fs.size(clean)

    def url(self, name):
        if not name:
            return ''
        clean = self._normalize_name(name)
        base = (settings.MEDIA_URL or '/media/').rstrip('/')
        return f"{base}/{clean}"


def serve_media(request, path):
    """Serve uploaded media files directly from DatabaseMediaStorage or local disk."""
    storage = DatabaseMediaStorage()
    try:
        clean = storage._normalize_name(path)
    except ValueError:
        raise Http404("Media tidak ditemukan.")

    row = storage._get_blob_row(clean)
    if row:
        content_type, _, data = row
        response = HttpResponse(bytes(data), content_type=content_type or 'application/octet-stream')
        response['Cache-Control'] = 'public, max-age=86400'
        return response

    if storage._fs.exists(clean):
        content_type = mimetypes.guess_type(clean)[0] or 'application/octet-stream'
        with storage._fs.open(clean, 'rb') as fp:
            response = HttpResponse(fp.read(), content_type=content_type)
        response['Cache-Control'] = 'public, max-age=86400'
        return response

    raise Http404("Media tidak ditemukan.")
