# WiFi Monitor

## Phase 11: App Tracking (Advanced)

This project now includes optional per-application internet usage tracking:

- Packet sniffing backend priority: `pydivert` first, then `scapy` fallback.
- Live mapping: packets are matched to process IDs using active socket tables.
- Dashboard panel: shows top apps by network usage for the current session.
- Database table: `app_usage_log` stores per-app deltas over time.

### Requirements

- Run the app with Administrator privileges for reliable PID mapping on Windows.
- Install optional dependencies:
  - `pydivert`
  - `scapy`

If packet capture is unavailable, normal WiFi usage monitoring still works.
