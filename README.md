<div align="center">
  <h1>Tilking Sound</h1>
  <p><b>System Audio Booster & 6-Band Parametric Equalizer for Windows</b></p>
  <p><i>Системный усилитель звука и 6-полосный параметрический эквалайзер для Windows</i></p>
  <p>
    <a href="https://github.com">
      <img src="https://shields.io" />
    </a>
  </p>
</div>

---

### О программе / About

**Tilking Sound** — лёгкая и быстрая утилита от студии **DevTilking** для усиления громкости (до 2000%) и тонкой настройки звука в Windows. Обработка аудио идёт через нативный движок на **C++** (WASAPI + Shared Memory) практически без задержки.

* **Усиление и контроль:** регулировка громкости всей системы или отдельного приложения (браузер, игра, Discord).
* **6-полосный эквалайзер:** настройка частот `60 Hz`, `150 Hz`, `400 Hz`, `1 kHz`, `4 kHz`, `12 kHz` от `-15 dB` до `+24 dB`.
* **Обработка сигнала:** встроенный лимитер (Limiter Ceiling), расширение стереобазы и два режима сатурации (*Soft Analog* / *Hard Clip*).
* **Пресеты и языки:** готовые профили (*Sub Bass Boost*, *FPS Footsteps*, *Voice & Podcasts*), сохранение своих настроек и интерфейс на **Русском / English**.

---

### Установка и запуск / Installation

1. Перейдите в раздел **[Releases](https://github.com)** справа.
2. Скачайте готовый файл **`TilkingSound.exe`**.
3. Запустите программу, выберите язык интерфейса и нажмите **Запустить аудио-движок**.

---

### Сборка из исходников / Build from Source

```bash
# 1. Компиляция C++ DSP-движка
python -m ziglang c++ -O3 booster.cpp -o booster.exe -lole32 -luuid

# 2. Установка зависимостей Python
pip install PySide6 pycaw pyinstaller

# 3. Сборка единого .exe файла
python -m PyInstaller --noconsole --onefile --icon="ico.ico" --name "TilkingSound" --add-data "booster.exe;." --add-data "ico.ico;." --add-data "bg.jpg;." tilking_sound.py
