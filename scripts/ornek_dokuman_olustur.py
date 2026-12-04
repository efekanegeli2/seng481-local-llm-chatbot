"""RAG örnek dokümanını (PDF) üretir. Görev: #12

    python scripts/ornek_dokuman_olustur.py

Çıktı: eval/docs/ornek_kutuphane_yonergesi.pdf

Doküman tamamen KURGUSALDIR. Bilgiler modelin önceden bilemeyeceği şekilde
uydurulmuştur; böylece RAG kapalıyken model cevabı bilemez, açıkken doğru
sayfayı göstermelidir (#16, #23). Metni değiştirirseniz script'i tekrar
çalıştırıp PDF'i de commit'leyin; tests/test_rag_loader.py sayfa içeriklerine
güvenir.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42  # TrueType gömülür, pypdf Türkçe metni çıkarabilir
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "eval" / "docs" / "ornek_kutuphane_yonergesi.pdf"

TITLE = "Mavikent Üniversitesi Selvi Kütüphanesi Kullanım Yönergesi"
NOTE = "(Kurgusal örnek doküman. RAG testleri için hazırlanmıştır.)"

PAGES = [
    # ---------------------------------------------------------------- sayfa 1
    """\
Bölüm 1. Amaç, kapsam ve çalışma saatleri

Bu yönerge, Mavikent Üniversitesi Selvi Kütüphanesi'nin kullanımına ilişkin kuralları belirler. Yönerge 1 Eylül 2026 tarihinde yürürlüğe girmiştir ve kütüphanenin tüm kullanıcılarını kapsar: lisans ve lisansüstü öğrenciler, akademik ve idari personel ile misafir kullanıcılar.

Kütüphane binası kampüsün kuzey girişinde, Fen Fakültesi'nin karşısında yer alır ve dört kattan oluşur. Zemin kat ödünç verme bankosu ile süreli yayınlara, birinci kat sessiz çalışma salonuna, ikinci kat grup çalışma odalarına, üçüncü kat ise nadir eserler koleksiyonuna ayrılmıştır.

Dönem içinde kütüphane hafta içi 08.30 ile 23.00, hafta sonu 10.00 ile 20.00 saatleri arasında açıktır. Final haftalarında birinci kattaki sessiz çalışma salonu 7 gün 24 saat açık tutulur; bu dönemde gece 23.00'ten sonra binaya yalnızca öğrenci kartıyla turnikeden giriş yapılabilir. Resmi tatillerde kütüphane kapalıdır. Yaz okulu döneminde çalışma saatleri hafta içi 09.00 ile 17.00 olarak uygulanır.

Kütüphane kullanıcılarına binaya girişte öğrenci ya da personel kartını turnikeye okutmaları zorunludur. Kartını unutan kullanıcı, kimlik belgesini danışmaya bırakarak günlük ziyaretçi kartı alabilir. Ziyaretçi kartı aynı gün kapanış saatinde iade edilmelidir.""",
    # ---------------------------------------------------------------- sayfa 2
    """\
Bölüm 2. Ödünç alma kuralları

Lisans öğrencileri aynı anda en fazla 6 kitabı 21 gün süreyle ödünç alabilir. Lisansüstü öğrenciler için bu sınır 10 kitap ve 30 gündür. Akademik personel aynı anda 20 kitabı 60 gün süreyle ödünç alabilir. Misafir kullanıcılar kitap ödünç alamaz; materyalleri yalnızca kütüphane içinde kullanabilir.

Ödünç süresi, başka bir kullanıcı tarafından ayırtılmamış olması koşuluyla en fazla 2 kez uzatılabilir. Uzatma işlemi kütüphane web sayfasındaki "Hesabım" bölümünden ya da ödünç verme bankosundan yapılır. Süresi geçmiş bir materyalin süresi uzatılamaz.

Ders kitapları rezerv koleksiyonunda tutulur ve yalnızca 3 saatliğine, kütüphane içinde kullanılmak üzere verilir. Rezerv kitaplar binadan çıkarılamaz. Ödünç verilen bir materyal başka bir kullanıcı tarafından ayırtılırsa, ödünç alan kullanıcıya e-posta ile bildirim gönderilir ve materyal 7 gün içinde iade edilmelidir.

Kütüphanede bulunmayan kitaplar, Kütüphaneler Arası Ödünç (KAÖ) hizmeti ile diğer üniversitelerden istenebilir. KAÖ talebi öğrenciler için ücretsizdir ve kitap genellikle 5 ile 10 iş günü içinde gelir. KAÖ ile gelen kitaplar 15 gün süreyle verilir ve süresi uzatılamaz.""",
    # ---------------------------------------------------------------- sayfa 3
    """\
Bölüm 3. Gecikme cezaları ve kayıp materyal

Süresi içinde iade edilmeyen her kitap için gün başına 2,5 TL gecikme ücreti uygulanır. Rezerv koleksiyondan alınan kitaplar için gecikme ücreti saat başına 5 TL'dir. Bir materyal için alınabilecek toplam gecikme ücreti 150 TL'yi geçemez.

Toplam borcu 50 TL'yi aşan kullanıcının ödünç alma hakkı, borç ödenene kadar askıya alınır. Borçlar üniversite kartına yüklenen bakiyeden ya da ödünç verme bankosundaki POS cihazından ödenebilir. Nakit ödeme kabul edilmez.

Kaybedilen ya da kullanılamayacak ölçüde hasar gören bir materyal için kullanıcı, materyalin güncel piyasa bedelini ve 100 TL işlem ücretini öder. Kullanıcı isterse bedel yerine aynı kitabın aynı ya da daha yeni baskısını getirebilir; bu durumda yalnızca işlem ücreti alınır.

Mezuniyet, kayıt dondurma ya da kayıt silme işlemlerinden önce öğrencinin kütüphaneden "ilişik kesme" belgesi alması gerekir. Bu belge, kullanıcının üzerinde ödünç materyal ve ödenmemiş borç bulunmadığında danışma bankosundan aynı gün verilir.""",
    # ---------------------------------------------------------------- sayfa 4
    """\
Bölüm 4. Grup çalışma odaları ve elektronik kaynaklar

İkinci katta 4 ile 8 kişilik toplam 12 grup çalışma odası bulunur. Odalar en az 3 kişilik gruplar tarafından, kütüphane web sayfasındaki rezervasyon sistemi üzerinden ayırtılabilir. Bir grup günde en fazla 3 saat ve haftada en fazla 2 kez rezervasyon yapabilir. Rezervasyon saatinden sonraki 15 dakika içinde gelinmezse rezervasyon iptal edilir ve oda başka bir gruba verilebilir.

Odalarda yiyecek tüketmek yasaktır; kapaklı su şişesi dışında içecek de getirilemez. Odalarda bulunan akıllı tahta ve ekran kullanımı serbesttir, ancak kullanıcılar çıkarken tahtayı silmekle yükümlüdür.

Kütüphanenin abone olduğu elektronik veri tabanlarına kampüs dışından erişmek için üniversitenin VPN hizmeti kullanılır. VPN girişinde öğrenci numarası ve üniversite e-posta parolası istenir. Bir kullanıcı aynı anda en fazla 2 cihazdan VPN'e bağlanabilir.

Kütüphanede kullanıcıların kendi bilgisayarlarıyla bağlanabileceği "Selvi-Misafir" adlı kablosuz ağ bulunur; bu ağda oturum süresi 4 saattir. Bölüm 1'de anılan sessiz çalışma salonunda telefonla konuşmak yasaktır ve telefonların sessize alınması zorunludur. Kural ihlalinde bulunan kullanıcılar uyarılır; ihlalin tekrarlanması durumunda kullanıcının kütüphaneye girişi 7 gün süreyle engellenir.""",
]

# A4, kenar boşlukları ve satır aralığı (inç / figür oranı)
PAGE_W, PAGE_H = 8.27, 11.69
LEFT, TOP = 0.10, 0.93
WRAP = 92  # satır başına karakter
FONT = 10
LINE = 0.0185


def render(path: Path = OUT) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(path, metadata={"Title": TITLE, "Author": "SENG 481 P02 ekibi", "CreationDate": None}) as pdf:
        for number, body in enumerate(PAGES, start=1):
            fig = plt.figure(figsize=(PAGE_W, PAGE_H))
            y = TOP
            if number == 1:
                fig.text(LEFT, y, TITLE, fontsize=13, weight="bold")
                y -= LINE * 1.4
                fig.text(LEFT, y, NOTE, fontsize=9, style="italic")
                y -= LINE * 2
            for paragraph in body.split("\n\n"):
                bold = paragraph.startswith("Bölüm ")
                for line in textwrap.wrap(paragraph, WRAP):
                    fig.text(LEFT, y, line, fontsize=FONT, weight="bold" if bold else "normal")
                    y -= LINE
                y -= LINE * 0.6
            if y < 0.05:
                raise ValueError(f"Sayfa {number} taştı, metni kısaltın.")
            pdf.savefig(fig)
            plt.close(fig)
    return path


if __name__ == "__main__":
    print(f"Yazıldı: {render()}")
