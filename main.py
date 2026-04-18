import sys
from PyQt6.QtWidgets import QApplication

from gui.dashboard import Dashboard
from monitor import NetworkMonitor
from database import Database
from config import load_config
from alerts import AlertManager

def main():

    app = QApplication(sys.argv)

    db = Database()
    
    # Init Configuration and Alert Manager
    config_dict = load_config()
    alert_manager = AlertManager(db, load_config)
    
    monitor = NetworkMonitor(
        interval=2,
        db=db,
        alert_manager=alert_manager,
        enable_app_tracking=config_dict.get("app_tracking_enabled", True),
    )

    window = Dashboard(monitor, db)
    
    # Phase 12 - Initialize the System Tray
    from gui.tray import SystemTrayApp
    tray_app = SystemTrayApp(app, window, monitor)
    tray_app.start()
    
    window.show()

    # We do NOT start the blocking monitor loop here.
    # The dashboard's QTimer drives the tracking by directly calling monitor.update()
    # monitor.start()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
