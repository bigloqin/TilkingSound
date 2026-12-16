import ctypes
import json
import mmap
import os
import struct
import subprocess
import sys
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QSlider,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)
from pycaw.pycaw import AudioUtilities

SHM_NAME = "Local\\TilkingSoundDSP"
SHM_FORMAT = "ffffffffffiiiff"
SHM_SIZE = struct.calcsize(SHM_FORMAT)

TRANSLATIONS = {
    "ru": {
        "lang_title": "Выбор языка / Select Language",
        "lang_subtitle": "Выберите язык интерфейса Tilking Sound",
        "remember_lang": "Запомнить выбор и не спрашивать при запуске",
        "standby": "ОЖИДАНИЕ",
        "active": "АКТИВЕН",
        "bypass": "ОБХОД",
        "fullscreen": "НА ВЕСЬ ЭКРАН [F11]",
        "target_stream": "ИСТОЧНИК ЗВУКА:",
        "system_master": "СИСТЕМНЫЙ МИКШЕР (Все приложения)",
        "scan": "ОБНОВИТЬ",
        "preset": "ПРЕСЕТ:",
        "save": "СОХРАНИТЬ",
        "preamp": "УСИЛЕНИЕ ГРОМКОСТИ",
        "stereo": "ШИРИНА СТЕРЕОБАЗЫ",
        "limiter": "ПОРОГ ЛИМИТЕРА",
        "sat_soft": "САТУРАЦИЯ: МЯГКИЙ АНАЛОГ",
        "sat_hard": "САТУРАЦИЯ: ЖЁСТКИЙ КЛИППИНГ",
        "peak_meter": "ИНДИКАТОР ПИКОВ ВЫХОДА (L / R)",
        "eq_title": "6-ПОЛОСНЫЙ ЭКВАЛАЙЗЕР (-15 дБ / +24 дБ)",
        "zero_eq": "СБРОС EQ",
        "start_engine": "ЗАПУСТИТЬ АУДИО-ДВИЖОК",
        "stop_engine": "ОСТАНОВИТЬ АУДИО-ДВИЖОК",
        "save_preset_title": "Сохранить пресет",
        "save_preset_prompt": "Название пресета:",
        "tray_open": "Открыть Tilking Sound",
        "tray_exit": "Выход",
        "presets": {
            "Flat (Default)": "Ровный (По умолчанию)",
            "Sub Bass Boost": "Усиление саб-баса",
            "Voice & Podcasts": "Голос и подкасты",
            "FPS Footsteps": "Шаги в играх (FPS)",
            "Extreme Overdrive": "Экстремальный перегруз",
        },
    },
    "en": {
        "lang_title": "Select Language / Выбор языка",
        "lang_subtitle": "Choose interface language for Tilking Sound",
        "remember_lang": "Remember choice and skip on startup",
        "standby": "STANDBY",
        "active": "ACTIVE",
        "bypass": "BYPASS",
        "fullscreen": "FULLSCREEN [F11]",
        "target_stream": "TARGET STREAM:",
        "system_master": "SYSTEM MASTER (All Applications)",
        "scan": "SCAN",
        "preset": "PRESET:",
        "save": "SAVE",
        "preamp": "MASTER PREAMP GAIN",
        "stereo": "STEREO FIELD WIDTH",
        "limiter": "LIMITER CEILING",
        "sat_soft": "SATURATION: SOFT ANALOG",
        "sat_hard": "SATURATION: HARD DIGITAL CLIP",
        "peak_meter": "OUTPUT PEAK METER (L / R)",
        "eq_title": "6-BAND PARAMETRIC EQUALIZER (-15 dB / +24 dB)",
        "zero_eq": "ZERO EQ",
        "start_engine": "ENGAGE AUDIO ENGINE",
        "stop_engine": "DISENGAGE AUDIO ENGINE",
        "save_preset_title": "Save Preset",
        "save_preset_prompt": "Preset name:",
        "tray_open": "Open Tilking Sound",
        "tray_exit": "Exit",
        "presets": {
            "Flat (Default)": "Flat (Default)",
            "Sub Bass Boost": "Sub Bass Boost",
            "Voice & Podcasts": "Voice & Podcasts",
            "FPS Footsteps": "FPS Footsteps",
            "Extreme Overdrive": "Extreme Overdrive",
        },
    },
}


def resource_path(rel_path):
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, rel_path)


def user_data_path(filename):
    app_dir = os.path.join(
        os.environ.get("APPDATA", os.path.abspath(".")), "TilkingSound"
    )
    os.makedirs(app_dir, exist_ok=True)
    return os.path.join(app_dir, filename)


def load_settings():
    path = user_data_path("settings.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_settings(data):
    path = user_data_path("settings.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


class LanguageDialog(QDialog):

    def __init__(self, icon_path=""):
        super().__init__()
        self.selected_lang = "ru"
        self.setWindowTitle("Tilking Sound")
        self.setFixedSize(400, 230)
        if icon_path and os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setStyleSheet("""
            QDialog {
                background-color: #12141c;
                color: #f4f4f5;
                font-family: 'Segoe UI', sans-serif;
            }
            QLabel#Title {
                font-size: 18px;
                font-weight: 700;
                color: #ffffff;
            }
            QLabel#Sub {
                font-size: 12px;
                color: #9ca3af;
            }
            QPushButton {
                background-color: #1c202e;
                border: 1px solid #33394f;
                border-radius: 10px;
                padding: 12px 18px;
                font-size: 14px;
                font-weight: 600;
                color: #f4f4f5;
            }
            QPushButton:hover {
                background-color: #6d28d9;
                border-color: #8b5cf6;
                color: #ffffff;
            }
            QCheckBox {
                color: #9ca3af;
                font-size: 12px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid #4b5563;
                background: #1c202e;
            }
            QCheckBox::indicator:checked {
                background: #7c3aed;
                border-color: #8b5cf6;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(14)

        title = QLabel("TILKING SOUND")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("Выберите язык / Choose your language")
        sub.setObjectName("Sub")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_ru = QPushButton("Русский")
        btn_ru.setCursor(Qt.PointingHandCursor)
        btn_ru.clicked.connect(lambda: self._choose("ru"))

        btn_en = QPushButton("English")
        btn_en.setCursor(Qt.PointingHandCursor)
        btn_en.clicked.connect(lambda: self._choose("en"))

        btn_row.addWidget(btn_ru)
        btn_row.addWidget(btn_en)
        layout.addLayout(btn_row)

        self.remember_cb = QCheckBox("Запомнить выбор / Remember choice")
        layout.addWidget(self.remember_cb, 0, Qt.AlignCenter)

    def _choose(self, lang):
        self.selected_lang = lang
        if self.remember_cb.isChecked():
            cfg = load_settings()
            cfg["lang"] = lang
            cfg["skip_lang_prompt"] = True
            save_settings(cfg)
        self.accept()


class ResettableSlider(QSlider):

    def __init__(self, orientation, default_val=0, parent=None):
        super().__init__(orientation, parent)
        self.default_val = default_val
        self.setCursor(Qt.PointingHandCursor)

    def mouseDoubleClickEvent(self, event):
        self.setValue(self.default_val)
        super().mouseDoubleClickEvent(event)


class AudioRouter:

    @staticmethod
    def list_sessions():
        sessions = []
        seen = set()
        self_pid = os.getpid()
        for s in AudioUtilities.GetAllSessions():
            p = s.Process
            if not p:
                continue
            pid = p.pid
            name = p.name()
            if pid == self_pid or pid in seen or "booster" in name.lower():
                continue
            seen.add(pid)
            sessions.append((f"{name.replace('.exe', '')} [{pid}]", pid))
        sessions.sort(key=lambda item: item[0].lower())
        return sessions

    @staticmethod
    def set_pid_volume(pid, val):
        for s in AudioUtilities.GetAllSessions():
            if s.Process and s.Process.pid == pid:
                s.SimpleAudioVolume.SetMasterVolume(val, None)

    @staticmethod
    def set_system_volume(val, exclude_pids):
        for s in AudioUtilities.GetAllSessions():
            if s.Process and s.Process.pid not in exclude_pids:
                s.SimpleAudioVolume.SetMasterVolume(val, None)


class BackgroundCanvas(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_pixmap = None
        for candidate in ("bg.jpg", "bg.png", "bg.webp", "bg.jpeg"):
            p = resource_path(candidate)
            if os.path.exists(p):
                pix = QPixmap(p)
                if not pix.isNull():
                    self.bg_pixmap = pix
                    break
            local_p = os.path.abspath(candidate)
            if os.path.exists(local_p):
                pix = QPixmap(local_p)
                if not pix.isNull():
                    self.bg_pixmap = pix
                    break

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.bg_pixmap and not self.bg_pixmap.isNull():
            scaled = self.bg_pixmap.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
            # Лёгкое затемнение, чтобы фон хорошо просвечивал, но текст читался
            painter.fillRect(self.rect(), QColor(10, 11, 16, 130))
        else:
            painter.fillRect(self.rect(), QColor(13, 14, 18))


class TilkingSoundWindow(QMainWindow):

    def __init__(self, lang="ru"):
        super().__init__()
        self.lang = lang if lang in TRANSLATIONS else "ru"
        self.setWindowTitle("Tilking Sound")
        self.setMinimumSize(900, 580)
        self.resize(1000, 640)

        self.icon_path = (
            resource_path("ico.ico")
            if os.path.exists(resource_path("ico.ico"))
            else os.path.abspath("ico.ico")
        )
        if os.path.exists(self.icon_path):
            self.setWindowIcon(QIcon(self.icon_path))

        self.shm = mmap.mmap(-1, SHM_SIZE, tagname=SHM_NAME)
        self.engine_proc = None
        self.active_target = None
        self.sessions_map = {}
        self.presets_file = user_data_path("presets.json")
        self.presets = self._load_presets()

        self._sync_shm(active=0)
        self._init_ui()
        self._init_tray()
        self._apply_stylesheet()
        self._retranslate_ui()
        self.refresh_devices()

        QShortcut(QKeySequence("F11"), self, self.toggle_fullscreen)

        self.meter_timer = QTimer(self)
        self.meter_timer.timeout.connect(self._update_meters)
        self.meter_timer.start(30)

    def tr_text(self, key):
        return TRANSLATIONS[self.lang].get(key, key)

    def _load_presets(self):
        defaults = {
            "Flat (Default)": {
                "vol": 100,
                "eq": [0, 0, 0, 0, 0, 0],
                "width": 100,
                "thresh": 100,
                "clip": False,
            },
            "Sub Bass Boost": {
                "vol": 220,
                "eq": [14, 10, -2, 0, 2, 4],
                "width": 115,
                "thresh": 95,
                "clip": False,
            },
            "Voice & Podcasts": {
                "vol": 250,
                "eq": [-6, -3, 4, 7, 5, 2],
                "width": 100,
                "thresh": 90,
                "clip": False,
            },
            "FPS Footsteps": {
                "vol": 300,
                "eq": [-8, -4, 3, 6, 9, 7],
                "width": 130,
                "thresh": 92,
                "clip": False,
            },
            "Extreme Overdrive": {
                "vol": 1400,
                "eq": [18, 15, 4, 3, 6, 8],
                "width": 120,
                "thresh": 100,
                "clip": True,
            },
        }
        if os.path.exists(self.presets_file):
            try:
                with open(self.presets_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                defaults.update(saved)
            except Exception:
                pass
        return defaults

    def _save_presets(self):
        with open(self.presets_file, "w", encoding="utf-8") as f:
            json.dump(self.presets, f, indent=2, ensure_ascii=False)

    def _make_btn(self, text="", obj_name="ActionBtn", checkable=False):
        btn = QPushButton(text)
        btn.setObjectName(obj_name)
        btn.setCheckable(checkable)
        btn.setCursor(Qt.PointingHandCursor)
        return btn

    def _init_ui(self):
        canvas = BackgroundCanvas(self)
        self.setCentralWidget(canvas)
        root = QVBoxLayout(canvas)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Верхняя панель
        top_bar = QHBoxLayout()
        title_lbl = QLabel("TILKING SOUND")
        title_lbl.setObjectName("AppTitle")
        top_bar.addWidget(title_lbl)

        self.status_badge = QLabel()
        self.status_badge.setObjectName("StatusBadgeOff")
        top_bar.addWidget(self.status_badge)
        top_bar.addStretch()

        self.lang_btn = self._make_btn("RU / EN", "GhostBtn")
        self.lang_btn.clicked.connect(self._switch_language)
        top_bar.addWidget(self.lang_btn)

        self.bypass_btn = self._make_btn("", "GhostBtn", checkable=True)
        self.bypass_btn.clicked.connect(self._on_param_change)
        top_bar.addWidget(self.bypass_btn)

        self.fs_btn = self._make_btn("", "GhostBtn")
        self.fs_btn.clicked.connect(self.toggle_fullscreen)
        top_bar.addWidget(self.fs_btn)

        root.addLayout(top_bar)

        # Панель выбора источника и пресетов
        routing_panel = QFrame()
        routing_panel.setObjectName("GlassPanel")
        routing_layout = QHBoxLayout(routing_panel)
        routing_layout.setContentsMargins(18, 14, 18, 14)
        routing_layout.setSpacing(12)

        self.lbl_target = QLabel()
        self.lbl_target.setObjectName("SectionLabel")
        routing_layout.addWidget(self.lbl_target)

        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(250)
        self.source_combo.setCursor(Qt.PointingHandCursor)
        routing_layout.addWidget(self.source_combo, 1)

        self.refresh_btn = self._make_btn("", "ActionBtn")
        self.refresh_btn.clicked.connect(self.refresh_devices)
        routing_layout.addWidget(self.refresh_btn)

        routing_layout.addSpacing(14)
        self.lbl_preset = QLabel()
        self.lbl_preset.setObjectName("SectionLabel")
        routing_layout.addWidget(self.lbl_preset)

        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(195)
        self.preset_combo.setCursor(Qt.PointingHandCursor)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_index_changed)
        routing_layout.addWidget(self.preset_combo)

        self.save_preset_btn = self._make_btn("", "ActionBtn")
        self.save_preset_btn.clicked.connect(self._create_preset)
        routing_layout.addWidget(self.save_preset_btn)

        root.addWidget(routing_panel)

        # Основная рабочая зона
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        # Левая панель: Громкость, стерео, лимитер
        gain_panel = QFrame()
        gain_panel.setObjectName("GlassPanel")
        gain_layout = QVBoxLayout(gain_panel)
        gain_layout.setContentsMargins(20, 18, 20, 18)
        gain_layout.setSpacing(14)

        gain_header = QHBoxLayout()
        self.lbl_preamp = QLabel()
        self.lbl_preamp.setObjectName("SectionLabel")
        gain_header.addWidget(self.lbl_preamp)
        self.vol_val_lbl = QLabel("100%")
        self.vol_val_lbl.setObjectName("ReadoutValue")
        gain_header.addStretch()
        gain_header.addWidget(self.vol_val_lbl)
        gain_layout.addLayout(gain_header)

        self.vol_slider = ResettableSlider(Qt.Horizontal, default_val=100)
        self.vol_slider.setRange(100, 2000)
        self.vol_slider.setValue(100)
        self.vol_slider.valueChanged.connect(self._on_param_change)
        gain_layout.addWidget(self.vol_slider)

        width_header = QHBoxLayout()
        self.lbl_stereo = QLabel()
        self.lbl_stereo.setObjectName("SectionLabel")
        width_header.addWidget(self.lbl_stereo)
        self.width_val_lbl = QLabel("100%")
        self.width_val_lbl.setObjectName("ReadoutValue")
        width_header.addStretch()
        width_header.addWidget(self.width_val_lbl)
        gain_layout.addLayout(width_header)

        self.width_slider = ResettableSlider(Qt.Horizontal, default_val=100)
        self.width_slider.setRange(0, 200)
        self.width_slider.setValue(100)
        self.width_slider.valueChanged.connect(self._on_param_change)
        gain_layout.addWidget(self.width_slider)

        thresh_header = QHBoxLayout()
        self.lbl_limiter = QLabel()
        self.lbl_limiter.setObjectName("SectionLabel")
        thresh_header.addWidget(self.lbl_limiter)
        self.thresh_val_lbl = QLabel("100%")
        self.thresh_val_lbl.setObjectName("ReadoutValue")
        thresh_header.addStretch()
        thresh_header.addWidget(self.thresh_val_lbl)
        gain_layout.addLayout(thresh_header)

        self.thresh_slider = ResettableSlider(Qt.Horizontal, default_val=100)
        self.thresh_slider.setRange(10, 100)
        self.thresh_slider.setValue(100)
        self.thresh_slider.valueChanged.connect(self._on_param_change)
        gain_layout.addWidget(self.thresh_slider)

        self.clip_btn = self._make_btn("", "ModeToggleBtn", checkable=True)
        self.clip_btn.clicked.connect(self._toggle_clip_mode)
        gain_layout.addWidget(self.clip_btn)

        gain_layout.addStretch()

        meter_box = QVBoxLayout()
        meter_box.setSpacing(6)
        self.lbl_meter = QLabel()
        self.lbl_meter.setObjectName("SectionLabel")
        meter_box.addWidget(self.lbl_meter)
        self.meter_l = QProgressBar()
        self.meter_l.setRange(0, 100)
        self.meter_l.setTextVisible(False)
        self.meter_l.setFixedHeight(8)
        self.meter_r = QProgressBar()
        self.meter_r.setRange(0, 100)
        self.meter_r.setTextVisible(False)
        self.meter_r.setFixedHeight(8)
        meter_box.addWidget(self.meter_l)
        meter_box.addWidget(self.meter_r)
        gain_layout.addLayout(meter_box)

        body_layout.addWidget(gain_panel, 4)

        # Правая панель: Эквалайзер
        eq_panel = QFrame()
        eq_panel.setObjectName("GlassPanel")
        eq_outer = QVBoxLayout(eq_panel)
        eq_outer.setContentsMargins(20, 18, 20, 18)

        eq_top = QHBoxLayout()
        self.lbl_eq_title = QLabel()
        self.lbl_eq_title.setObjectName("SectionLabel")
        eq_top.addWidget(self.lbl_eq_title)
        eq_top.addStretch()

        self.reset_eq_btn = self._make_btn("", "ActionBtn")
        self.reset_eq_btn.clicked.connect(self._zero_eq)
        eq_top.addWidget(self.reset_eq_btn)
        eq_outer.addLayout(eq_top)

        sliders_row = QHBoxLayout()
        sliders_row.setSpacing(12)
        self.eq_sliders = []
        self.eq_readouts = []
        band_names = ["60 Hz", "150 Hz", "400 Hz", "1 kHz", "4 kHz", "12 kHz"]

        for name in band_names:
            col = QVBoxLayout()
            col.setAlignment(Qt.AlignCenter)

            val_lbl = QLabel("0 dB")
            val_lbl.setAlignment(Qt.AlignCenter)
            val_lbl.setObjectName("BandReadout")
            col.addWidget(val_lbl)

            sl = ResettableSlider(Qt.Vertical, default_val=0)
            sl.setRange(-15, 24)
            sl.setValue(0)
            sl.valueChanged.connect(self._on_param_change)
            col.addWidget(sl, 1, Qt.AlignHCenter)

            freq_lbl = QLabel(name)
            freq_lbl.setAlignment(Qt.AlignCenter)
            freq_lbl.setObjectName("BandFreq")
            col.addWidget(freq_lbl)

            sliders_row.addLayout(col)
            self.eq_sliders.append(sl)
            self.eq_readouts.append(val_lbl)

        eq_outer.addLayout(sliders_row, 1)
        body_layout.addWidget(eq_panel, 6)

        root.addLayout(body_layout, 1)

        # Нижняя кнопка запуска
        bottom_bar = QHBoxLayout()
        self.power_btn = self._make_btn("", "PowerBtnOff")
        self.power_btn.setFixedHeight(50)
        self.power_btn.clicked.connect(self.toggle_engine)
        bottom_bar.addWidget(self.power_btn, 1)

        root.addLayout(bottom_bar)

    def _retranslate_ui(self):
        self.lang_btn.setText("EN" if self.lang == "ru" else "RU")
        self.bypass_btn.setText(self.tr_text("bypass"))
        self.fs_btn.setText(self.tr_text("fullscreen"))
        self.lbl_target.setText(self.tr_text("target_stream"))
        self.refresh_btn.setText(self.tr_text("scan"))
        self.lbl_preset.setText(self.tr_text("preset"))
        self.save_preset_btn.setText(self.tr_text("save"))
        self.lbl_preamp.setText(self.tr_text("preamp"))
        self.lbl_stereo.setText(self.tr_text("stereo"))
        self.lbl_limiter.setText(self.tr_text("limiter"))
        self.lbl_meter.setText(self.tr_text("peak_meter"))
        self.lbl_eq_title.setText(self.tr_text("eq_title"))
        self.reset_eq_btn.setText(self.tr_text("zero_eq"))

        if self.clip_btn.isChecked():
            self.clip_btn.setText(self.tr_text("sat_hard"))
        else:
            self.clip_btn.setText(self.tr_text("sat_soft"))

        if self.engine_proc:
            self.power_btn.setText(self.tr_text("stop_engine"))
            self.status_badge.setText(self.tr_text("active"))
        else:
            self.power_btn.setText(self.tr_text("start_engine"))
            self.status_badge.setText(self.tr_text("standby"))

        # Обновляем список пресетов с переводом стандартных названий
        current_key = self.preset_combo.currentData()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        preset_names_map = TRANSLATIONS[self.lang]["presets"]
        for key in self.presets.keys():
            display_name = preset_names_map.get(key, key)
            self.preset_combo.addItem(display_name, userData=key)
        if current_key:
            idx = self.preset_combo.findData(current_key)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
        self.preset_combo.blockSignals(False)

        if hasattr(self, "show_act"):
            self.show_act.setText(self.tr_text("tray_open"))
            self.quit_act.setText(self.tr_text("tray_exit"))

    def _switch_language(self):
        self.lang = "en" if self.lang == "ru" else "ru"
        cfg = load_settings()
        cfg["lang"] = self.lang
        save_settings(cfg)
        self._retranslate_ui()
        self.refresh_devices()

    def _apply_stylesheet(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                color: #f4f4f5;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }
            #AppTitle {
                font-size: 21px;
                font-weight: 800;
                letter-spacing: 1.5px;
                color: #ffffff;
            }
            #SectionLabel {
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.6px;
                color: #d4d4d8;
            }
            #StatusBadgeOff {
                background-color: rgba(24, 26, 36, 190);
                color: #a1a1aa;
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 12px;
                padding: 4px 12px;
                font-weight: 700;
                font-size: 11px;
                margin-left: 10px;
            }
            #StatusBadgeOn {
                background-color: rgba(16, 185, 129, 55);
                color: #34d399;
                border: 1px solid #10b981;
                border-radius: 12px;
                padding: 4px 12px;
                font-weight: 700;
                font-size: 11px;
                margin-left: 10px;
            }
            #GlassPanel {
                background-color: rgba(16, 18, 26, 175);
                border: 1px solid rgba(255, 255, 255, 28);
                border-radius: 14px;
            }
            #ReadoutValue {
                font-family: 'Consolas', monospace;
                font-size: 14px;
                font-weight: 700;
                color: #a78bfa;
            }
            #BandReadout {
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: 600;
                color: #c4b5fd;
                min-width: 46px;
            }
            #BandFreq {
                font-size: 11px;
                font-weight: 700;
                color: #a1a1aa;
            }
            QComboBox {
                background-color: rgba(24, 27, 38, 210);
                border: 1px solid rgba(255, 255, 255, 32);
                border-radius: 8px;
                padding: 7px 12px;
                color: #f4f4f5;
                font-weight: 600;
            }
            QComboBox:hover {
                border-color: #8b5cf6;
                background-color: rgba(30, 34, 48, 230);
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background-color: #181b26;
                border: 1px solid #3f3f46;
                selection-background-color: #7c3aed;
                color: #ffffff;
                outline: 0;
            }
            #GhostBtn {
                background-color: rgba(24, 27, 38, 180);
                border: 1px solid rgba(255, 255, 255, 28);
                border-radius: 8px;
                padding: 7px 14px;
                font-weight: 600;
                color: #e4e4e7;
            }
            #GhostBtn:hover {
                background-color: rgba(139, 92, 246, 45);
                border-color: #8b5cf6;
                color: #ffffff;
            }
            #GhostBtn:checked {
                background-color: rgba(217, 119, 6, 190);
                border-color: #f59e0b;
                color: #ffffff;
            }
            #ActionBtn {
                background-color: rgba(32, 36, 52, 210);
                border: 1px solid rgba(139, 92, 246, 70);
                border-radius: 8px;
                padding: 7px 16px;
                font-weight: 600;
                color: #f4f4f5;
            }
            #ActionBtn:hover {
                background-color: #7c3aed;
                border-color: #a78bfa;
                color: #ffffff;
            }
            #ActionBtn:pressed {
                background-color: #6d28d9;
            }
            #ModeToggleBtn {
                background-color: rgba(26, 29, 42, 200);
                border: 1px solid rgba(139, 92, 246, 80);
                border-radius: 9px;
                padding: 9px 12px;
                font-weight: 700;
                color: #c4b5fd;
            }
            #ModeToggleBtn:hover {
                background-color: rgba(124, 58, 237, 45);
                border-color: #a78bfa;
            }
            #ModeToggleBtn:checked {
                background-color: rgba(220, 38, 38, 70);
                border-color: #ef4444;
                color: #fca5a5;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: rgba(15, 17, 24, 220);
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6d28d9, stop:1 #38bdf8);
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 2px solid #8b5cf6;
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #f5f3ff;
                border-color: #38bdf8;
            }
            QSlider::groove:vertical {
                width: 6px;
                background: rgba(15, 17, 24, 220);
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 3px;
            }
            QSlider::add-page:vertical {
                background: qlineargradient(x1:0, y1:1, x2:0, y2:0,
                    stop:0 #6d28d9, stop:1 #38bdf8);
                border-radius: 3px;
            }
            QSlider::handle:vertical {
                background: #ffffff;
                border: 2px solid #8b5cf6;
                width: 16px;
                height: 16px;
                margin: 0 -6px;
                border-radius: 9px;
            }
            QSlider::handle:vertical:hover {
                background: #f5f3ff;
                border-color: #38bdf8;
            }
            QProgressBar {
                background-color: rgba(15, 17, 24, 220);
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 4px;
            }
            QProgressBar::chunk {
                border-radius: 3px;
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10b981, stop:0.75 #f59e0b, stop:1 #ef4444);
            }
            #PowerBtnOff {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6d28d9, stop:1 #0284c7);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 12px;
                font-size: 14px;
                font-weight: 800;
                letter-spacing: 1.5px;
                color: #ffffff;
            }
            #PowerBtnOff:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7c3aed, stop:1 #0ea5e9);
            }
            #PowerBtnOn {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #dc2626, stop:1 #b91c1c);
                border: 1px solid #f87171;
                border-radius: 12px;
                font-size: 14px;
                font-weight: 800;
                letter-spacing: 1.5px;
                color: #ffffff;
            }
            #PowerBtnOn:hover {
                background-color: #ef4444;
            }
        """)

    def _init_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self)
        if os.path.exists(self.icon_path):
            self.tray.setIcon(QIcon(self.icon_path))
        menu = QMenu()
        self.show_act = QAction(self.tr_text("tray_open"), self)
        self.show_act.triggered.connect(self.showNormal)
        self.quit_act = QAction(self.tr_text("tray_exit"), self)
        self.quit_act.triggered.connect(self._shutdown)
        menu.addAction(self.show_act)
        menu.addSeparator()
        menu.addAction(self.quit_act)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_click)
        self.tray.show()

    def _on_tray_click(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def refresh_devices(self):
        current_target = self.sessions_map.get(self.source_combo.currentText())
        self.sessions_map.clear()
        self.source_combo.clear()

        sys_label = self.tr_text("system_master")
        self.sessions_map[sys_label] = ("system", 0)
        self.source_combo.addItem(sys_label)

        restore_idx = 0
        for label, pid in AudioRouter.list_sessions():
            self.sessions_map[label] = ("process", pid)
            self.source_combo.addItem(label)
            if current_target and current_target == ("process", pid):
                restore_idx = self.source_combo.count() - 1

        self.source_combo.setCurrentIndex(restore_idx)

    def _toggle_clip_mode(self):
        if self.clip_btn.isChecked():
            self.clip_btn.setText(self.tr_text("sat_hard"))
        else:
            self.clip_btn.setText(self.tr_text("sat_soft"))
        self._on_param_change()

    def _zero_eq(self):
        for sl in self.eq_sliders:
            sl.setValue(0)

    def _on_preset_index_changed(self, idx):
        key = self.preset_combo.itemData(idx)
        if key:
            self._apply_preset(key)

    def _apply_preset(self, name):
        cfg = self.presets.get(name)
        if not cfg:
            return
        self.vol_slider.setValue(cfg["vol"])
        for sl, val in zip(self.eq_sliders, cfg["eq"]):
            sl.setValue(val)
        self.width_slider.setValue(cfg["width"])
        self.thresh_slider.setValue(cfg["thresh"])
        self.clip_btn.setChecked(cfg["clip"])
        self._toggle_clip_mode()

    def _create_preset(self):
        name, ok = QInputDialog.getText(
            self,
            self.tr_text("save_preset_title"),
            self.tr_text("save_preset_prompt"),
        )
        if ok and name.strip():
            clean = name.strip()
            self.presets[clean] = {
                "vol": self.vol_slider.value(),
                "eq": [s.value() for s in self.eq_sliders],
                "width": self.width_slider.value(),
                "thresh": self.thresh_slider.value(),
                "clip": self.clip_btn.isChecked(),
            }
            self._save_presets()
            if self.preset_combo.findData(clean) < 0:
                self.preset_combo.addItem(clean, userData=clean)
            idx = self.preset_combo.findData(clean)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)

    def _on_param_change(self):
        vol_pct = self.vol_slider.value()
        width_pct = self.width_slider.value()
        thresh_pct = self.thresh_slider.value()

        self.vol_val_lbl.setText(f"{vol_pct}%")
        self.width_val_lbl.setText(f"{width_pct}%")
        self.thresh_val_lbl.setText(f"{thresh_pct}%")

        for sl, lbl in zip(self.eq_sliders, self.eq_readouts):
            v = sl.value()
            lbl.setText(f"{v:+d} dB" if v != 0 else "0 dB")

        if self.engine_proc:
            self._sync_shm(active=1)

    def _sync_shm(self, active=1):
        vol = self.vol_slider.value() / 100.0 if hasattr(self, "vol_slider") else 1.0
        eq_vals = (
            [s.value() for s in self.eq_sliders]
            if hasattr(self, "eq_sliders")
            else [0.0] * 6
        )
        width = (
            self.width_slider.value() / 100.0
            if hasattr(self, "width_slider")
            else 1.0
        )
        thresh = (
            self.thresh_slider.value() / 100.0
            if hasattr(self, "thresh_slider")
            else 1.0
        )
        hard = 1 if (hasattr(self, "clip_btn") and self.clip_btn.isChecked()) else 0
        bypass = (
            1 if (hasattr(self, "bypass_btn") and self.bypass_btn.isChecked()) else 0
        )

        self.shm.seek(0)
        self.shm.write(
            struct.pack(
                SHM_FORMAT,
                vol,
                float(eq_vals[0]),
                float(eq_vals[1]),
                float(eq_vals[2]),
                float(eq_vals[3]),
                float(eq_vals[4]),
                float(eq_vals[5]),
                width,
                thresh,
                50.0,
                hard,
                bypass,
                active,
                0.0,
                0.0,
            )
        )

    def toggle_engine(self):
        if self.engine_proc:
            self._stop_engine()
        else:
            self._start_engine()

    def _start_engine(self):
        engine_exe = resource_path("booster.exe")
        if not os.path.exists(engine_exe):
            return

        selected = self.source_combo.currentText()
        target = self.sessions_map.get(selected)
        if not target:
            return

        kind, pid = target
        self.active_target = target
        self._sync_shm(active=1)

        if kind == "system":
            AudioRouter.set_system_volume(0.02, {os.getpid()})
            cmd = [engine_exe, "0", "1"]
        else:
            AudioRouter.set_pid_volume(pid, 0.02)
            cmd = [engine_exe, str(pid), "0"]

        self.engine_proc = subprocess.Popen(cmd, creationflags=0x08000000)
        self.power_btn.setText(self.tr_text("stop_engine"))
        self.power_btn.setObjectName("PowerBtnOn")
        self.power_btn.style().polish(self.power_btn)

        self.status_badge.setText(self.tr_text("active"))
        self.status_badge.setObjectName("StatusBadgeOn")
        self.status_badge.style().polish(self.status_badge)

    def _stop_engine(self):
        self._sync_shm(active=0)
        if self.engine_proc:
            self.engine_proc.terminate()
            self.engine_proc = None

        if self.active_target:
            kind, pid = self.active_target
            if kind == "system":
                AudioRouter.set_system_volume(1.0, {os.getpid()})
            else:
                AudioRouter.set_pid_volume(pid, 1.0)
            self.active_target = None

        self.meter_l.setValue(0)
        self.meter_r.setValue(0)
        self.power_btn.setText(self.tr_text("start_engine"))
        self.power_btn.setObjectName("PowerBtnOff")
        self.power_btn.style().polish(self.power_btn)

        self.status_badge.setText(self.tr_text("standby"))
        self.status_badge.setObjectName("StatusBadgeOff")
        self.status_badge.style().polish(self.status_badge)

    def _update_meters(self):
        if self.engine_proc:
            self.shm.seek(SHM_SIZE - 8)
            pl, pr = struct.unpack("ff", self.shm.read(8))
            self.meter_l.setValue(min(100, int(pl * 100)))
            self.meter_r.setValue(min(100, int(pr * 100)))

    def closeEvent(self, event):
        self._shutdown()
        event.accept()

    def _shutdown(self):
        self._stop_engine()
        self.shm.close()
        QApplication.quit()


if __name__ == "__main__":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "DevTilking.TilkingSound"
    )
    app = QApplication(sys.argv)

    ico = (
        resource_path("ico.ico")
        if os.path.exists(resource_path("ico.ico"))
        else os.path.abspath("ico.ico")
    )

    settings = load_settings()
    if settings.get("skip_lang_prompt") and settings.get("lang") in TRANSLATIONS:
        chosen_lang = settings["lang"]
    else:
        dlg = LanguageDialog(ico)
        if dlg.exec() != QDialog.Accepted:
            sys.exit(0)
        chosen_lang = dlg.selected_lang

    window = TilkingSoundWindow(lang=chosen_lang)
    window.show()
    sys.exit(app.exec())
