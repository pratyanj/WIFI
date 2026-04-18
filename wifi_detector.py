import psutil

def get_wifi_interface():
    """
    Detect the WiFi adapter automatically.
    Returns the name of the WiFi interface interface or None if not found.
    """
    interfaces = psutil.net_if_stats()
    
    wifi_keywords = ["wifi", "wi-fi", "wlan", "wireless"]
    
    for interface_name, stats in interfaces.items():
        name_lower = interface_name.lower()
        if any(keyword in name_lower for keyword in wifi_keywords):
            # Check if the interface is actually active/up
            if stats.isup:
                return interface_name
            
    # If no active one found, just try to find any matching one
    for interface_name in interfaces:
        name_lower = interface_name.lower()
        if any(keyword in name_lower for keyword in wifi_keywords):
            return interface_name
            
    return None

if __name__ == "__main__":
    interface = get_wifi_interface()
    if interface:
        print(f"WiFi interface detected: {interface}")
    else:
        print("No WiFi interface detected.")
