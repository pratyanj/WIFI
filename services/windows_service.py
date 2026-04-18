import os
import sys

def add_to_startup():
    """
    Creates a shortcut in the Windows Startup folder so the app
    starts automatically when the user logs in.
    """
    try:
        import win32com.client
    except ImportError:
        print("Error: pywin32 is not installed. Run 'uv add pywin32' to install it.")
        return False
        
    # Path to the startup folder
    startup_dir = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs\Startup")
    shortcut_path = os.path.join(startup_dir, "WiFiMonitor.lnk")
    
    if getattr(sys, 'frozen', False):
        # If the application is run as a bundle, the PyInstaller bootloader
        # extends the sys module by a flag frozen=True and sets the app 
        # path into variable _MEIPASS'.
        python_exec = sys.executable
        working_dir = os.path.dirname(sys.executable)
        arguments = ""
    else:
        # Target executable (try to use pythonw.exe so the terminal hides in background if available)
        python_exec = sys.executable
        if python_exec.endswith("python.exe"):
            pythonw_exec = python_exec.replace("python.exe", "pythonw.exe")
            if os.path.exists(pythonw_exec):
                python_exec = pythonw_exec
                
        # Assuming main.py is in the root directory (one level up from services/)
        main_script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'main.py'))
        working_dir = os.path.dirname(main_script_path)
        arguments = f'"{main_script_path}"'
    
    # Create the shortcut
    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(shortcut_path)
    shortcut.Targetpath = python_exec
    shortcut.Arguments = arguments
    shortcut.WorkingDirectory = working_dir
    shortcut.IconLocation = python_exec
    shortcut.save()
    
    print(f"✅ Startup shortcut created successfully!\nLocation: {shortcut_path}")
    return True

def remove_from_startup():
    """Removes the shortcut from the Startup folder."""
    startup_dir = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs\Startup")
    shortcut_path = os.path.join(startup_dir, "WiFiMonitor.lnk")
    
    if os.path.exists(shortcut_path):
        os.remove(shortcut_path)
        print("✅ Startup shortcut removed successfully.")
    else:
        print("ℹ️ Shortcut not found in Startup folder.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Manage background service / startup for WiFi Monitor.")
    parser.add_argument("--add-startup", action="store_true", help="Add WiFi Monitor to Windows Startup folder")
    parser.add_argument("--remove-startup", action="store_true", help="Remove WiFi Monitor from Windows Startup folder")
    args = parser.parse_args()
    
    if args.add_startup:
        add_to_startup()
    elif args.remove_startup:
        remove_from_startup()
    else:
        parser.print_help()
