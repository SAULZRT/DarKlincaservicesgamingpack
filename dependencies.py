import subprocess
import sys
import os
import re
import urllib.request
import zipfile
import platform


def get_chrome_version():
    try:
        chrome_paths = [
            "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Users\\{}\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe".format(os.getenv('USERNAME')),
        ]
        
        for path in chrome_paths:
            if os.path.exists(path):
                result = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=5)
                version = result.stdout.strip().replace("Google Chrome ", "")
                return version.split(".")[0]
        return None
    except:
        return None


def download_chromedriver(version):
    try:
        url = f"https://googlechromelabs.github.io/chrome-for-testing/"
        response = urllib.request.urlopen(f"https://googlechromelabs.github.io/chrome-for-testing/known-good-versions.json")
        import json
        data = json.loads(response.read())
        
        versions = data.get("versions", [])
        matching_version = None
        
        for v in versions:
            if v["version"].startswith(f"{version}."):
                matching_version = v["version"]
                break
        
        if not matching_version:
            return None, None
        
        downloads = v.get("downloads", {})
        chromedriver_downloads = downloads.get("chromedriver", [])
        
        for download in chromedriver_downloads:
            if "win64" in download.get("platform", ""):
                return matching_version, download.get("url")
        
        return None, None
    except:
        return None, None


def install_chromedriver():
    chrome_version = get_chrome_version()
    
    if not chrome_version:
        return False, "Chrome no encontrado"
    
    version, download_url = download_chromedriver(chrome_version)
    
    if not download_url:
        return False, f"No se encontró ChromeDriver para Chrome {chrome_version}"
    
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        zip_path = os.path.join(current_dir, "chromedriver.zip")
        driver_path = os.path.join(current_dir, "chromedriver.exe")
        
        subprocess.run([sys.executable, "-m", "pip", "install", "webdriver-manager"], check=True)
        
        from webdriver_manager.chrome import ChromeDriverManager
        driver = ChromeDriverManager().install()
        
        import shutil
        shutil.copy(driver, driver_path)
        
        return True, f"ChromeDriver {version} instalado correctamente"
    except Exception as e:
        return False, f"Error al instalar ChromeDriver: {str(e)}"


def check_and_install_dependencies():
    required_packages = {
        'selenium': 'selenium',
        'bs4': 'beautifulsoup4'
    }
    
    missing_packages = []
    
    for import_name, pip_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(pip_name)
    
    return missing_packages


def install_packages(packages):
    try:
        for package in packages:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        return True
    except Exception as e:
        return False


def get_missing_packages_message(packages):
    msg = "Se necesitan instalar las siguientes dependencias:\n\n"
    for pkg in packages:
        msg += f"• {pkg}\n"
    msg += "\n¿Deseas instalarlas ahora?"
    return msg
