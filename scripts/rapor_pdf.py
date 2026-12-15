"""Rapor taslağını LibreOffice ile PDF'e çevirir; İçindekiler ve şekil/tablo listelerini önce günceller. Sorumlu: #32

Word gerekmez. LibreOffice'in kendi Python'u ile çalıştırılır (uno modülü onda var):

    Windows: "C:\\Program Files\\LibreOffice\\program\\python.exe" scripts\\rapor_pdf.py
    macOS:   /Applications/LibreOffice.app/Contents/Resources/python scripts/rapor_pdf.py
    Linux:   python3 scripts/rapor_pdf.py   (python3-uno paketi kuruluysa)

Varsayılan girdi docs/rapor/SENG481_P02_Rapor_Taslak.docx, çıktı aynı adla .pdf'tir; ikisi de
argüman olarak verilebilir. Önce `python scripts/rapor_birlestir.py` ile taslak üretilmelidir.
Script girdi .docx dosyasını değiştirmez; arka planda geçici bir LibreOffice açıp kapatır.

`--docx` eklenirse dizinleri güncellenmiş bir Word kopyası da PDF'in yanına aynı adla (.docx)
yazılır. Bu kopya LibreOffice ile kaydedildiği için Word'de küçük biçim farkları olabilir.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import uno
    from com.sun.star.beans import PropertyValue
except ImportError:  # pragma: no cover
    sys.exit("uno modülü yok: script'i LibreOffice'in Python'u ile çalıştırın (dosyanın başındaki açıklamaya bakın).")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "docs" / "rapor" / "SENG481_P02_Rapor_Taslak.docx"


def find_soffice() -> str:
    candidates = [
        os.environ.get("SOFFICE", ""),
        str(Path(sys.executable).with_name("soffice.exe")),  # Windows: program\python.exe yanında
        str(Path(sys.executable).parents[1] / "MacOS" / "soffice"),  # macOS: Contents/Resources/python
        shutil.which("soffice") or "",
        shutil.which("libreoffice") or "",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return path
    sys.exit("soffice bulunamadı; SOFFICE ortam değişkeniyle yolunu verin.")


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("localhost", 0))
        return s.getsockname()[1]


def connect(port: int):
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(120):
        try:
            return resolver.resolve(f"uno:socket,host=localhost,port={port};urp;StarOffice.ComponentContext")
        except Exception:
            time.sleep(0.5)
    sys.exit("LibreOffice'e bağlanılamadı.")


def convert(src: Path, dst: Path, word_copy: Path | None = None) -> list[tuple[str, int]]:
    """Dizinleri günceller, PDF'i (istenirse Word kopyasını da) yazar; (dizin adı, satır sayısı) döndürür."""
    port = free_port()
    profile = Path(tempfile.mkdtemp(prefix="rapor-pdf-"))  # açık bir LibreOffice penceresiyle çakışmasın
    proc = subprocess.Popen([
        find_soffice(), "--headless", "--invisible", "--norestore", "--nologo",
        f"-env:UserInstallation={profile.as_uri()}",
        f"--accept=socket,host=localhost,port={port};urp;",
    ])
    desktop = None
    try:
        ctx = connect(port)
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(src.resolve().as_uri(), "_blank", 0, (prop("Hidden", True),))
        indexes = doc.getDocumentIndexes()
        for _ in range(2):  # ilk güncelleme sayfaları kaydırır; ikinci tur sayfa numaralarını düzeltir
            doc.refresh()
            for i in range(indexes.getCount()):
                indexes.getByIndex(i).update()
        doc.getTextFields().refresh()
        summary = []
        for i in range(indexes.getCount()):
            index = indexes.getByIndex(i)
            lines = [line for line in index.getAnchor().getString().splitlines() if line.strip()]
            summary.append((index.getName(), len(lines)))
        doc.storeToURL(dst.resolve().as_uri(), (prop("FilterName", "writer_pdf_Export"),))
        if word_copy is not None:
            doc.storeToURL(word_copy.resolve().as_uri(), (prop("FilterName", "MS Word 2007 XML"),))
        doc.close(True)
        return summary
    finally:
        if desktop is not None:
            try:
                desktop.terminate()
            except Exception:
                pass
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def main(argv: list[str]) -> None:
    args = [a for a in argv[1:] if a != "--docx"]
    src = Path(args[0]) if args else DEFAULT_INPUT
    dst = Path(args[1]) if len(args) > 1 else src.with_suffix(".pdf")
    if not src.is_file():
        sys.exit(f"Girdi yok: {src} (önce python scripts/rapor_birlestir.py)")
    word_copy = dst.with_suffix(".docx") if "--docx" in argv else None
    if word_copy is not None and word_copy.resolve() == src.resolve():
        sys.exit("--docx kopyası girdinin üzerine yazılamaz; farklı bir PDF adı verin.")
    for name, count in convert(src, dst, word_copy):
        print(f"Güncellendi: {name} ({count} satır)")
    print(f"Yazıldı: {dst}")
    if word_copy is not None:
        print(f"Yazıldı: {word_copy}")


if __name__ == "__main__":
    main(sys.argv)
