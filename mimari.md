# Proje Mimarisi (Architecture)

Bu belge, **Mukaddes Aksoy Yatılı Bakım Merkezi** için geliştirilen **Hospital Operations Navigator** projesinin mimari yapısını açıklamaktadır.

---

## 1. Teknolojik Altyapı (Tech Stack)

Uygulama modern web teknolojileri üzerine inşa edilmiştir:
- **Framework & Routing**: [TanStack Start](https://tanstack.com/router/v1/docs/start/overview) (React tabanlı SSR/hybrid framework) & [Vite](https://vitejs.dev/)
- **State Management & Caching**: [TanStack Query (React Query)](https://tanstack.com/query/latest)
- **Styling**: [Tailwind CSS](https://tailwindcss.com/) & [shadcn/ui](https://ui.shadcn.com/) (Radix UI tabanlı bileşen kütüphanesi)
- **Database / Backend**: [Supabase](https://supabase.com/) & Local File-based Mock Database
- **Excel Processing**: [SheetJS (xlsx)](https://sheetjs.com/) ve Python veri işleme scriptleri

---

## 2. Veri Katmanı (Data Layer)

Sistem çift yönlü bir veri katmanı mimarisine sahiptir:

```mermaid
graph TD
    A[Kullanıcı Arayüzü] --> B{Kimlik Doğrulama / Rol}
    B -- Geliştirici Modu / Mock Admin Token --> C[Local JSON Veritabanı]
    B -- Üretim Modu / Supabase Token --> D[Supabase Postgres]
    C --> E[src/server-data/*.json]
    D --> F[patients / puantaj / personnel / personnel_shifts Tabloları]
    G[muko.xlsm Excel Dosyası] -->|Python Ayrıştırıcıları| E
```

### A. Üretim Modu (Supabase)
Supabase PostgreSQL üzerinde şu tablolar yönetilir:
- `patients`: Hastaların (engelli sakinlerin) detaylı kişisel bilgileri, kabul/onay/ayrılış tarihleri ve yerleşim durumları.
- `puantaj`: Hastaların günlük durum kayıtları (Mevcut, Hastane, İzin vb.).
- `personnel`: Kurumda çalışan personellerin ünvan, görev ve sağlık personeli olup olmadıkları bilgisi.
- `personnel_shifts`: Personellerin aylık mesai/izin çizelgesi.

### B. Geliştirici Modu (Yerel Mock DB)
Veritabanı bağlantısı veya internet olmadığında, uygulama `src/server-data/` altındaki yerel JSON dosyalarını kullanır:
- `patients-db.json`
- `puantaj-db.json`
- `personnel-db.json`

---

## 3. Kimlik Doğrulama ve Sunucu Fonksiyonları (Authentication & Server Functions)

- **Kimlik Doğrulama**: `requireSupabaseAuth` ara katmanı (middleware) kullanılır. Gelen istek başlığındaki (authorization header) token'ı doğrular.
- **Geliştirici Modu**: Eğer token `"mock-admin-token"` ise istek otomatik olarak `mock-admin-id` kullanıcısına yönlendirilir ve sunucu fonksiyonları (`patients.functions.ts`, `personnel.functions.ts`) veri okuma/yazma işlemlerini doğrudan yerel JSON dosyaları üzerinde gerçekleştirir.
- **Güvenlik**: Sunucu tarafında çalışan API işlevleri (`createServerFn`) yetkilendirme kontrolünü bu ara katman ile sağlar.

---

## 4. Veri Aktarımı ve Dönüştürme (Excel/TSV Parsing)

Mevcut Excel tablosundan (`muko.xlsm`) veri çekmek amacıyla yazılmış Python scriptleri bulunmaktadır.
3. `seed.ts`: Bu verileri doğrudan Supabase veritabanına aktarmak için kullanılır.

---

## 5. İş Mantığı ve Hesaplama Kuralları (muko.xlsm ve EK-10 Yapısı)

Excel dosyasının (`muko.xlsm`) detaylı incelemesinde tespit edilen operasyonel kurallar, kapasite kuralları ve hak ediş (billing) formülleri aşağıda açıklanmıştır:

### A. Blok ve Sakin (Hasta) Kapasite Kuralları
- **Maksimum Kapasite**: Her bakım bloğunun (A, B, C, D, E) maksimum sakin kapasitesi **100 kişidir**.
- **Blok Bölünmeleri ve Bakım Türleri**:
  - **A Blok**: Bedensel Engelli
  - **B Blok**: Ruhsal / Zihinsel
  - **C Blok**: Karma Bakım
  - **D Blok**: Karma Bakım
  - **E Blok**: Ruhsal / Zihinsel
- Her bloğun kendine has puantaj (yoklama) matrisi vardır ve sakinlerin günlük durum kodları (X: Mevcut, H: Hastane, V: Vefat/Çıkış, A: Aileye Teslim, İZ: İzin) üzerinden takip edilir.

### B. Kadro Normları ve Günlük Personel Karşılaştırması
Ek-10 tablosu, günlük aktif engelli sayılarına göre yasal olarak kurumda çalıştırılması gereken minimum personel sayısını (kadro normu) hesaplar ve o gün çalışan personel sayısı ile karşılaştırarak farkı bulur:

1. **Meslek Elemanı (Sosyal Çalışmacı, Psikolog vb.) Gereksinimi**:
   - Kurumun toplam sakin sayısına ($P_{\text{toplam}}$) bağlı basamaklı bir fonksiyondur.
   - Her 36 sakin için gereken meslek elemanı sayısı 1 artar:
     $$\text{Gereken Meslek Elemanı} = \begin{cases} 14, & P_{\text{toplam}} > 468 \\ 13, & P_{\text{toplam}} > 432 \\ \dots & \text{her 36 sakin için } +1 \end{cases}$$
2. **Sağlık Personeli (Hemşire/Sağlık Memuru) Gereksinimi**:
   - Yasal kadro normu gereği, gereken sağlık personeli sayısı meslek elemanı sayısına eşittir.
3. **Bakıcı Personel Gereksinimi**:
   - Blok bazında hesaplanır ve her bloğun sakin sayısına ($P_{\text{blok}}$) göre şu yasal formül uygulanır:
     $$\text{Gereken Bakıcı}_X = \lceil P_{\text{blok}} / 3 \rceil + \lfloor (P_{\text{blok}} - 72) / 12 \rfloor$$
     *(Örn: 94 sakin bulunan A bloğunda gereken bakıcı sayısı: $32 + 1 = 33$ kişidir. Tüm blokların toplamı genel bakıcı ihtiyacını verir).*
4. **Temizlik Personeli Gereksinimi**:
   - Her blok için ayrı hesaplanır:
     - Bloktaki sakin sayısı $\le 72$ ise **1 personel**.
     - Bloktaki sakin sayısı $> 72$ ise **2 personel** gerekir.
5. **Nöbetçi Personel**:
   - Vardiyalı çalışan gece ve gündüz nöbetçileri de yasal kadroya eklenir.

### C. Hak Ediş ve Teşvik Formülleri (Billing)
Kurumun gelir hesabı doğrudan devlet memur maaşı katsayısına bağlı yasal göstergeler üzerinden günlük/aylık olarak hesaplanır:

1. **Göstergeler ve Katsayılar** (Mayıs 2026 Örneği):
   - **Memur Maaş Katsayısı (MMK)**: `1.387871`
   - **1. Teşvik Göstergesi (TG1)**: `5251`
   - **BHKS Göstergesi (BHKS_G)**: `12730`
   - **Personel Teşvik Göstergesi (PTG)**: `2093`
   - **Sabit Çarpan**: `20000`
2. **Birim Sakin Aylık Hak Ediş Ücreti**:
   - Bakanlıkça ödenen her bir sakin için aylık bakım ücreti:
     $$\text{Aylık Sakin Ücreti} = \text{Sabit Çarpan} \times \text{MMK} = 20000 \times 1.387871 = 27.757,42 \text{ TL}$$
   - Daily rate (Günlük Sakin Ücreti): $\text{Aylık Ücret} / \text{Ayın Gün Sayısı}$ (Örn: $27.757,42 / 31 = 895,40 \text{ TL}$).
3. **Sakin Teşvik Ödemeleri**:
   - **Aylık 1. Teşvik**: $5251 \times 1.387871 = 7.287,71 \text{ TL}$ (sakin başına).
   - **Aylık BHKS Teşviki**: $12730 \times 1.387871 = 17.667,59 \text{ TL}$ (sakin başına).
4. **Personel Teşvik Havuzu (Excess Staff Incentive Pool)**:
   - Kurumun kadro normundan fazla çalıştırdığı ortalama personel sayısı için aldığı teşviktir.
   - Ortalama fazla çalışan sayısı cap (üst sınır) ile sınırlandırılır:
     $$\text{Teşvik Üst Sınırı} = \lfloor \text{Teşvik Sakin Sayısı} / 10 \rfloor - 1$$
     *(420 teşvik sakini için bu sınır $42 - 1 = 41$ kişidir. Kurumun fazla çalışan ortalaması $18.03$ ise yasal limitlerin altında kaldığı için $18.0$ kişi üzerinden tam ödeme alır).*
   - **Aylık Personel Teşvik Havuzu**:
     $$\text{Teşvik Havuzu} = \text{Ort. Fazla Çalışan} \times 20930 \times \text{MMK} \times 10 = 18.0 \times 29.048,14 = 522.866 \text{ TL}$$
   - Bu havuz, teşvik alan sakinlere aylık olarak bölünerek yansıtılır (Örn: sakin başına $522.866 / 420 = 1.244,91 \text{ TL}$ veya unrounded ortalama ile $1.246,99 \text{ TL}$).

### D. KDV ve Tevkifat (Withholding VAT) Hesaplamaları
- **KDV Oranı**: Tüm bakım ve teşvik ödemelerine **%10 KDV** uygulanır.
- **KDV Tevkifatı (Vergi Tevkifatı)**: Devlet ödemelerinde **5/10 (yani %50)** KDV tevkifatı (kesintisi) uygulanır.
- **Net Ödenecek Tutar**:
  $$\text{Ödenecek Tutar} = \text{Matrah (Hakedişler Toplamı)} + \text{KDV} - \text{Tevkif Edilen KDV (50% KDV)}$$
  $$\text{Ödenecek Tutar} = \text{Matrah} + 50\% \text{ KDV}$$

