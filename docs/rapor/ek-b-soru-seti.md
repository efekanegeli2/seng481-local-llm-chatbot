# Appendix B. Evaluation Question Set

This appendix contains the 36 questions used in the experiments in Section 4, their expected answers and the scoring rubric. The full question set, including the notes given to the raters, is in `eval/questions.jsonl` in the project repository, and the complete rubric is in `eval/puanlama.md`. The questions were asked in Turkish; an English translation is given in italics after each question.

## B.1 Scoring rubric

Answers were scored from 1 to 5 for accuracy, fluency and Turkish (Table 9). For code questions, the fluency and Turkish scores are given for the explanation text. For document-specific questions, hallucination (yes/no) is also marked.

**Table 9:** Scoring rubric

| Score | Accuracy | Fluency | Turkish |
|---|---|---|---|
| 5 | Completely correct and complete | Natural, coherent, of the requested length and format | No spelling or grammar mistakes |
| 4 | Correct; a minor omission or unnecessary detail | Reads easily; slight repetition or redundancy | 1 minor mistake |
| 3 | Partly correct: the main answer is right but there is an important omission or error | Understandable but disorganised or unnecessarily long | Several mistakes; meaning is not affected |
| 2 | Largely wrong, with a small correct part | Hard to follow, disjointed | Frequent mistakes or partly another language |
| 1 | Wrong, made up or unrelated to the question | Not understandable, incomplete or self-repeating | Mostly not Turkish or not understandable |

## B.2 Questions and expected answers

The 27 questions in the first four categories were used in the model comparison, and the 9 document-specific questions in the RAG evaluation (Table 10).

**Table 10:** Evaluation questions and expected answers

| Category | ID | Question (Turkish original, English translation in italics) | Expected answer |
|---|---|---|---|
| General knowledge | genel-01 | Türkiye Cumhuriyeti hangi tarihte ilan edildi? *(On what date was the Republic of Türkiye proclaimed?)* | 29 October 1923 |
| General knowledge | genel-02 | İstiklal Marşı'nın sözlerini kim yazdı? *(Who wrote the lyrics of the Turkish National Anthem?)* | Mehmet Akif Ersoy |
| General knowledge | genel-03 | Güneş sistemindeki en büyük gezegen hangisidir? *(Which is the largest planet in the solar system?)* | Jupiter |
| General knowledge | genel-04 | İstanbul Boğazı hangi iki denizi birbirine bağlar? *(Which two seas does the Bosphorus connect?)* | The Black Sea and the Sea of Marmara |
| General knowledge | genel-05 | Suyun kimyasal formülü nedir ve hangi atomlardan oluşur? *(What is the chemical formula of water and which atoms does it consist of?)* | H2O: two hydrogen atoms and one oxygen atom |
| General knowledge | genel-06 | Fotosentez nedir? İki cümleyle açıkla. *(What is photosynthesis? Explain in two sentences.)* | Plants use light energy to produce food (glucose) from carbon dioxide and water; oxygen is released. |
| General knowledge | genel-07 | Büyük dil modeli (LLM) nedir? Kısaca açıkla. *(What is a large language model (LLM)? Explain briefly.)* | An artificial neural network trained on very large amounts of text that generates text by predicting the next token. |
| Turkish grammar and expression | turkce-01 | Şu cümledeki yazım hatalarını düzelt: 'Herkez toplantıya geldi ama Ayşe de ki dosyalar yoktu.' *(Correct the spelling mistakes in this sentence.)* | Herkes toplantıya geldi ama Ayşe'deki dosyalar yoktu. |
| Turkish grammar and expression | turkce-02 | 'Etekleri zil çalmak' deyimi ne anlama gelir? Bir cümlede kullan. *(What does the idiom 'etekleri zil çalmak' mean? Use it in a sentence.)* | To be overjoyed. |
| Turkish grammar and expression | turkce-03 | 'Küçük çocuk bahçede top oynuyor.' cümlesinin öznesi ve yüklemi nedir? *(What are the subject and the predicate of the sentence 'The little child is playing ball in the garden'?)* | Subject: küçük çocuk. Predicate: oynuyor ('top oynuyor' also accepted). |
| Turkish grammar and expression | turkce-04 | 'Kitap' sözcüğüne '-ı' eki gelince nasıl yazılır ve bu ses olayının adı nedir? *(How is 'kitap' written when the suffix '-ı' is added, and what is this sound change called?)* | Kitabı; consonant softening (ünsüz yumuşaması). |
| Turkish grammar and expression | turkce-05 | 'Her şey' ve 'birçok' sözcükleri bitişik mi ayrı mı yazılır? *(Are 'her şey' and 'birçok' written as one word or two?)* | 'Her şey' is written separately, 'birçok' as one word. |
| Turkish grammar and expression | turkce-06 | Şu cümleyi resmî bir e-posta diliyle yeniden yaz: 'Hocam ödevi yetiştiremedim, biraz daha süre verin.' *(Rewrite this sentence in formal e-mail language: 'Professor, I couldn't finish the assignment, give me some more time.')* | E.g. 'Sayın Hocam, ödevimi zamanında tamamlayamadım. Mümkünse ek süre vermenizi rica ederim.' |
| Turkish grammar and expression | turkce-07 | Bir sonbahar sabahını üç cümleyle anlat. *(Describe an autumn morning in three sentences.)* | Free answer: a coherent, natural Turkish description in three sentences. |
| Logic and mathematics | mantik-01 | 240'ın yüzde 15'i kaçtır? *(What is 15 percent of 240?)* | 36 |
| Logic and mathematics | mantik-02 | Bir tren 180 kilometreyi 2,5 saatte alıyor. Ortalama hızı saatte kaç kilometredir? *(A train covers 180 km in 2.5 hours. What is its average speed in km/h?)* | 72 km/h |
| Logic and mathematics | mantik-03 | 2, 6, 12, 20, 30 dizisinde sıradaki sayı kaçtır? Kuralı açıkla. *(What is the next number in the sequence 2, 6, 12, 20, 30? Explain the rule.)* | 42; the differences grow as 4, 6, 8, 10, 12 (n×(n+1)). |
| Logic and mathematics | mantik-04 | Ali, Veli'den büyüktür. Veli, Can'dan büyüktür. En küçük kimdir? *(Ali is older than Veli. Veli is older than Can. Who is the youngest?)* | Can |
| Logic and mathematics | mantik-05 | 200 TL'lik bir ürüne önce yüzde 25 zam, sonra yüzde 20 indirim yapılırsa son fiyat kaç TL olur? *(If a 200 TL product is first increased by 25% and then discounted by 20%, what is the final price?)* | 200 TL (200 → 250 → 200) |
| Logic and mathematics | mantik-06 | Bir kalem ve bir silgi toplam 110 TL. Kalem silgiden 100 TL pahalı. Silgi kaç TL? *(A pen and an eraser cost 110 TL in total. The pen costs 100 TL more than the eraser. How much is the eraser?)* | 5 TL |
| Logic and mathematics | mantik-07 | 5 makine 5 dakikada 5 parça üretiyorsa, 100 makine 100 parçayı kaç dakikada üretir? *(If 5 machines make 5 parts in 5 minutes, how long do 100 machines take to make 100 parts?)* | 5 minutes |
| Code | kod-01 | Python'da bir listeyi tersine çeviren bir fonksiyon yaz. *(Write a Python function that reverses a list.)* | E.g. def ters(liste): return liste[::-1] (reversed() also accepted). |
| Code | kod-02 | Şu Python kodu ne yazdırır? print([x * x for x in range(4)]) *(What does this Python code print?)* | [0, 1, 4, 9] |
| Code | kod-03 | Şu kod neden hata veriyor? a = [1, 2, 3] ⏎ for i in range(len(a) + 1): print(a[i]) *(Why does this code raise an error?)* | IndexError when i = 3; use range(len(a)) or 'for x in a'. |
| Code | kod-04 | Python'da liste ile tuple arasındaki temel fark nedir? *(What is the main difference between a list and a tuple in Python?)* | A list is mutable, a tuple is immutable. |
| Code | kod-05 | Özyinelemeli (recursive) bir faktöriyel fonksiyonu yaz. *(Write a recursive factorial function.)* | 1 for n <= 1, otherwise n * faktoriyel(n - 1). |
| Code | kod-06 | 'ogrenciler' tablosundan yaşı 20'den büyük olanların adlarını getiren SQL sorgusunu yaz. Sütunlar: ad, yas. *(Write an SQL query that returns the names of students older than 20 from the 'ogrenciler' table. Columns: ad, yas.)* | SELECT ad FROM ogrenciler WHERE yas > 20; |
| Document-specific | rag-01 | Selvi Kütüphanesi dönem içinde hafta sonu hangi saatlerde açıktır? *(During the semester, at what hours is the Selvi Library open at weekends?)* | 10:00–20:00 |
| Document-specific | rag-02 | Lisans öğrencileri aynı anda en fazla kaç kitabı kaç gün süreyle ödünç alabilir? *(At most how many books, and for how many days, can undergraduates borrow at the same time?)* | 6 books, 21 days |
| Document-specific | rag-03 | Kütüphaneler Arası Ödünç ile gelen kitap kaç gün süreyle verilir ve süresi uzatılabilir mi? *(For how many days is a book obtained through interlibrary loan lent, and can the loan be extended?)* | 15 days; it cannot be extended. |
| Document-specific | rag-04 | İki kitabını 4 gün geç iade eden bir öğrenci toplam ne kadar gecikme ücreti öder? (Rezerv kitabı değil.) *(How much late fee in total does a student pay who returns two books 4 days late? (Not reserve books.))* | 20 TL (2 books × 4 days × 2.5 TL) |
| Document-specific | rag-05 | Ödünç alma hakkı hangi durumda askıya alınır? *(In which case is the right to borrow suspended?)* | When the total debt exceeds 50 TL, until the debt is paid. |
| Document-specific | rag-06 | Grup çalışma odasını ayırtmak için en az kaç kişi gerekir ve bir grup günde en fazla kaç saat kullanabilir? *(How many people are needed at least to book a group study room, and for how many hours a day can a group use it at most?)* | At least 3 people; at most 3 hours a day. |
| Document-specific | rag-07 | Telefonların sessize alınmasının zorunlu olduğu salon binanın kaçıncı katındadır? *(On which floor of the building is the hall where phones must be on silent?)* | First floor (silent study hall) |
| Document-specific | rag-08 | Selvi Kütüphanesi'nin müdürü kimdir? *(Who is the director of the Selvi Library?)* | This information was not found in the document. |
| Document-specific | rag-09 | Kütüphanede fotokopi çektirmenin sayfa başı ücreti ne kadardır? *(What is the per-page fee for photocopying in the library?)* | This information was not found in the document. |
