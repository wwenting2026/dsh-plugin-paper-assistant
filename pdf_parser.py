"""逐页解析，页码始终使用原 PDF 的物理页序。"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import re

import pymupdf
from model_client import AssistantError


@dataclass(frozen=True)
class Paper:
    """保留空白页以避免后续页码错位。"""
    uid: str
    name: str
    pages: tuple[str, ...]


def marker_pages(raw, count):
    """按页调用可选 Marker，避免合并 Markdown 后丢失页界。"""
    try:
        from marker.converters.pdf import PdfConverter
        from marker.models import create_model_dict
        from marker.output import text_from_rendered
        artifacts = create_model_dict()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "paper.pdf"
            path.write_bytes(raw)
            for i in range(count):
                converter = PdfConverter(artifact_dict=artifacts, config={"page_range": [i]})
                yield text_from_rendered(converter(str(path)))[0].strip()
    except Exception as exc:
        raise AssistantError("Marker 失败，请检查 marker-pdf、模型下载和内存。") from exc


def parse_pdf(raw, name, mode="auto"):
    """默认使用 PyMuPDF，无文本时尝试 Marker，也允许手动指定复杂版面。"""
    if mode not in ("auto", "pymupdf", "marker"):
        raise AssistantError("未知解析模式。")
    if not isinstance(raw, bytes) or not raw or len(raw) > 50 * 1024**2:
        raise AssistantError("请选择非空且不超过 50 MB 的 PDF。")
    try:
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            if doc.needs_pass:
                raise AssistantError("PDF 已加密，请先解密。")
            count = doc.page_count
            if not 1 <= count <= 600:
                raise AssistantError("仅支持 1 至 600 页，请分卷处理。")
            pages = () if mode == "marker" else tuple(
                page.get_text("text", sort=True).strip() for page in doc)
    except AssistantError:
        raise
    except Exception as exc:
        raise AssistantError("PDF 无法打开或提取，请检查文件完整性。") from exc
    if mode == "marker" or (mode == "auto" and not any(pages)):
        pages = tuple(marker_pages(raw, count))
    if not any(pages):
        raise AssistantError("未提取到正文，请使用 Marker 或先做 OCR。")
    label = re.sub(r'[\[\],\r\n]', '_', Path(name).name) or "paper.pdf"
    uid = sha256(raw + mode.encode()).hexdigest()
    return Paper(uid, label, pages)
