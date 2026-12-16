<div align="center">

# 🎚️ Tilking Sound

**System Audio Booster & 6-Band Parametric Equalizer for Windows**

*Системный усилитель звука и 6-полосный параметрический эквалайзер для Windows*

[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![Engine](https://img.shields.io/badge/engine-C%2B%2B%20%7C%20WASAPI-00599C?logo=cplusplus&logoColor=white)](#)
[![UI](https://img.shields.io/badge/UI-Python%20%7C%20PySide6-3776AB?logo=python&logoColor=white)](#)
[![Release](https://img.shields.io/github/v/release/bigloqin/TilkingSound?label=release)](https://github.com/bigloqin/TilkingSound/releases)
[![Downloads](https://img.shields.io/github/downloads/bigloqin/TilkingSound/total?color=success)](https://github.com/bigloqin/TilkingSound/releases)

[🇷🇺 Русский](#-русский) · [🇬🇧 English](#-english) · [⬇️ Download](https://github.com/bigloqin/TilkingSound/releases)

</div>

---

## 🇷🇺 Русский

### О программе

**Tilking Sound** — лёгкая и быстрая утилита от студии **DevTilking** для усиления громкости (до **2000%**) и тонкой настройки звука в Windows. Обработка аудио идёт через нативный движок на **C++** (WASAPI + Shared Memory) практически без задержки.

### ✨ Возможности

| | Функция | Описание |
|---|---|---|
| 🔊 | **Усиление громкости** | До 2000% для всей системы или отдельного приложения (браузер, игра, Discord) |
| 🎛️ | **6-полосный эквалайзер** | 60 Hz, 150 Hz, 400 Hz, 1 kHz, 4 kHz, 12 kHz, диапазон от −15 dB до +24 dB |
| 🛡️ | **Лимитер** | Настраиваемый Limiter Ceiling защищает от клиппинга и перегрузки |
| 🎧 | **Стереобаза** | Расширение стереопанорамы |
| 🔥 | **Сатурация** | Два режима: *Soft Analog* (мягкая, ламповая) и *Hard Clip* (жёсткая) |
| 💾 | **Пресеты** | Готовые профили и сохранение собственных настроек |
| 🌐 | **Языки** | Интерфейс на русском и английском |

### 🎯 Встроенные пресеты

| Пресет | Для чего |
|---|---|
| **Sub Bass Boost** | Глубокий, плотный бас для музыки и фильмов |
| **FPS Footsteps** | Акцент на высоких частотах: шаги и перезарядка слышны лучше |
| **Voice & Podcasts** | Чёткая и разборчивая речь |

### 📦 Установка

1. Откройте раздел **[Releases](https://github.com/bigloqin/TilkingSound/releases)**.
2. Скачайте **`TilkingSound.exe`**.
3. Запустите программу, выберите язык интерфейса и нажмите **«Запустить аудио-движок»**.

> Установка не требуется: это один портативный `.exe`-файл.

### 🛠️ Сборка из исходников

**Требования:** Windows 10/11, Python 3.10+.

```bash
# 1. Компиляция C++ DSP-движка
python -m ziglang c++ -O3 booster.cpp -o booster.exe -lole32 -luuid

# 2. Установка зависимостей Python
pip install PySide6 pycaw pyinstaller ziglang

# 3. Сборка единого .exe файла
python -m PyInstaller --noconsole --onefile --icon="ico.ico" --name "TilkingSound" \
  --add-data "booster.exe;." --add-data "ico.ico;." --add-data "bg.jpg;." tilking_sound.py
```

Готовый файл появится в папке `dist/`.

### 🧩 Как это работает

```
 ┌──────────────┐   Shared Memory   ┌────────────────────┐   WASAPI   ┌──────────┐
 │  GUI (Python │ ────────────────► │  DSP-движок (C++)  │ ─────────► │ Колонки/ │
 │   PySide6)   │   параметры EQ    │  EQ → Saturation → │            │ наушники │
 └──────────────┘                   │  Stereo → Limiter  │            └──────────┘
                                    └────────────────────┘
```

Интерфейс управляет параметрами, а вся обработка сигнала выполняется в отдельном нативном процессе, поэтому задержка минимальна, а GUI не влияет на качество звука.

---

## 🇬🇧 English

### About

**Tilking Sound** is a lightweight, fast utility by **DevTilking** studio for boosting volume (up to **2000%**) and fine-tuning audio on Windows. Audio is processed by a native **C++** engine (WASAPI + Shared Memory) with virtually no latency.

### ✨ Features

- 🔊 **Volume boost** up to 2000%, system-wide or per application (browser, game, Discord)
- 🎛️ **6-band parametric EQ:** 60 Hz, 150 Hz, 400 Hz, 1 kHz, 4 kHz, 12 kHz, from −15 dB to +24 dB
- 🛡️ **Limiter** with adjustable ceiling to prevent clipping
- 🎧 **Stereo widening**
- 🔥 **Two saturation modes:** *Soft Analog* and *Hard Clip*
- 💾 **Presets:** *Sub Bass Boost*, *FPS Footsteps*, *Voice & Podcasts*, plus your own saved profiles
- 🌐 **Interface language:** Russian / English

### 📦 Installation

1. Go to **[Releases](https://github.com/bigloqin/TilkingSound/releases)**.
2. Download **`TilkingSound.exe`**.
3. Run it, choose your language and click **Start audio engine**.

> No installer needed: it is a single portable `.exe`.

### 🛠️ Build from source

**Requirements:** Windows 10/11, Python 3.10+.

```bash
# 1. Compile the C++ DSP engine
python -m ziglang c++ -O3 booster.cpp -o booster.exe -lole32 -luuid

# 2. Install Python dependencies
pip install PySide6 pycaw pyinstaller ziglang

# 3. Build a single .exe
python -m PyInstaller --noconsole --onefile --icon="ico.ico" --name "TilkingSound" \
  --add-data "booster.exe;." --add-data "ico.ico;." --add-data "bg.jpg;." tilking_sound.py
```

The result will be in the `dist/` folder.

---

## ❓ FAQ

**Звук искажается на высокой громкости / Sound distorts at high gain**
Уменьшите усиление или снизьте *Limiter Ceiling*. Громкость выше 100% неизбежно повышает риск клиппинга.
Lower the gain or reduce the *Limiter Ceiling*. Anything above 100% increases clipping risk.

**Антивирус ругается на .exe / Antivirus flags the .exe**
Сборки PyInstaller иногда дают ложные срабатывания. Вы можете проверить код и собрать файл самостоятельно (см. выше).
PyInstaller builds sometimes trigger false positives. You can review the code and build it yourself (see above).

**Береги слух! / Protect your hearing!**
Усиление до 2000% может быть опасно для динамиков и слуха. Повышайте громкость постепенно.
Boosting up to 2000% can damage speakers and hearing. Increase volume gradually.

---

## 🤝 Contributing

Нашли баг или есть идея? Создайте [Issue](https://github.com/bigloqin/TilkingSound/issues) или отправьте Pull Request.
Found a bug or have an idea? Open an [Issue](https://github.com/bigloqin/TilkingSound/issues) or send a Pull Request.

---

<div align="center">
<sub>Developed by <a href="https://github.com/bigloqin"><b>Egor (bigloqin)</b></a> • <b>DevTilking Studio</b></sub>
</div>
