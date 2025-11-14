import os
import requests
from PyQt6.QtCore import QThread, pyqtSignal


class SearchThread(QThread):
    result_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, query: str, api_key: str = None):
        super().__init__()
        self.query = query
        self.api_key = api_key or os.getenv("SERPAPI_KEY") or "4b24c7cb07ae5eea786b0d106f0831c37113016c1de8f98fe1a850e462c4723a"

    def run(self):
        try:
            params = {
                "q": self.query,
                "api_key": self.api_key
            }
            response = requests.get("https://serpapi.com/search", params=params, timeout=10)
            data = response.json()

            if "error" in data:
                self.error_occurred.emit(f"❌ Error SerpAPI: {data['error']}")
                return

            result_text = "🔍 **Resultados de Búsqueda**\n\n"

            if "answer_box" in data:
                answer = data["answer_box"]
                if "answer" in answer:
                    result_text += f"💡 **Respuesta Rápida:**\n{answer['answer']}\n\n"
                elif "snippet" in answer:
                    result_text += f"💡 **Snippet:**\n{answer['snippet']}\n\n"

            if "organic_results" in data:
                result_text += "📄 **Resultados:**\n"
                for idx, result in enumerate(data["organic_results"][:5], 1):
                    title = result.get("title", "Sin título")
                    snippet = result.get("snippet", "")[:150]
                    link = result.get("link", "")
                    result_text += f"\n{idx}. {title}\n   {snippet}...\n   🔗 {link}\n"

            if result_text == "🔍 **Resultados de Búsqueda**\n\n":
                result_text = "❌ No se encontraron resultados"

            self.result_ready.emit(result_text)

        except requests.exceptions.Timeout:
            self.error_occurred.emit("❌ Timeout en la búsqueda (>10s)")
        except requests.exceptions.ConnectionError:
            self.error_occurred.emit("❌ Error de conexión. Verifica tu internet")
        except Exception as e:
            self.error_occurred.emit(f"❌ Error: {str(e)}")


class SimpleSearcher:
    @staticmethod
    def search(query: str, api_key: str = None) -> str:
        api_key = api_key or os.getenv("SERPAPI_KEY") or "4b24c7cb07ae5eea786b0d106f0831c37113016c1de8f98fe1a850e462c4723a"

        try:
            params = {
                "q": query,
                "api_key": api_key
            }
            response = requests.get("https://serpapi.com/search", params=params, timeout=10)
            data = response.json()

            if "error" in data:
                return f"❌ Error: {data['error']}"

            result_text = "🔍 Resultados:\n\n"

            if "organic_results" in data:
                for idx, result in enumerate(data["organic_results"][:3], 1):
                    title = result.get("title", "")
                    snippet = result.get("snippet", "")[:100]
                    result_text += f"{idx}. {title}\n   {snippet}...\n\n"

            return result_text if result_text != "🔍 Resultados:\n\n" else "❌ Sin resultados"

        except Exception as e:
            return f"❌ Error: {str(e)}"
