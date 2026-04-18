import psutil
import time
from wifi_detector import get_wifi_interface
from app_tracker import AppTrafficTracker

class NetworkMonitor:
    def __init__(self, interval=2, db=None, alert_manager=None, enable_app_tracking=True):
        self.interval = interval
        self.interface = get_wifi_interface()
        self.db = db
        self.alert_manager = alert_manager
        self.tick_count = 0
        self.top_apps_snapshot = []
        
        if not self.interface:
            raise ValueError("No WiFi interface found to monitor.")
            
        self.is_running = False
        
        # Initial counters
        counters = self._get_counters()
        self.last_recv = counters.bytes_recv
        self.last_sent = counters.bytes_sent
        
        # Usage totals for current session
        self.session_downloaded = 0
        self.session_uploaded = 0
        self.current_dl_speed = 0
        self.current_ul_speed = 0

        # Phase 11 (advanced): packet sniffing + process mapping.
        self.app_tracker = AppTrafficTracker(enabled=enable_app_tracking, prefer_backend="pydivert")
        self.app_tracker.start()
        status = self.app_tracker.get_status()
        if status["enabled"] and not status["running"] and status["error"]:
            print(f"App tracking unavailable: {status['error']}")

    def _get_counters(self):
        counters = psutil.net_io_counters(pernic=True)
        return counters.get(self.interface)

    def start(self):
        self.is_running = True
        print(f"Started monitoring on interface: {self.interface} every {self.interval} seconds.")
        
        try:
            while self.is_running:
                time.sleep(self.interval)
                self.update()
        except KeyboardInterrupt:
            self.stop()
            print("\nMonitoring stopped.")


    def update(self):
        counters = self._get_counters()
        if not counters:
            return
            
        new_recv = counters.bytes_recv
        new_sent = counters.bytes_sent
        
        download_bytes = new_recv - self.last_recv
        upload_bytes = new_sent - self.last_sent
        
        # Store for next iteration
        self.last_recv = new_recv
        self.last_sent = new_sent
        
        # Update session totals
        self.session_downloaded += download_bytes
        self.session_uploaded += upload_bytes
        
        # Log to database if there was any traffic
        if download_bytes > 0 or upload_bytes > 0:
            if hasattr(self, 'db') and self.db:
                self.db.log_usage(download_bytes, upload_bytes)
        
        # Calculate speed
        self.current_dl_speed = download_bytes / self.interval
        self.current_ul_speed = upload_bytes / self.interval
        
        self.display_stats(self.current_dl_speed, self.current_ul_speed, download_bytes, upload_bytes)

        # Persist packet-derived app usage deltas when available.
        app_rows = self.app_tracker.drain_usage_deltas()
        if app_rows and hasattr(self, 'db') and self.db:
            self.db.log_app_usage(app_rows)
        self.top_apps_snapshot = self.app_tracker.get_top_apps(limit=5)
        
        # Trigger Limit Checks periodically (e.g., every 30 updates = every 1 minute)
        if self.alert_manager:
            self.tick_count += 1
            if self.tick_count >= 30:
                self.alert_manager.check_limits()
                self.tick_count = 0

    def display_stats(self, dl_speed, ul_speed, dl_bytes, ul_bytes):
        # Convert to MB/s
        dl_speed_mb = dl_speed / (1024 * 1024)
        ul_speed_mb = ul_speed / (1024 * 1024)
        
        # print(f"Download Speed: {dl_speed_mb:.2f} MB/s | Upload Speed: {ul_speed_mb:.2f} MB/s | "
        #       f"Downloaded: {dl_bytes} B | Uploaded: {ul_bytes} B")

    def get_top_apps(self, limit=5):
        return self.top_apps_snapshot[: max(0, int(limit))]
        
    def stop(self):
        self.is_running = False
        if self.app_tracker:
            self.app_tracker.stop()

if __name__ == "__main__":
    from database import Database
    db = Database()
    monitor = NetworkMonitor(interval=2, db=db)
    monitor.start()
