import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "daily_limit_mb": 1024, # Default: 1 GB limit a day
    "monthly_limit_mb": 51200, # Default: 50 GB limit a month
    "alert_enabled": True,
    "app_tracking_enabled": True
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except:
        return DEFAULT_CONFIG

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)

if __name__ == "__main__":
    print(load_config())
