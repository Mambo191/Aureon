import requests
import time

def is_website_online(url="https//google.com"):
    """Checking if a public website is online"""
    try:
        response = requests.get(url, timeout=5)
        return response.status_code == 200
    except:
        return False

def is_my_device_online(ip="8.8.8.8"):
    """Checking is user can reach the internet"""
    import subprocess, platform

    # Pinging a server
    param = '-n' if platform.system().lower() == "windows" else '-c'
    command = ['ping', param, '1', ip]

    try:
        result = subprocess.run(command, capture_output=True, timeout=2)
        return result.returncode == 0
    except:
        return False

def is_service_online(host="api.github.com", port=443):
    """Check if the server is online as well"""
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False
