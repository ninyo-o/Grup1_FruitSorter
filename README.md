# Fruit Sorter

**Grup:** Grup1
**GitHub:** https://github.com/ninyo-o/Grup1_FruitSorter

Fruit Sorter, 3–8 yaş arası çocuklar için hazırlanmış bir meyve ayırma oyunudur. Oyuncu yukarıdan düşen meyveleri fareyle sürükleyip doğru sepete bırakır. Çürük meyveler çöp kutusuna atılır. Arılara tıklayan oyuncu can kaybeder. Oyunda 10 normal bölüm ve 1 bonus bölüm vardır.

## Grup Üyeleri

| Ad Soyad | Öğrenci No | Görev |
|---|---|---|
| Buğrahan Aras | K20240249 | Proje ekibi |
| Buse Çelik | K20250527 | Proje ekibi |
| Hilal Yıldırım | K20250411 | Proje ekibi |
| Mine Tanrıverdi | K20240362 | Proje yönetimi ve kontrol |

Ders sorumlusu: İdrissa Adamu

## Klasör Yapısı

```
Grup1_FruitSorter/
├── README.md
├── Fruit_Sorter_Scratch_Game_sunum.pptx   # Sunum
├── Fruit_Sorter_Oyun_Dokumani.docx        # Oyun dokümanı (kurallar, kontroller, görevler)
└── Furit_Sorter/                          # Python oyun dosyaları
    ├── fruit_game.py                      # Oyunun ana dosyası
    ├── levels.json                        # Bölüm ayarları
    ├── assets/                            # Görseller ve sesler
    ├── libs/                              # Oyunla birlikte gelen pygame-ce
    ├── install_pygame.py                  # Gerekirse pygame kurulumu
    ├── unpack_assets.py                   # assets.zip'i açar
    ├── selftest.py                        # Otomatik test botu
    └── README.txt
```

## Nasıl Çalıştırılır

1. `Furit_Sorter` klasörünü VS Code ile açın (File → Open Folder).
2. `fruit_game.py` dosyasını açın ve sağ üstteki ▶ (Run Python File) butonuna basın.
   Terminalden çalıştırmak için:

   ```
   cd Furit_Sorter
   python fruit_game.py
   ```

3. Ekranda "pygame is not installed" yazarsa önce aşağıdaki komutu bir kez çalıştırın, sonra 2. adımı tekrarlayın:

   ```
   python install_pygame.py
   ```

`fruit_game.py`, `levels.json` ve `assets/` aynı klasörde durmalıdır. Oyundaki ilerleme `save.json` dosyasına kaydedilir.

## Kontroller

- **Sol tık + sürükle:** Meyveyi tut ve sepete ya da çöpe bırak
- **Tıklama:** Güçlendirmeleri topla (arılara tıklamayın!)
- **ESC / P:** Oyunu duraklat
