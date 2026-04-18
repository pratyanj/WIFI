from plyer import notification
from datetime import datetime

class AlertManager:
    def __init__(self, db, get_config_func):
        self.db = db
        self.get_config_func = get_config_func
        self.daily_alert_sent = False
        self.monthly_alert_sent = False
        self.last_check_date = datetime.now().date()
        self.last_check_month = datetime.now().strftime("%Y-%m")

    def _reset_flags_if_needed(self):
        now = datetime.now()
        current_date = now.date()
        current_month = now.strftime("%Y-%m")
        
        if current_date != self.last_check_date:
            self.daily_alert_sent = False
            self.last_check_date = current_date
            
        if current_month != self.last_check_month:
            self.monthly_alert_sent = False
            self.last_check_month = current_month

    def check_limits(self):
        config = self.get_config_func()
        if not config.get("alert_enabled", True):
            return

        self._reset_flags_if_needed()
        
        daily_limit = config.get("daily_limit_mb", 0) * 1024 * 1024
        monthly_limit = config.get("monthly_limit_mb", 0) * 1024 * 1024
        
        if daily_limit > 0 and not self.daily_alert_sent:
            today_usage = self.db.get_today_usage()["total"]
            if today_usage > daily_limit:
                self.show_notification(
                    "Daily Data Limit Reached",
                    f"You have used {today_usage / (1024*1024):.2f} MB today!"
                )
                self.daily_alert_sent = True
                
        if monthly_limit > 0 and not self.monthly_alert_sent:
            month_usage = self.db.get_current_month_usage()["total"]
            if month_usage > monthly_limit:
                self.show_notification(
                    "Monthly Data Limit Reached",
                    f"You have used {month_usage / (1024*1024*1024):.2f} GB this month!"
                )
                self.monthly_alert_sent = True

    def show_notification(self, title, message):
        try:
            notification.notify(
                title=title,
                message=message,
                app_name='WiFi Monitor',
                timeout=10
            )
            print(f"Alert sent: {title} - {message}")
        except Exception as e:
            print(f"Failed to show notification: {e}")

if __name__ == "__main__":
    from database import Database
    from config import load_config
    db = Database()
    am = AlertManager(db, load_config)
    am.check_limits()
