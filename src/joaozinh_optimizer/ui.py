from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, APP_VERSION
from .config import is_windows
from .logger import open_log_path
from .system_info import cleanup_estimates, cleanup_locations, drives, format_bytes, overview, startup_items, top_processes
from .windows_actions import (
    apply_gaming_mode,
    apply_fivem_mouse_sensitivity,
    check_connectivity,
    clean_categories,
    create_restore_point,
    diagnostic_report,
    disable_user_startup_item,
    dns_test,
    flush_dns,
    fivem_sensitivity_profile,
    get_windows_mouse_speed,
    is_admin,
    optimize_drive,
    ping_host,
    quick_optimize,
    renew_ip,
    restart_as_admin,
    restore_settings,
    restore_fivem_mouse_sensitivity,
    restore_user_startup_item,
    run_dism,
    run_sfc,
    stop_selected_process,
    startup_backup_names,
)
from .workers import ActionWorker, TelemetryWorker


THEME = """
QMainWindow, QWidget { background: #0a0710; color: #f7f2ff; font-family: Segoe UI, Arial; font-size: 13px; }
QFrame#sidebar { background: #100a1d; border-right: 1px solid #2b1745; }
QFrame#topbar { background: #0f0a18; border-bottom: 1px solid #2a1742; }
QFrame.card, QGroupBox { background: #130d20; border: 1px solid #2d1a48; border-radius: 12px; }
QGroupBox { margin-top: 16px; padding: 15px; font-weight: 700; color: #d9b8ff; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; }
QLabel#brandPrimary { color: #f5edff; font-size: 22px; font-weight: 900; letter-spacing: 1px; }
QLabel#brandSecondary { color: #b55cff; font-size: 10px; font-weight: 800; letter-spacing: 3px; }
QLabel#statusOnline { color: #81ffb0; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
QLabel.metricValue { color: #d68cff; font-size: 30px; font-weight: 800; }
QLabel.metricLabel { color: #b4a9c4; font-size: 11px; font-weight: 700; }
QLabel.muted { color: #a39ab0; }
QListWidget { background: transparent; border: 0; outline: 0; padding: 6px; }
QListWidget::item { color: #c7bad7; padding: 12px 14px; border-radius: 8px; margin: 2px 0; font-weight: 600; }
QListWidget::item:hover { background: #211230; color: #fff; }
QListWidget::item:selected { background: #682ab0; color: #fff; }
QPushButton { background: #2c1745; color: #f7f2ff; border: 1px solid #5c2a8f; border-radius: 8px; min-height: 36px; padding: 0 13px; font-weight: 700; }
QPushButton:hover { background: #4d2180; border-color: #c175ff; }
QPushButton:pressed { background: #1d102e; }
QPushButton#primary { background: #a647f5; color: #fff; border-color: #d185ff; }
QPushButton#primary:hover { background: #be67ff; }
QPushButton#danger { background: #54213c; border-color: #b24d7e; }
QLineEdit, QPlainTextEdit, QTableWidget { background: #0d0915; color: #efe7f9; border: 1px solid #3b235c; border-radius: 7px; padding: 8px; selection-background-color: #8641cf; }
QLineEdit:focus, QPlainTextEdit:focus, QTableWidget:focus { border: 2px solid #bd70ff; }
QHeaderView::section { background: #1b112a; color: #bfafd1; border: 0; border-bottom: 1px solid #3b235c; padding: 9px; font-size: 11px; font-weight: 800; }
QTableWidget { gridline-color: #241634; }
QTableWidget::item { padding: 6px; }
QProgressBar { border: 1px solid #49246f; border-radius: 6px; text-align: center; background: #100a1a; min-height: 18px; color: #f7f2ff; }
QProgressBar::chunk { background: #a647f5; border-radius: 5px; }
QCheckBox { spacing: 8px; color: #d6cade; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #7042a2; border-radius: 3px; background: #0d0915; }
QCheckBox::indicator:checked { background: #ae5cf7; border-color: #d891ff; }
QScrollArea { border: 0; background: transparent; }
QScrollBar:vertical { background: #0d0915; width: 11px; margin: 2px; }
QScrollBar::handle:vertical { background: #4a2870; border-radius: 5px; min-height: 24px; }
QDialog { background: #110b1b; }
"""


class ActionDialog(QDialog):
    def __init__(self, title: str, task: Callable) -> None:
        super().__init__()
        self.setWindowTitle(title)
        self.setMinimumSize(690, 430)
        self.setModal(True)
        layout = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 21px; font-weight: 800; color: #e8c6ff;")
        layout.addWidget(heading)
        self.current = QLabel("Preparando operação…")
        self.current.setObjectName("statusOnline")
        layout.addWidget(self.current)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.StandardButton.Close).setEnabled(False)
        self.result_text = ""
        layout.addWidget(self.buttons)
        self.worker = ActionWorker(task)
        self.worker.progress_changed.connect(self._set_progress)
        self.worker.output.connect(self.output.appendPlainText)
        self.worker.completed.connect(self._complete)
        self.worker.failed.connect(self._fail)
        QTimer.singleShot(120, self.worker.start)

    def _set_progress(self, value: int, text: str) -> None:
        self.progress.setValue(value)
        self.current.setText(text)

    def _complete(self, result: str) -> None:
        self.result_text = result
        self.progress.setValue(100)
        self.current.setText("OPERAÇÃO CONCLUÍDA")
        self.output.appendPlainText("\n✓ " + result)
        self.buttons.button(QDialogButtonBox.StandardButton.Close).setEnabled(True)

    def _fail(self, error: str) -> None:
        self.current.setText("OPERAÇÃO INTERROMPIDA")
        self.output.appendPlainText("\n✕ " + error)
        self.buttons.button(QDialogButtonBox.StandardButton.Close).setEnabled(True)


class OptimizerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self.setMinimumSize(1080, 680)
        self.cleanup_boxes: dict[str, QCheckBox] = {}
        self.drive_records: list[dict] = []
        self.startup_records: list[dict] = []
        self._telemetry_busy = False
        self._telemetry_paused = False
        self._resizing_window = False
        self._pending_snapshot: dict | None = None
        self._last_static_refresh = 0.0
        self._static_values: dict[str, str] = {"gpu": "Carregando…", "windows": "Carregando…"}
        self._resize_idle_timer = QTimer(self)
        self._resize_idle_timer.setSingleShot(True)
        self._resize_idle_timer.timeout.connect(self._finish_resize)
        self._build_window()
        self._request_dashboard_refresh(force_static=True)
        self._refresh_processes()
        self._refresh_drives()
        self._refresh_startup()
        self._refresh_fivem_sensitivity()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._request_dashboard_refresh)
        self.timer.start(2000)

    def _build_window(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.stack = QStackedWidget()
        root_layout.addWidget(self._build_sidebar())
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self._build_topbar())
        for page in (
            self._dashboard_page(), self._quick_page(), self._gaming_page(), self._cleanup_page(),
            self._network_page(), self._drives_page(), self._repair_page(), self._startup_page(),
            self._diagnostic_page(), self._settings_page(),
        ):
            self.stack.addWidget(page)
        content_layout.addWidget(self.stack, 1)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(250)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 22, 20, 18)
        brand = QVBoxLayout()
        primary = QLabel("JOAOZINH")
        primary.setObjectName("brandPrimary")
        secondary = QLabel("OPTIMIZER")
        secondary.setObjectName("brandSecondary")
        brand.addWidget(primary)
        brand.addWidget(secondary)
        layout.addLayout(brand)
        self.nav = QListWidget()
        labels = [
            "⚡  Otimização Rápida", "🎮  Gaming / FiveM", "🧹  Limpeza", "🌐  Rede",
            "💾  SSD / HD", "🛠  Reparar Windows", "🚀  Inicialização", "📊  Diagnóstico", "⚙  Configurações",
        ]
        self.nav.addItem("▣  Dashboard")
        for label in labels:
            self.nav.addItem(label)
        self.nav.currentRowChanged.connect(self._change_page)
        self.nav.setCurrentRow(0)
        layout.addWidget(self.nav, 1)
        badge = QLabel("●  SYSTEM STATUS: ONLINE")
        badge.setObjectName("statusOnline")
        layout.addWidget(badge)
        admin = QLabel("Administrador: ativo" if is_admin() else "Administrador: necessário em reparos")
        admin.setObjectName("muted")
        admin.setWordWrap(True)
        layout.addWidget(admin)
        return sidebar

    def _build_topbar(self) -> QWidget:
        topbar = QFrame()
        topbar.setObjectName("topbar")
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(26, 14, 26, 14)
        self.page_title = QLabel("DASHBOARD")
        self.page_title.setStyleSheet("font-size: 15px; font-weight: 800; letter-spacing: 2px; color: #dec6f5;")
        layout.addWidget(self.page_title)
        layout.addStretch(1)
        self.refresh_status = QLabel("ATUALIZAÇÃO: 2s")
        self.refresh_status.setObjectName("muted")
        layout.addWidget(self.refresh_status)
        self.refresh_rate = QComboBox()
        self.refresh_rate.addItems(["1 s", "2 s", "5 s", "10 s"])
        self.refresh_rate.setCurrentText("2 s")
        self.refresh_rate.currentTextChanged.connect(self._set_refresh_rate)
        layout.addWidget(self.refresh_rate)
        self.pause_button = QPushButton("PAUSAR PAINEL")
        self.pause_button.clicked.connect(self._toggle_telemetry)
        layout.addWidget(self.pause_button)
        refresh_button = QPushButton("ATUALIZAR AGORA")
        refresh_button.clicked.connect(lambda: self._request_dashboard_refresh(force_static=True))
        layout.addWidget(refresh_button)
        log_button = QPushButton("ABRIR LOG")
        log_button.clicked.connect(self._open_log)
        layout.addWidget(log_button)
        return topbar

    def _scroll_page(self, widget: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        shell = QWidget()
        layout = QVBoxLayout(shell)
        layout.setContentsMargins(30, 26, 30, 30)
        layout.addWidget(widget)
        layout.addStretch(1)
        area.setWidget(shell)
        return area

    def _heading(self, eyebrow: str, title: str, body: str) -> QWidget:
        frame = QWidget()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 18)
        tag = QLabel(eyebrow)
        tag.setObjectName("statusOnline")
        headline = QLabel(title)
        headline.setStyleSheet("font-size: 28px; font-weight: 900; color: #f4eaff;")
        description = QLabel(body)
        description.setObjectName("muted")
        description.setWordWrap(True)
        layout.addWidget(tag)
        layout.addWidget(headline)
        layout.addWidget(description)
        return frame

    def _card(self, title: str, value: str = "—", accent: str = "#d68cff") -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        label = QLabel(title.upper())
        label.setProperty("class", "metricLabel")
        value_label = QLabel(value)
        value_label.setProperty("class", "metricValue")
        value_label.setStyleSheet(f"color: {accent}; font-size: 28px; font-weight: 800;")
        layout.addWidget(label)
        layout.addWidget(value_label)
        return card, value_label

    def _dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("SISTEMA LOCAL · LEITURA EM TEMPO REAL", "Seu PC, sem promessas milagrosas.", "Acompanhe o consumo e use somente ações explicadas, registradas e reversíveis quando possível."))
        grid = QGridLayout()
        self.dashboard_fields: dict[str, QLabel] = {}
        metrics = [("CPU", "cpu"), ("RAM", "ram"), ("DISCO", "disk"), ("GPU", "gpu"), ("TEMPERATURAS", "temps"), ("UPTIME", "uptime")]
        for index, (label, key) in enumerate(metrics):
            card, field = self._card(label)
            self.dashboard_fields[key] = field
            grid.addWidget(card, index // 3, index % 3)
        layout.addLayout(grid)
        diagnostics = QGroupBox("Resumo do sistema")
        diag_layout = QGridLayout(diagnostics)
        self.windows_field = QLabel("—")
        self.ram_detail = QLabel("—")
        self.disk_detail = QLabel("—")
        self.health_detail = QLabel("—")
        for row, (label, field) in enumerate((("Windows", self.windows_field), ("Memória disponível", self.ram_detail), ("Espaço livre", self.disk_detail), ("Carga atual", self.health_detail))):
            diag_layout.addWidget(QLabel(label), row, 0)
            diag_layout.addWidget(field, row, 1)
        layout.addWidget(diagnostics)
        return self._scroll_page(page)

    def _quick_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 01 · MANUTENÇÃO SEGURA", "Otimização Rápida", "Executa uma rotina visível: temporários seguros, caches de shader, logs locais, DNS e DISM CheckHealth. Não altera registro nem remove arquivos pessoais."))
        plan = QGroupBox("Plano de execução")
        plan_layout = QVBoxLayout(plan)
        for text in ("✓ Limpa temporários e caches específicos", "✓ Limpa DNS", "✓ Executa DISM CheckHealth", "✓ Registra cada ação no log local"):
            plan_layout.addWidget(QLabel(text))
        layout.addWidget(plan)
        run = QPushButton("⚡ EXECUTAR OTIMIZAÇÃO RÁPIDA")
        run.setObjectName("primary")
        run.clicked.connect(lambda: self._confirm_and_run("Otimização Rápida", "Serão limpos apenas temporários, caches de shader e logs locais. O app também limpará o DNS e executará DISM CheckHealth. Esta operação requer administrador para verificar o Windows.", quick_optimize, admin=True))
        layout.addWidget(run)
        return self._scroll_page(page)

    def _gaming_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 02 · ESTABILIDADE", "Gaming / FiveM", "Aplica o plano Alto desempenho e limpa DNS. O plano anterior é registrado para restauração; não desativa serviços essenciais."))
        actions = QHBoxLayout()
        apply_button = QPushButton("🎮 APLICAR GAMING MODE")
        apply_button.setObjectName("primary")
        apply_button.clicked.connect(lambda: self._confirm_and_run("Aplicar Gaming Mode", "O plano de energia será alterado para Alto desempenho e o plano atual será salvo para restauração. O cache DNS também será limpo.", apply_gaming_mode))
        restore_button = QPushButton("↩ RESTAURAR CONFIGURAÇÕES")
        restore_button.clicked.connect(lambda: self._confirm_and_run("Restaurar Configurações", "O aplicativo tentará restaurar somente o plano de energia registrado por ele.", restore_settings))
        actions.addWidget(apply_button)
        actions.addWidget(restore_button)
        layout.addLayout(actions)
        sensitivity_group = QGroupBox("Perfil de sensibilidade FiveM")
        sensitivity_layout = QVBoxLayout(sensitivity_group)
        explanation = QLabel("Este perfil altera a sensibilidade do mouse do Windows durante sua sessão de FiveM. Ele não modifica arquivos do jogo, não cria macro e não automatiza mira. Use Restaurar ao terminar de jogar.")
        explanation.setObjectName("muted")
        explanation.setWordWrap(True)
        sensitivity_layout.addWidget(explanation)
        value_row = QHBoxLayout()
        self.fivem_speed_label = QLabel("SENSIBILIDADE: —/20")
        self.fivem_speed_label.setStyleSheet("font-size: 18px; font-weight: 800; color: #d68cff;")
        self.fivem_profile_label = QLabel("Perfil: não aplicado")
        self.fivem_profile_label.setObjectName("statusOnline")
        value_row.addWidget(self.fivem_speed_label)
        value_row.addStretch(1)
        value_row.addWidget(self.fivem_profile_label)
        sensitivity_layout.addLayout(value_row)
        self.fivem_speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.fivem_speed_slider.setMinimum(1)
        self.fivem_speed_slider.setMaximum(20)
        self.fivem_speed_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.fivem_speed_slider.setTickInterval(1)
        self.fivem_speed_slider.setValue(10)
        self.fivem_speed_slider.valueChanged.connect(self._update_fivem_speed_label)
        sensitivity_layout.addWidget(self.fivem_speed_slider)
        presets = QHBoxLayout()
        for label, speed in (("PRECISO · 6", 6), ("PADRÃO · 10", 10), ("RÁPIDO · 14", 14)):
            preset = QPushButton(label)
            preset.clicked.connect(lambda _, value=speed: self.fivem_speed_slider.setValue(value))
            presets.addWidget(preset)
        sensitivity_layout.addLayout(presets)
        sensitivity_actions = QHBoxLayout()
        apply_sensitivity = QPushButton("APLICAR PERFIL FIVE M")
        apply_sensitivity.setObjectName("primary")
        apply_sensitivity.clicked.connect(self._apply_fivem_sensitivity)
        restore_sensitivity = QPushButton("RESTAURAR SENSIBILIDADE")
        restore_sensitivity.clicked.connect(self._restore_fivem_sensitivity)
        sensitivity_actions.addWidget(apply_sensitivity)
        sensitivity_actions.addWidget(restore_sensitivity)
        sensitivity_layout.addLayout(sensitivity_actions)
        layout.addWidget(sensitivity_group)
        process_box = QGroupBox("Processos com maior consumo — selecione somente se tiver certeza")
        box_layout = QVBoxLayout(process_box)
        self.process_table = self._table(["Processo", "PID", "CPU %", "RAM %", "Usuário"])
        box_layout.addWidget(self.process_table)
        process_actions = QHBoxLayout()
        refresh = QPushButton("Atualizar processos")
        refresh.clicked.connect(self._refresh_processes)
        kill = QPushButton("Encerrar processo selecionado")
        kill.setObjectName("danger")
        kill.clicked.connect(self._stop_selected_process)
        process_actions.addWidget(refresh)
        process_actions.addWidget(kill)
        box_layout.addLayout(process_actions)
        layout.addWidget(process_box)
        return self._scroll_page(page)

    def _cleanup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 03 · ESPAÇO SEGURO", "Limpeza", "Escolha categorias seguras. Documentos, Downloads, fotos, vídeos e a Área de Trabalho nunca são selecionados por este aplicativo."))
        group = QGroupBox("Categorias de limpeza")
        group_layout = QVBoxLayout(group)
        self.cleanup_estimate = QLabel("Clique em Calcular espaço para verificar a estimativa.")
        self.cleanup_estimate.setObjectName("statusOnline")
        group_layout.addWidget(self.cleanup_estimate)
        for label in cleanup_locations():
            box = QCheckBox(label)
            box.setChecked(True)
            self.cleanup_boxes[label] = box
            group_layout.addWidget(box)
        layout.addWidget(group)
        buttons = QHBoxLayout()
        calculate = QPushButton("CALCULAR ESPAÇO")
        calculate.clicked.connect(self._calculate_cleanup)
        clean = QPushButton("🧹 LIMPAR CATEGORIAS SELECIONADAS")
        clean.setObjectName("primary")
        clean.clicked.connect(self._clean_selected)
        buttons.addWidget(calculate)
        buttons.addWidget(clean)
        layout.addLayout(buttons)
        return self._scroll_page(page)

    def _network_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 04 · CONECTIVIDADE", "Rede", "Ferramentas de diagnóstico e renovação de rede. Nenhuma delas promete reduzir ping ou alterar seu provedor."))
        host_group = QGroupBox("Teste de ping")
        host_layout = QHBoxLayout(host_group)
        self.host_input = QLineEdit("1.1.1.1")
        self.host_input.setPlaceholderText("Servidor ou IP")
        test_ping = QPushButton("TESTAR PING")
        test_ping.setObjectName("primary")
        test_ping.clicked.connect(lambda: self._confirm_and_run("Teste de Ping", f"Serão enviados quatro pings ao host informado: {self.host_input.text().strip()}.", lambda p, o: ping_host(self.host_input.text(), p, o)))
        host_layout.addWidget(self.host_input, 1)
        host_layout.addWidget(test_ping)
        layout.addWidget(host_group)
        grid = QGridLayout()
        for index, (text, callback, message, admin) in enumerate((
            ("FLUSH DNS", flush_dns, "O cache DNS local será limpo.", False),
            ("RENOVAR IP", renew_ip, "O endereço IP atual será liberado e renovado. Sua conexão pode ficar indisponível por alguns segundos.", True),
            ("TESTAR DNS", lambda p, o: dns_test(), "Será consultado o DNS de www.microsoft.com.", False),
            ("VERIFICAR CONEXÃO", lambda p, o: check_connectivity(), "Será feita uma conexão curta de diagnóstico à porta DNS pública.", False),
        )):
            button = QPushButton(text)
            button.clicked.connect(lambda _, cb=callback, msg=message, elevated=admin, title=text: self._confirm_and_run(title, msg, cb, elevated))
            grid.addWidget(button, index // 2, index % 2)
        layout.addLayout(grid)
        return self._scroll_page(page)

    def _drives_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 05 · ARMAZENAMENTO", "SSD / HD", "O aplicativo detecta unidades e oferece comandos nativos. Confirme o tipo de unidade antes de escolher TRIM ou desfragmentação."))
        self.drive_table = self._table(["Unidade", "Sistema", "Capacidade", "Livre", "Uso", "Tipo"])
        layout.addWidget(self.drive_table)
        buttons = QHBoxLayout()
        refresh = QPushButton("ATUALIZAR UNIDADES")
        refresh.clicked.connect(self._refresh_drives)
        trim = QPushButton("OTIMIZAR SSD (TRIM)")
        trim.setObjectName("primary")
        trim.clicked.connect(lambda: self._optimize_selected_drive("trim"))
        defrag = QPushButton("OTIMIZAR HD (DESFRAG)")
        defrag.clicked.connect(lambda: self._optimize_selected_drive("defrag"))
        buttons.addWidget(refresh)
        buttons.addWidget(trim)
        buttons.addWidget(defrag)
        layout.addLayout(buttons)
        warning = QLabel("IMPORTANTE: use TRIM para SSD. O aplicativo não identifica o tipo físico com certeza em todos os computadores, portanto confirme a unidade antes de executar.")
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #ffb2d1;")
        layout.addWidget(warning)
        return self._scroll_page(page)

    def _repair_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 06 · INTEGRIDADE", "Reparar Windows", "Ferramentas oficiais do Windows para analisar e reparar componentes. Todas exigem administrador e podem demorar."))
        group = QGroupBox("Ferramentas oficiais")
        grid = QGridLayout(group)
        actions = [
            ("DISM CHECKHEALTH", "Verifica rapidamente se uma corrupção foi marcada.", lambda p, o: run_dism("check", p, o)),
            ("DISM SCANHEALTH", "Faz uma análise mais profunda da imagem do Windows.", lambda p, o: run_dism("scan", p, o)),
            ("DISM RESTOREHEALTH", "Tenta reparar a imagem do Windows usando fontes disponíveis.", lambda p, o: run_dism("restore", p, o)),
            ("SFC /SCANNOW", "Verifica e tenta restaurar arquivos de sistema protegidos.", run_sfc),
        ]
        for index, (label, detail, action) in enumerate(actions):
            button = QPushButton(label)
            button.clicked.connect(lambda _, a=action, d=detail, name=label: self._confirm_and_run(name, d, a, admin=True))
            grid.addWidget(button, index // 2, index % 2)
        layout.addWidget(group)
        return self._scroll_page(page)

    def _startup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 07 · INICIALIZAÇÃO", "Programas ao iniciar", "Itens de todo o computador são apenas informativos. O aplicativo permite alterar somente itens do seu usuário e grava uma cópia para restauração."))
        self.startup_table = self._table(["Nome", "Escopo", "Comando"])
        layout.addWidget(self.startup_table)
        buttons = QHBoxLayout()
        refresh = QPushButton("ATUALIZAR")
        refresh.clicked.connect(self._refresh_startup)
        disable = QPushButton("DESABILITAR ITEM DO USUÁRIO")
        disable.setObjectName("danger")
        disable.clicked.connect(self._disable_startup)
        restore = QPushButton("RESTAURAR ITEM")
        restore.clicked.connect(self._restore_startup)
        buttons.addWidget(refresh)
        buttons.addWidget(disable)
        buttons.addWidget(restore)
        layout.addLayout(buttons)
        return self._scroll_page(page)

    def _diagnostic_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("ROTEIRO 08 · LEITURA DO SISTEMA", "Diagnóstico", "Gera um relatório local com CPU, memória, armazenamento, GPU disponível, Windows e processos com maior consumo."))
        self.diagnostic_text = QPlainTextEdit()
        self.diagnostic_text.setReadOnly(True)
        self.diagnostic_text.setMinimumHeight(330)
        layout.addWidget(self.diagnostic_text)
        report = QPushButton("📊 EXECUTAR DIAGNÓSTICO E GERAR RELATÓRIO")
        report.setObjectName("primary")
        report.clicked.connect(self._run_diagnostic)
        layout.addWidget(report)
        return self._scroll_page(page)

    def _settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self._heading("CONTROLE E RESTAURAÇÃO", "Configurações", "Antes de mudanças profundas, crie um ponto de restauração. Os registros e cópias de reversão permanecem somente no seu computador."))
        group = QGroupBox("Segurança")
        group_layout = QVBoxLayout(group)
        restore_point = QPushButton("CRIAR PONTO DE RESTAURAÇÃO")
        restore_point.setObjectName("primary")
        restore_point.clicked.connect(lambda: self._confirm_and_run("Criar Ponto de Restauração", "O Windows criará um ponto de restauração chamado 'Joaozinh Optimizer - Antes de manutenção'. Requer administrador e proteção do sistema habilitada.", create_restore_point, admin=True))
        open_log = QPushButton("ABRIR LOG")
        open_log.clicked.connect(self._open_log)
        group_layout.addWidget(restore_point)
        group_layout.addWidget(open_log)
        layout.addWidget(group)
        return self._scroll_page(page)

    def _table(self, headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setAlternatingRowColors(False)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)
        return table

    def _change_page(self, row: int) -> None:
        self.stack.setCurrentIndex(row)
        item = self.nav.item(row)
        if hasattr(self, "page_title"):
            self.page_title.setText(item.text().replace("⚡", "").replace("🎮", "").replace("🧹", "").replace("🌐", "").replace("💾", "").replace("🛠", "").replace("🚀", "").replace("📊", "").replace("⚙", "").strip().upper())
        if row == 0:
            self._request_dashboard_refresh()
        elif row == 2:
            self._refresh_fivem_sensitivity()

    def _set_refresh_rate(self, text: str) -> None:
        seconds = int(text.split()[0])
        self.timer.setInterval(seconds * 1000)
        self.refresh_status.setText(f"ATUALIZAÇÃO: {seconds}s")

    def _toggle_telemetry(self) -> None:
        self._telemetry_paused = not self._telemetry_paused
        self.pause_button.setText("RETOMAR PAINEL" if self._telemetry_paused else "PAUSAR PAINEL")
        self.refresh_status.setText("ATUALIZAÇÃO PAUSADA" if self._telemetry_paused else f"ATUALIZAÇÃO: {self.refresh_rate.currentText()}")
        if not self._telemetry_paused:
            self._request_dashboard_refresh()

    def resizeEvent(self, event) -> None:
        self._resizing_window = True
        self._resize_idle_timer.start(260)
        super().resizeEvent(event)

    def _finish_resize(self) -> None:
        self._resizing_window = False
        if self._pending_snapshot is not None:
            snapshot = self._pending_snapshot
            self._pending_snapshot = None
            self._apply_dashboard_snapshot(snapshot)
        else:
            self._request_dashboard_refresh()

    def _request_dashboard_refresh(self, force_static: bool = False) -> None:
        if self._telemetry_paused or self._telemetry_busy or self._resizing_window:
            return
        if hasattr(self, "stack") and self.stack.currentIndex() != 0 and not force_static:
            return
        include_static = force_static or (time.monotonic() - self._last_static_refresh > 60)
        self._telemetry_busy = True
        self._telemetry_worker = TelemetryWorker(include_static=include_static)
        self._telemetry_worker.snapshot_ready.connect(self._apply_dashboard_snapshot)
        self._telemetry_worker.failed.connect(lambda error: self.refresh_status.setText(f"LEITURA INDISPONÍVEL: {error[:36]}"))
        self._telemetry_worker.finished.connect(lambda: setattr(self, "_telemetry_busy", False))
        self._telemetry_worker.start()

    def _apply_dashboard_snapshot(self, info: dict) -> None:
        if self._resizing_window:
            self._pending_snapshot = info
            return
        if "gpu" in info:
            self._static_values["gpu"] = str(info["gpu"])
            self._static_values["windows"] = str(info["windows"])
            self._last_static_refresh = time.monotonic()
        self.dashboard_fields["cpu"].setText(f"{float(info['cpu_percent']):.0f}%")
        self.dashboard_fields["ram"].setText(f"{float(info['ram_percent']):.0f}%")
        self.dashboard_fields["disk"].setText(f"{float(info['disk_percent']):.0f}%")
        self.dashboard_fields["gpu"].setText(self._static_values["gpu"][:22])
        self.dashboard_fields["temps"].setText(f"CPU {info['cpu_temp']}")
        self.dashboard_fields["uptime"].setText(str(info["uptime"]))
        self.windows_field.setText(self._static_values["windows"])
        self.ram_detail.setText(f"{info['ram_available']} disponíveis de {info['ram_total']}")
        self.disk_detail.setText(f"{info['disk_free']} livres de {info['disk_total']}")
        self.health_detail.setText(self._health_status(info))

    def _health_status(self, info: dict) -> str:
        peak = max(float(info["cpu_percent"]), float(info["ram_percent"]), float(info["disk_percent"]))
        if peak < 65:
            return "Baixa — sem alerta de carga"
        if peak < 85:
            return "Moderada — revise processos em uso"
        return "Alta — feche processos que você reconhece"

    def _refresh_processes(self) -> None:
        if not hasattr(self, "process_table"):
            return
        records = top_processes()
        self.process_table.setRowCount(len(records))
        for row, proc in enumerate(records):
            values = [proc["name"], str(proc["pid"]), f"{proc['cpu']:.1f}", f"{proc['memory']:.1f}", proc["user"]]
            for col, value in enumerate(values):
                self.process_table.setItem(row, col, QTableWidgetItem(str(value)))
        self.process_table.resizeColumnsToContents()

    def _refresh_fivem_sensitivity(self) -> None:
        if not hasattr(self, "fivem_speed_slider"):
            return
        try:
            current = get_windows_mouse_speed()
            self.fivem_speed_slider.blockSignals(True)
            self.fivem_speed_slider.setValue(current)
            self.fivem_speed_slider.blockSignals(False)
            self._update_fivem_speed_label(current)
        except RuntimeError:
            self.fivem_speed_label.setText("SENSIBILIDADE: Windows necessário")
        profile = fivem_sensitivity_profile()
        if profile["applied_speed"] is not None:
            self.fivem_profile_label.setText(f"Perfil ativo: {profile['applied_speed']}/20")
        else:
            self.fivem_profile_label.setText("Perfil: não aplicado")

    def _update_fivem_speed_label(self, value: int) -> None:
        self.fivem_speed_label.setText(f"SENSIBILIDADE: {value}/20")

    def _apply_fivem_sensitivity(self) -> None:
        speed = self.fivem_speed_slider.value()
        self._confirm_and_run(
            "Aplicar perfil FiveM",
            f"A sensibilidade do mouse do Windows será alterada para {speed}/20 durante sua sessão de FiveM. O valor anterior será salvo para restauração. Arquivos do FiveM/GTA V não serão modificados.",
            lambda p, o: apply_fivem_mouse_sensitivity(speed, p, o),
            after=self._refresh_fivem_sensitivity,
        )

    def _restore_fivem_sensitivity(self) -> None:
        self._confirm_and_run(
            "Restaurar sensibilidade FiveM",
            "A sensibilidade do mouse retornará ao valor salvo antes do perfil FiveM ser aplicado.",
            restore_fivem_mouse_sensitivity,
            after=self._refresh_fivem_sensitivity,
        )

    def _refresh_drives(self) -> None:
        if not hasattr(self, "drive_table"):
            return
        self.drive_records = drives()
        self.drive_table.setRowCount(len(self.drive_records))
        for row, drive in enumerate(self.drive_records):
            values = [drive["letter"], drive["filesystem"], format_bytes(drive["total"]), format_bytes(drive["free"]), f"{drive['used_percent']}%", drive["type"]]
            for col, value in enumerate(values):
                self.drive_table.setItem(row, col, QTableWidgetItem(str(value)))
        self.drive_table.resizeColumnsToContents()

    def _refresh_startup(self) -> None:
        if not hasattr(self, "startup_table"):
            return
        self.startup_records = startup_items()
        self.startup_table.setRowCount(len(self.startup_records))
        for row, item in enumerate(self.startup_records):
            for col, value in enumerate((item["name"], item["scope"], item["command"])):
                self.startup_table.setItem(row, col, QTableWidgetItem(str(value)))
        self.startup_table.resizeColumnsToContents()

    def _calculate_cleanup(self) -> None:
        selected = [label for label, box in self.cleanup_boxes.items() if box.isChecked()]

        def estimate_task(progress, output):
            progress(10, "Calculando arquivos seguros")
            estimates = cleanup_estimates()
            total = sum(estimates[label] for label in selected)
            lines = [f"{label}: {format_bytes(size)}" for label, size in estimates.items()]
            result = f"ESPAÇO QUE SERÁ LIBERADO (estimativa): {format_bytes(total)}\n" + "\n".join(lines)
            output(result)
            progress(100, "Estimativa concluída")
            return result

        dialog = ActionDialog("Calcular espaço seguro", estimate_task)
        dialog.exec()
        if dialog.result_text:
            self.cleanup_estimate.setText(dialog.result_text)

    def _clean_selected(self) -> None:
        selected = [label for label, box in self.cleanup_boxes.items() if box.isChecked()]
        self._confirm_and_run("Limpeza segura", "Serão removidos somente os conteúdos das categorias marcadas. Arquivos pessoais e a pasta Downloads não são incluídos.", lambda p, o: clean_categories(selected, p, o))

    def _stop_selected_process(self) -> None:
        row = self.process_table.currentRow()
        if row < 0:
            self._alert("Selecione um processo na tabela.")
            return
        pid = int(self.process_table.item(row, 1).text())
        name = self.process_table.item(row, 0).text()
        self._confirm_and_run("Encerrar processo", f"O processo selecionado será encerrado: {name} (PID {pid}). Salve seu trabalho nesse aplicativo antes de continuar.", lambda p, o: stop_selected_process(pid), after=self._refresh_processes)

    def _optimize_selected_drive(self, operation: str) -> None:
        row = self.drive_table.currentRow()
        if row < 0 or row >= len(self.drive_records):
            self._alert("Selecione uma unidade antes de otimizar.")
            return
        letter = str(self.drive_records[row]["letter"])
        detail = "Será executado o TRIM nativo do Windows. Confirme que a unidade selecionada é SSD." if operation == "trim" else "Será executada a desfragmentação nativa do Windows. Confirme que a unidade selecionada é um HD mecânico."
        self._confirm_and_run("Otimizar unidade", detail, lambda p, o: optimize_drive(letter, operation, p, o), admin=True)

    def _disable_startup(self) -> None:
        row = self.startup_table.currentRow()
        if row < 0 or row >= len(self.startup_records):
            self._alert("Selecione um item de inicialização.")
            return
        item = self.startup_records[row]
        if item["scope"] != "Usuário":
            self._alert("Itens do computador são somente informativos para evitar mudanças administrativas inesperadas.")
            return
        self._confirm_and_run("Desabilitar inicialização", f"{item['name']} deixará de iniciar com seu usuário. O comando original será copiado para restauração.", lambda p, o: disable_user_startup_item(item["name"]), after=self._refresh_startup)

    def _restore_startup(self) -> None:
        names = startup_backup_names()
        if not names:
            self._alert("Não há itens de inicialização desabilitados pelo aplicativo para restaurar.")
            return
        name, accepted = QInputDialog.getItem(self, "Restaurar inicialização", "Escolha um item salvo pelo aplicativo:", names, 0, False)
        if accepted and name:
            self._confirm_and_run("Restaurar inicialização", f"O aplicativo restaurará o último comando salvo por ele para {name}.", lambda p, o: restore_user_startup_item(name), after=self._refresh_startup)

    def _run_diagnostic(self) -> None:
        def task(progress, output):
            progress(15, "Coletando dados do sistema")
            report = diagnostic_report()
            progress(85, "Salvando relatório local")
            result = f"Diagnóstico concluído. Relatório salvo em:\n{report}"
            output(result)
            progress(100, "Diagnóstico concluído")
            return result

        dialog = ActionDialog("Executar diagnóstico", task)
        dialog.exec()
        if dialog.result_text:
            self.diagnostic_text.setPlainText(dialog.result_text)
            self._alert(dialog.result_text, QMessageBox.Icon.Information)

    def _confirm_and_run(self, title: str, explanation: str, task: Callable, admin: bool = False, after: Callable | None = None) -> None:
        confirmation = QMessageBox(self)
        confirmation.setWindowTitle(title)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setText("Confirme a operação")
        confirmation.setInformativeText(explanation + "\n\nCada comando e resultado será anotado no log local.")
        confirmation.setStandardButtons(QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Ok)
        confirmation.button(QMessageBox.StandardButton.Ok).setText("Continuar")
        if confirmation.exec() != QMessageBox.StandardButton.Ok:
            return
        if admin and not is_admin():
            elevate = QMessageBox.question(self, "Permissão de administrador", "Esta operação exige privilégios de administrador. Deseja reiniciar o aplicativo com UAC? Depois de reiniciar, selecione a operação novamente.", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if elevate == QMessageBox.StandardButton.Yes:
                if not restart_as_admin():
                    self._alert("Não foi possível solicitar elevação de permissões.")
                else:
                    QApplication.quit()
            return
        dialog = ActionDialog(title, task)
        dialog.exec()
        if after:
            after()

    def _open_log(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(open_log_path())))

    def _alert(self, message: str, icon: QMessageBox.Icon = QMessageBox.Icon.Warning) -> None:
        box = QMessageBox(self)
        box.setIcon(icon)
        box.setWindowTitle(APP_NAME)
        box.setText(message)
        box.exec()


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(THEME)
    icon_path = Path(__file__).resolve().parents[2] / "assets" / "joaozinh_icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    window = OptimizerWindow()
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    window.show()
    return app.exec()
