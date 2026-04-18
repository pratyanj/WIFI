import sys
import os

# Add parent directory to path so it can be run standalone
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QFrame, QApplication, QTabWidget,
                             QTableWidget, QTableWidgetItem, QHeaderView)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

import matplotlib
matplotlib.use('QtAgg')
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class SpeedGraph(FigureCanvas):
    def __init__(self, parent=None, width=5, height=3, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.fig.patch.set_facecolor('#212121')
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor('#212121')
        
        # Style the axes
        self.ax.spines['bottom'].set_color('#45475A')
        self.ax.spines['top'].set_color('#1E1E2E')
        self.ax.spines['left'].set_color('#45475A')
        self.ax.spines['right'].set_color('#1E1E2E')
        self.ax.tick_params(axis='x', colors='#A6ADC8')
        self.ax.tick_params(axis='y', colors='#A6ADC8')
        
        super().__init__(self.fig)
        
        # Track 60 seconds (or intervals) of history
        self.dl_data = [0]*60
        self.ul_data = [0]*60
        
        self.dl_line, = self.ax.plot(self.dl_data, color='#89B4FA', label='Download (MB/s)', linewidth=2)
        # Fill under the download line
        self.dl_fill = self.ax.fill_between(range(60), self.dl_data, color='#89B4FA', alpha=0.2)
        
        self.ul_line, = self.ax.plot(self.ul_data, color='#A6E3A1', label='Upload (MB/s)', linewidth=2)
        self.ul_fill = self.ax.fill_between(range(60), self.ul_data, color='#A6E3A1', alpha=0.2)
        
        self.ax.set_ylim(0, 5) # Default scale
        self.ax.set_xlim(0, 59)
        self.ax.set_xticks([]) # Hide x ticks for cleaner look
        
        # Elegant legend
        self.ax.legend(loc='upper left', facecolor='#1E1E2E', edgecolor='#45475A', labelcolor='#CDD6F4')
        self.fig.tight_layout()

    def update_graph(self, dl, ul):
        self.dl_data.pop(0)
        self.dl_data.append(dl)
        self.ul_data.pop(0)
        self.ul_data.append(ul)
        
        self.dl_line.set_ydata(self.dl_data)
        self.ul_line.set_ydata(self.ul_data)
        
        # Dynamically update the fill
        self.dl_fill.remove()
        self.ul_fill.remove()
        self.dl_fill = self.ax.fill_between(range(60), self.dl_data, color='#89B4FA', alpha=0.2)
        self.ul_fill = self.ax.fill_between(range(60), self.ul_data, color='#A6E3A1', alpha=0.2)
        
        # Scale dynamic Y-axis slightly above the maximum element
        max_val = max(max(self.dl_data), max(self.ul_data))
        self.ax.set_ylim(0, max(max_val * 1.5, 1.0))
        
        self.draw()


class StatCard(QFrame):
    def __init__(self, title, initial_value, color):
        super().__init__()
        self.setStyleSheet(f"""
            StatCard {{
                background-color: #313244;
                border-radius: 12px;
                border: 1px solid #45475A;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(15, 20, 15, 20)
        
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(f"color: {color}; font-size: 16px; font-weight: bold; background-color: #313244;")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.value_label = QLabel(initial_value)
        self.value_label.setStyleSheet("color: #CDD6F4; font-size: 26px; font-weight: bold; background-color: #313244;")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(self.title_label)
        layout.addSpacing(10)
        layout.addWidget(self.value_label)
        
    def update_value(self, value):
        self.value_label.setText(value)


class Dashboard(QMainWindow):
    def __init__(self, monitor, db):
        super().__init__()
        self.monitor = monitor
        self.db = db
        
        self.setWindowTitle("WiFi Monitor Dashboard")
        self.setMinimumSize(900, 600)
        self.setStyleSheet("background-color: #1E1E2E; color: #CDD6F4; font-family: 'Segoe UI', Arial, sans-serif;")
        
        from utils import get_resource_path
        from PyQt6.QtGui import QIcon
        icon_path = get_resource_path("App_icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
            
        self.init_ui()
        
        # Timer handles querying the monitor AND updating GUI
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(2000)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Setup Tabs Container
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 0;
            }
            QTabBar::tab {
                background: #313244;
                color: #A6ADC8;
                padding: 12px 24px;
                margin: 0px 4px 0px 0px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }
            QTabBar::tab:selected {
                background: #89B4FA;
                color: #1E1E2E;
            }
        """)
        
        self.tab_overview = QWidget()
        self.tab_apps = QWidget()
        
        self.tabs.addTab(self.tab_overview, "📊 Overview")
        self.tabs.addTab(self.tab_apps, "📱 Applications")
        
        main_layout.addWidget(self.tabs)
        
        # ==========================================
        # TAB 1: OVERVIEW SETTINGS
        # ==========================================
        overview_layout = QVBoxLayout(self.tab_overview)
        overview_layout.setContentsMargins(30, 20, 30, 30)
        overview_layout.setSpacing(25)
        
        # App Title Header
        header_layout = QHBoxLayout()
        header_title = QLabel("📡 Analytics Dashboard")
        header_title.setStyleSheet("font-size: 30px; font-weight: 800; color: #CBA6F7;")
        header_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        status_label = QLabel("● Live")
        status_label.setStyleSheet("color: #A6E3A1; font-weight: bold; font-size: 16px;")
        status_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(status_label)
        
        overview_layout.addLayout(header_layout)
        
        # Overview Cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)
        
        self.dl_card = StatCard("↓ Download Speed", "0.00 MB/s", "#89B4FA")
        self.ul_card = StatCard("↑ Upload Speed", "0.00 MB/s", "#A6E3A1")
        self.today_card = StatCard("📅 Today's Usage", "0.00 MB", "#F9E2AF")
        self.month_card = StatCard("📊 Month's Usage", "0.00 MB", "#F38BA8")
        
        cards_layout.addWidget(self.dl_card)
        cards_layout.addWidget(self.ul_card)
        cards_layout.addWidget(self.today_card)
        cards_layout.addWidget(self.month_card)
        
        overview_layout.addLayout(cards_layout)
        
        # Graph Card Container
        graph_container = QFrame()
        graph_container.setStyleSheet("""
            QFrame {
                background-color: #313244;
                border-radius: 12px;
                border: 1px solid #45475A;
            }
        """)
        graph_layout = QVBoxLayout(graph_container)
        graph_layout.setContentsMargins(15, 15, 15, 15)
        
        graph_title = QLabel("Network Traffic History")
        graph_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #CDD6F4;")
        graph_layout.addWidget(graph_title)
        
        self.graph = SpeedGraph(self)
        graph_layout.addWidget(self.graph)
        
        overview_layout.addWidget(graph_container, stretch=1)
        
        # ==========================================
        # TAB 2: APPLICATIONS SETTINGS
        # ==========================================
        apps_layout = QVBoxLayout(self.tab_apps)
        apps_layout.setContentsMargins(30, 30, 30, 30)
        apps_layout.setSpacing(15)

        apps_header_title = QLabel("📱 App Network Usage")
        apps_header_title.setStyleSheet("font-size: 24px; font-weight: 800; color: #BAA6E7;")
        apps_layout.addWidget(apps_header_title)
        
        apps_subtitle = QLabel("Network traffic consumed by individual applications during this session.")
        apps_subtitle.setStyleSheet("color: #BAC2DE; font-size: 14px;")
        apps_layout.addWidget(apps_subtitle)

        self.apps_table = QTableWidget(0, 3)
        self.apps_table.setHorizontalHeaderLabels(["Application Name", "Process ID", "Total Session Usage"])
        self.apps_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.apps_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.apps_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.apps_table.verticalHeader().setVisible(False)
        self.apps_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.apps_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.apps_table.setStyleSheet("""
            QTableWidget {
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 8px;
                gridline-color: #313244;
                font-size: 14px;
            }
            QHeaderView::section {
                background-color: #313244;
                color: #CDD6F4;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #45475A;
                font-weight: bold;
                font-size: 14px;
            }
            QTableWidget::item {
                padding: 8px;
                border: none;
            }
        """)
        
        apps_layout.addWidget(self.apps_table, stretch=1)

    @staticmethod
    def format_bytes(b):
        if b >= 1024**3:
            return f"{b/(1024**3):.2f} GB"
        return f"{b/(1024**2):.2f} MB"

    def closeEvent(self, event):
        # Phase 12 Feature: Don't exit, minimize to the System Tray!
        event.ignore()
        self.hide()
        
    def update_stats(self):
        # We drive the update phase from the GUI for now (if not using QThread)
        self.monitor.update()
        
        # --- Update Overview Stats ---
        dl_mbps = self.monitor.current_dl_speed / (1024 * 1024)
        ul_mbps = self.monitor.current_ul_speed / (1024 * 1024)
        
        self.dl_card.update_value(f"{dl_mbps:.2f} MB/s")
        self.ul_card.update_value(f"{ul_mbps:.2f} MB/s")
        
        self.graph.update_graph(dl_mbps, ul_mbps)
        
        today = self.db.get_today_usage()
        month = self.db.get_current_month_usage()

        self.today_card.update_value(self.format_bytes(today['total']))
        self.month_card.update_value(self.format_bytes(month['total']))

        # --- Update Applications Stats ---
        top_apps = self.monitor.get_top_apps(limit=50)  # We can pull more since it's a table
        self.apps_table.setRowCount(0)
        
        if not top_apps:
            self.apps_table.setRowCount(1)
            item = QTableWidgetItem("Collecting app traffic data... (Requires admin privileges if empty)")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(Qt.GlobalColor.lightGray)
            self.apps_table.setItem(0, 0, item)
            self.apps_table.setSpan(0, 0, 1, 3)
            return

        for i, row in enumerate(top_apps):
            self.apps_table.insertRow(i)
            app_name = row.get("process_name", "Unknown")
            pid = str(row.get("pid", -1))
            usage = self.format_bytes(row.get("total_bytes", 0))
            
            self.apps_table.setItem(i, 0, QTableWidgetItem(app_name))
            self.apps_table.setItem(i, 1, QTableWidgetItem(pid))
            self.apps_table.setItem(i, 2, QTableWidgetItem(usage))


if __name__ == '__main__':
    from monitor import NetworkMonitor
    from database import Database
    
    app = QApplication(sys.argv)
    db = Database()
    monitor = NetworkMonitor(interval=2, db=db)
    
    window = Dashboard(monitor, db)
    window.show()
    sys.exit(app.exec())
