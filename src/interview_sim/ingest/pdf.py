"""Extração de texto de PDFs (currículo), com limites e erros claros.

O PDF é entrada não confiável: validamos o tamanho, o cabeçalho e o número de
páginas antes de processar, e truncamos o texto para não estourar o contexto.
"""

import re
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 10
MAX_CHARS = 12_000


class PdfError(ValueError):
    """Erro genérico ao ler o PDF (a mensagem pode ser mostrada ao usuário)."""


class NotAPdfError(PdfError):
    """O arquivo não é um PDF válido."""


class EmptyPdfError(PdfError):
    """O PDF não tem texto extraível (provavelmente é uma imagem escaneada)."""


@dataclass(frozen=True)
class ExtractedDocument:
    text: str
    pages: int
    truncated: bool


def _normalize(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf_text(
    data: bytes,
    *,
    max_pages: int = MAX_PAGES,
    max_chars: int = MAX_CHARS,
    max_bytes: int = MAX_PDF_BYTES,
) -> ExtractedDocument:
    if len(data) > max_bytes:
        raise PdfError(f"O PDF excede o limite de {max_bytes // (1024 * 1024)} MB.")
    if not data.lstrip().startswith(b"%PDF-"):
        raise NotAPdfError("O arquivo enviado não é um PDF.")

    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfError("O PDF está protegido por senha.")
        total_pages = len(reader.pages)
        chunks = [page.extract_text() or "" for page in reader.pages[:max_pages]]
    except PyPdfError as exc:
        raise NotAPdfError("Não foi possível ler o PDF (arquivo corrompido?).") from exc

    text = _normalize("\n\n".join(chunks))
    if not text:
        raise EmptyPdfError(
            "O PDF não tem texto extraível (parece ser uma imagem escaneada). "
            "Exporte o currículo como PDF com texto ou cole o texto manualmente."
        )

    truncated = total_pages > max_pages or len(text) > max_chars
    return ExtractedDocument(text=text[:max_chars], pages=total_pages, truncated=truncated)
