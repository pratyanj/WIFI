# WiFi Usage Monitor & Personal Network Analyzer (Python)

A phase-by-phase roadmap to build a Windows background service that
tracks WiFi usage, monitors speed, stores data in SQLite, and provides a
GUI dashboard.

------------------------------------------------------------------------

# Phase 1 --- Project Planning

Goal: Define system architecture and features.

Core Features: - Track WiFi upload/download usage - Live speed
monitoring - Store data in SQLite - Daily & monthly usage statistics -
Data limit alerts - Background service auto‑start with Windows - GUI
dashboard for visualization - Speed graphs - Track top applications
using internet (advanced) - Optional FastAPI dashboard later

Architecture Overview:

System Service (Background Monitor) │ │ collects data ▼ SQLite Database
│ ├── GUI Dashboard │ └── Reports / Alerts

Tech Stack: - Python - psutil - SQLite - PyQt / Tkinter GUI - matplotlib
or plotly - pystray (system tray) - pywin32 (Windows auto start)

------------------------------------------------------------------------

# Phase 2 --- Project Setup

Create project structure:

wifi-monitor/ │ ├── main.py ├── monitor.py ├── database.py ├── speed.py
├── wifi_detector.py ├── alerts.py ├── config.py │ ├── gui/ │ ├──
dashboard.py │ ├── charts.py │ └── tray.py │ ├── services/ │ └──
windows_service.py │ ├── database/ │ └── usage.db │ └── docs/ └──
project_phases.md

Install dependencies:

pip install psutil matplotlib pystray

Optional later:

pip install fastapi uvicorn plotly scapy

------------------------------------------------------------------------

# Phase 3 --- Detect WiFi Interface

Goal: Automatically detect the WiFi adapter.

Use:

psutil.net_if_stats()

Example result:

Wi‑Fi Ethernet Loopback

Logic: Find adapter containing: - WiFi - WLAN - Wireless

Output:

interface = "Wi-Fi"

------------------------------------------------------------------------

# Phase 4 --- Network Usage Monitoring

Goal: Capture network byte counters.

Use:

psutil.net_io_counters(pernic=True)

Returns:

bytes_sent bytes_recv

Workflow:

Start script │ ▼ Capture initial counters │ ▼ Loop every 2 seconds │ ▼
Calculate difference │ ▼ Store usage

Download calculation:

download = new_recv - old_recv upload = new_sent - old_sent

------------------------------------------------------------------------

# Phase 5 --- Live Speed Monitoring

Speed formula:

speed = bytes / seconds

Example:

2 MB downloaded in 2 seconds

Speed = 1 MB/s

Output example:

Download Speed: 2.3 MB/s Upload Speed: 0.4 MB/s

Update every 1--2 seconds.

------------------------------------------------------------------------

# Phase 6 --- SQLite Database Design

Database: usage.db

Table: usage_log

Columns:

id timestamp download_bytes upload_bytes total_bytes

Table: daily_usage

date download upload total

Table: monthly_usage

month download upload total

------------------------------------------------------------------------

# Phase 7 --- Background Service

Goal: Run automatically with Windows.

Options:

1)  Windows Startup Folder
2)  Windows Service (advanced)
3)  Scheduled Task

Recommended start:

Startup folder shortcut.

Later upgrade to:

Windows Service using pywin32.

------------------------------------------------------------------------

# Phase 8 --- Data Limit Alerts

Example:

Limit = 100GB

Logic:

if usage_today \> limit: alert()

Alert types:

-   Windows notification
-   GUI popup
-   System tray warning

------------------------------------------------------------------------

# Phase 9 --- GUI Dashboard

Goal: User-friendly interface.

Recommended library:

PyQt6 or CustomTkinter.

Dashboard Sections:

1)  Current Speed
2)  Today Usage
3)  Monthly Usage
4)  Data Usage Graph
5)  Limit Status

Example UI Layout:

  ------------------------
  WiFi Monitor Dashboard
  ------------------------

Download Speed: 3.4 MB/s Upload Speed: 0.6 MB/s

Today's Usage: 4.2 GB

\[ Speed Graph \]

\[ Daily Usage Chart \]

------------------------------------------------------------------------

------------------------------------------------------------------------

# Phase 10 --- Graphs

Libraries:

matplotlib or plotly

Graphs:

-   Real-time speed graph
-   Daily usage graph
-   Monthly usage chart

------------------------------------------------------------------------

# Phase 11 --- Track App Internet Usage (Advanced)

Goal: See which apps use internet.

Possible methods:

scapy packet sniffing pydivert packet capture

Example output:

Chrome 2.4 GB VSCode 350 MB Telegram 120 MB

This phase is complex and optional.

------------------------------------------------------------------------

# Phase 12 --- System Tray App

Using:

pystray

Features:

-   show usage
-   open dashboard
-   exit monitor

Example:

WiFi Monitor Open Dashboard Show Usage Exit

------------------------------------------------------------------------

# Phase 13 --- Optional Web Dashboard

You could also add:

FastAPI

Features:

-   web dashboard
-   remote monitoring
-   usage API

------------------------------------------------------------------------

# Phase 14 --- Packaging

Convert project into EXE:

pyinstaller main.py

or

auto-py-to-exe

------------------------------------------------------------------------

# Phase 15 --- GitHub Project

Final project could include:

README docs screenshots installation guide

Possible repository name:

wifi-network-analyzer-python

------------------------------------------------------------------------

# Final Result

Application Features:

✓ WiFi usage tracking ✓ Live speed monitoring ✓ Daily & monthly
statistics ✓ Data limit alerts ✓ GUI dashboard ✓ System tray monitor ✓
Background service ✓ Optional app usage tracking ✓ Optional web
dashboard

This becomes a full **Python Network Analyzer Tool** similar to
GlassWire.
