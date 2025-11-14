from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from PyQt6.QtCore import QThread, pyqtSignal
import time
import re

try:
    from bs4 import BeautifulSoup
    HAS_BEAUTIFULSOUP = True
except ImportError:
    HAS_BEAUTIFULSOUP = False


class ChromeSearchThread(QThread):
    result_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, query: str):
        super().__init__()
        self.query = query

    def run(self):
        try:
            result = self.search_with_chrome()
            self.result_ready.emit(result)
        except Exception as e:
            self.error_occurred.emit(f"❌ Error Chrome: {str(e)}")

    def search_with_chrome(self):
        options = Options()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("--start-maximized")
        
        driver = None
        try:
            driver = webdriver.Chrome(options=options)
            
            search_url = f"https://www.google.com/search?q={self.query}"
            driver.get(search_url)
            
            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "g")))
            
            time.sleep(2)
            
            results = []
            search_results = driver.find_elements(By.CLASS_NAME, "g")
            
            for result in search_results[:8]:
                try:
                    title_elem = result.find_element(By.TAG_NAME, "h3")
                    title = title_elem.text
                    
                    link_elem = result.find_element(By.TAG_NAME, "a")
                    link = link_elem.get_attribute("href")
                    
                    snippet_elem = result.find_elements(By.CLASS_NAME, "VwiC3b")
                    snippet = snippet_elem[0].text if snippet_elem else "Sin descripción"
                    
                    if title and link and link.startswith("http"):
                        results.append({
                            "title": title,
                            "snippet": snippet[:120],
                            "link": link
                        })
                except:
                    continue
            
            if not results:
                return "❌ No se encontraron resultados en Google"
            
            result_text = f"🌐 **BÚSQUEDA CHROME - {self.query}**\n"
            result_text += f"📊 Resultados encontrados: {len(results)}\n\n"
            
            for idx, res in enumerate(results, 1):
                result_text += f"{idx}. {res['title']}\n"
                result_text += f"   📝 {res['snippet']}...\n"
                result_text += f"   🔗 {res['link'][:60]}...\n\n"
            
            return result_text
            
        finally:
            if driver:
                driver.quit()


class SimpleChomeSearcher:
    @staticmethod
    def search(query: str) -> str:
        try:
            options = Options()
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            driver = webdriver.Chrome(options=options)
            
            search_url = f"https://www.google.com/search?q={query}"
            driver.get(search_url)
            
            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "g")))
            
            time.sleep(1)
            
            results = []
            search_results = driver.find_elements(By.CLASS_NAME, "g")
            
            for result in search_results[:5]:
                try:
                    title_elem = result.find_element(By.TAG_NAME, "h3")
                    title = title_elem.text
                    
                    link_elem = result.find_element(By.TAG_NAME, "a")
                    link = link_elem.get_attribute("href")
                    
                    if title and link and link.startswith("http"):
                        results.append({"title": title, "link": link})
                except:
                    continue
            
            driver.quit()
            
            if not results:
                return "❌ Sin resultados"
            
            result_text = f"🌐 Resultados para: {query}\n\n"
            for idx, res in enumerate(results, 1):
                result_text += f"{idx}. {res['title']}\n   {res['link']}\n\n"
            
            return result_text
            
        except Exception as e:
            return f"❌ Error: {str(e)}"


class ChromeDeepSearchThread(QThread):
    result_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, query: str):
        super().__init__()
        self.query = query

    def run(self):
        try:
            result = self.deep_search()
            self.result_ready.emit(result)
        except Exception as e:
            self.error_occurred.emit(f"❌ Error Chrome: {str(e)}")

    def find_chrome(self):
        import os
        
        chrome_paths = [
            "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            "C:\\Users\\{}\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe".format(os.getenv('USERNAME')),
        ]
        
        for path in chrome_paths:
            if os.path.exists(path):
                return path
        return None
    
    def get_chrome_version(self, chrome_path):
        import subprocess
        try:
            result = subprocess.run([chrome_path, "--version"], capture_output=True, text=True, timeout=5)
            version = result.stdout.strip().replace("Google Chrome ", "")
            return version.split(".")[0]
        except:
            return None
    
    def find_chromedriver(self):
        import os
        current_dir = os.path.dirname(os.path.abspath(__file__))
        driver_path = os.path.join(current_dir, "chromedriver.exe")
        if os.path.exists(driver_path):
            return driver_path
        return None
    
    def deep_search(self):
        import subprocess
        import os
        
        chrome_path = self.find_chrome()
        
        if not chrome_path:
            return (
                "❌ **GOOGLE CHROME NO ENCONTRADO**\n\n"
                "Por favor instala Google Chrome desde:\n"
                "https://www.google.com/chrome\n\n"
                "Después de instalar, reinicia la aplicación."
            )
        
        chromedriver_path = self.find_chromedriver()
        chrome_version = self.get_chrome_version(chrome_path)
        
        if not chromedriver_path:
            msg = (
                "❌ **CHROMEDRIVER NO ENCONTRADO**\n\n"
                "Necesitas descargar ChromeDriver compatible:\n\n"
            )
            if chrome_version:
                msg += f"📌 Tu versión de Chrome: {chrome_version}\n\n"
                msg += f"1. Descarga ChromeDriver {chrome_version}.x desde:\n"
                msg += f"   https://googlechromelabs.github.io/chrome-for-testing/\n\n"
            else:
                msg += "1. Descarga ChromeDriver desde:\n"
                msg += "   https://googlechromelabs.github.io/chrome-for-testing/\n\n"
            
            msg += "2. Coloca 'chromedriver.exe' en la carpeta del proyecto\n"
            msg += "3. Reinicia la aplicación\n"
            return msg
        
        search_url = f"https://www.google.com/search?q={self.query.replace(' ', '+')}"
        
        try:
            subprocess.Popen([chrome_path, search_url])
            result_text = f"🌐 **CHROME ABIERTO**\n\n"
            result_text += f"🔍 Búsqueda: {self.query}\n"
            result_text += f"🔗 URL: {search_url}\n\n"
            result_text += f"✓ Chrome se abrió con la búsqueda"
            return result_text
        except Exception as e:
            return f"❌ Error al abrir Chrome: {str(e)}"
