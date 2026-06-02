# Geliştirme Dokümanı (Development & Code Structure)

Bu belge, **Hospital Operations Navigator** projesinin kod tabanı yapısını, mevcut sayfaları, sunucu fonksiyonlarını ve geliştirme ortamını çalıştırma yönergelerini içermektedir.

---

## 1. Dizin ve Dosya Yapısı (Folder Structure)

```text
hospital-ops-navigator/
├── src/
│   ├── routes/                # Uygulama Sayfaları ve Yönlendirmeleri
│   │   ├── _authenticated/    # Giriş Yapmış Kullanıcı Sayfaları
│   │   │   ├── bloklar.$blok.tsx  # Belirli bloktaki hasta listesi, ekleme/düzenleme/silme
│   │   │   ├── bloklar.index.tsx # Blok listesi ve özetleri
│   │   │   ├── dashboard.tsx     # Genel durum istatistikleri ve Excel aktarım butonu
│   │   │   ├── ek-3.tsx          # Meslek elemanları aylık çalışma çizelgesi (A4 Yazdırma / Excel)
│   │   │   ├── ek-4.tsx          # Sağlık elemanları aylık çalışma çizelgesi (A4 Yazdırma / Excel)
│   │   │   ├── hastalar.tsx      # Tüm hastaların listesi ve arama
│   │   │   ├── personeller.tsx   # Personel yönetimi (Ekleme/düzenleme, resim yükleme)
│   │   │   ├── puantaj.tsx       # Hasta günlük puantaj takibi (Devamsızlık matrisi)
│   │   │   └── route.tsx         # Giriş yapılmış sayfa şablonu (AppShell sarmalayıcı)
│   │   ├── auth.tsx              # Giriş / Kayıt sayfası (Geliştirici girişi: admin@test.com / 12345678)
│   │   └── index.tsx             # Ana sayfa (Doğrudan dashboard'a yönlendirir)
│   ├── components/            # UI Bileşenleri
│   │   ├── ui/                # shadcn/ui bileşenleri (Button, Dialog, Table, Input vb.)
│   │   └── AppShell.tsx       # Yan menü ve üst navigasyon barı barındıran ana düzen
│   ├── lib/                   # Sunucu Fonksiyonları ve Yardımcı Kodlar
│   │   ├── local-db.ts        # Yerel JSON veritabanı okuma/yazma metotları
│   │   ├── patients.functions.ts  # Hasta verileri sunucu fonksiyonları (list, stats, upsert, delete)
│   │   ├── personnel.functions.ts # Personel verileri sunucu fonksiyonları
│   │   └── puantaj.functions.ts   # Hasta puantaj verileri sunucu fonksiyonları
│   ├── server-data/           # Yerel veriler ve seed dosyaları
│   │   ├── extracted_patients.json
│   │   ├── extracted_personnel.json
│   │   ├── extracted_puantaj.json
│   │   ├── patients-db.json       # Yerel hasta veritabanı dosyası
│   │   ├── personnel-db.json      # Yerel personel veritabanı dosyası
│   │   ├── puantaj-db.json        # Yerel puantaj veritabanı dosyası
│   │   └── seed.ts                # Supabase veritabanı tohumlama scripti
│   ├── server.ts              # TanStack Start sunucu giriş noktası
│   └── styles.css             # Genel stil dosyası
├── parse_excel.py             # Excel'den hasta/puantaj verisi çeken Python scripti
├── extract_personnel.py       # TSV dosyalarından personel verisi çeken Python scripti
├── package.json               # Bağımlılıklar ve script tanımları
└── tsconfig.json              # TypeScript yapılandırması
```

---

## 2. Sayfalar ve Özellikleri (Features)

### A. Giriş (Auth)
- `admin@test.com` ve `12345678` şifresi ile giriş yapıldığında **Geliştirici Modu (Developer Mode)** aktif olur. Bu modda Supabase gereksinimi olmadan tüm veriler yerel JSON dosyalarından okunur ve güncellenir.
- Diğer e-posta ve şifre kombinasyonları doğrudan **Supabase Authentication** servisine yönlendirilir.

### B. Genel Bakış (Dashboard)
- Toplam aktif hasta sayısı, bu dönem ayrılanlar ve cinsiyet dağılımı kartları gösterilir.
- Bloklar bazında aktif hasta ve toplam kayıt sayıları özetlenir.
- Ödeme durumuna göre hasta sayıları listelenir.
- Eğer veritabanı boş ise "Mayıs Excel verisini içe aktar" butonu ile veritabanına ön tanımlı veriler yüklenebilir.

### C. Hasta Puantaj Çizelgesi
- Aylık bazda hastaların günlük durum kodlarını (X: Mevcut, H: Hastane, V: Vefat/Çıkış, A: Aileye Teslim, İZ: İzin) yönetmeyi sağlayan interaktif matris.
- Seçilen bloğa göre filtreleme imkanı.
- Aylık puantaj verisini doğrudan Excel formatında indirme (`xlsx`).
- Tarayıcı üzerinden yazdırma formatında (A4 Landscape) çıktı alabilme.

### D. Çalışma Çizelgeleri (Ek-3 & Ek-4)
- **Ek-3 Çizelgesi**: Sağlık personeli olmayan (sorumlu müdür, meslek elemanı vb.) çalışanların nöbet ve izin durumlarını gösteren resmi A4 Landscape şablonu.
- **Ek-4 Çizelgesi**: Sağlık personeli olan çalışanların nöbet ve izin durumlarını gösteren resmi A4 Landscape şablonu.
- Hücrelere tıklanarak nöbet durumları (X: Mevcut, H.İZ.: Haftalık İzin vb.) hızlıca değiştirilebilir.
- Sayfa altlarında resmi imzacıların (Mehmet Emcet Taşdemir, Muhammet Hulat vb.) onay alanı bulunur.

### E. Personel Yönetimi
- Personel listesi üzerinde arama ve filtreleme (Aktif çalışanlar / Ayrılanlar).
- Yeni personel ekleme ve düzenleme dialog penceresi.
- Personel fotoğrafı yükleme (base64 olarak kaydedilir).
- "Sağlık Elemanı mı?" seçeneği işaretlenirse personel Ek-4 tablosuna, işaretlenmezse Ek-3 tablosuna dahil edilir.

---

## 3. Komutlar ve Çalıştırma (Development Commands)

### Yerel Geliştirme Sunucusu
```bash
# Bağımlılıkları yükleyin (PowerShell yetki sorunu çözülmüş olmalıdır)
npm install

# Geliştirme sunucusunu başlatın
npm run dev
```

### Projeyi Derleme (Build)
```bash
npm run build
```

### Excel'den Veri Çekme Scriptlerini Çalıştırma (Gereksinim: Python)
```bash
# Excel verisini çekmek için
python parse_excel.py
python extract_personnel.py
```

### Supabase Veritabanını Tohumlama (Seeding)
```bash
# .env dosyasında SUPABASE_URL ve SUPABASE_SERVICE_ROLE_KEY tanımlandıktan sonra:
npx tsx src/server-data/seed.ts
```
