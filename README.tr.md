# openheatsync

**GamePower Heat&Sync v1** 3.5" kasa ekranı için Linux desteği: üreticinin sadece Windows'ta
çalışan uygulaması gibi, CPU ve GPU sıcaklığınızı ekranda gösterir.

[English](README.md)

> **Resmî değildir.** openheatsync bir topluluk projesidir. GamePower tarafından
> yapılmamış, onaylanmamış ya da desteklenmemektedir. "GamePower" ve "Heat&Sync" onların
> markalarıdır, burada sadece hangi donanımla çalıştığını belirtmek için kullanılır.

## Ne yapar

Ekranın teması içinde kayıtlı ve onu ekranın kendisi çiziyor: bilgisayar sadece iki sayı
gönderiyor, CPU ve GPU sıcaklığı. openheatsync bunları sisteminizden okur ve resmî uygulama
gibi 0,8 saniyede bir gönderir. Özel resim ya da tema gösteremez, çünkü ekranın yazılımı
bunları yok sayıyor (bkz. [docs/protocol.md](docs/protocol.md)).

## Desteklenen donanım

| | |
|---|---|
| Ekran | GamePower Heat&Sync v1 (3.5", anakarttaki dahili USB soketine takılır) |
| USB kimliği | `1a86:5722`, seri no `USB35INCHIPSV2`. Kontrol: `lsusb \| grep 1a86:5722` |
| CPU sıcaklığı | AMD (`k10temp`, `zenpower`), Intel (`coretemp`), diğerleri hwmon üzerinden |
| GPU sıcaklığı | NVIDIA (NVML ya da `nvidia-smi`), AMD (`amdgpu`) |

Aynı USB kimliğiyle başka markalar altında satılan ekranlar da çalışabilir. Sizinki
çalışıyorsa `openheatsync detect` çıktısıyla bir issue açın.

## Kurulum (Linux)

### Ubuntu, Linux Mint, Zorin, Pop!_OS, Debian

1. [Releases](https://github.com/muhep06/openheatsync/releases) sayfasından
   `openheatsync_<sürüm>_all.deb` dosyasını indirin.
2. Çift tıklayın ve *Yükle*'yi seçin. Yazılım merkezi **bilinmeyen yayıncı** uyarısı
   verir: dağıtımın kendi deposu dışından indirilen her paket için bu normaldir. Ya da
   terminalde: `sudo apt install ./openheatsync_*_all.deb`
3. Bu kadar: ekran birkaç saniye içinde sıcaklıkları göstermeye başlar ve bundan sonra
   her oturum açılışında kendiliğinden çalışır.

Yeni bir sürüme güncellemek için yeni dosyayla `sudo apt install ./openheatsync_*_all.deb`
çalıştırın: yazılım merkezi sadece *yüklü* der, güncellemeyi önermez. Ekran çalışmaya
devam eder.

Kaldırmak için: `sudo apt remove openheatsync`. Ekran kararır. (İndirilen bir dosyadan
kurulan paketler Ubuntu'nun App Center'ında görünmez, bu yüzden oradan kaldırılamaz.)

### Diğer dağıtımlar (kaynaktan)

Python 3.10 veya daha yenisi gerekir:

```bash
sudo apt install git pipx       # ya da dağıtımınızdaki karşılığı
git clone https://github.com/muhep06/openheatsync
cd openheatsync
pipx install .
pipx inject openheatsync nvidia-ml-py     # sadece NVIDIA kartlar için: daha hızlı okuma
```

Kullanıcınızın ekrana root olmadan erişebilmesi için (bir kez):

```bash
sudo cp packaging/linux/60-openheatsync.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

Her şeyin bulunduğunu kontrol edin, sonra deneyin:

```bash
openheatsync detect
openheatsync run -v        # durdurmak için Ctrl+C; çıkışta ekran kararır
```

Oturum açılınca otomatik başlatmak için:

```bash
mkdir -p ~/.config/systemd/user
cp packaging/linux/openheatsync.service ~/.config/systemd/user/
systemctl --user enable --now openheatsync
```

Ekran bulunamazsa ya da uykudan dönüşte bağlantı koparsa servis kendini yeniden başlatır.
Kayıtlar: `journalctl --user -u openheatsync`.

## Kullanım

| Komut | |
|---|---|
| `openheatsync` ya da `openheatsync run` | canlı sıcaklıkları ekrana gönderir |
| `openheatsync detect` | ekranı, bütün sıcaklık sensörlerini ve GPU'ları listeler |
| `openheatsync off` / `on` | ekranı kapatır / açar |
| `openheatsync --version` | |

`run` seçenekleri:

| Seçenek | |
|---|---|
| `--cpu-sensor ID` | `detect`'te görünen CPU sıcaklık sensörü, örneğin `k10temp/Tccd1`, ya da `k10temp` gibi bir çip adı |
| `--gpu N` | `detect`'te görünen GPU numarası (varsayılan 0) |
| `--interval SANİYE` | iki güncelleme arasındaki süre (varsayılan 0.8) |
| `--once` | tek bir güncelleme gönderip çıkar |
| `--keep-on` | çıkarken ekranı açık bırakır |
| `--dry-run` | paketleri göndermek yerine ekrana basar: ekran olmadan denemek için |
| `--port YOL` | otomatik bulma yanlış portu seçerse seri port |
| `-v` | her paketi yazdırır |

CPU sıcaklığı varsayılan olarak `Tdie`'den, yoksa `Tctl`'den (AMD) ya da `Package id 0`'dan
(Intel) alınır. Servisle seçenek kullanmak için `systemctl --user edit openheatsync`
çalıştırıp şunu ekleyin (.deb paketiyle komutun yolu `/usr/bin/openheatsync`):

```ini
[Service]
ExecStart=
ExecStart=%h/.local/bin/openheatsync run --wait --cpu-sensor k10temp/Tccd1
```

## Sorun giderme

**`Heat&Sync display not found`**: `lsusb | grep 1a86:5722` ile kontrol edin. Listede yoksa
anakarttaki USB 2.0 soketine takılı kabloyu kontrol edin.

**`Could not exclusively lock port`**: ekranı başka bir kopya kullanıyor, genelde servis.
Önce onu durdurun: `systemctl --user stop openheatsync`.

**`Permission denied`**: yukarıdaki udev kuralını kurun, sonra ekranı çıkarıp takın ya da
bilgisayarı yeniden başlatın. Kural, bilgisayarın başında oturum açmış kullanıcıya erişim verir.

**CPU ya da GPU 00 görünüyor**: `openheatsync detect` çalıştırın. Varsayılan sensör yoksa
`--cpu-sensor` ile bir tane seçin. NVIDIA için kapalı kaynak sürücü gerekir (`nvidia-smi` çalışmalı).

**Ekran eski değerlerde donmuş**: ekran aldığı son sayıları gösterir. `openheatsync`'in
çalıştığını kontrol edin (`systemctl --user status openheatsync`).

## Windows

Windows ana hedef değil ve orada resmî uygulama zaten var, ama openheatsync orada da
çalışır. Önce GAMEPOWER uygulamasını kapatın, sonra:

```bat
pip install git+https://github.com/muhep06/openheatsync
openheatsync detect
openheatsync run -v
```

Windows programların CPU sıcaklığını doğrudan okumasına izin vermediği için openheatsync
bu değeri [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)'dan
alır: onu yönetici olarak çalıştırın ve *Options → Remote Web Server → Run* seçeneğini açın.
O çalışmazsa CPU sıcaklığı 00 görünür.

## Nasıl çalışır

Protokol, resmî uygulamanın ekranın seri portuna yazdıkları kaydedilerek çözüldü.
Ayrıntılar, neyin çalışmadığı ve nedeni dahil, [docs/protocol.md](docs/protocol.md)
dosyasında (İngilizce).

## Katkı

Hata bildirimleri, başka donanımlarla test sonuçları ve pull request'ler memnuniyetle
karşılanır. Bkz. [CONTRIBUTING.md](CONTRIBUTING.md) (İngilizce). Ekran olmadan da
`--dry-run` ile geliştirme yapabilirsiniz.

## Lisans

[GPL-3.0-or-later](LICENSE). openheatsync'i kullanabilir, değiştirebilir ve
paylaşabilirsiniz. Değiştirilmiş ya da değiştirilmemiş olarak dağıtırsanız kaynak kodunu
da aynı lisansla paylaşmanız gerekir.
