import os
import requests
from PyQt6.QtCore import QThread, pyqtSignal


class AutoSearcherThread(QThread):
    result_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, keyword: str, mode: str = "optimize"):
        super().__init__()
        self.keyword = keyword
        self.mode = mode
        self.api_key = os.getenv("SERPAPI_KEY") or "4b24c7cb07ae5eea786b0d106f0831c37113016c1de8f98fe1a850e462c4723a"

    def run(self):
        try:
            if self.mode == "optimize":
                result = self.optimize_search()
            elif self.mode == "related":
                result = self.find_related()
            elif self.mode == "trending":
                result = self.trending_search()
            else:
                result = "❌ Modo no válido"
            
            self.result_ready.emit(result)
        except Exception as e:
            self.error_occurred.emit(f"❌ Error: {str(e)}")

    def optimize_search(self):
        try:
            keywords = [self.keyword, f"{self.keyword} tutorial", f"{self.keyword} guía", 
                       f"{self.keyword} mejores prácticas", f"{self.keyword} 2024"]
            
            result_text = "🚀 **BÚSQUEDA OPTIMIZADA**\n"
            result_text += f"📌 Término Principal: {self.keyword}\n\n"
            
            all_results = []
            
            for idx, query in enumerate(keywords[:3], 1):
                try:
                    params = {"q": query, "api_key": self.api_key}
                    response = requests.get("https://serpapi.com/search", params=params, timeout=5)
                    data = response.json()
                    
                    if "organic_results" in data:
                        best = data["organic_results"][0]
                        all_results.append({
                            "query": query,
                            "title": best.get("title", ""),
                            "snippet": best.get("snippet", "")[:120],
                            "link": best.get("link", "")
                        })
                except:
                    pass
            
            for i, res in enumerate(all_results, 1):
                result_text += f"\n{i}. 🔎 {res['query']}\n"
                result_text += f"   ✅ {res['title']}\n"
                result_text += f"   📝 {res['snippet']}...\n"
                result_text += f"   🔗 {res['link']}\n"
            
            return result_text if all_results else "❌ Sin resultados optimizados"
            
        except Exception as e:
            return f"❌ Error en optimización: {str(e)}"

    def find_related(self):
        try:
            related_queries = [
                f"{self.keyword} vs alternativas",
                f"cómo {self.keyword}",
                f"{self.keyword} ventajas",
                f"{self.keyword} desventajas"
            ]
            
            result_text = "🔗 **BÚSQUEDAS RELACIONADAS**\n\n"
            
            for query in related_queries[:3]:
                try:
                    params = {"q": query, "api_key": self.api_key}
                    response = requests.get("https://serpapi.com/search", params=params, timeout=5)
                    data = response.json()
                    
                    if "organic_results" in data:
                        best = data["organic_results"][0]
                        title = best.get("title", "")[:80]
                        result_text += f"🔍 {query}\n   → {title}\n\n"
                except:
                    pass
            
            return result_text
            
        except Exception as e:
            return f"❌ Error: {str(e)}"

    def trending_search(self):
        try:
            result_text = "📈 **TÉRMINOS TRENDING**\n\n"
            
            trending = [f"{self.keyword} tendencia 2024", f"{self.keyword} popular"]
            
            for query in trending:
                try:
                    params = {"q": query, "api_key": self.api_key}
                    response = requests.get("https://serpapi.com/search", params=params, timeout=5)
                    data = response.json()
                    
                    if "organic_results" in data:
                        for idx, result in enumerate(data["organic_results"][:2], 1):
                            title = result.get("title", "")
                            result_text += f"⭐ {title}\n"
                except:
                    pass
            
            return result_text if "⭐" in result_text else "❌ Sin resultados trending"
            
        except Exception as e:
            return f"❌ Error: {str(e)}"
