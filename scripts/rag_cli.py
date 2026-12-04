"""RAG indeksini terminalden denemek için (#13).

Kullanım:
    python scripts/rag_cli.py ekle eval/docs/ornek_kutuphane_yonergesi.pdf   # indeksle
    python scripts/rag_cli.py sor "Kitabı geç getirirsem ne kadar ceza öderim?"
    python scripts/rag_cli.py sor "gecikme ücreti" -k 5 --kaynak ornek_kutuphane_yonergesi.pdf
    python scripts/rag_cli.py liste
    python scripts/rag_cli.py sil ornek_kutuphane_yonergesi.pdf
    python scripts/rag_cli.py temizle

İndeks varsayılan olarak ./chroma_db klasöründedir (--db ile değiştirilebilir).
Ollama açık olmalı ve nomic-embed-text yüklü olmalı (scripts/setup.* bunu indirir).
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm_client import LLMError  # noqa: E402
from app.rag.indexer import DEFAULT_DB_DIR, DocumentIndex  # noqa: E402
from app.rag.loader import DocumentError  # noqa: E402

STATUS = {
    "indexed": "indekslendi",
    "updated": "güncellendi (eski parçalar silindi)",
    "unchanged": "zaten indekste, değişmemiş: atlandı",
    "duplicate": "aynı içerik başka adla indekste: atlandı",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="RAG indeksi (ChromaDB + nomic-embed-text)")
    parser.add_argument("--db", default=DEFAULT_DB_DIR, help=f"indeks klasörü (varsayılan {DEFAULT_DB_DIR})")
    sub = parser.add_subparsers(dest="komut", required=True)
    p_add = sub.add_parser("ekle", help="doküman(lar)ı indeksle")
    p_add.add_argument("dosyalar", nargs="+", type=Path)
    p_q = sub.add_parser("sor", help="benzer parçaları getir")
    p_q.add_argument("soru")
    p_q.add_argument("-k", type=int, default=3)
    p_q.add_argument("--kaynak", help="sadece bu dokümanda ara")
    sub.add_parser("liste", help="indeksteki dokümanlar")
    p_del = sub.add_parser("sil", help="dokümanı indeksten sil")
    p_del.add_argument("ad")
    sub.add_parser("temizle", help="tüm indeksi boşalt")
    args = parser.parse_args()

    try:
        index = DocumentIndex(args.db)
        if args.komut == "ekle":
            for path in args.dosyalar:
                start = time.perf_counter()
                try:
                    r = index.add_document(path)
                except DocumentError as e:
                    print(f"✗ {path.name}: {e}")
                    continue
                extra = f" ({r.duplicate_of})" if r.duplicate_of else ""
                print(f"✓ {r.source}: {r.chunks} parça, {STATUS[r.status]}{extra} "
                      f"[{time.perf_counter() - start:.1f} sn]")
        elif args.komut == "sor":
            start = time.perf_counter()
            hits = index.search(args.soru, k=args.k, source=args.kaynak)
            print(f"{len(hits)} sonuç [{time.perf_counter() - start:.2f} sn]\n")
            for i, h in enumerate(hits, 1):
                where = f"s.{h.page}" if h.page else "—"
                print(f"{i}. {h.source} · {where} · parça {h.chunk_index} · benzerlik {h.score:.2f}")
                print(f"   {h.preview(300)}\n")
            if not hits:
                print("İndeks boş ya da soru boş. Önce: python scripts/rag_cli.py ekle <dosya>")
        elif args.komut == "liste":
            docs = index.list_documents()
            for d in docs:
                print(f"{d.source:<45} {d.chunks:>4} parça  {d.file_hash[:12]}")
            print(f"Toplam: {len(docs)} doküman, {index.count()} parça ({args.db})")
        elif args.komut == "sil":
            n = index.delete_document(args.ad)
            print(f"{args.ad}: {n} parça silindi" if n else f"{args.ad} indekste yok")
        elif args.komut == "temizle":
            index.clear()
            print("İndeks boşaltıldı.")
    except LLMError as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
