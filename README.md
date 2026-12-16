# Duyuru Radar

Türkçe akademik duyurulardan sınav, teslim ve sunumları çıkaran yerel web uygulaması. Her kaydı kaynak satırıyla birlikte gösterir. Eksik bilgiyi ve aynı saate denk gelen kayıtları işaretler.

## Hızlı başlangıç

ZIP'i çıkar. Python 3.10 veya üzeri kurulu bir Windows bilgisayarda `Baslat.bat` dosyasına çift tıkla. Alternatif olarak bu klasörde bir terminal aç ve `python app.py` çalıştır. Ek Python paketi gerekmez. Tarayıcı otomatik açılmazsa http://127.0.0.1:8765/ adresine git. Sunucuyu Ctrl+C ile durdur.

1. İlk örnek, proje teslimi ve finalin aynı saate denk gelmesini gösterir. Kurallı deneme model kullanmaz.
2. Yapay zekâ modları için [Ollama](https://ollama.com/) uygulamasını kurup aç. Terminalde `ollama pull qwen2.5:7b` çalıştır. İlk indirme birkaç GB yer ve internet bağlantısı gerektirir. Uygulama modeli otomatik indirmez.
3. Web sayfasında “V1 ve V2’yi karşılaştır” seç. “Duyuruyu incele” düğmesine bas. İki sürüm art arda çalışır. Hata olursa kurallı moda sessizce geçilmez.
4. Her olayı gün, ay, yıl ve varsa saatiyle tek satırda tut. Örnek olarak “Sunum 18 Aralık 2026 saat 14.30.” yaz. Girdiler en çok 5000 karakter ve 60 dolu satır olabilir. Kişisel verileri kaldır.
5. İstersen JSON indir. İndirilen çıktı kaynak satırlarını içerebilir. Özel duyuruları açık bir depoya koyma.

## Ölçüm ve tekrar

Proje kökünde çalıştır. Windows'ta python komutu tanınmazsa py kullan.

```text
python -m unittest discover -s tests -v
python evaluate.py
python experiment.py
```

İlk komut yazılım testlerini, ikinci komut kurallı karşılaştırma temelini çalıştırır. Üçüncü komut Ollama üzerinden 12 girdi × 2 sürüm için 24 gerçek çağrı yapar. Tekrar çalıştırmak önceki aynı adlı sonuçların üzerine yazar. Farklı bir deneyden önce eski dosyaları ayrı klasöre kopyala.

- `core.py` satır numaralandırma, LLM istemcisi, şema doğrulama, tarih ve çakışma kontrolleri
- `app.py` yerel HTTP sunucusu, `web/` arayüz
- `prompts/` iki sistem promptu, `tests/cases.json` etiketli örnekler
- `results/tests.txt` yazılım test kaydı, `results/rules.md` ve `results/rules.json` kurallı sonuçlar
- `results/comparison.md` ve `results/comparison.json` yalnızca LLM deneyi tamamlandığında oluşan tablo ve ayrıntılı kayıtlar
- `RAPOR.md` proje raporu ve deney yöntemi


Windows üzerinde Deney.bat aynı deneyi başlatır. Modelin önceden Ollama ile indirilmiş olması gerekir. Başarılı deney RAPOR.md dosyasının model deneyi bölümünü günceller ve üst klasöre DuyuruRadar_Sonuc.zip yazar. Bu arşiv yalnızca kaynak kodunu, dokümantasyonu, promptları, etiketleri ve sonuçları içerir. Kayıtlar yapay örnekler ve kişisel bilgilerden arındırılmış kısa duyurularla sınırlıdır.

## Kaydedilmiş deney

16 Aralık 2026 tarihli gerçek Qwen2.5 7B deneyi `results/comparison.md` ve `results/comparison.json` dosyalarındadır. V1 7/12, V2 11/12 tam eşleşme sağlamıştır. V2'nin kalan hatası iptal edilen sunumu olay olarak seçmesidir. Bu sonuçlar küçük test kümesine aittir. Arayüzün Colab içinde görünürlüğü için başlık renkleri deneyden sonra açıkça tanımlanmıştır; model ve değerlendirme kodu değiştirilmemiştir.
