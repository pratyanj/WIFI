from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import Qt
import os

class SystemTrayApp:
    def __init__(self, app: QApplication, window, monitor):
        self.app = app
        self.window = window
        self.monitor = monitor
        
        # Phase 12 feature: Don't quit the whole application if the user closes the dashboard window
        self.app.setQuitOnLastWindowClosed(False)
        
        self.tray_icon = QSystemTrayIcon(self.app)
        
        from utils import get_resource_path
        icon_path = get_resource_path("App_icon.ico")
        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
        else:
            icon = window.style().standardIcon(window.style().StandardPixmap.SP_DriveNetIcon)
            
        self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("WiFi Monitor - Running in background")
        
        # Create Context Menu
        self.menu = QMenu()
        
        # Action: Show Usage (Triggers a quick notification)
        self.show_usage_action = QAction("Show Usage", self.window)
        self.show_usage_action.triggered.connect(self.show_quick_usage)
        self.menu.addAction(self.show_usage_action)
        
        # Action: Open Dashboard
        self.open_action = QAction("Open Dashboard", self.window)
        self.open_action.triggered.connect(self.show_dashboard)
        self.menu.addAction(self.open_action)
        
        # Action: Toggle Run on Startup
        from services.windows_service import add_to_startup, remove_from_startup
        self.startup_action = QAction("Run on Startup", self.window)
        self.startup_action.setCheckable(True)
        # Check if it's already in startup
        startup_dir = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
        shortcut_path = os.path.join(startup_dir, "WiFiMonitor.lnk")
        self.startup_action.setChecked(os.path.exists(shortcut_path))
        self.startup_action.triggered.connect(self.toggle_startup)
        self.menu.addAction(self.startup_action)
        
        self.menu.addSeparator()
        
        # Action: Exit Monitor
        self.exit_action = QAction("Exit Monitor", self.window)
        self.exit_action.triggered.connect(self.exit_app)
        self.menu.addAction(self.exit_action)
        
        self.tray_icon.setContextMenu(self.menu)
        
        # Double Click triggers the dashboard
        self.tray_icon.activated.connect(self.on_tray_activated)

    def toggle_startup(self, checked):
        from services.windows_service import add_to_startup, remove_from_startup
        if checked:
            success = add_to_startup()
            if not success:
                self.startup_action.setChecked(False)
        else:
            remove_from_startup()

    def start(self):
        self.tray_icon.show()
        # Non-intrusive startup notification
        self.tray_icon.showMessage(
            "WiFi Monitor", 
            "Monitoring active in the background.", 
            QSystemTrayIcon.MessageIcon.Information, 
            2000
        )

    def show_quick_usage(self):
        """Phase 12 Feature: Show brief usage summary via a notification without opening the app."""
        usage = self.window.db.get_today_usage()
        total_mb = usage["total"] / (1024 * 1024)
        
        self.tray_icon.showMessage(
            "Today's Network Usage", 
            f"You have used {total_mb:.2f} MB today.", 
            QSystemTrayIcon.MessageIcon.Information, 
            3000
        )

    def show_dashboard(self):
        self.window.showNormal()
        self.window.activateWindow()
        self.window.raise_()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_dashboard()

    def exit_app(self):
        # Graceful shutdown process when Exit is clicked from the tray menu
        self.monitor.stop()
        self.window.db.close()
        self.tray_icon.hide()
        self.app.quit()
