/** #24 için yayımlanmamış bir Google Forms taslağı oluşturur. */
function kullaniciTestiFormuOlustur() {
  const form = FormApp.create("Yerel LLM Chatbot — Kullanıcı testi", false);
  form.setCollectEmail(false);
  form.setDescription(
    "Üç görevi denedikten sonra yaklaşık iki dakikanızı ayırın. " +
    "Gözlemcinin verdiği katılımcı kodunu kullanın ve ad ya da e-posta yazmayın."
  );

  form.addListItem()
    .setTitle("Katılımcı kodu")
    .setChoiceValues(["K01", "K02", "K03", "K04", "K05"])
    .setRequired(true);

  const outcomes = ["Yardımsız tamamladım", "Yardımla tamamladım", "Tamamlayamadım"];
  const tasks = ["Serbest sohbet", "Model değişimi", "Belgeyle sohbet"];
  for (const task of tasks) {
    form.addMultipleChoiceItem()
      .setTitle(task + " görevini nasıl tamamladınız?")
      .setChoiceValues(outcomes)
      .setRequired(true);
  }

  const ratings = [
    ["Uygulamayı kullanmak ne kadar kolaydı?", "Çok zor", "Çok kolay"],
    ["Yanıt kalitesini nasıl değerlendirirsiniz?", "Çok düşük", "Çok yüksek"],
    ["Yanıt hızını nasıl değerlendirirsiniz?", "Çok yavaş", "Çok hızlı"],
  ];
  for (const [question, minimum, maximum] of ratings) {
    form.addScaleItem()
      .setTitle(question)
      .setBounds(1, 5)
      .setLabels(minimum, maximum)
      .setRequired(true);
  }

  form.addParagraphTextItem()
    .setTitle("Nerede takıldınız veya neyin değişmesini isterdiniz?");
  console.log(form.getEditUrl());
}
