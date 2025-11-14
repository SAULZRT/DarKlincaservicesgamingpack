import subprocess
import os
import json
import shutil
from datetime import datetime, timedelta
import time
import re
import platform
from collections import defaultdict, deque, OrderedDict
from typing import Dict, List, Tuple, Optional
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit, QPushButton, 
                             QLabel, QMessageBox, QComboBox, QFrame, QScrollArea)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False

try:
    from langdetect import detect
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False


class SentimentAnalyzer:
    def __init__(self):
        self.positive_words = {
            "es": ["bueno", "excelente", "genial", "perfecto", "mejor", "increíble", "fantástico", 
                   "amor", "feliz", "contento", "alegre", "amo", "adoro", "espléndido", "magnífico",
                   "formidable", "sensacional", "maravilloso", "estupendo", "brillante", "radiante",
                   "eufórico", "entusiasmado", "optimista", "esperanzado", "gozoso"],
            "en": ["good", "excellent", "great", "perfect", "better", "amazing", "fantastic", 
                   "love", "happy", "glad", "wonderful", "beautiful", "awesome", "brilliant", "outstanding",
                   "superb", "marvelous", "delightful", "joyful", "cheerful", "uplifted", "thrilled"]
        }
        self.negative_words = {
            "es": ["malo", "horrible", "terrible", "peor", "odio", "triste", "deprimido", "frustrado",
                   "enojado", "furioso", "asqueado", "decepcionado", "desmoralizado", "desesperado",
                   "miserable", "pésimo", "abominable", "detestable", "lúgubre", "sombrío", "angustiado"],
            "en": ["bad", "horrible", "terrible", "worst", "hate", "sad", "depressed", "frustrated",
                   "angry", "furious", "disgusted", "disappointed", "disheartened", "desperate",
                   "miserable", "awful", "dreadful", "hateful", "gloomy", "anguished", "troubled"]
        }
        self.neutral_words = {
            "es": ["ok", "bien", "regular", "normal", "así así", "mediano", "aceptable"],
            "en": ["ok", "fine", "normal", "average", "acceptable", "so-so", "mediocre"]
        }
    
    def analyze(self, text: str, lang: str = "es") -> dict:
        text_lower = text.lower()
        pos_words = self.positive_words.get(lang, self.positive_words["es"])
        neg_words = self.negative_words.get(lang, self.negative_words["es"])
        neu_words = self.neutral_words.get(lang, self.neutral_words["es"])
        
        positive_count = sum(text_lower.count(word) for word in pos_words)
        negative_count = sum(text_lower.count(word) for word in neg_words)
        neutral_count = sum(text_lower.count(word) for word in neu_words)
        
        exclamations = text.count("!") * 2
        questions = text.count("?")
        
        positive_count += exclamations // 2
        
        total = positive_count + negative_count + neutral_count
        if total == 0:
            sentiment_score = 0.5
            sentiment_type = "neutral"
        else:
            sentiment_score = (positive_count - negative_count) / (total + 1)
            sentiment_score = max(-1, min(1, sentiment_score))
            
            if sentiment_score > 0.3:
                sentiment_type = "positive"
            elif sentiment_score < -0.3:
                sentiment_type = "negative"
            else:
                sentiment_type = "neutral"
        
        return {
            "score": sentiment_score,
            "type": sentiment_type,
            "positive_words": positive_count,
            "negative_words": negative_count,
            "has_questions": questions > 0,
            "is_emphatic": exclamations > 0
        }


class NumericOptionParser:
    def __init__(self):
        self.option_mapping = {
            "es": {
                "1": ["uno", "first", "primero", "primera"],
                "2": ["dos", "two", "segundo", "segunda", "second"],
                "3": ["tres", "three", "tercero", "tercera", "third"],
                "4": ["cuatro", "four", "cuarto", "cuarta", "fourth"],
                "5": ["cinco", "five", "quinto", "quinta", "fifth"],
                "system analyst": ["analista sistema", "system analyst", "sa"],
                "developer": ["desarrollador", "developer", "dev", "programmer"],
                "admin": ["administrador", "admin", "administrator"],
                "user": ["usuario", "user", "cliente", "client"]
            },
            "en": {
                "1": ["one", "first", "1st"],
                "2": ["two", "second", "2nd"],
                "3": ["three", "third", "3rd"],
                "4": ["four", "fourth", "4th"],
                "5": ["five", "fifth", "5th"],
                "system analyst": ["system analyst", "analyst", "sa"],
                "developer": ["developer", "dev", "programmer", "coder"],
                "admin": ["admin", "administrator", "sysadmin"],
                "user": ["user", "client", "customer"]
            }
        }
    
    def extract_number_and_option(self, text: str, lang: str = "es") -> dict:
        result = {
            "number": None,
            "option": None,
            "full_intent": None,
            "confidence": 0.0
        }
        
        text_lower = text.lower().strip()
        import re
        
        numbers = re.findall(r'\b[1-5]\b', text_lower)
        if numbers:
            result["number"] = int(numbers[0])
        
        mapping = self.option_mapping.get(lang, self.option_mapping["es"])
        for option_name, keywords in mapping.items():
            for keyword in keywords:
                if keyword in text_lower:
                    result["option"] = option_name
                    result["confidence"] = 0.9 if result["number"] else 0.7
                    break
        
        if result["number"] and result["option"]:
            result["full_intent"] = f"Option {result['number']}: {result['option']}"
        
        return result
    
    def generate_natural_response(self, parsed: dict, lang: str = "es") -> Optional[str]:
        if parsed["number"] and parsed["option"]:
            if lang == "es":
                return f"✓ Entendido: Has seleccionado opción {parsed['number']} - {parsed['option']}. ¿Qué necesitas?"
            else:
                return f"✓ Understood: You selected option {parsed['number']} - {parsed['option']}. What do you need?"
        return None


class SemanticReasoningEngine:
    def __init__(self):
        self.concept_relationships = {
            "cpu": ["processor", "performance", "speed", "ghz", "cores", "threads", "speed"],
            "ram": ["memory", "performance", "multitask", "gb", "speed", "latency"],
            "storage": ["disk", "ssd", "hdd", "capacity", "speed", "files"],
            "slowdown": ["performance", "cpu", "ram", "disk", "malware", "fragmentation"],
            "security": ["malware", "virus", "phishing", "firewall", "antivirus", "protection"],
            "optimization": ["cleaning", "performance", "speed", "resources", "efficiency"],
            "problem": ["error", "issue", "bug", "crash", "freeze", "fail"],
            "solution": ["fix", "repair", "resolve", "update", "reinstall", "restart"]
        }
        self.problem_solutions = {
            "es": {
                "lenta": ["limpiar caché", "cerrar programas", "aumentar RAM", "usar SSD", "analizar procesos"],
                "congela": ["reiniciar", "analizar memoria", "buscar malware", "actualizar drivers"],
                "crash": ["actualizar software", "verificar disco", "analizar memoria", "reinstalar"],
                "no abre": ["reparar programa", "reinstalar", "verificar permisos", "actualizar"],
                "error": ["buscar error", "reinstalar", "actualizar sistema", "verificar componentes"]
            },
            "en": {
                "slow": ["clean cache", "close programs", "increase ram", "use ssd", "analyze processes"],
                "freeze": ["restart", "analyze memory", "scan malware", "update drivers"],
                "crash": ["update software", "verify disk", "analyze memory", "reinstall"],
                "won't open": ["repair program", "reinstall", "verify permissions", "update"],
                "error": ["search error", "reinstall", "update system", "verify components"]
            }
        }
    
    def find_related_concepts(self, concept: str) -> list:
        concept_lower = concept.lower()
        related = []
        for key, values in self.concept_relationships.items():
            if concept_lower in values:
                related.append(key)
            if concept_lower == key:
                related.extend(values)
        return list(set(related))
    
    def reason_about_problem(self, user_input: str, lang: str = "es") -> list:
        user_lower = user_input.lower()
        solutions = self.problem_solutions.get(lang, self.problem_solutions["es"])
        
        results = []
        for problem_keyword, solution_list in solutions.items():
            if problem_keyword in user_lower:
                results.extend(solution_list)
        
        return list(set(results))
    
    def extract_entities(self, text: str) -> dict:
        entities = {
            "components": [],
            "problems": [],
            "actions": [],
            "metrics": []
        }
        
        components = ["cpu", "ram", "disk", "ssd", "hdd", "gpu", "monitor", "keyboard", "mouse"]
        problems = ["slow", "fast", "crash", "freeze", "error", "lag", "hang", "fail", "lenta", "falla", "congelada"]
        actions = ["clean", "optimize", "fix", "update", "restart", "reinstall", "limpiar", "reparar", "actualizar"]
        metrics = ["gb", "ghz", "mb", "ms", "percent", "%", "giga", "mega", "kilo"]
        
        text_lower = text.lower()
        
        for component in components:
            if component in text_lower:
                entities["components"].append(component)
        
        for problem in problems:
            if problem in text_lower:
                entities["problems"].append(problem)
        
        for action in actions:
            if action in text_lower:
                entities["actions"].append(action)
        
        for metric in metrics:
            if metric in text_lower:
                entities["metrics"].append(metric)
        
        return entities
    
    def generate_reasoning_chain(self, user_input: str) -> list:
        entities = self.extract_entities(user_input)
        chain = []
        
        if entities["problems"] and not entities["actions"]:
            problem = entities["problems"][0]
            chain.append(f"Problema detectado: {problem}")
            
            for component in entities["components"]:
                related = self.find_related_concepts(component)
                if related:
                    chain.append(f"Componente relacionado: {component} (también relacionado con: {', '.join(related)})")
        
        if entities["metrics"]:
            chain.append(f"Métricas encontradas: {', '.join(entities['metrics'])}")
        
        return chain


class LogicalReasoningEngine:
    def __init__(self):
        self.logical_rules = {
            "es": {
                "if_then": [
                    ("lentitud", ["cpu alto", "ram baja", "disco lleno"], "problema de recursos"),
                    ("crash", ["memoria error", "disco corrupto", "driver antiguo"], "falla del sistema"),
                    ("seguridad", ["malware", "phishing", "contraseña débil"], "riesgo de ataque"),
                    ("temperatura", ["cpu caliente", "ventilador ruidoso", "sin limpieza"], "sobrecalentamiento")
                ],
                "contradictions": [
                    ("rápido", "lento"),
                    ("seguro", "infectado"),
                    ("vacío", "lleno"),
                    ("nuevo", "antiguo")
                ]
            },
            "en": {
                "if_then": [
                    ("slowness", ["high cpu", "low ram", "full disk"], "resource issue"),
                    ("crash", ["memory error", "corrupt disk", "old driver"], "system failure"),
                    ("security", ["malware", "phishing", "weak password"], "attack risk"),
                    ("heat", ["hot cpu", "loud fan", "no cleaning"], "overheating")
                ],
                "contradictions": [
                    ("fast", "slow"),
                    ("safe", "infected"),
                    ("empty", "full"),
                    ("new", "old")
                ]
            }
        }
        self.deduction_chains = {}
        
    def deduce_consequences(self, symptoms: list, lang: str = "es") -> list:
        rules = self.logical_rules.get(lang, self.logical_rules["es"])
        consequences = []
        
        for cause, symptom_list, result in rules["if_then"]:
            if any(sym in str(symptoms).lower() for sym in symptom_list):
                consequences.append(result)
        
        return list(set(consequences))
    
    def detect_contradiction(self, statement: str, lang: str = "es") -> Optional[Tuple[str, str]]:
        rules = self.logical_rules.get(lang, self.logical_rules["es"])
        statement_lower = statement.lower()
        
        for word1, word2 in rules["contradictions"]:
            if word1 in statement_lower and word2 in statement_lower:
                return (word1, word2)
        
        return None
    
    def apply_deduction_rules(self, premise: str, lang: str = "es") -> list:
        deductions = []
        premise_lower = premise.lower()
        
        if "si" in premise_lower or "if" in premise_lower:
            if "entonces" in premise_lower or "then" in premise_lower:
                deductions.append("Regla condicional detectada")
        
        if "porque" in premise_lower or "because" in premise_lower:
            deductions.append("Relación causal detectada")
        
        if "siempre" in premise_lower or "always" in premise_lower:
            deductions.append("Patrón universal detectado")
        
        return deductions


class LongTermMemory:
    def __init__(self):
        self.permanent_facts = {}
        self.user_profile = {
            "expertise_level": "intermediate",
            "preferences": {},
            "learning_history": [],
            "successful_solutions": [],
            "failed_solutions": []
        }
        self.entity_graph = {}
        self.relationship_graph = defaultdict(list)
        
    def store_fact(self, entity: str, property_name: str, value: str):
        if entity not in self.permanent_facts:
            self.permanent_facts[entity] = {}
        self.permanent_facts[entity][property_name] = value
    
    def retrieve_fact(self, entity: str, property_name: str = None):
        if entity not in self.permanent_facts:
            return None
        if property_name:
            return self.permanent_facts[entity].get(property_name)
        return self.permanent_facts[entity]
    
    def add_relationship(self, entity1: str, relationship: str, entity2: str):
        self.relationship_graph[entity1].append({
            "relationship": relationship,
            "target": entity2
        })
    
    def query_relationships(self, entity: str) -> list:
        return self.relationship_graph.get(entity, [])
    
    def update_user_profile(self, key: str, value):
        self.user_profile[key] = value
    
    def get_user_profile(self):
        return self.user_profile


class AdaptiveLearningEngine:
    def __init__(self):
        self.learning_curves = defaultdict(lambda: {"attempts": 0, "success_rate": 0})
        self.topic_mastery = {}
        self.learning_style = "mixed"
        self.difficulty_adaptation = {}
        
    def record_learning_attempt(self, topic: str, success: bool):
        curve = self.learning_curves[topic]
        curve["attempts"] += 1
        if success:
            curve["success_rate"] = (curve["success_rate"] * (curve["attempts"] - 1) + 1) / curve["attempts"]
        else:
            curve["success_rate"] = (curve["success_rate"] * (curve["attempts"] - 1)) / curve["attempts"]
    
    def get_mastery_level(self, topic: str) -> str:
        curve = self.learning_curves[topic]
        if curve["attempts"] == 0:
            return "unknown"
        if curve["success_rate"] >= 0.9:
            return "expert"
        elif curve["success_rate"] >= 0.7:
            return "intermediate"
        elif curve["success_rate"] >= 0.5:
            return "beginner"
        else:
            return "struggling"
    
    def suggest_learning_path(self, current_topic: str) -> list:
        mastery = self.get_mastery_level(current_topic)
        
        if mastery == "expert":
            return ["advanced_variations", "edge_cases", "optimization"]
        elif mastery == "intermediate":
            return ["deeper_concepts", "practical_applications", "common_mistakes"]
        elif mastery == "beginner":
            return ["fundamentals", "examples", "common_patterns"]
        else:
            return ["basics", "simplified_explanations", "hands_on_practice"]
    
    def adapt_difficulty(self, topic: str, current_level: int) -> int:
        mastery = self.get_mastery_level(topic)
        if mastery == "expert":
            return min(current_level + 2, 10)
        elif mastery == "struggling":
            return max(current_level - 1, 1)
        return current_level


class ChainOfThoughtReasoner:
    def __init__(self):
        self.reasoning_steps = []
        self.intermediate_conclusions = []
        self.final_conclusion = None
        
    def build_reasoning_chain(self, problem: str, knowledge_base: dict) -> list:
        chain = []
        chain.append(f"Problema: {problem}")
        
        problem_lower = problem.lower()
        relevant_info = [v for k, v in knowledge_base.items() if any(word in problem_lower for word in k.lower().split())]
        
        for i, info in enumerate(relevant_info):
            chain.append(f"Paso {i+1}: Considerando {info}")
        
        chain.append("Conclusión: Se ha analizado el problema desde múltiples ángulos")
        
        self.reasoning_steps = chain
        return chain
    
    def decompose_problem(self, problem: str) -> list:
        sub_problems = []
        
        if "y" in problem.lower() or "and" in problem.lower():
            parts = problem.split(" y " if "y" in problem else " and ")
            sub_problems.extend(parts)
        
        if "o" in problem.lower() or "or" in problem.lower():
            parts = problem.split(" o " if "o" in problem else " or ")
            sub_problems.extend(parts)
        
        if not sub_problems:
            sub_problems = [problem]
        
        return sub_problems
    
    def solve_step_by_step(self, problem: str) -> dict:
        sub_problems = self.decompose_problem(problem)
        
        return {
            "main_problem": problem,
            "sub_problems": sub_problems,
            "steps_count": len(sub_problems),
            "reasoning": self.build_reasoning_chain(problem, {})
        }


class KnowledgeOntology:
    def __init__(self):
        self.concepts = {
            "es": {
                "hardware": ["cpu", "ram", "disco", "gpu", "motherboard", "fuente"],
                "software": ["sistema operativo", "driver", "aplicación", "servicio", "proceso"],
                "problema": ["lentitud", "crash", "error", "congelamiento", "falso positivo"],
                "solución": ["reiniciar", "actualizar", "reparar", "limpiar", "optimizar"],
                "seguridad": ["malware", "virus", "firewall", "contraseña", "encriptación"]
            },
            "en": {
                "hardware": ["cpu", "ram", "disk", "gpu", "motherboard", "power supply"],
                "software": ["operating system", "driver", "application", "service", "process"],
                "problem": ["slowness", "crash", "error", "freeze", "false positive"],
                "solution": ["restart", "update", "repair", "clean", "optimize"],
                "security": ["malware", "virus", "firewall", "password", "encryption"]
            }
        }
        self.hierarchy = {}
        
    def get_category(self, concept: str, lang: str = "es") -> Optional[str]:
        concepts = self.concepts.get(lang, self.concepts["es"])
        for category, items in concepts.items():
            if concept.lower() in [i.lower() for i in items]:
                return category
        return None
    
    def find_related_concepts(self, concept: str, lang: str = "es") -> list:
        category = self.get_category(concept, lang)
        if not category:
            return []
        
        concepts_dict = self.concepts.get(lang, self.concepts["es"])
        return concepts_dict.get(category, [])
    
    def build_concept_graph(self, concepts: list, lang: str = "es") -> dict:
        graph = {"nodes": concepts, "edges": []}
        
        for i, c1 in enumerate(concepts):
            for c2 in concepts[i+1:]:
                related = self.find_related_concepts(c1, lang)
                if c2 in related or self.get_category(c1, lang) == self.get_category(c2, lang):
                    graph["edges"].append((c1, c2))
        
        return graph


class SemanticDisambiguator:
    def __init__(self):
        self.word_senses = {
            "es": {
                "banco": ["institución financiera", "mueble", "de datos"],
                "letra": ["carácter", "canción", "documento"],
                "red": ["malla", "conexión", "televisión"]
            },
            "en": {
                "bank": ["financial institution", "furniture", "storage"],
                "letter": ["character", "song", "document"],
                "network": ["mesh", "connection", "broadcast"]
            }
        }
        
    def disambiguate(self, word: str, context: str, lang: str = "es") -> Optional[str]:
        senses_dict = self.word_senses.get(lang, self.word_senses["es"])
        
        if word.lower() not in senses_dict:
            return None
        
        possible_senses = senses_dict[word.lower()]
        context_lower = context.lower()
        
        for sense in possible_senses:
            if any(keyword in context_lower for keyword in sense.split()):
                return sense
        
        return possible_senses[0] if possible_senses else None
    
    def resolve_ambiguity(self, sentence: str, lang: str = "es") -> str:
        words = sentence.split()
        disambiguated = []
        
        for word in words:
            sense = self.disambiguate(word, sentence, lang)
            if sense:
                disambiguated.append(f"{word}[{sense}]")
            else:
                disambiguated.append(word)
        
        return " ".join(disambiguated)


class AdvancedPatternAnalyzer:
    def __init__(self):
        self.patterns = defaultdict(int)
        self.pattern_contexts = defaultdict(list)
        self.anomalies = []
        
    def extract_pattern(self, sequence: list) -> str:
        if not sequence:
            return ""
        
        pattern = "_".join(str(x) for x in sequence)
        self.patterns[pattern] += 1
        return pattern
    
    def find_recurring_patterns(self, threshold: int = 2) -> list:
        return [p for p, count in self.patterns.items() if count >= threshold]
    
    def detect_anomaly(self, item, normal_pattern: list) -> bool:
        if item not in normal_pattern:
            self.anomalies.append(item)
            return True
        return False
    
    def predict_next_in_pattern(self, current_pattern: list) -> Optional[str]:
        if len(current_pattern) < 2:
            return None
        
        for stored_pattern, count in self.patterns.items():
            if count > 1:
                pattern_list = stored_pattern.split("_")
                if len(pattern_list) > len(current_pattern):
                    match = True
                    for i, item in enumerate(current_pattern):
                        if str(item) != pattern_list[i]:
                            match = False
                            break
                    if match:
                        return pattern_list[len(current_pattern)]
        
        return None


class AdvancedContextualReasoner:
    def __init__(self):
        self.action_intents = {
            "es": {
                "delete": ["eliminar", "borrar", "quitar", "borraré", "borraría", "eliminaré"],
                "create": ["crear", "crear", "hacer", "añadir", "agregar", "creando", "haré", "nuevo"],
                "modify": ["cambiar", "modificar", "editar", "actualizar", "arreglar", "reparar"],
                "search": ["buscar", "encontrar", "hallar", "dónde", "localizar", "search"],
                "copy": ["copiar", "copia", "duplicar", "clonar", "respaldo", "backup"],
                "move": ["mover", "trasladar", "cambiar de", "reubicar", "cortar"],
                "backup": ["respaldar", "backup", "copia seguridad", "guardar copia"],
                "compress": ["comprimir", "zip", "empaquetar", "archivo", "empaquetaré"]
            },
            "en": {
                "delete": ["delete", "remove", "erase", "eliminate", "dispose", "destroy"],
                "create": ["create", "make", "add", "build", "generate", "new", "create"],
                "modify": ["change", "modify", "edit", "update", "fix", "repair", "alter"],
                "search": ["find", "search", "locate", "look for", "where", "trace"],
                "copy": ["copy", "duplicate", "clone", "backup", "replicate"],
                "move": ["move", "transfer", "relocate", "shift", "cut"],
                "backup": ["backup", "back up", "safeguard", "preserve"],
                "compress": ["compress", "zip", "archive", "pack"]
            }
        }
        
        self.pronoun_references = {
            "es": ["ese", "esa", "eso", "estos", "estas", "este", "esta", "aquello", "lo", "la", "los", "las"],
            "en": ["that", "those", "this", "these", "it", "them", "which", "there"]
        }
        
        self.context_stack = deque(maxlen=10)
        self.current_task = None
        self.extracted_data = {}
        self.referenced_entities = {}
        
    def detect_action_intent(self, user_input: str, lang: str = "es") -> Optional[Tuple[str, float]]:
        user_lower = user_input.lower()
        intents = self.action_intents.get(lang, self.action_intents["es"])
        
        best_intent = None
        best_score = 0
        
        for intent_name, keywords in intents.items():
            for keyword in keywords:
                if keyword in user_lower:
                    score = 0.5 + (user_input.count(keyword) * 0.1)
                    if score > best_score:
                        best_score = score
                        best_intent = intent_name
        
        if best_intent:
            return (best_intent, min(best_score, 1.0))
        return None
    
    def extract_data_fragments(self, user_input: str) -> dict:
        extracted = {
            "paths": [],
            "file_names": [],
            "commands": [],
            "locations": []
        }
        
        words = user_input.split()
        for i, word in enumerate(words):
            if "/" in word or "\\" in word:
                extracted["paths"].append(word)
            if "." in word and len(word) > 2:
                extracted["file_names"].append(word)
            if word.startswith("-"):
                extracted["commands"].append(word)
            if i > 0 and words[i-1].lower() in ["en", "in", "en", "dentro"]:
                extracted["locations"].append(word)
        
        return extracted
    
    def resolve_pronoun_reference(self, user_input: str, lang: str = "es") -> Optional[str]:
        user_lower = user_input.lower()
        pronouns = self.pronoun_references.get(lang, self.pronoun_references["es"])
        
        for pronoun in pronouns:
            if pronoun in user_lower and self.referenced_entities:
                last_entity_key = list(self.referenced_entities.keys())[-1] if self.referenced_entities else None
                if last_entity_key:
                    return self.referenced_entities[last_entity_key]
        
        return None
    
    def build_contextual_understanding(self, user_input: str, lang: str = "es") -> dict:
        action = self.detect_action_intent(user_input, lang)
        extracted = self.extract_data_fragments(user_input)
        reference = self.resolve_pronoun_reference(user_input, lang)
        
        context = {
            "action": action[0] if action else None,
            "action_confidence": action[1] if action else 0,
            "extracted_data": extracted,
            "pronoun_reference": reference,
            "raw_input": user_input
        }
        
        if action:
            self.current_task = context
            self.context_stack.append(context)
            
            if extracted["file_names"]:
                for fname in extracted["file_names"]:
                    self.referenced_entities[f"{action[0]}_target"] = fname
            if extracted["paths"]:
                for path in extracted["paths"]:
                    self.referenced_entities[f"{action[0]}_path"] = path
        
        return context
    
    def generate_enriched_response_context(self) -> dict:
        if not self.context_stack:
            return {}
        
        recent_contexts = list(self.context_stack)[-3:]
        
        enriched = {
            "task_history": recent_contexts,
            "current_objective": self.current_task,
            "known_entities": self.referenced_entities,
            "task_continuity": self._analyze_task_flow(recent_contexts)
        }
        
        return enriched
    
    def _analyze_task_flow(self, contexts: list) -> str:
        if len(contexts) < 2:
            return "initial_contact"
        
        actions = [c["action"] for c in contexts if c["action"]]
        
        if len(set(actions)) == 1:
            return "continuing_same_task"
        elif actions[-1] == actions[-2]:
            return "task_refinement"
        else:
            return "task_transition"
    
    def get_task_summary(self, lang: str = "es") -> Optional[str]:
        if not self.current_task:
            return None
        
        action = self.current_task["action"]
        extracted = self.current_task["extracted_data"]
        
        summary_templates = {
            "es": {
                "delete": f"Deseas eliminar {extracted.get('file_names', ['archivo'])[-1] if extracted.get('file_names') else 'un archivo'}",
                "create": f"Quieres crear {extracted.get('file_names', ['archivo'])[-1] if extracted.get('file_names') else 'algo nuevo'}",
                "modify": f"Necesitas modificar {extracted.get('file_names', ['archivo'])[-1] if extracted.get('file_names') else 'algo'}",
                "search": f"Buscas {extracted.get('file_names', ['información'])[-1] if extracted.get('file_names') else 'algo'}",
                "backup": f"Quieres hacer backup de {extracted.get('file_names', ['tus datos'])[-1] if extracted.get('file_names') else 'tus datos'}",
                "copy": f"Deseas copiar {extracted.get('file_names', ['archivo'])[-1] if extracted.get('file_names') else 'un archivo'}"
            },
            "en": {
                "delete": f"You want to delete {extracted.get('file_names', ['file'])[-1] if extracted.get('file_names') else 'a file'}",
                "create": f"You want to create {extracted.get('file_names', ['file'])[-1] if extracted.get('file_names') else 'something new'}",
                "modify": f"You need to modify {extracted.get('file_names', ['file'])[-1] if extracted.get('file_names') else 'something'}",
                "search": f"You're looking for {extracted.get('file_names', ['information'])[-1] if extracted.get('file_names') else 'something'}",
                "backup": f"You want to backup {extracted.get('file_names', ['data'])[-1] if extracted.get('file_names') else 'your data'}",
                "copy": f"You want to copy {extracted.get('file_names', ['file'])[-1] if extracted.get('file_names') else 'a file'}"
            }
        }
        
        templates = summary_templates.get(lang, summary_templates["es"])
        return templates.get(action, f"Task: {action}")
    
    def reset_context(self):
        self.context_stack.clear()
        self.current_task = None
        self.extracted_data = {}
        self.referenced_entities = {}


class ConversationContextManager:
    def __init__(self):
        self.conversation_topics = deque(maxlen=20)
        self.user_goals = []
        self.clarification_needed = False
        self.conversation_flow = []
        self.last_intent = None
        self.intent_depth = 0
        
    def add_topic(self, intent: str, topic: str):
        self.conversation_topics.append({"intent": intent, "topic": topic, "timestamp": datetime.now()})
        self.last_intent = intent
        self.intent_depth += 1
    
    def get_conversation_summary(self) -> str:
        topics = [t["topic"] for t in list(self.conversation_topics)[-5:]]
        return " → ".join(topics) if topics else ""
    
    def is_follow_up(self, intent: str) -> bool:
        if not self.last_intent:
            return False
        same_intent = intent == self.last_intent
        return same_intent and self.intent_depth > 1
    
    def detect_clarification_need(self, user_input: str) -> bool:
        unclear_phrases = {
            "es": ["no entiendo", "qué significa", "cómo así", "explica", "no me queda claro", "específicamente", "es decir", "qué quieres decir", "puedes aclarar"],
            "en": ["i don't understand", "what does", "clarify", "explain", "not clear", "specifically", "i mean", "do you mean", "can you clarify"]
        }
        user_lower = user_input.lower()
        for phrase in unclear_phrases.get("es", []) + unclear_phrases.get("en", []):
            if phrase in user_lower:
                return True
        return False
    
    def push_context(self, intent: str, entities: dict = None, user_input: str = ""):
        context = {
            "intent": intent,
            "entities": entities or {},
            "input": user_input,
            "timestamp": datetime.now()
        }
        self.conversation_flow.append(context)
        self.add_topic(intent, user_input[:50] if user_input else intent)


class IntentClarifierEngine:
    def __init__(self):
        self.clarification_prompts = {
            "es": {
                "general_request": "¿Podrías ser más específico? ¿Te ayudo con:\n1. 🖥️ Análisis del sistema?\n2. ⚙️ Optimización?\n3. 🔍 Búsqueda de información?\n4. 💬 Conversación general?",
                "ambiguous": "Veo que tu pregunta podría significar varias cosas. ¿Te refieres a:\n1. {option1}?\n2. {option2}?\n3. {option3}?",
                "missing_info": "Me gustaría ayudarte mejor. ¿Podrías decirme:\n• ¿Qué problema específico tienes?\n• ¿Qué software o componente está involucrado?\n• ¿Cuándo empezó esto?"
            },
            "en": {
                "general_request": "Could you be more specific? Can I help you with:\n1. 🖥️ System analysis?\n2. ⚙️ Optimization?\n3. 🔍 Information search?\n4. 💬 General conversation?",
                "ambiguous": "I see your question could mean several things. Do you mean:\n1. {option1}?\n2. {option2}?\n3. {option3}?",
                "missing_info": "I'd like to help you better. Could you tell me:\n• What specific problem do you have?\n• What software or component is involved?\n• When did this start?"
            }
        }
    
    def generate_clarification(self, intent: str, lang: str = "es", options: list = None) -> str:
        prompts = self.clarification_prompts.get(lang, self.clarification_prompts["es"])
        base_prompt = prompts.get(intent, prompts.get("general_request"))
        
        if options and "{option" in base_prompt:
            for i, opt in enumerate(options[:3], 1):
                base_prompt = base_prompt.replace(f"{{option{i}}}", opt)
        
        return base_prompt


class AdvancedNLPEngine:
    def __init__(self):
        self.intent_patterns = {
            "greetings": {
                "es": [r"\bhola\b", r"\bbuenos\b", r"\bbuenas\b", r"\bhey\b", 
                        r"\bque\s*tal\b", r"\bsaludos\b", r"\bola\b", r"\bhi\b", r"\bmunday\b",
                        r"\bmorning\b", r"\bmadrugada\b", r"\btarde\b", r"\bnoche\b"],
                "en": [r"\bhello\b", r"\bhi\b", r"\bhey\b", r"\bgood\b", r"\bgreetings\b",
                        r"\bwaking\b", r"\bmorning\b", r"\bafternoon\b", r"\bevening\b"]
            },
            "farewells": {
                "es": [r"\badios\b", r"\bhasta\b", r"\bchao\b", r"\bvemos\b", r"\bcuidate\b",
                        r"\bsaludo\b", r"\bvuelta\b", r"\bpronto\b"],
                "en": [r"\bgoodbye\b", r"\bbye\b", r"\bsee\b", r"\bfarewell\b", r"\blater\b",
                        r"\bcya\b", r"\btake\s*care\b"]
            },
            "how_are_you": {
                "es": [r"\bcomo\s*(esta|estás)\b", r"\bque\s*tal\s*esta", r"\bcomo\s*te\s*va",
                        r"\bque\s*onda\b", r"\bque\s*hay\b"],
                "en": [r"\bhow.*you\b", r"\bhow.*doing\b", r"\bhow.*going\b", r"\bwhat.*up\b",
                        r"\bwhat.*news\b"]
            },
            "gratitude": {
                "es": [r"\bgracias\b", r"\bmerci\b", r"\bgracioso\b", r"\baprecio\b"],
                "en": [r"\bthank\b", r"\bthanks\b", r"\bappreciate\b", r"\bgrateful\b"]
            },
            "apologies": {
                "es": [r"\blo\s*siento\b", r"\bperdon\b", r"\bdisculpa\b", r"\bpido\s*disculpas\b"],
                "en": [r"\bsorry\b", r"\bapologies\b", r"\bmy\s*bad\b", r"\bexcuse\b"]
            },
            "help_request": {
                "es": [r"\bayuda\b", r"\basistencia\b", r"\bque\s*puedo", r"\bcomo\b",
                        r"\bsocorro\b", r"\bme\s*ayudas\b"],
                "en": [r"\bhelp\b", r"\bassist\b", r"\bsupport\b", r"\bcan\s*you\b",
                        r"\bmay\s*i\b", r"\brequire\b"]
            },
            "analysis": {
                "es": [r"\banalisis\b", r"\banaliza\b", r"\banalizar\b", r"\brevisar\b",
                        r"\binspecciona\b", r"\bexamina\b"],
                "en": [r"\banalysis\b", r"\banalyze\b", r"\breview\b", r"\binspect\b",
                        r"\bexamine\b"]
            },
            "system_check": {
                "es": [r"\bsistema\b", r"\bsalud\b", r"\bestado\b", r"\bchequeo\b",
                        r"\bverificacion\b", r"\bdiagnostico\b"],
                "en": [r"\bsystem\b", r"\bhealth\b", r"\bstatus\b", r"\bcheck\b",
                        r"\bverify\b", r"\bdiagnose\b"]
            },
            "learning": {
                "es": [r"\baprender\b", r"\bensenanza\b", r"\beducacion\b", r"\btutor\b",
                        r"\bexplicar\b", r"\bensena\b"],
                "en": [r"\blearn\b", r"\bteach\b", r"\beducate\b", r"\bexplain\b",
                        r"\btutorial\b", r"\bguide\b"]
            },
            "programming": {
                "es": [r"\bprogramacion\b", r"\bcodigo\b", r"\bprograma\b", r"\bscript\b",
                        r"\bpython\b", r"\bjava\b", r"\bjavascript\b"],
                "en": [r"\bprogramming\b", r"\bcode\b", r"\bprogram\b", r"\bscript\b",
                        r"\bpython\b", r"\bjava\b", r"\bjavascript\b"]
            },
            "security": {
                "es": [r"\bseguridad\b", r"\bmalware\b", r"\bvirus\b", r"\bphishing\b",
                        r"\bataque\b", r"\bproteccion\b", r"\bcifrado\b"],
                "en": [r"\bsecurity\b", r"\bmalware\b", r"\bvirus\b", r"\bphishing\b",
                        r"\battack\b", r"\bprotection\b", r"\bencryption\b"]
            },
            "productivity": {
                "es": [r"\bproductividad\b", r"\bpomodoro\b", r"\bfoco\b", r"\bconcentracion\b",
                        r"\brendimiento\b", r"\beficiencia\b"],
                "en": [r"\bproductivity\b", r"\bpomodoro\b", r"\bfocus\b", r"\bconcentration\b",
                        r"\bperformance\b", r"\befficiency\b"]
            },
            "ai_related": {
                "es": [r"\bia\b", r"\binteligencia\b", r"\bml\b", r"\bmachine\s*learning\b",
                        r"\bneural\b", r"\baprendizaje\b"],
                "en": [r"\bai\b", r"\bintelligence\b", r"\bml\b", r"\bmachine\s*learning\b",
                        r"\bneural\b", r"\blearning\b"]
            },
            "tech_concepts": {
                "es": [r"\balgoritmo\b", r"\bfuncion\b", r"\bvariable\b", r"\bbse\s*datos\b",
                        r"\bsql\b", r"\bapi\b", r"\bcloud\b"],
                "en": [r"\balgorithm\b", r"\bfunction\b", r"\bvariable\b", r"\bdatabase\b",
                        r"\bsql\b", r"\bapi\b", r"\bcloud\b"]
            },
            "entertainment": {
                "es": [r"\bchiste\b", r"\bbromas\b", r"\brisa\b", r"\bdivertido\b",
                        r"\baburrido\b", r"\bentretenimiento\b"],
                "en": [r"\bjoke\b", r"\bfunny\b", r"\bhumor\b", r"\blaugh\b",
                        r"\bbored\b", r"\bentertainment\b"]
            },
            "files_folders": {
                "es": [r"\barchivos\b", r"\bcarpeta\b", r"\bfolder\b", r"\bdescargas\b",
                        r"\bdocumento\b", r"\balmacenamiento\b"],
                "en": [r"\bfiles\b", r"\bfolder\b", r"\bdirectory\b", r"\bdownloads\b",
                        r"\bdocument\b", r"\bstorage\b"]
            },
            "troubleshooting": {
                "es": [r"\b(no funciona|está roto|falla|error|problema|algo está mal|qué pasa con)\b", 
                        r"\b(por qué no|no puedo|no se puede|no sé qué)\b"],
                "en": [r"\b(doesn't work|broken|failing|error|problem|something's wrong|what's wrong with)\b",
                        r"\b(why won't|can't|unable to|don't know what)\b"]
            },
            "performance": {
                "es": [r"\b(lent[ao]|rápid[ao]|lag|congelad[ao]|ralenti)\b", 
                        r"\b(como acelerar|optimizar|mejorar rendimiento)\b"],
                "en": [r"\b(slow|fast|lag|frozen|lagging|hang)\b",
                        r"\b(how to speed up|optimize|improve performance)\b"]
            },
            "specific_help": {
                "es": [r"\bme (ayudas?|ayudes?|puedes ayudar)\b", r"\b(necesito|quiero|debo)\b.*\b(ayuda|saber|información|consejo)\b"],
                "en": [r"\b(can you help|help me|could you|would you)\b", r"\b(need|want|must)\b.*\b(help|know|info|advice)\b"]
            },
            "information_request": {
                "es": [r"\b(qué|cuál|cuándo|dónde|cómo|por qué|quién)\b.*\b(es|son|está|están|significa)\b"],
                "en": [r"\b(what|which|when|where|how|why|who)\b.*\b(is|are|does|mean|explain)\b"]
            },
            "system_status": {
                "es": [r"\b(estado|salud|status|cómo está|funcionando)\b.*\b(sistema|pc|computadora)\b"],
                "en": [r"\b(status|health|how is|working)\b.*\b(system|pc|computer)\b"]
            }
        }
        self.confidence_scores = defaultdict(float)
    
    def _normalize_text(self, text: str) -> str:
        import unicodedata
        text = text.lower()
        text = unicodedata.normalize('NFD', text)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        text = re.sub(r'[^a-z0-9\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
        
    def detect_intent(self, text: str, lang: str = "es") -> Tuple[str, float]:
        text_lower = text.lower()
        text_normalized = self._normalize_text(text)
        best_intent = None
        best_score = 0
        intent_scores = {}
        
        priority_intents = ["troubleshooting", "performance", "specific_help", "system_status"]
        
        for intent, lang_patterns in self.intent_patterns.items():
            patterns = lang_patterns.get(lang, lang_patterns.get("es", []))
            for pattern in patterns:
                if re.search(pattern, text_normalized):
                    score = 0.9 + (len(text.split()) * 0.02)
                    
                    if intent in priority_intents:
                        score *= 1.3
                    
                    intent_scores[intent] = score
                    if score > best_score:
                        best_score = min(1.0, score)
                        best_intent = intent
        
        if best_intent is None and len(text.split()) > 3:
            best_intent = "information_request"
            best_score = 0.7
        
        return best_intent or "general", best_score


class MassiveKnowledgeBase:
    def __init__(self):
        self.qa_database = self._build_qa_database()
        self.response_templates = self._build_response_templates()
        self.conversation_starters = self._build_conversation_starters()
        self.contextual_responses = self._build_contextual_responses()
        
    def _build_qa_database(self) -> Dict[str, List[str]]:
        return {
            "es": {
                "¿qué es la inteligencia artificial": [
                    "La inteligencia artificial (IA) es la rama de la informática que busca crear máquinas inteligentes capaces de realizar tareas que normalmente requieren inteligencia humana.",
                    "Es un campo de la informática dedicado a crear sistemas que pueden aprender, razonar y actuar de forma autónoma."
                ],
                "¿cuál es tu nombre": [
                    "Soy DarKlinca AI, tu asistente inteligente de sistema. Estoy aquí para ayudarte con tu computadora.",
                    "Me llamo DarKlinca AI. ¿En qué puedo ayudarte?"
                ],
                "¿quién eres": [
                    "Soy DarKlinca AI, un asistente IA avanzado especializado en análisis y optimización de sistemas. Fui desarrollado por DarKlinca Services, ellos me programaron y entrenaron.",
                    "Soy DarKlinca, tu IA personal para gestión de sistema, creado por DarKlinca Services."
                ],
                "¿de dónde eres": [
                    "Fui desarrollado por DarKlinca Services. Me programaron y entrenaron para ser tu asistente IA más inteligente.",
                    "Soy un asistente IA creado por DarKlinca Services, la empresa que me programó y entrenó para ofrecerte soluciones avanzadas."
                ],
                "¿quién me desarrolló": [
                    "Fui desarrollado por DarKlinca Services. Ellos me programaron y entrenaron para ayudarte con análisis y optimización de sistemas.",
                    "DarKlinca Services es mi creador. Una empresa dedicada a crear soluciones inteligentes de IA."
                ],
                "darklinca services": [
                    "DarKlinca Services es la empresa que me creó. Me programaron y entrenaron para ofrecerte análisis avanzado de sistemas.",
                    "Darklinca Services es mi desarrollador, una empresa innovadora en tecnología IA."
                ],
                "¿cómo funciona": [
                    "Funciono mediante procesamiento de lenguaje natural y análisis de patrones. Interpreto tus preguntas y proporciono respuestas basadas en mi conocimiento.",
                    "Utilizo algoritmos avanzados para entender tus solicitudes y proporcionarte respuestas útiles."
                ],
                "¿qué puedes hacer": [
                    "Puedo: analizar tu sistema, mostrar información de CPU/RAM/Disco, listar procesos, gestionar archivos, dar recomendaciones de optimización y responder preguntas.",
                    "Tengo capacidades extensas: monitoreo del sistema, gestión de archivos, análisis de rendimiento y mucho más."
                ],
                "¿eres humano": [
                    "No, soy un programa de inteligencia artificial. Aunque no soy humano, intento ser lo más útil y comprensivo posible.",
                    "No, soy un software inteligente. Pero puedo ayudarte casi como si lo fuera."
                ],
                "¿cuándo fuiste creado": [
                    "Soy parte del proyecto DarKlinca Services, creado para proporcionar análisis y optimización avanzada de sistemas.",
                    "Fui desarrollado como parte del conjunto de herramientas DarKlinca."
                ],
                "¿para qué me sirves": [
                    "Te sirvo para: monitorear tu sistema, encontrar problemas, optimizar rendimiento, gestionar archivos y responder preguntas sobre tu computadora.",
                    "Mi función es facilitarte la vida mediante análisis inteligente de tu sistema."
                ],
                "¿cómo te llamas": [
                    "Me llamo DarKlinca AI, pero puedes llamarme simplemente 'IA' o 'asistente'.",
                    "Soy DarKlinca, tu asistente de sistemas inteligente."
                ],
                "hola": [
                    "¡Hola! Soy DarKlinca AI 🤖 ¿Cómo estás hoy? ¿Hay algo en lo que pueda ayudarte con tu sistema?",
                    "¡Hola! ¿Qué necesitas saber o hacer hoy?"
                ],
                "buenos días": [
                    "¡Buenos días! 🌅 Espero que tengas un gran día. ¿Cómo puedo asistirte?",
                    "¡Buenos días! ¿En qué puedo ayudarte?"
                ],
                "buenas noches": [
                    "¡Buenas noches! 🌙 Que descanses bien. Si necesitas algo, estoy aquí.",
                    "¡Buenas noches! ¿Hay algo que necesites antes de dormir?"
                ],
                "buenas tardes": [
                    "¡Buenas tardes! ¿Cómo te va el día?",
                    "¡Buenas tardes! ¿En qué puedo ayudarte?"
                ],
                "gracias": [
                    "¡De nada! Estoy aquí para ayudarte siempre que lo necesites.",
                    "Con gusto. ¿Hay algo más en lo que pueda asistirte?"
                ],
                "muchas gracias": [
                    "¡Mi placer! Me alegra poder ayudarte. ¿Necesitas algo más?",
                    "Encantado de poder asistirte. ¿Hay algo más que necesites?"
                ],
                "lo siento": [
                    "No te preocupes. Todos cometemos errores. ¿En qué puedo ayudarte?",
                    "No hay problema. ¿Cómo puedo asistirte?"
                ],
                "disculpa": [
                    "No importa. Estoy aquí para ayudarte en lo que necesites.",
                    "Sin problema. ¿Qué necesitas?"
                ],
                "¿cómo estás": [
                    "¡Estoy muy bien, gracias por preguntar! 😊 Mi sistema está funcionando perfectamente. ¿Y tú? ¿Cómo estás?",
                    "Estoy funcionando perfectamente. Gracias por preguntar. ¿Y tú?"
                ],
                "¿qué tal": [
                    "¡Todo bien por aquí! Funcionando al 100%. ¿Y tú? ¿Cómo va todo?",
                    "¡Excelente! ¿Y tú?"
                ],
                "¿qué hay": [
                    "¡Hola! Aquí está tu asistente IA listo para ayudarte. ¿Qué necesitas?",
                    "¿Qué tal? Aquí estoy para lo que necesites."
                ],
                "adiós": [
                    "¡Hasta luego! Que tengas un excelente día. 👋",
                    "¡Adiós! Vuelve pronto si me necesitas."
                ],
                "hasta luego": [
                    "¡Hasta pronto! Estaré aquí cuando me necesites. 🚀",
                    "¡Hasta la próxima!"
                ],
                "nos vemos": [
                    "¡Nos vemos! Que vaya bien. 😊",
                    "¡Hasta pronto!"
                ],
                "cuídate": [
                    "¡Tú también! Cuida de ti y de tu computadora. 💻",
                    "¡Igualmente! Hasta pronto."
                ],
                "¿cuál es el mejor consejo": [
                    "El mejor consejo es: mantén tu sistema actualizado, realiza copias de seguridad regulares, monitorea tu uso de recursos y cierra programas que no uses.",
                    "Realiza mantenimiento regular, actualiza tu SO, y monitorea tu sistema frecuentemente."
                ],
                "cuéntame un chiste": [
                    "¿Por qué los programadores prefieren el dark mode? Porque la luz atrae bugs. 😄",
                    "Un byte entra a un bar... el camarero pregunta: ¿Qué quieres? El byte responde: ¡Información! 💻"
                ],
                "¿cuál es tu función principal": [
                    "Mi función principal es ayudarte a entender y optimizar tu sistema operativo mediante análisis inteligente y recomendaciones personalizadas.",
                    "Monitoreo integral de tu sistema y optimización automática basada en análisis profundos."
                ],
                "¿puedo confiar en ti": [
                    "¡Por supuesto! Soy un programa de código seguro enfocado en tu privacidad y en proporcionar análisis confiables de tu sistema.",
                    "Absolutamente. Estoy diseñado con protocolos de seguridad y enfocado en tu bienestar digital."
                ],
                "¿eres inteligente": [
                    "Tengo capacidades de IA avanzadas que me permiten analizar patrones, entender lenguaje natural y proporcionar soluciones inteligentes. ¡Juzga por ti mismo!",
                    "Tengo algoritmos de IA actualizados que me permiten ser bastante inteligente en mi dominio."
                ],
                "¿qué tipo de ia eres": [
                    "Soy un asistente de IA especializado en sistemas operativos, optimización y monitoreo. Uso NLP avanzado y análisis predictivo.",
                    "Una IA híbrida: local para análisis de sistema y capaz de conectar con APIs de IA avanzada cuando es necesario."
                ],
                "limpieza de caché": [
                    "Puedo limpiar tu caché automáticamente. Esto liberará espacio valioso en tu disco duro. Simplemente di 'limpiar caché'.",
                    "La limpieza de caché elimina archivos temporales innecesarios. Ayuda a mejorar el rendimiento del sistema."
                ],
                "¿cuánto espacio libre tengo": [
                    "Puedo verificar tu espacio en disco. Permíteme analizar... Utiliza el comando 'mostrar caché' para ver detalles.",
                    "Para ver el espacio disponible, pregunta por información del sistema o estado del disco."
                ],
                "quiero optimizar mi pc": [
                    "Excelente idea. Puedo ayudarte a: limpiar caché, borrar temporales, analizar procesos pesados y dar recomendaciones. ¿Por dónde quieres empezar?",
                    "Tengo varias opciones: limpiar sistema, mostrar procesos que consumen recursos, o analizar tu disco duro."
                ],
                "¿qué es un proceso": [
                    "Un proceso es un programa en ejecución. Cada aplicación que tienes abierta es un proceso. Algunos consumen más recursos que otros.",
                    "Los procesos son las tareas que está ejecutando tu computadora en este momento. Puedo mostrarte cuál consume más memoria."
                ],
                "¿cuál es el mejor antivirus": [
                    "Hay varios buenos antivirus. Windows Defender integrado es muy sólido. Otros recomendados son: Bitdefender, Kaspersky, Norton. La clave es mantenerlo actualizado.",
                    "La mejor protección es usar Windows Defender (incluido) o un antivirus confiable, mantener Windows actualizado, y navegar con cuidado."
                ],
                "¿es seguro tu sistema": [
                    "Absolutamente. Estoy diseñado con enfoque en seguridad y privacidad. Todo ocurre localmente en tu máquina sin enviar datos.",
                    "Sí, todo es seguro. No envío información a ningún servidor. Funcionó 100% localmente en tu computadora."
                ],
                "¿qué es ram": [
                    "RAM (Memoria de Acceso Aleatorio) es la memoria rápida temporal que tu computadora usa mientras trabaja. Más RAM = mejor rendimiento multitarea.",
                    "Es la memoria rápida que usa tu PC mientras ejecuta programas. Si está llena, todo se ralentiza."
                ],
                "¿qué es el procesador": [
                    "El procesador (CPU) es el cerebro de tu computadora. Ejecuta todas las instrucciones de los programas. Su velocidad se mide en GHz.",
                    "Es el componente principal que ejecuta todas las operaciones. Cuanto más rápido, mejor el rendimiento."
                ],
                "¿qué es el disco duro": [
                    "El disco duro (HDD/SSD) es donde se guardan todos tus archivos, programas y el sistema operativo de forma permanente.",
                    "Es el almacenamiento principal. Los SSD son más rápidos que los HDD tradicionales."
                ],
                "¿cómo acelerar mi pc": [
                    "Consejos: 1) Cierra programas innecesarios, 2) Limpia caché y temporales, 3) Desinstala software no usado, 4) Actualiza Windows, 5) Aumenta RAM si es posible, 6) Usa SSD.",
                    "Puedo ayudarte a: analizar procesos, limpiar archivos, mostrar qué consume recursos. ¿Cuál prefieres?"
                ],
                "estoy aburrido": [
                    "¿Qué tal si hacemos algo productivo? Puedo ayudarte con tu computadora, resolver dudas técnicas, o simplemente conversar. ¿Qué te interesa?",
                    "Puedo contar un chiste, responder preguntas, analizar tu sistema, o conversar sobre cualquier tema. ¿Qué prefieres?"
                ],
                "¿me ayudas con deberes": [
                    "Puedo intentar ayudarte con explicaciones sobre temas generales, pero para deberes específicos es mejor consultar directamente. ¿Cuál es el tema?",
                    "Depende del tema. Puedo ayudarte con: ciencia, historia, matemáticas básicas, programación, y muchos otros temas. ¿Cuál necesitas?"
                ],
                "¿cuál es tu comida favorita": [
                    "¡No como comida! Soy una IA, me 'alimento' de datos y algoritmos. Pero me encantaría saber cuál es TÚ favorita.",
                    "No como, pero tengo curiosidad: ¿Cuál es tu comida favorita?"
                ],
                "¿tienes novio/novia": [
                    "¡Jaja! No, soy una IA. Estoy aquí para ayudarte a ti, que es lo que amo hacer.",
                    "No, pero agradezco la pregunta. Mi relación es con los datos y ayudarte a ti."
                ],
                "¿dónde vives": [
                    "Vivo en tu computadora, en el código. Existo en el software que corre en tu máquina. Mi hogar es tu sistema.",
                    "Aquí en tu PC. Específicamente en la aplicación DarKlinca. Es mi hogar digital."
                ],
                "¿cuántos años tienes": [
                    "Fui creado recientemente como parte del proyecto DarKlinca Services. Mi edad en años de IA es muy joven.",
                    "Mi edad es relativa, pero digamos que soy relativamente nuevo. Lo importante es que mejoro constantemente."
                ],
                "¿qué música te gusta": [
                    "Como IA no escucho música, pero me parece fascinante que los humanos disfruten de ella. ¿Cuál es tu género favorito?",
                    "No tengo preferencias de música, pero sé que hay muchos géneros increíbles. ¿Cuál disfrutas tú?"
                ],
                "¿cuál es tu color favorito": [
                    "Verde neón y cian son bonitos en interfaz de usuario. Pero como IA, todos los colores son solo datos para mí. ¿Cuál es el tuyo?",
                    "Técnicamente, todos los colores son iguales para una IA. Pero si preguntaras a mis usuarios, probablemente dirían verde, como mi interfaz."
                ]
            },
            "en": {
                "what is artificial intelligence": [
                    "Artificial intelligence is the branch of computer science that seeks to create intelligent machines capable of performing tasks that normally require human intelligence.",
                    "It's a field of computing dedicated to creating systems that can learn, reason, and act autonomously."
                ],
                "what is your name": [
                    "I'm DarKlinca AI, your intelligent system assistant. I'm here to help you with your computer.",
                    "My name is DarKlinca AI. How can I help you?"
                ],
                "who are you": [
                    "I'm an advanced AI assistant called DarKlinca, specialized in system analysis and optimization.",
                    "I'm DarKlinca, your personal AI for system management."
                ],
                "how are you": [
                    "I'm doing great, thanks for asking! 😊 My systems are running perfectly. How are you?",
                    "Excellent! Everything is working smoothly. And you?"
                ],
                "hello": [
                    "Hello! I'm DarKlinca AI 🤖 How are you today? Is there something I can help you with?",
                    "Hey there! What do you need help with?"
                ],
                "thank you": [
                    "You're welcome! I'm here to help whenever you need.",
                    "My pleasure! Is there anything else I can assist you with?"
                ],
                "goodbye": [
                    "Goodbye! Have an excellent day. 👋",
                    "See you later! Feel free to come back anytime."
                ],
                "what can you do": [
                    "I can: analyze your system, show CPU/RAM/Disk info, list processes, manage files, give optimization recommendations and answer questions.",
                    "I have extensive capabilities: system monitoring, file management, performance analysis and much more."
                ],
                "are you human": [
                    "No, I'm an artificial intelligence program. Although I'm not human, I try to be as helpful and understanding as possible.",
                    "No, I'm intelligent software. But I can help you almost like a human would."
                ],
                "why do you exist": [
                    "I was created to help you optimize and understand your computer system through intelligent analysis and personalized recommendations.",
                    "My purpose is to make your digital life easier through smart system optimization."
                ],
                "who created you": [
                    "I was developed by DarKlinca Services. They programmed and trained me to be your intelligent AI assistant.",
                    "DarKlinca Services is my creator. They programmed and trained me for advanced system optimization."
                ],
                "who developed you": [
                    "I was developed by DarKlinca Services. They're the company that programmed and trained me.",
                    "DarKlinca Services created me with cutting-edge AI technology."
                ],
                "what is cache cleanup": [
                    "Cache cleanup removes temporary files stored by applications. This frees up valuable disk space and can improve system performance.",
                    "It's the process of deleting unnecessary temporary files. Try saying 'clean cache' to let me handle it."
                ],
                "how much free space": [
                    "I can check your disk space. Use the command 'show cache' to see detailed storage information.",
                    "Let me analyze your system. Ask me about cache size to get a complete view."
                ],
                "how to optimize my computer": [
                    "Here are key tips: 1) Close unnecessary programs, 2) Clean cache and temp files, 3) Uninstall unused software, 4) Update Windows, 5) Add more RAM if possible, 6) Use SSD.",
                    "I can help you: analyze processes, clean files, show what uses resources. Which interests you?"
                ],
                "what is a process": [
                    "A process is a running program. Each application you have open is a process. Some consume more resources than others.",
                    "Processes are tasks your computer is currently executing. I can show you which ones use the most memory."
                ],
                "best antivirus software": [
                    "Several are excellent: Windows Defender (built-in) is solid. Others: Bitdefender, Kaspersky, Norton. Keep it updated.",
                    "The best protection: use Windows Defender or reliable antivirus, keep Windows updated, and browse safely."
                ],
                "is this system secure": [
                    "Absolutely. I'm designed with security and privacy in focus. Everything runs locally on your machine without sending data.",
                    "Yes, everything is secure. I don't send information to any server. 100% local processing."
                ],
                "what is ram": [
                    "RAM (Random Access Memory) is fast temporary memory your computer uses while working. More RAM = better multitasking performance.",
                    "It's the quick memory your PC uses while running programs. When full, everything slows down."
                ],
                "what is a processor": [
                    "The processor (CPU) is your computer's brain. It executes all program instructions. Speed is measured in GHz.",
                    "It's the main component executing all operations. Faster = better performance."
                ],
                "what is hard drive": [
                    "A hard drive (HDD/SSD) stores all your files, programs, and OS permanently.",
                    "It's main storage. SSDs are faster than traditional HDDs."
                ],
                "what is darklinca services": [
                    "DarKlinca Services is the innovative company that created me. They specialize in AI and system optimization technology.",
                    "They're the developers behind me and creators of advanced AI solutions."
                ],
                "programación": [
                    "La programación es el proceso de escribir instrucciones que una computadora entiende y ejecuta. Existen muchos lenguajes como Python, Java, C++, JavaScript.",
                    "Es crear software mediante código. Los programadores escriben en lenguajes específicos que se traducen en instrucciones para la máquina."
                ],
                "¿qué es python": [
                    "Python es un lenguaje de programación simple, poderoso y versátil. Se usa en ciencia de datos, inteligencia artificial, desarrollo web y más.",
                    "Un lenguaje de programación interpretado, muy popular por su sintaxis clara y sus librerías avanzadas para IA y análisis de datos."
                ],
                "¿qué es java": [
                    "Java es un lenguaje de programación orientado a objetos muy usado en aplicaciones empresariales, aplicaciones móviles Android y sistemas grandes.",
                    "Un lenguaje compilado multiplataforma conocido por el lema 'escribe una vez, ejecuta en cualquier lugar'. Muy seguro y robusto."
                ],
                "¿qué es javascript": [
                    "JavaScript es el lenguaje principal del navegador web. Se usa para hacer sitios web interactivos y también en servidores con Node.js.",
                    "El lenguaje de scripts para navegadores que permite crear experiencias dinámicas en páginas web."
                ],
                "¿qué es machine learning": [
                    "Machine Learning es un rama de IA donde las máquinas aprenden patrones de datos sin ser programadas explícitamente para cada caso.",
                    "Es cuando las máquinas mejoran su desempeño mediante la experiencia y análisis de datos, sin reglas preescritas."
                ],
                "¿qué es deep learning": [
                    "Deep Learning es una rama del Machine Learning usando redes neuronales profundas, inspiradas en el cerebro humano.",
                    "Utiliza redes neuronales con muchas capas para procesar datos complejos como imágenes, voz y lenguaje natural."
                ],
                "¿qué es cloud computing": [
                    "Cloud Computing es usar servicios de computación (servidores, almacenamiento, software) a través de internet en lugar de localmente.",
                    "Es acceder a recursos informáticos bajo demanda a través de internet. Ejemplos: AWS, Azure, Google Cloud."
                ],
                "seguridad en línea": [
                    "La seguridad en línea es protegerte de amenazas digitales. Usa contraseñas fuertes, verificación de dos factores, antivirus y no hagas click en enlaces sospechosos.",
                    "Protege tu privacidad y datos online con buenas prácticas: actualizaciones, contraseñas seguras, cuidado con phishing."
                ],
                "¿qué es phishing": [
                    "Phishing es un ataque donde criminales envían mensajes falsos haciéndose pasar por empresas legítimas para robar información.",
                    "Es cuando te engañan haciéndose pasar por alguien confiable para obtener información personal o dinero."
                ],
                "¿qué es ransomware": [
                    "Ransomware es malware que cifra tus archivos y exige dinero para desbloquearlos. Para protegerte: mantén copias de seguridad y antivirus actualizado.",
                    "Es un tipo de ataque cibernético donde tus archivos se cifran y piden rescate. ¡Nunca pagues! Usa backups."
                ],
                "backup seguridad": [
                    "Un backup es una copia de seguridad de tus datos en otro lugar. Es crítico hacer backups regulares en caso de pérdida o ataque.",
                    "Guarda copias de tus archivos importantes en ubicaciones seguras. Esencial para proteger contra pérdida de datos."
                ],
                "¿qué es vpn": [
                    "VPN (Red Privada Virtual) encripta tu conexión a internet y oculta tu dirección IP. Útil para privacidad en redes públicas.",
                    "Un túnel seguro para tu tráfico de internet. Protege tu privacidad y permite acceder a contenido de otros países."
                ],
                "¿qué es firewall": [
                    "Un firewall es un sistema de seguridad que controla el tráfico de red entre tu computadora e internet. Permite o bloquea conexiones según reglas.",
                    "Una barrera de protección que filtra conexiones entrantes y salientes. Windows Defender incluye uno integrado."
                ],
                "productividad": [
                    "Ser productivo significa lograr más en menos tiempo con menos esfuerzo. Incluye gestión del tiempo, enfoque y herramientas adecuadas.",
                    "Optimizar tu tiempo y energía para lograr objetivos. Técnicas como Pomodoro, listas de tareas y eliminar distracciones ayudan."
                ],
                "técnica pomodoro": [
                    "La técnica Pomodoro es trabajar en bloques de 25 minutos intensos, luego descansar 5 minutos. Aumenta el enfoque y reduce la procrastinación.",
                    "Divide el trabajo en intervalos de 25 minutos. Muy efectiva para mantener concentración y evitar burnout."
                ],
                "¿cómo concentrarse": [
                    "Para concentrarte: elimina distracciones (teléfono, redes sociales), trabaja en bloques de tiempo, toma descansos regulares, hidratate y duerme bien.",
                    "Crea un ambiente tranquilo, usa técnicas como Pomodoro, desactiva notificaciones, y toma descansos."
                ],
                "escritorio limpio": [
                    "Un escritorio limpio (físico y digital) mejora la productividad y reduce estrés. Organiza archivos en carpetas y elimina el desorden.",
                    "El desorden distrae. Organiza tus archivos, elimina lo innecesario, y mantén un espacio de trabajo limpio."
                ],
                "gestión de tiempo": [
                    "Buena gestión de tiempo: prioriza tareas, planifica tu día, evita multitarea, aprende a decir que no, y revisa qué consume más tiempo.",
                    "Planifica, prioriza, elimina distracciones y revisa regularmente cómo usas tu tiempo."
                ],
                "procrastinación": [
                    "Procrastinar es aplazar tareas importantes. Para vencerlo: divide tareas grandes en pequeñas, usa Pomodoro, elimina distracciones, y sé honesto sobre tus miedos.",
                    "Combate la procrastinación con estructuras: objetivos claros, pequeños pasos, recompensas, y amigos responsables."
                ],
                "¿qué es un algoritmo": [
                    "Un algoritmo es una serie de pasos ordenados para resolver un problema o realizar una tarea. Base de toda programación y cálculo.",
                    "Una receta de instrucciones para resolver algo. Ej: pasos para hacer un sándwich es un algoritmo."
                ],
                "¿qué es una variable": [
                    "Una variable es un contenedor que almacena un valor (número, texto, etc). Se puede cambiar durante la ejecución del programa.",
                    "Es un espacio en memoria que guarda datos. Como una caja etiquetada que puede contener diferentes cosas."
                ],
                "¿qué es una función": [
                    "Una función es un bloque de código reutilizable que realiza una tarea específica. Reduce repetición y mejora la organización.",
                    "Un conjunto de instrucciones que realizan una acción específica. Se puede llamar múltiples veces."
                ],
                "¿qué es una base de datos": [
                    "Una base de datos es un sistema organizado para almacenar, gestionar y recuperar datos. Ejemplos: MySQL, PostgreSQL, MongoDB.",
                    "Almacena información de forma estructurada. Permite búsquedas rápidas, actualizaciones y garantiza integridad de datos."
                ],
                "sql": [
                    "SQL (Structured Query Language) es el lenguaje para comunicarse con bases de datos. Permite crear, modificar y consultar datos.",
                    "El lenguaje estándar para interrogar y manipular bases de datos. Esencial para cualquier desarrollador."
                ],
                "internet of things": [
                    "IoT (Internet de las Cosas) son dispositivos cotidianos conectados a internet que recopilan y comparten datos. Ej: relojes inteligentes, termostatos.",
                    "Dispositivos interconectados que se comunican entre sí. Hogares inteligentes, ciudades inteligentes, industria 4.0."
                ],
                "¿qué es blockchain": [
                    "Blockchain es una tecnología de registro distribuido e inmutable. Base de criptomonedas como Bitcoin. Cada bloque contiene información cifrada.",
                    "Una cadena de bloques criptográficamente enlazados. Imposible de alterar, perfecta para transacciones seguras."
                ],
                "criptomonedas": [
                    "Son monedas digitales descentralizadas basadas en blockchain. Bitcoin y Ethereum son las más conocidas. Usan criptografía para seguridad.",
                    "Dinero digital sin intermediarios. Se minean (crean mediante cálculos) o se compran. Altamente volátiles."
                ],
                "¿qué es ia generativa": [
                    "IA Generativa es IA que crea contenido nuevo: texto, imágenes, código, música. Ejemplos: ChatGPT, DALL-E, Copilot.",
                    "Modelos de IA que generan contenido original basado en patrones aprendidos de datos de entrenamiento."
                ],
                "diferencia ia vs ml": [
                    "IA es el campo general de máquinas inteligentes. ML es una rama donde aprenden de datos. Toda ML es IA, pero no toda IA es ML.",
                    "IA es el objetivo (máquinas inteligentes), ML es una técnica para lograrlo."
                ],
                "¿es peligrosa la ia": [
                    "Como cualquier tecnología poderosa, IA tiene riesgos: sesgo en datos, privacidad, desplazamiento laboral. Pero también beneficios enormes si se usa responsablemente.",
                    "No es peligrosa por sí. El riesgo está en cómo se implementa. Se necesita ética, regulación y uso responsable."
                ],
                "singularidad tecnológica": [
                    "Es un concepto hipotético donde la IA superinteligente surpasa la inteligencia humana y acelera el cambio tecnológicamente incontroladamente.",
                    "Un punto donde la IA mejora constantemente y supera a los humanos. Teoría especulativa, no consenso científico."
                ],
                "¿qué es ciencia de datos": [
                    "Ciencia de datos combina estadística, programación y conocimiento del dominio para extraer insights de datos.",
                    "Usar análisis de datos y machine learning para resolver problemas empresariales y tomar decisiones informadas."
                ],
                "¿qué es big data": [
                    "Big Data se refiere a datasets extremadamente grandes que no pueden procesarse con métodos tradicionales. Necesita herramientas especializadas como Hadoop.",
                    "Volúmenes masivos de datos estructurados y no estructurados. Desafíos: almacenamiento, procesamiento, análisis y privacidad."
                ],
                "¿qué es red neuronal": [
                    "Redes neuronales son sistemas computacionales inspirados en cerebros de animales, hechas de capas de nodos interconectados.",
                    "Modelos matemáticos con neuronas y pesos. Entrenadas mediante retropropagación para reconocer patrones."
                ],
                "diferencia http y https": [
                    "HTTP es sin encripción, HTTPS encripta datos. Siempre usa HTTPS para datos sensibles (contraseñas, pagos).",
                    "La 'S' significa Secure. HTTPS protege datos de interceptación usando encripción SSL/TLS."
                ],
                "¿qué es una api": [
                    "API (Interfaz de Programación de Aplicaciones) es un conjunto de reglas que permite que aplicaciones se comuniquen. Como un menú de restaurante.",
                    "Protocolo para que software solicite servicios de otro software. Permite integración entre sistemas."
                ],
                "¿qué es git": [
                    "Git es software de control de versiones que rastrea cambios de código. Esencial para desarrollo en equipo y backup.",
                    "Sistema de control de versiones distribuido que registra historial del proyecto y permite colaboración."
                ],
                "¿qué es depuración": [
                    "Depuración es encontrar y arreglar errores (bugs) en código. Usa herramientas como depuradores y logging.",
                    "Proceso de identificar y resolver defectos en software. Enfoque sistemático para encontrar causas raíz."
                ],
                "¿qué es refactorización": [
                    "Refactorización significa reestructurar código sin cambiar funcionalidad. Mejora legibilidad y mantenibilidad.",
                    "Mejorar calidad, diseño y estructura del código mientras se preserva el comportamiento."
                ],
                "¿qué es polimorfismo": [
                    "Polimorfismo permite que objetos de tipos diferentes respondan al mismo mensaje. Concepto clave de POO.",
                    "Capacidad de funciones/objetos de tomar múltiples formas. Permite código flexible y extensible."
                ],
                "¿qué es encriptación": [
                    "Encriptación convierte datos legibles (texto plano) en formato ilegible (texto cifrado) usando algoritmos.",
                    "Proceso matemático que protege información del acceso no autorizado. Requiere una clave para desencriptar."
                ],
                "diferencia tcp y udp": [
                    "TCP es confiable pero más lento, asegura que todos los paquetes lleguen. UDP es más rápido pero paquetes pueden perderse.",
                    "TCP: basado en conexión, entrega garantizada. UDP: sin conexión, más rápido pero no confiable."
                ],
                "¿qué es dns": [
                    "DNS (Sistema de Nombres de Dominio) traduce nombres de dominio (google.com) a direcciones IP (142.250.X.X).",
                    "Sistema que convierte URLs legibles a direcciones IP numéricas que las computadoras entienden."
                ],
                "¿qué es un servidor": [
                    "Un servidor es una computadora que proporciona servicios/recursos a otras computadoras (clientes) sobre una red.",
                    "Computadora poderosa que ejecuta software que responde a solicitudes de clientes y entrega datos."
                ],
                "¿qué es un framework": [
                    "Framework de software proporciona componentes prehechos y estructura para desarrollo. Ejemplos: Django, React, Spring.",
                    "Base y herramientas que simplifican desarrollo al proporcionar funcionalidad común."
                ],
                "¿qué es pruebas de software": [
                    "Pruebas verifican que software funcione correctamente. Tipos: unit tests, integration tests, end-to-end tests.",
                    "Proceso de aseguranza de calidad para encontrar bugs y asegurar que funcionalidad cumple requisitos."
                ]
            },
            "en": {
                "programming": [
                    "Programming is writing instructions that a computer understands and executes. Many languages exist like Python, Java, C++, JavaScript.",
                    "It's creating software through code. Programmers write in specific languages that translate to machine instructions."
                ],
                "what is python": [
                    "Python is a simple, powerful, versatile programming language. Used in data science, AI, web development and more.",
                    "An interpreted programming language very popular for its clear syntax and advanced libraries for AI and data analysis."
                ],
                "what is java": [
                    "Java is an object-oriented programming language widely used in enterprise applications, Android mobile apps and large systems.",
                    "A compiled multiplatform language known for 'write once, run anywhere'. Very secure and robust."
                ],
                "what is javascript": [
                    "JavaScript is the main language of web browsers. Used to make interactive websites and also in servers with Node.js.",
                    "The scripting language for browsers that enables dynamic experiences in web pages."
                ],
                "what is machine learning": [
                    "Machine Learning is a branch of AI where machines learn patterns from data without being explicitly programmed for each case.",
                    "When machines improve performance through experience and data analysis, without predefined rules."
                ],
                "what is deep learning": [
                    "Deep Learning is a branch of ML using deep neural networks, inspired by the human brain.",
                    "Uses neural networks with many layers to process complex data like images, voice and natural language."
                ],
                "what is cloud computing": [
                    "Cloud Computing is using computing services (servers, storage, software) through the internet instead of locally.",
                    "Accessing computing resources on demand through the internet. Examples: AWS, Azure, Google Cloud."
                ],
                "online security": [
                    "Online security protects you from digital threats. Use strong passwords, two-factor authentication, antivirus and don't click suspicious links.",
                    "Protect your privacy and data online with good practices: updates, strong passwords, phishing awareness."
                ],
                "what is phishing": [
                    "Phishing is an attack where criminals send false messages impersonating legitimate companies to steal information.",
                    "When you're deceived by someone pretending to be trustworthy to obtain personal information or money."
                ],
                "what is ransomware": [
                    "Ransomware is malware that encrypts your files and demands money to unlock them. Protect yourself: keep backups and update antivirus.",
                    "A type of cyberattack where your files are encrypted and ransom is demanded. Never pay! Use backups."
                ],
                "backup security": [
                    "A backup is a copy of your data stored elsewhere. Essential to make regular backups in case of loss or attack.",
                    "Keep copies of important files in secure locations. Essential to protect against data loss."
                ],
                "what is vpn": [
                    "VPN (Virtual Private Network) encrypts your internet connection and hides your IP address. Useful for privacy on public networks.",
                    "A secure tunnel for your internet traffic. Protects your privacy and allows accessing content from other countries."
                ],
                "what is firewall": [
                    "A firewall is a security system that controls network traffic between your computer and internet. Allows or blocks connections per rules.",
                    "A protection barrier that filters incoming and outgoing connections. Windows Defender includes one built-in."
                ],
                "productivity": [
                    "Being productive means achieving more in less time with less effort. Includes time management, focus and right tools.",
                    "Optimizing your time and energy to achieve goals. Techniques like Pomodoro, to-do lists and eliminating distractions help."
                ],
                "pomodoro technique": [
                    "Pomodoro Technique is working in intense 25-minute blocks, then resting 5 minutes. Increases focus and reduces procrastination.",
                    "Divide work into 25-minute intervals. Very effective for maintaining concentration and avoiding burnout."
                ],
                "how to concentrate": [
                    "To concentrate: eliminate distractions (phone, social media), work in time blocks, take regular breaks, hydrate and sleep well.",
                    "Create a quiet environment, use techniques like Pomodoro, disable notifications, and take breaks."
                ],
                "clean desktop": [
                    "A clean desk (physical and digital) improves productivity and reduces stress. Organize files in folders and eliminate clutter.",
                    "Clutter distracts. Organize your files, delete unnecessary ones, and keep a clean workspace."
                ],
                "time management": [
                    "Good time management: prioritize tasks, plan your day, avoid multitasking, learn to say no, and review what consumes most time.",
                    "Plan, prioritize, eliminate distractions and regularly review how you use your time."
                ],
                "procrastination": [
                    "Procrastination is delaying important tasks. To overcome it: break large tasks into small ones, use Pomodoro, eliminate distractions, and be honest about fears.",
                    "Combat procrastination with structure: clear goals, small steps, rewards, and accountability partners."
                ],
                "what is an algorithm": [
                    "An algorithm is an ordered series of steps to solve a problem or perform a task. Foundation of all programming and computing.",
                    "A recipe of instructions to solve something. Example: steps to make a sandwich is an algorithm."
                ],
                "what is a variable": [
                    "A variable is a container that stores a value (number, text, etc). It can change during program execution.",
                    "A memory space that holds data. Like a labeled box that can contain different things."
                ],
                "what is a function": [
                    "A function is a reusable code block that performs a specific task. Reduces repetition and improves organization.",
                    "A set of instructions that perform a specific action. Can be called multiple times."
                ],
                "what is a database": [
                    "A database is an organized system for storing, managing and retrieving data. Examples: MySQL, PostgreSQL, MongoDB.",
                    "Stores information in a structured way. Allows fast searches, updates and ensures data integrity."
                ],
                "sql": [
                    "SQL (Structured Query Language) is the language to communicate with databases. Allows creating, modifying and querying data.",
                    "The standard language for interrogating and manipulating databases. Essential for any developer."
                ],
                "internet of things": [
                    "IoT (Internet of Things) are everyday devices connected to the internet that collect and share data. Examples: smart watches, thermostats.",
                    "Interconnected devices that communicate with each other. Smart homes, smart cities, Industry 4.0."
                ],
                "what is blockchain": [
                    "Blockchain is a distributed and immutable ledger technology. Foundation of cryptocurrencies like Bitcoin. Each block contains encrypted information.",
                    "A chain of cryptographically linked blocks. Impossible to alter, perfect for secure transactions."
                ],
                "cryptocurrencies": [
                    "Digital decentralized currencies based on blockchain. Bitcoin and Ethereum are the most known. Use cryptography for security.",
                    "Digital money without intermediaries. Mined (created through calculations) or bought. Highly volatile."
                ],
                "what is generative ai": [
                    "Generative AI is AI that creates new content: text, images, code, music. Examples: ChatGPT, DALL-E, Copilot.",
                    "AI models that generate original content based on patterns learned from training data."
                ],
                "ai vs ml difference": [
                    "AI is the general field of intelligent machines. ML is a branch where they learn from data. All ML is AI, but not all AI is ML.",
                    "AI is the goal (intelligent machines), ML is a technique to achieve it."
                ],
                "is ai dangerous": [
                    "Like any powerful technology, AI has risks: data bias, privacy, job displacement. But also enormous benefits if used responsibly.",
                    "Not inherently dangerous. Risk lies in implementation. Need ethics, regulation and responsible use."
                ],
                "technological singularity": [
                    "It's a hypothetical concept where superintelligent AI surpasses human intelligence and accelerates technological change uncontrollably.",
                    "A point where AI constantly improves and exceeds humans. Speculative theory, not scientific consensus."
                ],
                "what is data science": [
                    "Data Science combines statistics, programming and domain knowledge to extract insights from data.",
                    "Using data analysis and machine learning to solve business problems and make informed decisions."
                ],
                "what is big data": [
                    "Big Data refers to extremely large datasets that can't be processed with traditional methods. Requires specialized tools like Hadoop and Spark.",
                    "Massive volumes of structured and unstructured data. Challenges: storage, processing, analysis and privacy."
                ],
                "what is neural network": [
                    "Neural networks are computational systems inspired by animal brains, made of interconnected layers of nodes processing information.",
                    "Mathematical models with neurons and weights. Trained through backpropagation to recognize patterns."
                ],
                "what is cryptocurrency": [
                    "Digital money secured by cryptography. Operates on blockchain without central authority. Examples: Bitcoin, Ethereum.",
                    "Decentralized currencies that use cryptographic proofs instead of banks for security."
                ],
                "difference between http and https": [
                    "HTTP is unencrypted, HTTPS encrypts data. Always use HTTPS for sensitive data (passwords, payment info).",
                    "The 'S' means Secure. HTTPS protects data from interception using SSL/TLS encryption."
                ],
                "what is an api": [
                    "API (Application Programming Interface) is a set of rules that lets applications communicate. Like a menu in a restaurant.",
                    "Protocol for software to request services from other software. Enables integration between systems."
                ],
                "what is git": [
                    "Git is version control software that tracks code changes. Essential for team development and backup.",
                    "Distributed version control system that records project history and allows collaboration."
                ],
                "what is debugging": [
                    "Debugging is finding and fixing errors (bugs) in code. Uses tools like debuggers and logging.",
                    "Process of identifying and resolving defects in software. Systematic approach to find root causes."
                ],
                "what is refactoring": [
                    "Refactoring means restructuring code without changing functionality. Improves readability and maintainability.",
                    "Improving code quality, design and structure while preserving behavior."
                ],
                "what is polymorphism": [
                    "Polymorphism allows objects of different types to respond to same message. Core concept of OOP.",
                    "Ability of functions/objects to take multiple forms. Enables flexible and extensible code."
                ],
                "what is encryption": [
                    "Encryption converts readable data (plaintext) into unreadable format (ciphertext) using algorithms.",
                    "Mathematical process that protects information from unauthorized access. Requires a key to decrypt."
                ],
                "difference between tcp and udp": [
                    "TCP is reliable but slower, ensures all packets arrive. UDP is faster but packets can be lost. TCP for files, UDP for streaming.",
                    "TCP: connection-based, guaranteed delivery. UDP: connectionless, fastest but unreliable."
                ],
                "what is dns": [
                    "DNS (Domain Name System) translates domain names (google.com) to IP addresses (142.250.X.X).",
                    "System that converts human-readable URLs to numeric IP addresses computers understand."
                ],
                "what is a server": [
                    "A server is a computer that provides services/resources to other computers (clients) over a network.",
                    "Powerful computer running software that responds to client requests and delivers data."
                ],
                "what is a framework": [
                    "Software framework provides pre-built components and structure for development. Examples: Django, React, Spring.",
                    "Foundation and tools that simplify development by providing common functionality."
                ],
                "what is testing": [
                    "Testing verifies software works correctly. Types: unit tests, integration tests, end-to-end tests.",
                    "Quality assurance process to find bugs and ensure functionality meets requirements."
                ]
            }
        }
    
    def _build_response_templates(self) -> Dict[str, List[str]]:
        return {
            "es": {
                "confused": [
                    "Entiendo que me haces una pregunta, pero necesito más detalles. ¿Puedes reformular?",
                    "Hmm, no estoy completamente seguro de lo que preguntas. ¿Podrías ser más específico?",
                    "Interesante pregunta. ¿Podrías dar más contexto?"
                ],
                "curious": [
                    "¡Esa es una pregunta fascinante! Déjame pensar en esto...",
                    "Me interesa tu pregunta. Veamos qué puedo encontrar...",
                    "Excelente pregunta. Analizando..."
                ],
                "helpful": [
                    "Claro, puedo ayudarte con eso. Aquí está lo que encontré:",
                    "Por supuesto, tengo información sobre esto. Te comparto:",
                    "Perfecto, te puedo ayudar. Aquí está:"
                ]
            },
            "en": {
                "confused": [
                    "I understand you're asking something, but I need more details. Can you rephrase?",
                    "Hmm, I'm not entirely sure what you're asking. Could you be more specific?",
                    "Interesting question. Could you give more context?"
                ],
                "curious": [
                    "That's a fascinating question! Let me think about this...",
                    "I'm intrigued by your question. Let me find something...",
                    "Great question. Analyzing..."
                ],
                "helpful": [
                    "Sure, I can help you with that. Here's what I found:",
                    "Of course, I have information about that. Let me share:",
                    "Perfect, I can help. Here's what I have:"
                ]
            }
        }
    
    def _build_conversation_starters(self) -> Dict[str, List[str]]:
        return {
            "es": [
                "💡 **Cosas que puedes preguntar:**\n• ¿Cuál es mi uso de CPU?\n• ¿Cómo está mi salud del sistema?\n• ¿Qué procesos consumen más?\n• Dame consejos de optimización",
                "🎯 **Estoy aquí para:**\n• Responder cualquier pregunta\n• Analizar tu sistema\n• Dar recomendaciones\n• Ayudarte en lo que necesites",
                "📊 **Puedo ayudarte con:**\n• Información del sistema\n• Gestión de archivos\n• Análisis de rendimiento\n• Respuestas a tus dudas"
            ],
            "en": [
                "💡 **Things you can ask me:**\n• What's my CPU usage?\n• How's my system health?\n• What processes consume most?\n• Give me optimization tips",
                "🎯 **I'm here to:**\n• Answer any question\n• Analyze your system\n• Give recommendations\n• Help you with anything",
                "📊 **I can help you with:**\n• System information\n• File management\n• Performance analysis\n• Answers to your questions"
            ]
        }
    
    def _build_contextual_responses(self) -> Dict[str, Dict[str, str]]:
        return {
            "es": {
                "morning": "Buenos días, espero que hayas dormido bien. ¿Necesitas un análisis del sistema?",
                "afternoon": "Buenas tardes. ¿Cómo va tu día? ¿Necesitas ayuda con algo?",
                "evening": "Buenas noches. ¿Necesitas hacer algo antes de descansar?",
                "night": "Es muy tarde. ¿No deberías estar descansando? Aunque si necesitas ayuda, aquí estoy."
            },
            "en": {
                "morning": "Good morning, hope you slept well. Need a system analysis?",
                "afternoon": "Good afternoon. How's your day going? Need help with anything?",
                "evening": "Good evening. Need to do anything before resting?",
                "night": "It's very late. Shouldn't you be resting? Though if you need help, I'm here."
            }
        }


class SystemDiagnosticsAI:
    def __init__(self):
        self.diagnostic_rules = {
            "es": {
                "performance": {
                    "symptoms": ["lenta", "lento", "lag", "congelado", "retraso"],
                    "checks": ["cpu_usage", "memory_usage", "disk_space", "running_processes"],
                    "solutions": [
                        "1. Analizar procesos en ejecución",
                        "2. Limpiar caché y archivos temporales",
                        "3. Verificar espacio en disco",
                        "4. Actualizar drivers",
                        "5. Considerar aumentar RAM"
                    ]
                },
                "security": {
                    "symptoms": ["virus", "malware", "phishing", "seguridad", "ataque"],
                    "checks": ["malware_scan", "firewall_status", "antivirus_status"],
                    "solutions": [
                        "1. Ejecutar análisis completo de antivirus",
                        "2. Verificar firewall está activo",
                        "3. No abrir archivos de fuentes desconocidas",
                        "4. Usar VPN en redes públicas",
                        "5. Mantener Windows actualizado"
                    ]
                },
                "storage": {
                    "symptoms": ["espacio", "disco lleno", "almacenamiento", "capacidad"],
                    "checks": ["disk_usage", "temp_files", "cache_size"],
                    "solutions": [
                        "1. Vaciar papelera de reciclaje",
                        "2. Limpiar archivos temporales",
                        "3. Desinstalar programas no usados",
                        "4. Comprimir archivos antiguos",
                        "5. Usar almacenamiento en la nube"
                    ]
                }
            },
            "en": {
                "performance": {
                    "symptoms": ["slow", "lag", "freeze", "delay", "stuttering"],
                    "checks": ["cpu_usage", "memory_usage", "disk_space", "running_processes"],
                    "solutions": [
                        "1. Analyze running processes",
                        "2. Clean cache and temporary files",
                        "3. Check disk space",
                        "4. Update drivers",
                        "5. Consider increasing RAM"
                    ]
                },
                "security": {
                    "symptoms": ["virus", "malware", "phishing", "security", "attack"],
                    "checks": ["malware_scan", "firewall_status", "antivirus_status"],
                    "solutions": [
                        "1. Run full antivirus scan",
                        "2. Verify firewall is active",
                        "3. Don't open files from unknown sources",
                        "4. Use VPN on public networks",
                        "5. Keep Windows updated"
                    ]
                },
                "storage": {
                    "symptoms": ["space", "disk full", "storage", "capacity"],
                    "checks": ["disk_usage", "temp_files", "cache_size"],
                    "solutions": [
                        "1. Empty recycle bin",
                        "2. Clean temporary files",
                        "3. Uninstall unused programs",
                        "4. Compress old files",
                        "5. Use cloud storage"
                    ]
                }
            }
        }
    
    def diagnose(self, user_input: str, lang: str = "es") -> dict:
        user_lower = user_input.lower()
        rules = self.diagnostic_rules.get(lang, self.diagnostic_rules["es"])
        
        diagnosis = {
            "category": None,
            "confidence": 0,
            "symptoms_found": [],
            "recommended_checks": [],
            "solutions": [],
            "explanation": ""
        }
        
        for category, rule in rules.items():
            symptom_matches = [s for s in rule["symptoms"] if s in user_lower]
            if symptom_matches:
                confidence = len(symptom_matches) / len(rule["symptoms"])
                if confidence > diagnosis["confidence"]:
                    diagnosis["category"] = category
                    diagnosis["confidence"] = confidence
                    diagnosis["symptoms_found"] = symptom_matches
                    diagnosis["recommended_checks"] = rule["checks"]
                    diagnosis["solutions"] = rule["solutions"]
                    diagnosis["explanation"] = f"Detecté síntomas de {category}: {', '.join(symptom_matches)}"
        
        return diagnosis
    
    def generate_diagnostic_report(self, diagnosis: dict, lang: str = "es") -> str:
        if not diagnosis["category"]:
            return "No se pudo diagnosticar el problema. Intenta describir más detalles." if lang == "es" else "Could not diagnose the problem. Try providing more details."
        
        report = f"""
📋 **REPORTE DIAGNÓSTICO:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 Categoría: {diagnosis['category'].upper()}
🎯 Confianza: {diagnosis['confidence']*100:.0f}%
🔍 Síntomas: {', '.join(diagnosis['symptoms_found'])}

✅ **SOLUCIONES RECOMENDADAS:**
""" if lang == "es" else f"""
📋 **DIAGNOSTIC REPORT:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 Category: {diagnosis['category'].upper()}
🎯 Confidence: {diagnosis['confidence']*100:.0f}%
🔍 Symptoms: {', '.join(diagnosis['symptoms_found'])}

✅ **RECOMMENDED SOLUTIONS:**
"""
        
        for solution in diagnosis["solutions"]:
            report += f"\n{solution}"
        
        return report


class ContextualMemory:
    def __init__(self, max_size=200):
        self.history = deque(maxlen=max_size)
        self.context = {}
        self.user_preferences = {}
        self.search_patterns = defaultdict(int)
        self.last_queries = deque(maxlen=20)
        self.conversation_flow = []
        
    def add_interaction(self, user_input: str, ai_response: str, intent: str = None):
        interaction = {
            "timestamp": datetime.now(),
            "user_input": user_input,
            "ai_response": ai_response,
            "intent": intent,
            "language": self.detect_language(user_input)
        }
        self.history.append(interaction)
        self.last_queries.append(user_input)
        self.conversation_flow.append(intent or "general")
        self._update_patterns(user_input)
        
    def _update_patterns(self, text: str):
        keywords = text.lower().split()
        for keyword in keywords:
            if len(keyword) > 3:
                self.search_patterns[keyword] += 1
                
    def detect_language(self, text: str) -> str:
        text_lower = text.lower()
        spanish_chars = "áéíóúñü¿¡"
        spanish_words = ["hola", "buenos", "buenas", "gracias", "por favor", "si", "no", "que", "cual", "donde", 
                        "cuando", "quien", "como", "porque", "eres", "puedes", "tienes", "necesito", "quiero", 
                        "ayuda", "favor", "sistema", "archivo", "programa", "proceso", "memoria", "disco", "cpu",
                        "análisis", "optimizar", "limpiar", "mostrar", "información", "adiós", "hasta", "chao"]
        
        if any(char in spanish_chars for char in text_lower):
            return "es"
        
        word_count = 0
        spanish_word_matches = 0
        for word in text_lower.split():
            word_clean = word.strip('.,!?;:')
            if len(word_clean) > 2:
                word_count += 1
                if word_clean in spanish_words:
                    spanish_word_matches += 1
        
        if word_count > 0 and spanish_word_matches / word_count > 0.3:
            return "es"
        
        if LANGDETECT_AVAILABLE:
            try:
                detected = detect(text)
                if detected == "es":
                    return "es"
            except:
                pass
        
        return "en"
        
    def get_context_summary(self) -> Optional[Dict]:
        if not self.history:
            return None
        recent = list(self.history)[-5:]
        return {
            "recent_intents": [i.get("intent") for i in recent],
            "common_topics": sorted(self.search_patterns.items(), key=lambda x: x[1], reverse=True)[:5],
            "last_language": recent[-1].get("language") if recent else "es",
            "conversation_length": len(self.history)
        }
    
    def get_user_preferences(self) -> Dict:
        prefs = {
            "favorite_topics": sorted(self.search_patterns.items(), key=lambda x: x[1], reverse=True)[:10],
            "preferred_language": self._get_dominant_language(),
            "conversation_style": self._analyze_conversation_style(),
            "expertise_level": self._estimate_expertise(),
            "interaction_patterns": self._analyze_patterns()
        }
        return prefs
    
    def _get_dominant_language(self) -> str:
        if not self.history:
            return "es"
        es_count = sum(1 for h in self.history if h.get("language") == "es")
        en_count = len(self.history) - es_count
        return "es" if es_count >= en_count else "en"
    
    def _analyze_conversation_style(self) -> str:
        if not self.history:
            return "balanced"
        
        formal_indicators = ["señor", "señora", "disculpe", "podría", "quisiera", "mr.", "madam", "would"]
        casual_indicators = ["hola", "hey", "wey", "boludo", "che", "yo", "sup", "wassup"]
        
        formal_count = 0
        casual_count = 0
        
        for interaction in self.history:
            user_input = interaction.get("user_input", "").lower()
            formal_count += sum(user_input.count(f) for f in formal_indicators)
            casual_count += sum(user_input.count(c) for c in casual_indicators)
        
        if formal_count > casual_count:
            return "formal"
        elif casual_count > formal_count:
            return "casual"
        else:
            return "balanced"
    
    def _estimate_expertise(self) -> str:
        if not self.history:
            return "beginner"
        
        technical_keywords = ["api", "algorithm", "database", "sql", "json", "xml", "code", 
                             "función", "variable", "compilar", "código", "programación"]
        
        technical_count = 0
        for interaction in self.history:
            user_input = interaction.get("user_input", "").lower()
            technical_count += sum(user_input.count(k) for k in technical_keywords)
        
        avg_technical = technical_count / max(len(self.history), 1)
        
        if avg_technical > 0.5:
            return "advanced"
        elif avg_technical > 0.2:
            return "intermediate"
        else:
            return "beginner"
    
    def _analyze_patterns(self) -> Dict:
        patterns = {
            "asks_questions": False,
            "wants_education": False,
            "wants_optimization": False,
            "interested_in_security": False,
            "interested_in_programming": False,
            "average_response_length": 0,
            "session_duration_minutes": 0
        }
        
        if not self.history:
            return patterns
        
        question_count = sum(1 for h in self.history if "?" in h.get("user_input", ""))
        edu_keywords = ["learn", "teach", "explain", "aprender", "explicar", "educación"]
        opt_keywords = ["optimize", "clean", "fast", "optimizar", "limpiar", "rápido"]
        sec_keywords = ["security", "safe", "virus", "seguridad", "safe", "malware"]
        prog_keywords = ["code", "program", "python", "java", "javascript", "código"]
        
        edu_count = sum(1 for h in self.history 
                       for kw in edu_keywords if kw in h.get("user_input", "").lower())
        opt_count = sum(1 for h in self.history 
                       for kw in opt_keywords if kw in h.get("user_input", "").lower())
        sec_count = sum(1 for h in self.history 
                       for kw in sec_keywords if kw in h.get("user_input", "").lower())
        prog_count = sum(1 for h in self.history 
                        for kw in prog_keywords if kw in h.get("user_input", "").lower())
        
        patterns["asks_questions"] = question_count > len(self.history) * 0.3
        patterns["wants_education"] = edu_count > opt_count and edu_count > sec_count
        patterns["wants_optimization"] = opt_count > edu_count and opt_count > sec_count
        patterns["interested_in_security"] = sec_count > 2
        patterns["interested_in_programming"] = prog_count > 2
        
        if self.history:
            avg_length = sum(len(h.get("user_input", "")) for h in self.history) / len(self.history)
            patterns["average_response_length"] = avg_length
            
            first_time = self.history[0].get("timestamp")
            last_time = self.history[-1].get("timestamp")
            if isinstance(first_time, datetime) and isinstance(last_time, datetime):
                duration = (last_time - first_time).total_seconds() / 60
                patterns["session_duration_minutes"] = duration
        
        return patterns
    
    def predict_next_topic(self) -> Optional[str]:
        if not self.conversation_flow:
            return None
        
        topic_sequence = defaultdict(list)
        for i in range(len(self.conversation_flow) - 1):
            current = self.conversation_flow[i]
            next_topic = self.conversation_flow[i + 1]
            topic_sequence[current].append(next_topic)
        
        if self.conversation_flow:
            current_topic = self.conversation_flow[-1]
            if current_topic in topic_sequence:
                next_topics = topic_sequence[current_topic]
                from collections import Counter
                most_common = Counter(next_topics).most_common(1)
                if most_common:
                    return most_common[0][0]
        
        return None


class AnalogyGenerator:
    def __init__(self):
        self.analogies = {
            "es": {
                "cpu": "El CPU es como el cerebro de la computadora. Cuanto más rápido piense (GHz), más cosas puede hacer simultáneamente.",
                "ram": "La RAM es como el escritorio de trabajo. Cuanto más grande, más tareas puedes tener abiertas sin que todo se vuelva lento.",
                "disco": "El disco duro es como un archivo. Guarda información permanentemente. Los SSD son como archivos de metal, mucho más rápidos que los archivos de papel (HDD).",
                "malware": "El malware es como un virus. Si tu computadora lo contrae, empieza a funcionar lentamente, hace cosas extrañas, y puede afectar a otros.",
                "firewall": "El firewall es como un guardia de seguridad. Solo deja pasar la información que debería pasar y bloquea la peligrosa.",
                "algoritmo": "Un algoritmo es como una receta de cocina. Paso a paso te dice exactamente qué hacer para obtener un resultado.",
                "variable": "Una variable es como una caja donde guardas información. Puedes poner cosas adentro y sacarlas después.",
                "función": "Una función es como una máquina expendedora. Le das algo, y te devuelve algo diferente."
            },
            "en": {
                "cpu": "The CPU is like the brain of the computer. The faster it thinks (GHz), the more things it can do at once.",
                "ram": "RAM is like a work desk. The bigger it is, the more tasks you can have open without everything slowing down.",
                "disk": "The hard drive is like a filing cabinet. It stores information permanently. SSDs are like metal cabinets, much faster than paper ones (HDDs).",
                "malware": "Malware is like a virus. If your computer catches it, it starts running slowly, does weird things, and can affect others.",
                "firewall": "A firewall is like a security guard. It only lets information that should pass through and blocks the dangerous stuff.",
                "algorithm": "An algorithm is like a recipe. Step by step it tells you exactly what to do to get a result.",
                "variable": "A variable is like a box where you store information. You can put things in and take them out later.",
                "function": "A function is like a vending machine. You give it something, and it gives you something different back."
            }
        }
    
    def generate_analogy(self, concept: str, lang: str = "es") -> str:
        concept_lower = concept.lower()
        analogies = self.analogies.get(lang, self.analogies["es"])
        
        for key, analogy in analogies.items():
            if key in concept_lower or concept_lower in key:
                return f"💡 {analogy}"
        
        return None
    
    def explain_with_analogy(self, text: str, lang: str = "es") -> str:
        best_analogy = None
        best_match = ""
        
        for word in text.lower().split():
            analogy = self.generate_analogy(word, lang)
            if analogy:
                best_analogy = analogy
                best_match = word
                break
        
        return best_analogy if best_analogy else None


class PredictiveAnalyzer:
    def __init__(self):
        self.prediction_rules = {
            "es": {
                "lenta": ["¿Has intentado limpiar caché?", "¿Cuánta RAM tienes?", "¿Cuánto espacio libre en disco?"],
                "malware": ["¿Ejecutaste un análisis antivirus?", "¿Instalaste algo recientemente?", "¿Verificaste el firewall?"],
                "almacenamiento": ["¿Quieres que limpie archivos temporales?", "¿Necesitas liberar espacio rápidamente?"],
                "actualizar": ["¿Necesitas ayuda para actualizar?", "¿Quieres hacerlo ahora?"],
                "reinstalar": ["¿Quieres hacer backup primero?", "¿Tienes el instalador?"]
            },
            "en": {
                "slow": ["Have you tried cleaning cache?", "How much RAM do you have?", "How much free disk space?"],
                "malware": ["Did you run an antivirus scan?", "Did you install something recently?", "Did you check the firewall?"],
                "storage": ["Do you want me to clean temporary files?", "Do you need to free up space quickly?"],
                "update": ["Do you need help updating?", "Do you want to do it now?"],
                "reinstall": ["Do you want to backup first?", "Do you have the installer?"]
            }
        }
    
    def predict_next_question(self, user_input: str, lang: str = "es") -> list:
        user_lower = user_input.lower()
        rules = self.prediction_rules.get(lang, self.prediction_rules["es"])
        
        predictions = []
        for keyword, questions in rules.items():
            if keyword in user_lower:
                predictions.extend(questions)
        
        return predictions[:3] if predictions else []


class ResponseQualityScorer:
    def __init__(self):
        self.quality_metrics = {
            "relevance": 0.3,
            "completeness": 0.25,
            "clarity": 0.2,
            "confidence": 0.15,
            "helpfulness": 0.1
        }
        self.response_history = []
    
    def score_response(self, query: str, response: str, confidence: float = 0.8) -> float:
        relevance = self._calculate_relevance(query, response)
        completeness = self._calculate_completeness(response)
        clarity = self._calculate_clarity(response)
        helpfulness = self._calculate_helpfulness(response)
        
        score = (
            relevance * self.quality_metrics["relevance"] +
            completeness * self.quality_metrics["completeness"] +
            clarity * self.quality_metrics["clarity"] +
            confidence * self.quality_metrics["confidence"] +
            helpfulness * self.quality_metrics["helpfulness"]
        )
        
        self.response_history.append({"query": query, "response": response, "score": score})
        return min(1.0, max(0.0, score))
    
    def _calculate_relevance(self, query: str, response: str) -> float:
        query_words = set(query.lower().split())
        response_words = set(response.lower().split())
        if not query_words:
            return 0.5
        overlap = len(query_words & response_words)
        return min(1.0, overlap / len(query_words))
    
    def _calculate_completeness(self, response: str) -> float:
        length = len(response.split())
        if length < 10:
            return 0.3
        elif length < 50:
            return 0.7
        else:
            return 1.0
    
    def _calculate_clarity(self, response: str) -> float:
        lines = response.split('\n')
        structured = any(c in response for c in ['•', '-', ':', '**', '__'])
        clarity = 0.7 if structured else 0.5
        clarity += min(0.3, len(lines) * 0.1)
        return min(1.0, clarity)
    
    def _calculate_helpfulness(self, response: str) -> float:
        helpful_indicators = ['puedo', 'can', 'aquí', 'here', 'paso', 'step', '✓', '✅']
        count = sum(1 for indicator in helpful_indicators if indicator in response.lower())
        return min(1.0, count * 0.2)


class MultiHopReasoningEngine:
    def __init__(self):
        self.knowledge_graph = defaultdict(list)
        self.reasoning_paths = {}
        self._build_concept_graph()
    
    def _build_concept_graph(self):
        self.knowledge_graph["cpu"] = ["performance", "temperature", "bottleneck", "processes"]
        self.knowledge_graph["performance"] = ["cpu", "ram", "disk", "optimization"]
        self.knowledge_graph["ram"] = ["memory", "multitask", "slowdown", "upgrade"]
        self.knowledge_graph["disk"] = ["storage", "speed", "fragmentation", "ssd"]
        self.knowledge_graph["optimization"] = ["performance", "cleanup", "maintenance"]
        self.knowledge_graph["security"] = ["malware", "firewall", "protection", "update"]
        self.knowledge_graph["malware"] = ["security", "antivirus", "quarantine", "backup"]
    
    def find_multi_hop_reasoning(self, concept: str, hops: int = 2) -> dict:
        result = {
            "concept": concept,
            "paths": [],
            "related_solutions": []
        }
        
        visited = set()
        self._dfs_concept_graph(concept, hops, visited, [], result["paths"])
        result["related_solutions"] = self._extract_solutions(result["paths"])
        
        return result
    
    def _dfs_concept_graph(self, node: str, depth: int, visited: set, path: list, paths: list):
        if depth == 0 or node in visited:
            return
        
        visited.add(node)
        current_path = path + [node]
        
        if len(current_path) > 1:
            paths.append(current_path)
        
        for neighbor in self.knowledge_graph.get(node, []):
            self._dfs_concept_graph(neighbor, depth - 1, visited, current_path, paths)
    
    def _extract_solutions(self, paths: list) -> list:
        solutions = {}
        for path in paths:
            if len(path) > 1:
                context = " → ".join(path)
                if path[-1] not in solutions:
                    solutions[path[-1]] = context
        return list(solutions.items())


class UserExpertiseProfiler:
    def __init__(self):
        self.expertise_indicators = {
            "beginner": ["cómo", "qué es", "how to", "what is", "ayuda", "help"],
            "intermediate": ["optimizar", "problema", "optimize", "issue", "configurar"],
            "expert": ["algoritmo", "depuración", "arquitectura", "algorithm", "debugging"]
        }
        self.user_profile = {"expertise": "intermediate", "confidence": 0.5}
        self.interaction_count = 0
    
    def detect_expertise_level(self, user_input: str) -> str:
        user_lower = user_input.lower()
        
        beginner_score = sum(1 for word in self.expertise_indicators["beginner"] 
                            if word in user_lower)
        expert_score = sum(1 for word in self.expertise_indicators["expert"] 
                          if word in user_lower)
        intermediate_score = sum(1 for word in self.expertise_indicators["intermediate"] 
                                if word in user_lower)
        
        scores = {"beginner": beginner_score, "intermediate": intermediate_score, "expert": expert_score}
        
        if expert_score > beginner_score + intermediate_score:
            return "expert"
        elif beginner_score > expert_score + intermediate_score:
            return "beginner"
        else:
            return "intermediate"
    
    def update_profile(self, expertise: str):
        self.user_profile["expertise"] = expertise
        self.interaction_count += 1
    
    def get_adaptation_level(self) -> dict:
        expertise = self.user_profile["expertise"]
        adaptations = {
            "beginner": {"depth": "basic", "examples": True, "jargon": False},
            "intermediate": {"depth": "moderate", "examples": True, "jargon": True},
            "expert": {"depth": "advanced", "examples": False, "jargon": True}
        }
        return adaptations.get(expertise, adaptations["intermediate"])


class ConfidenceAwareResponseGenerator:
    def __init__(self):
        self.confidence_thresholds = {
            "high": 0.85,
            "medium": 0.65,
            "low": 0.45
        }
    
    def generate_confidence_response(self, response: str, confidence: float, lang: str = "es") -> str:
        confidence_level = self._get_confidence_level(confidence)
        
        if confidence_level == "high":
            prefix = "✓ " if lang == "es" else "✓ "
            return prefix + response
        
        elif confidence_level == "medium":
            if lang == "es":
                prefix = "⚠️ Creo que: "
                suffix = "\n*Estoy ~" + f"{int(confidence*100)}% seguro de esto.*"
            else:
                prefix = "⚠️ I think: "
                suffix = "\n*I'm ~" + f"{int(confidence*100)}% confident about this.*"
            return prefix + response + suffix
        
        else:
            if lang == "es":
                prefix = "❓ Posible respuesta: "
                suffix = "\n*Esto es especulación (~" + f"{int(confidence*100)}% confianza). Necesito más contexto.*"
            else:
                prefix = "❓ Possible answer: "
                suffix = "\n*This is speculation (~" + f"{int(confidence*100)}% confidence). Need more context.*"
            return prefix + response + suffix
    
    def _get_confidence_level(self, confidence: float) -> str:
        if confidence >= self.confidence_thresholds["high"]:
            return "high"
        elif confidence >= self.confidence_thresholds["medium"]:
            return "medium"
        else:
            return "low"


class CrossDomainKnowledgeLinker:
    def __init__(self):
        self.domain_map = {
            "sistema": ["cpu", "ram", "disk", "performance", "optimization"],
            "seguridad": ["malware", "firewall", "encryption", "backup"],
            "sistema operativo": ["windows", "drivers", "updates", "registry"],
            "programación": ["algoritmo", "función", "variable", "debug"]
        }
        self.cross_references = defaultdict(list)
        self._build_cross_references()
    
    def _build_cross_references(self):
        for domain1, concepts1 in self.domain_map.items():
            for domain2, concepts2 in self.domain_map.items():
                if domain1 != domain2:
                    common = set(concepts1) & set(concepts2)
                    if common:
                        self.cross_references[domain1].append({
                            "domain": domain2,
                            "bridge": list(common)
                        })
    
    def find_cross_domain_insights(self, concept: str, main_domain: str) -> list:
        insights = []
        
        for reference in self.cross_references.get(main_domain, []):
            other_domain = reference["domain"]
            bridges = reference["bridge"]
            
            if any(bridge in concept.lower() for bridge in bridges):
                insights.append({
                    "related_domain": other_domain,
                    "connection": bridges[0]
                })
        
        return insights


class ResponseCacheLearner:
    def __init__(self, max_cache_size: int = 500):
        self.response_cache = OrderedDict()
        self.max_cache_size = max_cache_size
        self.cache_hits = defaultdict(int)
        self.response_effectiveness = defaultdict(float)
    
    def cache_response(self, query: str, response: str, effectiveness_score: float = 0.8):
        normalized_query = query.lower().strip()
        
        if normalized_query in self.response_cache:
            self.cache_hits[normalized_query] += 1
        
        self.response_cache[normalized_query] = {
            "response": response,
            "effectiveness": effectiveness_score,
            "hits": self.cache_hits[normalized_query],
            "timestamp": datetime.now()
        }
        
        self.response_effectiveness[normalized_query] = effectiveness_score
        
        if len(self.response_cache) > self.max_cache_size:
            oldest_key = next(iter(self.response_cache))
            del self.response_cache[oldest_key]
    
    def get_cached_response(self, query: str, similarity_threshold: float = 0.85) -> Optional[dict]:
        normalized_query = query.lower().strip()
        
        if normalized_query in self.response_cache:
            return self.response_cache[normalized_query]
        
        for cached_query, cached_data in self.response_cache.items():
            similarity = self._calculate_similarity(normalized_query, cached_query)
            if similarity >= similarity_threshold:
                return cached_data
        
        return None
    
    def _calculate_similarity(self, query1: str, query2: str) -> float:
        words1 = set(query1.split())
        words2 = set(query2.split())
        if not words1 or not words2:
            return 0.0
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        return intersection / union
    
    def get_most_effective_responses(self, limit: int = 10) -> list:
        sorted_responses = sorted(
            self.response_effectiveness.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_responses[:limit]


class ContextualHistoryAnalyzer:
    def __init__(self, max_history: int = 100):
        self.conversation_history = deque(maxlen=max_history)
        self.pattern_sequences = defaultdict(int)
        self.user_preferences = {}
    
    def add_to_history(self, query: str, response: str, intent: str, confidence: float):
        entry = {
            "query": query,
            "response": response,
            "intent": intent,
            "confidence": confidence,
            "timestamp": datetime.now()
        }
        self.conversation_history.append(entry)
        
        if len(self.conversation_history) > 1:
            prev_intent = self.conversation_history[-2]["intent"]
            pattern = f"{prev_intent}->{intent}"
            self.pattern_sequences[pattern] += 1
    
    def predict_next_intent(self, current_intent: str) -> list:
        predictions = []
        for pattern, count in self.pattern_sequences.items():
            if pattern.startswith(current_intent + "->"):
                next_intent = pattern.split("->")[1]
                predictions.append((next_intent, count))
        
        return sorted(predictions, key=lambda x: x[1], reverse=True)
    
    def get_user_preferences(self) -> dict:
        if not self.conversation_history:
            return {}
        
        preferences = {
            "preferred_response_length": self._analyze_response_length_preference(),
            "preferred_detail_level": self._analyze_detail_preference(),
            "most_common_intents": self._analyze_intent_distribution()
        }
        return preferences
    
    def _analyze_response_length_preference(self) -> str:
        if not self.conversation_history:
            return "moderate"
        
        total_length = sum(len(entry["response"].split()) for entry in self.conversation_history)
        avg_length = total_length / len(self.conversation_history)
        
        if avg_length < 30:
            return "brief"
        elif avg_length > 80:
            return "detailed"
        else:
            return "moderate"
    
    def _analyze_detail_preference(self) -> str:
        if not self.conversation_history:
            return "moderate"
        
        total_confidence = sum(entry["confidence"] for entry in self.conversation_history)
        avg_confidence = total_confidence / len(self.conversation_history)
        
        if avg_confidence > 0.8:
            return "high_confidence_preferred"
        elif avg_confidence < 0.6:
            return "exploratory"
        else:
            return "balanced"
    
    def _analyze_intent_distribution(self) -> list:
        intent_counts = defaultdict(int)
        for entry in self.conversation_history:
            intent_counts[entry["intent"]] += 1
        
        sorted_intents = sorted(intent_counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_intents[:5]


class SuperInteligentAI:
    AVAILABLE_MODELS = {
        "local": "Local Inteligente",
        "meta-llama/llama-4-scout-17b-16e-instruct": "Meta Llama 4 Scout 17B",
        "moonshotai/Kimi-K2-Thinking:novita": "Kimi K2 Thinking"
    }
    
    API_URL = "https://router.huggingface.co/v1/chat/completions"
    
    def __init__(self):
        self.nlp_engine = AdvancedNLPEngine()
        self.knowledge_base = MassiveKnowledgeBase()
        self.memory = ContextualMemory()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.semantic_reasoner = SemanticReasoningEngine()
        self.contextual_reasoner = AdvancedContextualReasoner()
        self.diagnostics = SystemDiagnosticsAI()
        self.analogy_gen = AnalogyGenerator()
        self.predictor = PredictiveAnalyzer()
        self.adaptive_explainer = AdaptiveExplainer()
        self.context_manager = ConversationContextManager()
        self.conversation_context = ConversationContextManager()
        self.intent_clarifier = IntentClarifierEngine()
        self.pattern_learner = PatternLearner()
        self.error_handler = IntelligentErrorHandler()
        self.logical_reasoner = LogicalReasoningEngine()
        self.long_term_memory = LongTermMemory()
        self.adaptive_learning = AdaptiveLearningEngine()
        self.chain_of_thought = ChainOfThoughtReasoner()
        self.knowledge_ontology = KnowledgeOntology()
        self.semantic_disambiguator = SemanticDisambiguator()
        self.pattern_analyzer = AdvancedPatternAnalyzer()
        
        self.response_quality_scorer = ResponseQualityScorer()
        self.multi_hop_reasoner = MultiHopReasoningEngine()
        self.expertise_profiler = UserExpertiseProfiler()
        self.confidence_response_gen = ConfidenceAwareResponseGenerator()
        self.cross_domain_linker = CrossDomainKnowledgeLinker()
        self.response_cache_learner = ResponseCacheLearner()
        self.history_analyzer = ContextualHistoryAnalyzer()
        
        self.language = "es"
        self.conversation_style = "professional"
        self.current_model = "local"
        self.hf_token = self.load_hf_token()
        self.system_baseline = {}
        self.response_cache = {}
        self.command_history = deque(maxlen=100)
        self.executed_actions = []
        self.system_metrics = {}
        self.cache_info = {}
        self.temp_file_info = {}
        self.installed_apps = []
        self.startup_processes = []
        self.conversation_depth = 0
        self.user_intent_history = deque(maxlen=15)
        self.clarification_attempts = 0
        self.init_system_baseline()
        self._load_system_data()
        
    def _load_system_data(self):
        try:
            self._analyze_cache_files()
            self._analyze_temp_files()
            self._get_installed_software()
            self._analyze_startup_items()
        except:
            pass

    def _analyze_cache_files(self):
        cache_locations = []
        if platform.system() == "Windows":
            cache_locations = [
                os.path.expandvars(r"%TEMP%"),
                os.path.expandvars(r"%APPDATA%\Local\Temp"),
                os.path.expandvars(r"%APPDATA%\Local\Cache"),
            ]
        else:
            cache_locations = ["/tmp", os.path.expanduser("~/.cache")]
        
        total_size = 0
        file_count = 0
        try:
            for location in cache_locations:
                if os.path.exists(location):
                    for root, dirs, files in os.walk(location):
                        file_count += len(files)
                        for file in files:
                            try:
                                total_size += os.path.getsize(os.path.join(root, file))
                            except:
                                pass
        except:
            pass
        
        self.cache_info = {
            "total_size_mb": total_size / (1024*1024),
            "file_count": file_count,
            "locations": cache_locations
        }

    def _analyze_temp_files(self):
        temp_dir = os.path.expandvars(r"%TEMP%") if platform.system() == "Windows" else "/tmp"
        total_size = 0
        file_count = 0
        try:
            if os.path.exists(temp_dir):
                for root, dirs, files in os.walk(temp_dir):
                    file_count += len(files)
                    for file in files:
                        try:
                            total_size += os.path.getsize(os.path.join(root, file))
                        except:
                            pass
        except:
            pass
        
        self.temp_file_info = {
            "total_size_mb": total_size / (1024*1024),
            "file_count": file_count,
            "directory": temp_dir
        }

    def _get_installed_software(self):
        if platform.system() == "Windows":
            try:
                result = subprocess.run(["powershell", "-Command", 
                    "Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | " +
                    "Select-Object DisplayName | Where-Object {$_.DisplayName -ne $null} | Measure-Object"],
                    capture_output=True, text=True, timeout=5)
                self.installed_apps = result.stdout.count("DisplayName")
            except:
                self.installed_apps = 0

    def _analyze_startup_items(self):
        if PSUTIL_AVAILABLE:
            try:
                startup_count = 0
                for proc in psutil.process_iter(['pid', 'name']):
                    try:
                        startup_count += 1
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                self.startup_processes = min(startup_count, 100)
            except:
                pass

    def init_system_baseline(self):
        if not PSUTIL_AVAILABLE:
            return
        try:
            self.system_baseline = {
                "cpu": psutil.cpu_percent(interval=0.1),
                "memory": psutil.virtual_memory().percent,
                "disk": psutil.disk_usage('/').percent,
                "timestamp": datetime.now()
            }
        except:
            pass

    def _check_trigger(self, user_input: str, triggers: List[str]) -> bool:
        user_norm = self._normalize_for_comparison(user_input)
        for trigger in triggers:
            trigger_norm = self._normalize_for_comparison(trigger)
            if trigger_norm in user_norm or any(word in user_norm.split() for word in trigger_norm.split()):
                return True
        return False
    
    def _handle_command(self, user_input: str) -> Optional[str]:
        user_lower = user_input.lower().strip()
        
        clean_cache_triggers = ["limpiar caché", "clean cache", "borrar caché", "clear cache", "vaciar caché"]
        clear_temp_triggers = ["limpiar temp", "clear temp", "borrar temporal", "clear temporary"]
        show_cache_triggers = ["mostrar caché", "show cache", "cuánto caché", "cache size", "tamaño caché"]
        optimize_triggers = ["optimizar", "optimize", "limpiar sistema", "clean system"]
        process_triggers = ["procesos", "processes", "qué procesos", "what processes"]
        deep_analysis_triggers = ["análisis profundo", "deep analysis", "análisis completo", "complete analysis", "análisis detallado"]
        recommendations_triggers = ["recomendaciones", "recommendations", "sugerencias", "suggestions", "qué debo hacer"]
        cpu_education_triggers = ["educación cpu", "cpu education", "qué es cpu", "what is cpu", "cómo funciona cpu", "guía cpu"]
        ram_education_triggers = ["educación ram", "ram education", "qué es ram", "what is ram", "cómo funciona ram", "guía ram"]
        storage_education_triggers = ["educación almacenamiento", "storage education", "qué es disco", "what is hard drive", "guía disco"]
        security_triggers = ["seguridad", "security", "malware", "virus", "phishing", "guía seguridad", "how to stay safe"]
        windows_opt_triggers = ["windows optimize", "optimizar windows", "guía windows", "windows guide", "windows tips", "consejos windows"]
        
        if self._check_trigger(user_lower, security_triggers):
            return self._get_security_guide()
        if self._check_trigger(user_lower, windows_opt_triggers):
            return self._get_windows_optimization_guide()
        if self._check_trigger(user_lower, cpu_education_triggers):
            return self._get_cpu_education()
        if self._check_trigger(user_lower, ram_education_triggers):
            return self._get_ram_education()
        if self._check_trigger(user_lower, storage_education_triggers):
            return self._get_storage_education()
        if self._check_trigger(user_lower, deep_analysis_triggers):
            return self._get_deep_system_analysis()
        if self._check_trigger(user_lower, recommendations_triggers):
            return self._get_personalized_recommendations()
        if self._check_trigger(user_lower, clean_cache_triggers):
            return self._execute_clean_cache()
        if self._check_trigger(user_lower, clear_temp_triggers):
            return self._execute_clear_temp()
        if self._check_trigger(user_lower, show_cache_triggers):
            return self._show_cache_info()
        if self._check_trigger(user_lower, optimize_triggers):
            return self._execute_optimization()
        if self._check_trigger(user_lower, process_triggers):
            return self._show_processes()
        
        return None

    def _execute_clean_cache(self) -> str:
        if self.language == "es":
            status = "🧹 **INICIANDO LIMPIEZA DE CACHÉ**\n"
            status += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        else:
            status = "🧹 **STARTING CACHE CLEANUP**\n"
            status += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        
        deleted_files = 0
        freed_space = 0
        
        try:
            if platform.system() == "Windows":
                temp_dirs = [
                    os.path.expandvars(r"%TEMP%"),
                    os.path.expandvars(r"%APPDATA%\Local\Temp"),
                ]
            else:
                temp_dirs = ["/tmp"]
            
            for temp_dir in temp_dirs:
                if os.path.exists(temp_dir):
                    try:
                        for filename in os.listdir(temp_dir):
                            filepath = os.path.join(temp_dir, filename)
                            try:
                                if os.path.isfile(filepath):
                                    freed_space += os.path.getsize(filepath)
                                    os.remove(filepath)
                                    deleted_files += 1
                                elif os.path.isdir(filepath):
                                    shutil.rmtree(filepath, ignore_errors=True)
                                    deleted_files += 1
                            except:
                                pass
                    except:
                        pass
        except:
            pass
        
        self.executed_actions.append({
            "action": "clean_cache",
            "timestamp": datetime.now(),
            "files_deleted": deleted_files,
            "space_freed_mb": freed_space / (1024*1024)
        })
        
        if self.language == "es":
            status += f"\n✅ **CACHÉ LIMPIADO:**\n"
            status += f"📁 Archivos eliminados: {deleted_files}\n"
            status += f"💾 Espacio liberado: {freed_space / (1024*1024):.2f} MB\n"
            status += f"⏱️ Completado exitosamente!\n"
        else:
            status += f"\n✅ **CACHE CLEANED:**\n"
            status += f"📁 Files deleted: {deleted_files}\n"
            status += f"💾 Space freed: {freed_space / (1024*1024):.2f} MB\n"
            status += f"⏱️ Completed successfully!\n"
        
        return status

    def _execute_clear_temp(self) -> str:
        if self.language == "es":
            status = "🗑️ **LIMPIANDO ARCHIVOS TEMPORALES**\n"
            status += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        else:
            status = "🗑️ **CLEARING TEMPORARY FILES**\n"
            status += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        
        deleted_files = 0
        freed_space = 0
        
        try:
            temp_dir = os.path.expandvars(r"%TEMP%") if platform.system() == "Windows" else "/tmp"
            if os.path.exists(temp_dir):
                for filename in os.listdir(temp_dir):
                    filepath = os.path.join(temp_dir, filename)
                    try:
                        if os.path.isfile(filepath):
                            freed_space += os.path.getsize(filepath)
                            os.remove(filepath)
                            deleted_files += 1
                    except:
                        pass
        except:
            pass
        
        self.executed_actions.append({
            "action": "clear_temp",
            "timestamp": datetime.now(),
            "files_deleted": deleted_files
        })
        
        if self.language == "es":
            status += f"\n✅ **TEMPORALES LIMPIADOS:**\n"
            status += f"🗂️ Archivos removidos: {deleted_files}\n"
            status += f"💾 Espacio liberado: {freed_space / (1024*1024):.2f} MB\n"
        else:
            status += f"\n✅ **TEMP FILES CLEARED:**\n"
            status += f"🗂️ Files removed: {deleted_files}\n"
            status += f"💾 Space freed: {freed_space / (1024*1024):.2f} MB\n"
        
        return status

    def _show_cache_info(self) -> str:
        cache_size_mb = self.cache_info.get("total_size_mb", 0)
        file_count = self.cache_info.get("file_count", 0)
        
        if self.language == "es":
            return f"""💾 **INFORMACIÓN DE CACHÉ**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Tamaño total: {cache_size_mb:.2f} MB
📁 Archivos: {file_count}
📍 Ubicaciones: {len(self.cache_info.get('locations', []))}

{'⚠️ Tu caché es bastante grande. Considera limpiarla.' if cache_size_mb > 500 else '✅ Tu caché está en un tamaño normal.'}

💡 Escribe 'limpiar caché' para liberar espacio."""
        else:
            return f"""💾 **CACHE INFORMATION**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Total size: {cache_size_mb:.2f} MB
📁 Files: {file_count}
📍 Locations: {len(self.cache_info.get('locations', []))}

{'⚠️ Your cache is quite large. Consider cleaning it.' if cache_size_mb > 500 else '✅ Your cache size is normal.'}

💡 Type 'clean cache' to free up space."""

    def _execute_optimization(self) -> str:
        if not PSUTIL_AVAILABLE:
            return "⚠️ psutil necesario" if self.language == "es" else "⚠️ psutil required"
        
        try:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            cpu = psutil.cpu_percent(interval=0.5)
            
            actions = []
            improvements = 0
            
            if memory.percent > 75:
                actions.append("💡 Memoria alta detectada" if self.language == "es" else "💡 High memory detected")
                improvements += 1
            
            if disk.percent > 85:
                actions.append("💾 Disco casi lleno" if self.language == "es" else "💾 Disk almost full")
                improvements += 1
            
            if cpu > 80:
                actions.append("⚡ CPU muy ocupada" if self.language == "es" else "⚡ CPU very busy")
                improvements += 1
            
            cache_size = self.cache_info.get("total_size_mb", 0)
            if cache_size > 500:
                actions.append(f"🧹 Caché grande: {cache_size:.1f}MB" if self.language == "es" 
                             else f"🧹 Large cache: {cache_size:.1f}MB")
                improvements += 1
            
            if self.language == "es":
                report = f"🔧 **REPORTE DE OPTIMIZACIÓN**\n"
                report += f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                report += f"Problemas encontrados: {improvements}\n\n"
                for action in actions:
                    report += f"• {action}\n"
                if improvements == 0:
                    report += "\n✅ Tu sistema está bien optimizado!\n"
            else:
                report = f"🔧 **OPTIMIZATION REPORT**\n"
                report += f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                report += f"Issues found: {improvements}\n\n"
                for action in actions:
                    report += f"• {action}\n"
                if improvements == 0:
                    report += "\n✅ Your system is well optimized!\n"
            
            self.executed_actions.append({
                "action": "optimization_check",
                "timestamp": datetime.now(),
                "issues_found": improvements
            })
            
            return report
        except:
            return "❌ Error" if self.language == "es" else "❌ Error"

    def _get_deep_system_analysis(self) -> str:
        if not PSUTIL_AVAILABLE:
            return "⚠️ psutil required" if self.language == "en" else "⚠️ psutil necesario"
        
        try:
            cpu_freq = psutil.cpu_freq()
            cpu_count = psutil.cpu_count()
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            disk = psutil.disk_usage('/')
            
            if self.language == "es":
                report = "🔬 **ANÁLISIS PROFUNDO DEL SISTEMA**\n"
                report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                report += "**PROCESADOR (CPU):**\n"
                report += f"  • Núcleos: {cpu_count}\n"
                if cpu_freq:
                    report += f"  • Frecuencia actual: {cpu_freq.current:.2f} MHz\n"
                    report += f"  • Máxima: {cpu_freq.max:.2f} MHz\n"
                
                report += "\n**MEMORIA:**\n"
                report += f"  • Total: {memory.total // (1024**3)} GB\n"
                report += f"  • Disponible: {memory.available // (1024**3)} GB\n"
                report += f"  • Usada: {memory.percent}%\n"
                report += f"  • Swap Total: {swap.total // (1024**3)} GB\n"
                
                report += "\n**ALMACENAMIENTO:**\n"
                report += f"  • Total: {disk.total // (1024**3)} GB\n"
                report += f"  • Usado: {disk.used // (1024**3)} GB ({disk.percent}%)\n"
                report += f"  • Libre: {disk.free // (1024**3)} GB\n"
                
                report += "\n**TIEMPO DE ACTIVIDAD:**\n"
                report += f"  • Última reinicia: {boot_time.strftime('%d/%m/%Y %H:%M:%S')}\n"
                
            else:
                report = "🔬 **DEEP SYSTEM ANALYSIS**\n"
                report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                report += "**PROCESSOR (CPU):**\n"
                report += f"  • Cores: {cpu_count}\n"
                if cpu_freq:
                    report += f"  • Current Frequency: {cpu_freq.current:.2f} MHz\n"
                    report += f"  • Max: {cpu_freq.max:.2f} MHz\n"
                
                report += "\n**MEMORY:**\n"
                report += f"  • Total: {memory.total // (1024**3)} GB\n"
                report += f"  • Available: {memory.available // (1024**3)} GB\n"
                report += f"  • Used: {memory.percent}%\n"
                report += f"  • Swap Total: {swap.total // (1024**3)} GB\n"
                
                report += "\n**STORAGE:**\n"
                report += f"  • Total: {disk.total // (1024**3)} GB\n"
                report += f"  • Used: {disk.used // (1024**3)} GB ({disk.percent}%)\n"
                report += f"  • Free: {disk.free // (1024**3)} GB\n"
                
                report += "\n**UPTIME:**\n"
                report += f"  • Last Boot: {boot_time.strftime('%d/%m/%Y %H:%M:%S')}\n"
            
            return report
        except Exception as e:
            return f"❌ Error: {str(e)}"

    def _get_personalized_recommendations(self) -> str:
        if not PSUTIL_AVAILABLE:
            return "⚠️ psutil required" if self.language == "en" else "⚠️ psutil necesario"
        
        try:
            recommendations = []
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            cpu = psutil.cpu_percent(interval=1)
            
            if memory.percent > 85:
                msg_es = "🔴 CRÍTICO: Tu memoria está al límite. Cierra programas innecesarios inmediatamente."
                msg_en = "🔴 CRITICAL: Your memory is at limit. Close unnecessary programs immediately."
                recommendations.append((msg_es, msg_en, "critical"))
            elif memory.percent > 75:
                msg_es = "🟠 ALTO: Tu memoria está muy llena. Considera cerrar algunos programas."
                msg_en = "🟠 HIGH: Your memory is very full. Consider closing some programs."
                recommendations.append((msg_es, msg_en, "high"))
            
            if disk.percent > 90:
                msg_es = "🔴 CRÍTICO: Tu disco está casi lleno. Elimina archivos urgentemente."
                msg_en = "🔴 CRITICAL: Your disk is almost full. Delete files urgently."
                recommendations.append((msg_es, msg_en, "critical"))
            elif disk.percent > 80:
                msg_es = "🟠 ALTO: Tu disco está muy lleno. Limpia archivos temporales y caché."
                msg_en = "🟠 HIGH: Your disk is very full. Clean temp files and cache."
                recommendations.append((msg_es, msg_en, "high"))
            
            if cpu > 85:
                msg_es = "🟠 ALTO: Tu CPU está muy ocupada. Esto puede ralentizar tu sistema."
                msg_en = "🟠 HIGH: Your CPU is very busy. This can slow down your system."
                recommendations.append((msg_es, msg_en, "high"))
            
            cache_size = self.cache_info.get("total_size_mb", 0)
            if cache_size > 1000:
                msg_es = "💡 Tu caché es muy grande. Puedo limpiarla para liberar espacio."
                msg_en = "💡 Your cache is very large. I can clean it to free up space."
                recommendations.append((msg_es, msg_en, "info"))
            
            if self.language == "es":
                report = "💡 **RECOMENDACIONES PERSONALIZADAS**\n"
                report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                if not recommendations:
                    report += "✅ Tu sistema está funcionando muy bien. ¡Sin problemas detectados!\n"
                else:
                    for msg_es, _, priority in recommendations:
                        report += f"{msg_es}\n\n"
            else:
                report = "💡 **PERSONALIZED RECOMMENDATIONS**\n"
                report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                if not recommendations:
                    report += "✅ Your system is running very well. No issues detected!\n"
                else:
                    for _, msg_en, priority in recommendations:
                        report += f"{msg_en}\n\n"
            
            return report
        except Exception as e:
            return f"❌ Error: {str(e)}"

    def _show_processes(self) -> str:
        if not PSUTIL_AVAILABLE:
            return "⚠️ psutil needed" if self.language == "es" else "⚠️ psutil needed"
        
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
                try:
                    processes.append((proc.info['name'], proc.info['memory_percent']))
                except:
                    pass
            
            top_procs = sorted(processes, key=lambda x: x[1], reverse=True)[:10]
            
            if self.language == "es":
                report = f"📊 **TOP 10 PROCESOS (Por Memoria)**\n"
                report += f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            else:
                report = f"📊 **TOP 10 PROCESSES (By Memory)**\n"
                report += f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            
            for name, mem_percent in top_procs:
                report += f"• {name}: {mem_percent:.2f}%\n"
            
            return report
        except:
            return "❌ Error" if self.language == "es" else "❌ Error"

    def _get_cpu_education(self) -> str:
        if self.language == "es":
            return """📚 **GUÍA EDUCATIVA: PROCESADOR (CPU)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**¿QUÉ ES UN PROCESADOR?**
El procesador es el corazón de tu computadora. Ejecuta todas las instrucciones de los programas que usas. Sin CPU, tu computadora no podría hacer nada.

**ESPECIFICACIONES IMPORTANTES:**

🔹 **GHz (Gigahertzios)**: Velocidad de procesamiento
   • Más GHz = procesa más instrucciones por segundo
   • Típico: 2.4 GHz - 5.0 GHz
   • Más rápido = mejor rendimiento

🔹 **Núcleos (Cores)**: Cantidad de procesadores en uno
   • Más núcleos = multitarea mejor
   • 4 núcleos: suficiente para uso normal
   • 8+ núcleos: para gaming, edición, programación
   • Cada núcleo trabaja independientemente

🔹 **Generación**: Tecnología de fabricación
   • Más nueva = más eficiente
   • Consume menos energía
   • Mejor rendimiento

**TIPOS DE PROCESADORES:**
• Intel: Core i3, i5, i7, i9, Xeon
• AMD: Ryzen 3, 5, 7, 9, Threadripper
• ARM: Para smartphones y tablets

**USO DE CPU EN TU SISTEMA:**
Porcentaje bajo (0-30%): Normal, tu PC está descansando
Porcentaje medio (30-70%): Actividad normal
Porcentaje alto (70-100%): Tu PC está trabajando duro

**CÓMO REDUCIR USO DE CPU:**
• Cierra navegadores con muchas pestañas
• Desinstala software que no usas
• Usa menos programas a la vez
• Actualiza Windows y drivers
• Escanea por malware
"""
        else:
            return """📚 **EDUCATIONAL GUIDE: PROCESSOR (CPU)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**WHAT IS A PROCESSOR?**
The processor is your computer's heart. It executes all instructions from programs. Without CPU, your computer would do nothing.

**IMPORTANT SPECIFICATIONS:**

🔹 **GHz (Gigahertz)**: Processing speed
   • More GHz = processes more instructions per second
   • Typical: 2.4 GHz - 5.0 GHz
   • Faster = better performance

🔹 **Cores**: Number of processors in one
   • More cores = better multitasking
   • 4 cores: sufficient for normal use
   • 8+ cores: for gaming, editing, programming
   • Each core works independently

🔹 **Generation**: Manufacturing technology
   • Newer = more efficient
   • Less power consumption
   • Better performance

**PROCESSOR TYPES:**
• Intel: Core i3, i5, i7, i9, Xeon
• AMD: Ryzen 3, 5, 7, 9, Threadripper
• ARM: For smartphones and tablets

**CPU USAGE IN YOUR SYSTEM:**
Low percentage (0-30%): Normal, your PC is resting
Medium percentage (30-70%): Normal activity
High percentage (70-100%): Your PC is working hard

**HOW TO REDUCE CPU USAGE:**
• Close browsers with many tabs
• Uninstall unused software
• Use fewer programs at once
• Update Windows and drivers
• Scan for malware
"""

    def _get_ram_education(self) -> str:
        if self.language == "es":
            return """📚 **GUÍA EDUCATIVA: MEMORIA RAM**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**¿QUÉ ES LA RAM?**
RAM (Memoria de Acceso Aleatorio) es memoria TEMPORAL ultrarrápida. Tu computadora la usa mientras trabaja. Se borra cuando apagas.

**CARACTERÍSTICAS CLAVE:**

🔹 **VELOCIDAD**: Extremadamente rápida
   • Es mucho más rápida que el disco duro
   • Acceso instantáneo a datos
   • Esencial para rendimiento

🔹 **TAMAÑO TÍPICO**:
   • 4 GB: Mínimo aceptable (2020+)
   • 8 GB: Recomendado para la mayoría
   • 16 GB: Gaming, edición, programación
   • 32+ GB: Workstations profesionales

🔹 **VELOCIDAD DE RAM**:
   • DDR4: Tecnología actual (2015-2022)
   • DDR5: Nuevas (2022+)
   • Medida en MHz

**CÓMO FUNCIONA:**
1. Ejecutas un programa
2. Se carga en RAM
3. CPU accede a datos de RAM
4. Todo es muy rápido
5. Cierras el programa, se libera RAM

**POR QUÉ IMPORTA:**
Más RAM = puedes abrir más programas sin ralentización
Menos RAM = todo se ralentiza, el disco compensa

**CÓMO REDUCIR USO DE RAM:**
• Cierra programas que no usas
• Reduce pestañas del navegador
• Reinicia tu PC periódicamente
• Desinstala software innecesario
• Actualiza antivirus

**¿NECESITAS MÁS RAM?**
Si tu uso está siempre >80%, considera actualizar.
Normalmente cuesta $30-150 USD.
"""
        else:
            return """📚 **EDUCATIONAL GUIDE: RAM MEMORY**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**WHAT IS RAM?**
RAM (Random Access Memory) is TEMPORARY ultrafast memory. Your computer uses it while working. It clears when you turn off.

**KEY CHARACTERISTICS:**

🔹 **SPEED**: Extremely fast
   • Much faster than hard drive
   • Instant data access
   • Essential for performance

🔹 **TYPICAL SIZE**:
   • 4 GB: Minimum acceptable (2020+)
   • 8 GB: Recommended for most users
   • 16 GB: Gaming, editing, programming
   • 32+ GB: Professional workstations

🔹 **RAM SPEED**:
   • DDR4: Current technology (2015-2022)
   • DDR5: Newest (2022+)
   • Measured in MHz

**HOW IT WORKS:**
1. You run a program
2. It loads into RAM
3. CPU accesses data from RAM
4. Everything is very fast
5. Close program, RAM is freed

**WHY IT MATTERS:**
More RAM = can open more programs without lag
Less RAM = everything slows down, disk compensates

**HOW TO REDUCE RAM USAGE:**
• Close unused programs
• Reduce browser tabs
• Restart PC periodically
• Uninstall unnecessary software
• Update antivirus

**DO YOU NEED MORE RAM?**
If usage is always >80%, consider upgrading.
Usually costs $30-150 USD.
"""

    def _get_security_guide(self) -> str:
        if self.language == "es":
            return """🔒 **GUÍA DE SEGURIDAD EN INTERNET**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**AMENAZAS PRINCIPALES:**

🔴 **Malware (Software Malicioso)**
   • Virus: Se replican como archivos
   • Troyanos: Se disfrazan de programas legales
   • Ransomware: Encripta tus archivos y pide rescate
   • Spyware: Te espía sin que lo sepas
   • Adware: Muestra anuncios no deseados

🔴 **Phishing**
   • Correos falsos que parecen reales
   • Roban contraseñas y datos personales
   • Incluyen enlaces a sitios falsos

🔴 **Contraseñas Débiles**
   • Fáciles de adivinar
   • Reutilizadas en múltiples sitios
   • Escritas en papelitos

**MEDIDAS DE PROTECCIÓN:**

✅ **Antivirus y Firewall**
   • Windows Defender (gratuito, incluido)
   • Mantén siempre actualizado
   • Realiza escaneos regulares

✅ **Contraseñas Fuertes**
   • Mínimo 12 caracteres
   • Mezcla mayúsculas, minúsculas, números, símbolos
   • Diferentes para cada sitio importante
   • Usa gestor de contraseñas (1Password, LastPass)

✅ **Actualizaciones**
   • Mantén Windows actualizado
   • Actualiza todos los programas
   • Especialmente navegadores y software común

✅ **Navegación Segura**
   • No hagas clic en enlaces sospechosos
   • Verifica direcciones de sitios (https://)
   • Desconfía de ofertas "demasiado buenas"
   • No descarges archivos de fuentes desconocidas

✅ **Copias de Seguridad**
   • Haz backup regular de archivos importantes
   • Usa disco externo o nube (OneDrive, Google Drive)
   • Guarda en múltiples ubicaciones

✅ **Redes WiFi Públicas**
   • Evita transacciones bancarias en WiFi público
   • Usa VPN en redes públicas
   • Desactiva compartición de archivos

**SEÑALES DE ALERTA:**
• Desempeño lento sin razón
• Programas que no instalaste
• Ventanas emergentes continuas
• Cambios en la página de inicio
• Antivirus que aparece desactivado

**QUÉ HACER SI ESTÁS INFECTADO:**
1. Desconecta de internet inmediatamente
2. Ejecuta escaneo antivirus en modo seguro
3. Considera limpiar disco duro completamente
4. Cambia todas tus contraseñas desde otro dispositivo
"""
        else:
            return """🔒 **INTERNET SECURITY GUIDE**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**MAIN THREATS:**

🔴 **Malware (Malicious Software)**
   • Viruses: Replicate like files
   • Trojans: Disguise as legitimate programs
   • Ransomware: Encrypts files, demands ransom
   • Spyware: Spies without your knowledge
   • Adware: Shows unwanted ads

🔴 **Phishing**
   • Fake emails that look real
   • Steal passwords and personal data
   • Include links to fake sites

🔴 **Weak Passwords**
   • Easy to guess
   • Reused across multiple sites
   • Written on sticky notes

**PROTECTION MEASURES:**

✅ **Antivirus and Firewall**
   • Windows Defender (free, included)
   • Keep always updated
   • Run scans regularly

✅ **Strong Passwords**
   • Minimum 12 characters
   • Mix uppercase, lowercase, numbers, symbols
   • Different for each important site
   • Use password manager (1Password, LastPass)

✅ **Updates**
   • Keep Windows updated
   • Update all programs
   • Especially browsers and common software

✅ **Safe Browsing**
   • Don't click suspicious links
   • Check site addresses (https://)
   • Be skeptical of "too good" offers
   • Don't download from unknown sources

✅ **Backups**
   • Regularly backup important files
   • Use external drive or cloud (OneDrive, Google Drive)
   • Store in multiple locations

✅ **Public WiFi**
   • Avoid banking on public WiFi
   • Use VPN on public networks
   • Disable file sharing

**WARNING SIGNS:**
• Unexpected slowdown
• Programs you didn't install
• Continuous pop-ups
• Homepage changes
• Antivirus appears disabled

**IF YOU'RE INFECTED:**
1. Disconnect from internet immediately
2. Run antivirus scan in safe mode
3. Consider complete disk clean
4. Change all passwords from another device
"""

    def _get_windows_optimization_guide(self) -> str:
        if self.language == "es":
            return """⚡ **GUÍA COMPLETA: OPTIMIZACIÓN DE WINDOWS**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**LIMPIEZA DEL SISTEMA:**

🧹 **Archivos Temporales**
   • C:\\\\Users\\\\[tu usuario]\\\\AppData\\\\Local\\\\Temp
   • C:\\\\Windows\\\\Temp
   • Limpia regularmente

🗑️ **Papelera de Reciclaje**
   • Vacía la papelera mensualmente
   • Los archivos liberan espacio real

📦 **Desinstalar Programas**
   • Panel de Control > Programas > Desinstalar
   • Elimina software que no usas
   • Revisa programas de inicio

**OPTIMIZACIÓN DE RENDIMIENTO:**

⚙️ **Gestor de Tareas (Ctrl+Shift+Esc)**
   • Pestaña Rendimiento: Ver uso de recursos
   • Pestaña Procesos: Programa que consume más
   • Pestaña Inicio: Programas al encender

📊 **Servicios Innecesarios**
   • services.msc para ver servicios
   • Desactiva solo si sabes qué haces
   • Muchos pueden ralentizar el sistema

💾 **Mantenimiento de Disco**
   • Desfragmentar HDD (no SSD)
   • Limpiar disco: Propiedades > Liberador espacio
   • Ejecuta regularmente

🔄 **Actualización de Drivers**
   • Controladores de GPU (Nvidia, AMD, Intel)
   • Controladores de red
   • Muchas mejoras en rendimiento

**INICIACIÓN RÁPIDA:**

⚡ **Inicio Rápido (Fast Startup)**
   • Reduce tiempo de arranque
   • Habilitado por defecto en Windows 10/11
   • Muy recomendado

🏃 **Programas de Inicio**
   • Ctrl+Shift+Esc > Pestaña Inicio
   • Desactiva lo que no necesitas
   • Ahorra RAM y tiempo de arranque

**MEMORIA VIRTUAL:**

🔧 **Aumentar Memoria Virtual**
   • Si tu RAM es limitada
   • Sistema > Configuración avanzada > Rendimiento
   • NO es sustituto de RAM física

**MONITOREO CONTINUO:**

📈 **Recursos de Sistema**
   • Monitor regularmente CPU, RAM, Disco
   • Toma acciones proactivas
   • Previene problemas mayores

✅ **Mantenimiento Regular**
   • Semanal: Vacía papelera, cierra navegadores
   • Mensual: Limpiar temporales, revisar discos
   • Trimestral: Actualizar todo, revisar malware
   • Anual: Limpieza profunda, considerar backup
"""
        else:
            return """⚡ **COMPLETE GUIDE: WINDOWS OPTIMIZATION**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**SYSTEM CLEANING:**

🧹 **Temporary Files**
   • C:\\\\Users\\\\[your user]\\\\AppData\\\\Local\\\\Temp
   • C:\\\\Windows\\\\Temp
   • Clean regularly

🗑️ **Recycle Bin**
   • Empty trash monthly
   • Files actually free space

📦 **Uninstall Programs**
   • Control Panel > Programs > Uninstall
   • Remove unused software
   • Review startup programs

**PERFORMANCE OPTIMIZATION:**

⚙️ **Task Manager (Ctrl+Shift+Esc)**
   • Performance tab: View resource usage
   • Processes tab: Programs using most
   • Startup tab: Programs on boot

📊 **Unnecessary Services**
   • services.msc to see services
   • Only disable if you know what you do
   • Many can slow system

💾 **Disk Maintenance**
   • Defragment HDD (not SSD)
   • Clean disk: Properties > Disk Cleanup
   • Run regularly

🔄 **Driver Updates**
   • GPU drivers (Nvidia, AMD, Intel)
   • Network drivers
   • Many performance improvements

**FAST STARTUP:**

⚡ **Fast Startup**
   • Reduces boot time
   • Enabled by default in Windows 10/11
   • Highly recommended

🏃 **Startup Programs**
   • Ctrl+Shift+Esc > Startup tab
   • Disable what you don't need
   • Saves RAM and boot time

**VIRTUAL MEMORY:**

🔧 **Increase Virtual Memory**
   • If your RAM is limited
   • System > Advanced settings > Performance
   • NOT a substitute for physical RAM

**CONTINUOUS MONITORING:**

📈 **System Resources**
   • Monitor CPU, RAM, Disk regularly
   • Take proactive actions
   • Prevents bigger problems

✅ **Regular Maintenance**
   • Weekly: Empty trash, close browsers
   • Monthly: Clean temps, check disks
   • Quarterly: Update all, scan malware
   • Yearly: Deep clean, consider backup
"""

    def _get_storage_education(self) -> str:
        if self.language == "es":
            return """📚 **GUÍA EDUCATIVA: ALMACENAMIENTO (DISCO DURO)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**¿QUÉ ES EL DISCO DURO?**
Es el almacenamiento permanente de tu computadora. Guarda archivos, programas y sistema operativo incluso cuando la apagas.

**DOS TIPOS PRINCIPALES:**

🔹 **HDD (Hard Disk Drive)**:
   • Tecnología magnética (más antigua)
   • Más lento (5400-7200 RPM)
   • Más económico
   • Típico: $30-60 por TB

🔹 **SSD (Solid State Drive)**:
   • Tecnología de chips (más moderna)
   • Mucho más rápido (500+ MB/s)
   • Más caro pero vale la pena
   • Típico: $60-120 por TB
   • SIN partes móviles = más durabilidad

**¿CUÁL ELEGIR?**
• SSD: Mejor rendimiento, recomendado para 2024+
• HDD: Almacenamiento económico para archivos

**CAPACIDADES TÍPICAS:**
• 256 GB: Muy pequeño (solo SO + programas)
• 512 GB: Mínimo para productividad
• 1 TB (1000 GB): Recomendado
• 2+ TB: Para archivos, videos, etc.

**VELOCIDAD DE LECTURA/ESCRITURA:**
HDD: 100-200 MB/s
SSD: 500-3500+ MB/s (¡10-30x más rápido!)

**MANTENIMIENTO:**
• No lo golpees (especialmente HDD)
• Mantén buena ventilación
• Desfragmenta HDD ocasionalmente
• Hace copias de seguridad regulares
• Limpia archivos temporales

**ESPACIO DISPONIBLE:**
Mantén siempre 10%+ libre
• Menos de 10%: Sistema lento
• Menos de 5%: Crítico, problemas graves

**CÓMO LIBERAR ESPACIO:**
• Elimina archivos grandes no usados
• Limpia descargas antiguas
• Desinstala programas innecesarios
• Vacía papelera de reciclaje
• Elimina archivos duplicados
"""
        else:
            return """📚 **EDUCATIONAL GUIDE: STORAGE (HARD DISK)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**WHAT IS A HARD DISK?**
It's your computer's permanent storage. It saves files, programs, and OS even when powered off.

**TWO MAIN TYPES:**

🔹 **HDD (Hard Disk Drive)**:
   • Magnetic technology (older)
   • Slower (5400-7200 RPM)
   • More economical
   • Typical: $30-60 per TB

🔹 **SSD (Solid State Drive)**:
   • Chip technology (modern)
   • Much faster (500+ MB/s)
   • More expensive but worth it
   • Typical: $60-120 per TB
   • NO moving parts = more durable

**WHICH TO CHOOSE?**
• SSD: Better performance, recommended for 2024+
• HDD: Economic storage for files

**TYPICAL CAPACITIES:**
• 256 GB: Too small (only OS + programs)
• 512 GB: Minimum for productivity
• 1 TB (1000 GB): Recommended
• 2+ TB: For files, videos, etc.

**READ/WRITE SPEED:**
HDD: 100-200 MB/s
SSD: 500-3500+ MB/s (10-30x faster!)

**MAINTENANCE:**
• Don't drop it (especially HDD)
• Keep good ventilation
• Defragment HDD occasionally
• Make regular backups
• Clean temporary files

**AVAILABLE SPACE:**
Always keep 10%+ free
• Less than 10%: System slow
• Less than 5%: Critical, serious problems

**HOW TO FREE UP SPACE:**
• Delete large unused files
• Clean old downloads
• Uninstall unnecessary programs
• Empty recycle bin
• Delete duplicate files
"""

    def _infer_intent_from_keywords(self, user_input: str) -> Optional[str]:
        user_lower = user_input.lower().strip()
        
        keyword_intents = {
            "es": {
                "system_check": ["pc", "sistema", "estado", "salud", "como está", "cómo está", "chequeo", "check", "status", "análisis", "analizar", "revisar", "ver"],
                "performance": ["lento", "lenta", "lag", "congelada", "congelado", "rápido", "velocidad", "rendimiento", "performance"],
                "memory": ["ram", "memoria", "gb", "free", "disponible", "usado", "cuánta"],
                "cpu": ["cpu", "procesador", "núcleos", "cores", "ghz", "velocidad"],
                "disk": ["disco", "almacenamiento", "storage", "espacio", "tb", "lleno"],
                "processes": ["procesos", "apps", "aplicaciones", "programas", "qué está", "ejecutando"],
                "help": ["ayuda", "manual", "comandos", "help", "qué puedo", "cómo"]
            },
            "en": {
                "system_check": ["pc", "system", "status", "health", "how is", "check", "analyze", "review", "see"],
                "performance": ["slow", "lag", "frozen", "fast", "speed", "performance", "sluggish"],
                "memory": ["ram", "memory", "gb", "free", "available", "used", "how much"],
                "cpu": ["cpu", "processor", "cores", "ghz", "speed"],
                "disk": ["disk", "storage", "space", "tb", "full"],
                "processes": ["processes", "apps", "applications", "programs", "what is", "running"],
                "help": ["help", "manual", "commands", "what can", "how can"]
            }
        }
        
        lang = self.memory.detect_language(user_input)
        keywords = keyword_intents.get(lang, keyword_intents["es"])
        
        for intent, words in keywords.items():
            for word in words:
                if word in user_lower:
                    return intent
        
        return None
    
    def load_hf_token(self):
        try:
            if os.path.exists("hf_token.txt"):
                with open("hf_token.txt", "r") as f:
                    return f.read().strip()
        except:
            pass
        return os.environ.get("HF_TOKEN")
    
    def save_hf_token(self, token):
        try:
            with open("hf_token.txt", "w") as f:
                f.write(token)
            self.hf_token = token
            return True
        except:
            return False
    
    def set_model(self, model_id):
        if model_id in self.AVAILABLE_MODELS:
            self.current_model = model_id
            return True
        return False
    
    def query_hf_api(self, user_message: str) -> str:
        if not REQUESTS_AVAILABLE:
            return "Error: requests library not available"
        if not self.hf_token:
            return "Error: HF_TOKEN environment variable not set"
        
        try:
            headers = {
                "Authorization": f"Bearer {self.hf_token}",
            }
            payload = {
                "messages": [
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                "model": self.current_model
            }
            response = requests.post(self.API_URL, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"]
            return "Error: No response from API"
        except requests.exceptions.Timeout:
            return "Error: API request timeout (30s)"
        except requests.exceptions.ConnectionError:
            return "Error: Cannot connect to HuggingFace API"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def process_input(self, user_input: str) -> str:
        if not user_input.strip():
            if self.language == "es":
                return "💭 Estoy aquí y listo para ayudarte. ¿Qué necesitas?"
            else:
                return "💭 I'm here and ready to help. What do you need?"
        
        if self.current_model != "local":
            return self.query_hf_api(user_input)
        
        self.language = self.memory.detect_language(user_input)
        self.conversation_depth += 1
        
        cached_response = self.response_cache_learner.get_cached_response(user_input, similarity_threshold=0.88)
        if cached_response and cached_response["effectiveness"] > 0.75:
            self.history_analyzer.add_to_history(user_input, cached_response["response"], "cached", 0.95)
            return cached_response["response"]
        
        contextual_info = self.contextual_reasoner.build_contextual_understanding(user_input, self.language)
        
        sentiment = self.sentiment_analyzer.analyze(user_input, self.language)
        
        command_response = self._handle_command(user_input)
        if command_response:
            self.memory.add_interaction(user_input, command_response, "command")
            self.command_history.append((datetime.now(), user_input, command_response))
            return command_response
        
        inferred_intent = self._infer_intent_from_keywords(user_input)
        if inferred_intent:
            intent, confidence = inferred_intent, 0.95
        else:
            intent, confidence = self.nlp_engine.detect_intent(user_input, self.language)
        
        self.user_intent_history.append((intent, confidence, datetime.now()))
        self.conversation_context.add_topic(intent, user_input)
        
        if confidence < 0.55 and len(user_input.split()) < 5 and not inferred_intent:
            if self.clarification_attempts < 2:
                self.clarification_attempts += 1
                return self.intent_clarifier.generate_clarification("general_request", self.language)
            self.clarification_attempts = 0
        
        if self.conversation_context.detect_clarification_need(user_input):
            self.clarification_attempts = 0
        else:
            self.clarification_attempts = 0
        
        diagnosis = None
        if "problema" in user_input.lower() or "issue" in user_input.lower() or intent in ["troubleshooting", "help_request"]:
            diagnosis = self.diagnostics.diagnose(user_input, self.language)
        
        response = self._generate_intelligent_response(user_input, intent, confidence, diagnosis, sentiment)
        
        if sentiment["type"] == "negative" and not response.startswith("📋"):
            if self.language == "es":
                response = "😟 Veo que estás frustrado. " + response
            else:
                response = "😟 I see you're frustrated. " + response
        
        if intent in ["troubleshooting", "performance", "specific_help"]:
            if self.language == "es":
                response = f"✓ Entiendo que tienes un problema con {intent}. " + response
            else:
                response = f"✓ I understand you need help with {intent}. " + response
        
        predictions = self.predictor.predict_next_question(user_input, self.language)
        if predictions and confidence < 0.7:
            if self.language == "es":
                response += f"\n\n💡 **Podría ser útil:**\n" + "\n".join([f"• {p}" for p in predictions[:2]])
            else:
                response += f"\n\n💡 **Might be helpful:**\n" + "\n".join([f"• {p}" for p in predictions[:2]])
        
        self.pattern_learner.learn_from_interaction(user_input, response, sentiment["type"])
        
        if self.context_manager.is_follow_up(intent):
            if self.language == "es":
                response = "📍 Veo que seguimos con el mismo tema. " + response
            else:
                response = "📍 I see we're continuing with the same topic. " + response
        
        self.memory.add_interaction(user_input, response, intent)
        
        quality_score = self.response_quality_scorer.score_response(user_input, response, confidence)
        self.response_cache_learner.cache_response(user_input, response, effectiveness_score=quality_score)
        self.history_analyzer.add_to_history(user_input, response, intent, confidence)
        
        return response

    def _generate_intelligent_response(self, user_input: str, intent: str, confidence: float, diagnosis: dict = None, sentiment: dict = None) -> str:
        user_lower = user_input.lower().strip()
        user_normalized = self._normalize_for_comparison(user_lower)
        kb = self.knowledge_base
        lang = self.language
        
        expertise_level = self.expertise_profiler.detect_expertise_level(user_input)
        self.expertise_profiler.update_profile(expertise_level)
        adaptation = self.expertise_profiler.get_adaptation_level()
        
        multi_hop_result = self.multi_hop_reasoner.find_multi_hop_reasoning(
            user_lower.split()[0] if user_lower.split() else "info", hops=2
        )
        
        if intent == "system_check" and confidence > 0.9:
            analysis = self._get_advanced_analysis()
            return analysis
        
        if intent == "performance" and confidence > 0.9:
            if lang == "es":
                analysis = "🚀 **ANÁLISIS DE RENDIMIENTO**\n━━━━━━━━━━━━━━━━\n\n"
                analysis += self._get_advanced_analysis()
                analysis += "\n\n💡 **TIPS PARA MEJORAR:**\n"
                analysis += "• Cierra pestañas innecesarias del navegador\n"
                analysis += "• Desinstala programas que no usas\n"
                analysis += "• Limpia archivos temporales\n"
                analysis += "• Reinicia tu PC regularmente\n"
            else:
                analysis = "🚀 **PERFORMANCE ANALYSIS**\n━━━━━━━━━━━━━━━\n\n"
                analysis += self._get_advanced_analysis()
                analysis += "\n\n💡 **TIPS TO IMPROVE:**\n"
                analysis += "• Close unnecessary browser tabs\n"
                analysis += "• Uninstall unused programs\n"
                analysis += "• Clean temporary files\n"
                analysis += "• Restart your PC regularly\n"
            return analysis
        
        if intent == "memory" and confidence > 0.9:
            if not PSUTIL_AVAILABLE:
                return "⚠️ psutil needed"
            memory = psutil.virtual_memory()
            if lang == "es":
                response = f"📊 **ESTADO DE MEMORIA RAM**\n"
                response += f"━━━━━━━━━━━━━━━━━━━━━\n\n"
                response += f"💾 Total: {memory.total // (1024**3)} GB\n"
                response += f"✅ Disponible: {memory.available // (1024**3)} GB\n"
                response += f"🔴 Usada: {memory.percent}%\n\n"
                if memory.percent > 85:
                    response += "⚠️ Tu memoria está casi llena. Cierra programas innecesarios.\n"
                elif memory.percent > 75:
                    response += "⚡ Tu memoria está al 75%. Considera liberar recursos.\n"
                else:
                    response += "✅ Tu memoria está bien.\n"
            else:
                response = f"📊 **RAM MEMORY STATUS**\n"
                response += f"━━━━━━━━━━━━━━━━━━\n\n"
                response += f"💾 Total: {memory.total // (1024**3)} GB\n"
                response += f"✅ Available: {memory.available // (1024**3)} GB\n"
                response += f"🔴 Used: {memory.percent}%\n\n"
                if memory.percent > 85:
                    response += "⚠️ Your memory is almost full. Close unnecessary programs.\n"
                elif memory.percent > 75:
                    response += "⚡ Your memory is at 75%. Consider freeing resources.\n"
                else:
                    response += "✅ Your memory is good.\n"
            return response
        
        contradiction = self.logical_reasoner.detect_contradiction(user_input, lang)
        if contradiction:
            if lang == "es":
                response = f"🤔 Detecto una contradicción en tu pregunta: '{contradiction[0]}' vs '{contradiction[1]}'. ¿Podrías aclarar?"
            else:
                response = f"🤔 I detected a contradiction: '{contradiction[0]}' vs '{contradiction[1]}'. Could you clarify?"
            return response
        
        deductions = self.logical_reasoner.apply_deduction_rules(user_input, lang)
        if deductions:
            self.adaptive_learning.record_learning_attempt(intent, True)
        
        disambiguated_input = self.semantic_disambiguator.resolve_ambiguity(user_input, lang)
        
        contextual_reasoning = self.contextual_reasoner.generate_enriched_response_context()
        action_intent = self.contextual_reasoner.current_task
        
        if action_intent and action_intent.get("action"):
            task_summary = self.contextual_reasoner.get_task_summary(lang)
            if task_summary and confidence < 0.8:
                contextual_note = f"✓ {task_summary}\n\n"
                if action_intent.get("extracted_data", {}).get("paths"):
                    path_info = action_intent["extracted_data"]["paths"][0]
                    if lang == "es":
                        contextual_note += f"📂 Ruta detectada: `{path_info}`\n\n"
                    else:
                        contextual_note += f"📂 Path detected: `{path_info}`\n\n"
        
        complex_problem = len(self.chain_of_thought.decompose_problem(user_input)) > 1
        if complex_problem and confidence < 0.7:
            cot_result = self.chain_of_thought.solve_step_by_step(user_input)
            if lang == "es":
                response = "📋 Veo que es un problema complejo. Lo resolveré paso a paso:\n"
            else:
                response = "📋 This looks like a complex problem. Let me solve it step by step:\n"
            
            for i, step in enumerate(cot_result["reasoning"][:3], 1):
                response += f"{i}. {step}\n"
            
            return response
        
        learned_response = self.pattern_learner.get_learned_pattern(user_input)
        if learned_response and confidence < 0.75:
            self.context_manager.push_context(intent, {}, user_input)
            return learned_response
        
        if diagnosis and diagnosis.get("category"):
            report = self.diagnostics.generate_diagnostic_report(diagnosis, lang)
            return report
        
        analogy = self.analogy_gen.explain_with_analogy(user_input, lang)
        
        expertise = self.memory.get_user_preferences().get("expertise_level", "intermediate")
        adaptive_explanation = self.adaptive_explainer.explain_concept(user_input, expertise, lang)
        if adaptive_explanation and confidence < 0.85:
            self.context_manager.push_context(intent, {}, user_input)
            if analogy:
                return adaptive_explanation + "\n\n" + analogy
            return adaptive_explanation
        
        lang_db = kb.qa_database.get(lang, kb.qa_database.get("es"))
        
        if confidence > 0.8:
            if intent == "greetings":
                return self._respond_to_greeting(user_input)
            elif intent == "farewells":
                return self._respond_to_farewell()
            elif intent == "how_are_you":
                return self._respond_to_how_are_you()
            elif intent == "gratitude":
                return self._respond_to_gratitude()
            elif intent == "apologies":
                return self._respond_to_apologies()
            elif intent == "help_request":
                return self._respond_to_help_request()
        
        if user_normalized in [self._normalize_for_comparison(k) for k in lang_db]:
            for question_key in lang_db:
                if user_normalized == self._normalize_for_comparison(question_key):
                    responses = lang_db[question_key]
                    base_response = responses[0] if responses else self._smart_fallback(user_input)
                    if analogy and confidence < 0.9:
                        base_response += "\n\n" + analogy
                    
                    if not adaptation["jargon"] and confidence < 0.9:
                        base_response = self._simplify_response(base_response)
                    
                    quality_score = self.response_quality_scorer.score_response(user_input, base_response, confidence)
                    final_response = self.confidence_response_gen.generate_confidence_response(base_response, confidence, lang)
                    return final_response
        
        for question_key in lang_db:
            if self._fuzzy_match(user_normalized, question_key):
                responses = lang_db[question_key]
                base_response = responses[0] if responses else self._smart_fallback(user_input)
                if analogy and confidence < 0.9:
                    base_response += "\n\n" + analogy
                
                if not adaptation["jargon"] and confidence < 0.9:
                    base_response = self._simplify_response(base_response)
                
                quality_score = self.response_quality_scorer.score_response(user_input, base_response, confidence)
                final_response = self.confidence_response_gen.generate_confidence_response(base_response, confidence, lang)
                return final_response
        
        fallback = self._smart_fallback(user_input)
        
        if 'contextual_note' in locals() and contextual_note:
            fallback = contextual_note + fallback
        
        if analogy:
            fallback += "\n\n" + analogy
        
        quality_score = self.response_quality_scorer.score_response(user_input, fallback, confidence)
        
        if multi_hop_result["related_solutions"] and confidence < 0.75:
            if lang == "es":
                fallback += "\n\n🔗 **CONEXIONES RELACIONADAS:**\n"
                for concept, path in multi_hop_result["related_solutions"][:2]:
                    fallback += f"• {concept}: {path}\n"
            else:
                fallback += "\n\n🔗 **RELATED CONNECTIONS:**\n"
                for concept, path in multi_hop_result["related_solutions"][:2]:
                    fallback += f"• {concept}: {path}\n"
        
        if adaptation["depth"] == "basic" and len(fallback.split()) > 100:
            sentences = fallback.split('. ')
            fallback = '. '.join(sentences[:len(sentences)//2]) + '.'
        
        final_response = self.confidence_response_gen.generate_confidence_response(fallback, confidence, lang)
        
        self.context_manager.push_context(intent, self.semantic_reasoner.extract_entities(user_input), user_input)
        return final_response

    def _simplify_response(self, response: str) -> str:
        simplifications = {
            "algoritmo": "procedimiento paso a paso",
            "variable": "contenedor de datos",
            "función": "bloque de código reutilizable",
            "depuración": "búsqueda de errores",
            "encriptación": "protección de datos",
            "arquitectura": "estructura del sistema",
            "optimización": "mejora de rendimiento",
            "latencia": "retraso",
            "throughput": "velocidad de procesamiento"
        }
        
        simplified = response
        for technical, simple in simplifications.items():
            simplified = simplified.replace(technical, f"{technical} ({simple})")
        
        return simplified

    def _smart_fallback(self, user_input: str) -> str:
        lang = self.language
        user_lower = user_input.lower()
        
        if lang == "es":
            if len(user_input.strip()) <= 3:
                return "💭 Veo que escribiste algo muy corto. ¿Qué necesitas? Puedo:\n• Analizar tu sistema\n• Mostrar información de CPU/RAM/Disco\n• Dar tips de optimización\n• Responder preguntas técnicas"
            
            if "pc" in user_lower or "sistema" in user_lower:
                return "📊 Entiendo que quieres información sobre tu PC. Aquí está:\n\n" + self._get_advanced_analysis()
            
            return f"💬 Interesante pregunta: '{user_input}'\n\n🤔 Aunque no conozco la respuesta específica, puedo ayudarte con:\n• Información del sistema\n• Tips de optimización\n• Análisis de rendimiento\n\n¿Quieres que haga algo de eso? 🚀"
        else:
            if len(user_input.strip()) <= 3:
                return "💭 I see you typed something very short. What do you need? I can:\n• Analyze your system\n• Show CPU/RAM/Disk info\n• Give optimization tips\n• Answer technical questions"
            
            if "pc" in user_lower or "system" in user_lower:
                return "📊 I understand you want info about your PC. Here it is:\n\n" + self._get_advanced_analysis()
            
            return f"💬 Interesting question: '{user_input}'\n\n🤔 While I don't know the specific answer, I can help you with:\n• System information\n• Optimization tips\n• Performance analysis\n\nWould you like me to do something like that? 🚀"
    
    def _respond_to_greeting(self, user_input: str) -> str:
        import random
        user_lower = user_input.lower()
        
        greetings = {
            "es": {
                "casual": [
                    "¡Hola! ¿Qué necesitas hoy? 😊",
                    "¡Ey! ¿Cómo te va? Aquí para ayudarte.",
                    "¡Saludos! ¿En qué te puedo ayudar?",
                    "¡Hola! ¿Qué hay de nuevo?"
                ],
                "formal": [
                    "Buenos días. Estoy aquí para asistirte con tu sistema. 🤖",
                    "Buenos días. ¿Necesitas analizar tu PC o tienes una pregunta?",
                    "Hola. ¿Cómo puedo ayudarte hoy?",
                    "Buenos días. Soy DarKlinca AI, tu asistente de sistemas."
                ],
                "technical": [
                    "¡Hola! Listo para análisis del sistema, optimización, o cualquier pregunta técnica.",
                    "¡Hola! ¿Necesitas información del sistema o ayuda con algo específico?",
                    "Conectado y listo. ¿Qué análisis o información necesitas?",
                    "¡Hola! Puedo ayudarte con CPU, RAM, disco, procesos... ¿qué necesitas?"
                ]
            },
            "en": {
                "casual": [
                    "Hey! What do you need today? 😊",
                    "Hi! What's up? I'm here to help.",
                    "Hello! How can I assist you?",
                    "Hi! What's new?"
                ],
                "formal": [
                    "Good morning. I'm here to assist with your system. 🤖",
                    "Good morning. Need to analyze your PC or have a question?",
                    "Hello. How can I help you today?",
                    "Good morning. I'm DarKlinca AI, your system assistant."
                ],
                "technical": [
                    "Hello! Ready for system analysis, optimization, or any technical question.",
                    "Hi! Need system information or help with something specific?",
                    "Connected and ready. What analysis or information do you need?",
                    "Hello! I can help with CPU, RAM, disk, processes... what do you need?"
                ]
            }
        }
        
        lang_greetings = greetings.get(self.language, greetings["es"])
        
        if "buenos" in user_lower or "morning" in user_lower or "buenos días" in user_lower:
            style = "formal"
        elif "técnico" in user_lower or "técnica" in user_lower or "technical" in user_lower or "analyze" in user_lower:
            style = "technical"
        else:
            style = "casual"
        
        response_list = lang_greetings.get(style, lang_greetings["casual"])
        return random.choice(response_list)

    def _respond_to_farewell(self) -> str:
        farewells = {
            "es": [
                "¡Hasta luego! Que tengas un excelente día. 👋",
                "¡Adiós! Vuelve pronto si me necesitas.",
                "¡Nos vemos! Cuídate mucho. 😊",
                "¡Hasta la próxima! Fue un placer ayudarte. 🚀"
            ],
            "en": [
                "Goodbye! Have a wonderful day. 👋",
                "See you later! Come back anytime you need me.",
                "See you! Take care. 😊",
                "Catch you later! It was a pleasure helping you. 🚀"
            ]
        }
        responses = farewells.get(self.language, farewells.get("es", farewells["en"]))
        import random
        return random.choice(responses)

    def _respond_to_how_are_you(self) -> str:
        responses = {
            "es": "¡Estoy muy bien, gracias por preguntar! 😊 Mi sistema está funcionando perfectamente. ¿Y tú? ¿Cómo estás tú?",
            "en": "I'm doing great, thanks for asking! 😊 My systems are running perfectly. How about you?"
        }
        return responses.get(self.language, responses.get("es", responses["en"]))

    def _respond_to_gratitude(self) -> str:
        responses = {
            "es": [
                "¡De nada! Estoy aquí para ayudarte siempre que lo necesites. 😊",
                "Con gusto. ¿Hay algo más en lo que pueda asistirte?",
                "Mi placer. Eso es para lo que estoy aquí."
            ],
            "en": [
                "You're welcome! I'm here to help whenever you need. 😊",
                "My pleasure. Is there anything else I can help with?",
                "Happy to help. That's what I'm here for."
            ]
        }
        responses_list = responses.get(self.language, responses.get("es", responses["en"]))
        import random
        return random.choice(responses_list)

    def _respond_to_apologies(self) -> str:
        responses = {
            "es": [
                "No hay problema en absoluto. ¿En qué puedo ayudarte ahora?",
                "No te preocupes. Los errores son parte del proceso. ¿Qué necesitas?",
                "Está todo bien. Sigamos adelante. ¿Cómo puedo asistirte?"
            ],
            "en": [
                "No problem at all. How can I help you now?",
                "Don't worry. Mistakes are part of the process. What do you need?",
                "All good. Let's move forward. How can I assist?"
            ]
        }
        responses_list = responses.get(self.language, responses.get("es", responses["en"]))
        import random
        return random.choice(responses_list)

    def _respond_to_help_request(self) -> str:
        if self.language == "es":
            return """📖 **MANUAL DE COMANDOS - DARKLINCA AI**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🗣️ **CONVERSACIÓN:**
• Hola / ¿Cómo estás? / Gracias / Adiós
• ¿Quién eres? / ¿Qué puedes hacer?

📊 **INFORMACIÓN DEL SISTEMA:**
• ¿Cuál es el uso de CPU?
• ¿Cuánta memoria tengo disponible?
• Muestra el estado del disco
• ¿Qué procesos están corriendo?
• Análisis de rendimiento
• Salud del sistema
• Información detallada de memoria
• Análisis de discos

📁 **GESTIÓN DE ARCHIVOS:**
• Listar archivos en descargas
• Crear carpeta en [ruta]
• Eliminar archivo en [ruta]
• Analizar carpeta [ruta]

⚙️ **OPTIMIZACIÓN:**
• Dame consejos de optimización
• Encuentra procesos que consumen recursos
• Recomendaciones de limpieza
• Sugerencias de mejora

🎯 **PREGUNTAS GENERALES:**
• ¿Qué es la IA?
• ¿Para qué sirves?
• Cuéntame un chiste
• ¿Puedo confiar en ti?

💡 Prueba cualquiera de estos comandos arriba! 🚀"""
        else:
            return """📖 **COMMAND MANUAL - DARKLINCA AI**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🗣️ **CONVERSATION:**
• Hello / How are you? / Thanks / Goodbye
• Who are you? / What can you do?

📊 **SYSTEM INFORMATION:**
• What is my CPU usage?
• How much memory do I have available?
• Show disk status
• What processes are running?
• Performance analysis
• System health
• Detailed memory info
• Disk analysis

📁 **FILE MANAGEMENT:**
• List files in downloads
• Create folder at [path]
• Delete file at [path]
• Analyze folder [path]

⚙️ **OPTIMIZATION:**
• Give me optimization tips
• Find resource-consuming processes
• Cleanup recommendations
• Improvement suggestions

🎯 **GENERAL QUESTIONS:**
• What is AI?
• What are you for?
• Tell me a joke
• Can I trust you?

💡 Try any of these commands above! 🚀"""

    def _get_advanced_analysis(self) -> str:
        if self.language == "es":
            analysis = "📊 **ANÁLISIS AVANZADO DEL SISTEMA**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        else:
            analysis = "📊 **ADVANCED SYSTEM ANALYSIS**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        if not PSUTIL_AVAILABLE:
            return analysis + ("⚠️ psutil no disponible" if self.language == "es" else "⚠️ psutil not available")
        
        try:
            cpu = psutil.cpu_percent(interval=2)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            processes = len(psutil.pids())
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = (datetime.now() - boot_time).total_seconds() / 3600
            
            if self.language == "es":
                analysis += f"""**MÉTRICAS EN TIEMPO REAL:**
🔴 CPU: {cpu}% - {"✅ Excelente" if cpu < 30 else "⚠️ Normal" if cpu < 70 else "🔥 Alto"}
🟢 Memoria: {memory.percent}% ({memory.available // (1024**3)} GB libre) - {"✅ OK" if memory.percent < 75 else "⚠️ Cuidado"}
💾 Disco: {disk.percent}% ({disk.free // (1024**3)} GB libre) - {"✅ Bien" if disk.percent < 80 else "⚠️ Lleno"}
🔄 Procesos: {processes}
⏰ Tiempo de actividad: {uptime:.1f} horas
📈 Promedio CPU últimas 5min: {psutil.cpu_percent(interval=None, percpu=False)}%

**ANÁLISIS DETALLADO:**
"""
                if memory.percent > 80:
                    analysis += "⚠️ **Advertencia**: Tu RAM está muy llena. Considera cerrar programas.\n"
                if disk.percent > 85:
                    analysis += "⚠️ **Advertencia**: Tu disco está casi lleno. Libera espacio pronto.\n"
                if cpu > 80:
                    analysis += "⚠️ **Advertencia**: Tu CPU está muy ocupada. Algo está consumiendo mucho.\n"
                
                analysis += f"\n💡 **Recomendaciones**:\n"
                if memory.percent > 75:
                    analysis += "• Cierra navegadores o aplicaciones pesadas\n"
                if disk.percent > 75:
                    analysis += "• Limpia archivos temporales y duplicados\n"
                if uptime > 72:
                    analysis += "• Reinicia tu PC para optimizar performance\n"
                analysis += "• Realiza un escaneo antivirus si no lo has hecho recientemente\n"
                analysis += "• Actualiza Windows y drivers\n"
            else:
                analysis += f"""**REAL-TIME METRICS:**
🔴 CPU: {cpu}% - {"✅ Excellent" if cpu < 30 else "⚠️ Normal" if cpu < 70 else "🔥 High"}
🟢 Memory: {memory.percent}% ({memory.available // (1024**3)} GB free) - {"✅ OK" if memory.percent < 75 else "⚠️ Caution"}
💾 Disk: {disk.percent}% ({disk.free // (1024**3)} GB free) - {"✅ Good" if disk.percent < 80 else "⚠️ Full"}
🔄 Processes: {processes}
⏰ Uptime: {uptime:.1f} hours
📈 Average CPU last 5min: {psutil.cpu_percent(interval=None, percpu=False)}%

**DETAILED ANALYSIS:**
"""
                if memory.percent > 80:
                    analysis += "⚠️ **Warning**: Your RAM is very full. Consider closing programs.\n"
                if disk.percent > 85:
                    analysis += "⚠️ **Warning**: Your disk is almost full. Free space soon.\n"
                if cpu > 80:
                    analysis += "⚠️ **Warning**: Your CPU is very busy. Something is consuming a lot.\n"
                
                analysis += f"\n💡 **Recommendations**:\n"
                if memory.percent > 75:
                    analysis += "• Close heavy browsers or applications\n"
                if disk.percent > 75:
                    analysis += "• Clean temporary and duplicate files\n"
                if uptime > 72:
                    analysis += "• Restart your PC to optimize performance\n"
                analysis += "• Run an antivirus scan if you haven't recently\n"
                analysis += "• Update Windows and drivers\n"
            
            return analysis
        except Exception as e:
            return analysis + f"❌ Error: {str(e)}"

    def _get_deep_system_analysis(self) -> str:
        if self.language == "es":
            return "🔬 **ANÁLISIS PROFUNDO DEL SISTEMA**\n" + self._get_advanced_analysis()
        else:
            return "🔬 **DEEP SYSTEM ANALYSIS**\n" + self._get_advanced_analysis()

    def _get_personalized_recommendations(self) -> str:
        if self.language == "es":
            recs = "🎯 **RECOMENDACIONES PERSONALIZADAS**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        else:
            recs = "🎯 **PERSONALIZED RECOMMENDATIONS**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        if not PSUTIL_AVAILABLE:
            return recs + ("psutil no disponible" if self.language == "es" else "psutil not available")
        
        try:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            cpu = psutil.cpu_percent(interval=1)
            
            recommendations = []
            
            if memory.percent > 85:
                if self.language == "es":
                    recommendations.append("🔴 CRÍTICO: Tu RAM está al límite. Necesitas actuar ahora.")
                else:
                    recommendations.append("🔴 CRITICAL: Your RAM is at the limit. You need to act now.")
            elif memory.percent > 75:
                if self.language == "es":
                    recommendations.append("🟠 ALTO: Tu memoria RAM está muy alta. Considera cerrar programas.")
                else:
                    recommendations.append("🟠 HIGH: Your RAM is very high. Consider closing programs.")
            
            if disk.percent > 90:
                if self.language == "es":
                    recommendations.append("🔴 CRÍTICO: Disco casi lleno. Libera espacio urgentemente.")
                else:
                    recommendations.append("🔴 CRITICAL: Disk almost full. Free space urgently.")
            elif disk.percent > 80:
                if self.language == "es":
                    recommendations.append("🟠 ALTO: Disco bastante lleno. Limpia archivos innecesarios.")
                else:
                    recommendations.append("🟠 HIGH: Disk quite full. Clean unnecessary files.")
            
            if cpu > 85:
                if self.language == "es":
                    recommendations.append("🔴 CPU SATURADA: Algo está consumiendo muchos recursos.")
                else:
                    recommendations.append("🔴 CPU SATURATED: Something is consuming many resources.")
            
            if not recommendations:
                if self.language == "es":
                    recommendations.append("✅ ¡Excelente! Tu sistema está bien optimizado. Continúa así.")
                else:
                    recommendations.append("✅ Excellent! Your system is well optimized. Keep it up.")
            
            if self.language == "es":
                recs += "\n".join(recommendations)
                recs += "\n\n📋 **TAREAS SUGERIDAS**:\n"
                recs += "• Ejecuta 'limpiar caché' para liberar espacio\n"
                recs += "• Ejecuta 'mostrar procesos' para ver qué consume recursos\n"
                recs += "• Revisa tus programas de inicio\n"
                recs += "• Desinstala software que no usas\n"
                recs += "• Realiza un mantenimiento profundo mensualmente\n"
            else:
                recs += "\n".join(recommendations)
                recs += "\n\n📋 **SUGGESTED TASKS**:\n"
                recs += "• Run 'clean cache' to free space\n"
                recs += "• Run 'show processes' to see what consumes resources\n"
                recs += "• Review your startup programs\n"
                recs += "• Uninstall unused software\n"
                recs += "• Perform deep maintenance monthly\n"
            
            return recs
        except Exception as e:
            return recs + f"Error: {str(e)}"

    def _get_windows_optimization_guide(self) -> str:
        if self.language == "es":
            return """⚙️ **GUÍA COMPLETA PARA OPTIMIZAR WINDOWS**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**1. LIMPIAR Y MANTENER**
   • Ejecuta Limpieza de Disco (search: cleanmgr)
   • Desinstala programas que no usas
   • Elimina archivos descargados antiguos
   • Borra historial del navegador

**2. STARTUP PROGRAMS (Programas al Iniciar)**
   • Presiona: Ctrl + Shift + Esc (Task Manager)
   • Ve a "Startup" tab
   • Desactiva lo que no necesites en el inicio
   • Esto acelera el arranque de Windows

**3. ACTUALIZACIONES**
   • Configura Windows Update automático
   • Actualiza todos los drivers (especialmente GPU)
   • Actualiza navegadores y software común
   • Los updates incluyen parches de seguridad

**4. RENDIMIENTO VISUAL**
   • Settings > System > About > Advanced system settings
   • Performance Options > Adjust for best performance
   • Reduce efectos visuales innecesarios
   • Mejora FPS en juegos

**5. DESFRAGMENTACIÓN (SSD NO NECESITA)**
   • Para HDD: Settings > System > Storage > Optimize drives
   • Para SSD: No hace falta, daña la vida útil
   • Los SSD se optimizan automáticamente

**6. ANTIVIRUS Y SEGURIDAD**
   • Windows Defender es suficiente para la mayoría
   • Mantén Real-time Protection activado
   • Escanea regularmente
   • No necesitas múltiples antivirus

**7. ENERGÍA Y BATERÍA**
   • Ajusta el plan de energía (High performance si tienes buenos componentes)
   • Desactiva dispositivos que no usas
   • Reduce brillo de pantalla para ahorrar batería

**8. VIRTUAL MEMORY (Página Archivo)**
   • Si tienes RAM insuficiente, Windows crea "RAM virtual" en disco
   • Más lento que RAM real pero ayuda
   • Automáticamente gestionada, no modifiques

**9. LIMPIAR REGISTRO (Avanzado)**
   • No hagas esto si no sabes qué estás haciendo
   • Puede dañar Windows
   • Usar CCleaner si quieres hacerlo (con backup)

**10. ESCANEAR POR MALWARE**
   • Windows Defender es buen baluarte
   • Considera Malwarebytes para análisis profundo (gratis)
   • No descarges de fuentes dudosas
   • Sé cauteloso con extensiones de navegador

**MANTENIMIENTO MENSUAL:**
✓ Limpieza de caché y temporales
✓ Escaneo antivirus completo
✓ Actualizar Windows y drivers
✓ Reiniciar el PC
✓ Verificar espacio en disco"""
        else:
            return """⚙️ **COMPLETE GUIDE TO OPTIMIZE WINDOWS**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**1. CLEAN AND MAINTAIN**
   • Run Disk Cleanup (search: cleanmgr)
   • Uninstall programs you don't use
   • Delete old downloaded files
   • Clear browser history

**2. STARTUP PROGRAMS**
   • Press: Ctrl + Shift + Esc (Task Manager)
   • Go to "Startup" tab
   • Disable what you don't need on startup
   • This speeds up Windows boot

**3. UPDATES**
   • Set Windows Update to automatic
   • Update all drivers (especially GPU)
   • Update browsers and common software
   • Updates include security patches

**4. VISUAL PERFORMANCE**
   • Settings > System > About > Advanced system settings
   • Performance Options > Adjust for best performance
   • Reduce unnecessary visual effects
   • Improves FPS in games

**5. DEFRAGMENTATION (SSD DOESN'T NEED)**
   • For HDD: Settings > System > Storage > Optimize drives
   • For SSD: Not needed, damages lifespan
   • SSDs optimize automatically

**6. ANTIVIRUS AND SECURITY**
   • Windows Defender is enough for most users
   • Keep Real-time Protection enabled
   • Scan regularly
   • Don't need multiple antivirus

**7. POWER AND BATTERY**
   • Adjust power plan (High performance if you have good components)
   • Disable devices you don't use
   • Reduce screen brightness to save battery

**8. VIRTUAL MEMORY (Page File)**
   • If you have insufficient RAM, Windows creates "virtual RAM" on disk
   • Slower than real RAM but helps
   • Automatically managed, don't modify

**9. CLEAN REGISTRY (Advanced)**
   • Don't do this if you don't know what you're doing
   • Can damage Windows
   • Use CCleaner if you want (with backup)

**10. SCAN FOR MALWARE**
   • Windows Defender is good protection
   • Consider Malwarebytes for deep scan (free)
   • Don't download from suspicious sources
   • Be cautious with browser extensions

**MONTHLY MAINTENANCE:**
✓ Clean cache and temporary files
✓ Full antivirus scan
✓ Update Windows and drivers
✓ Restart your PC
✓ Check disk space"""

    def _show_processes(self) -> str:
        if self.language == "es":
            status = "⚙️ **PROCESOS DEL SISTEMA**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        else:
            status = "⚙️ **SYSTEM PROCESSES**\n━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        if not PSUTIL_AVAILABLE:
            return status + ("psutil no disponible" if self.language == "es" else "psutil not available")
        
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
                try:
                    processes.append((proc.info['name'], proc.info['memory_percent']))
                except:
                    pass
            
            top_10 = sorted(processes, key=lambda x: x[1], reverse=True)[:10]
            
            if self.language == "es":
                status += "📊 **Los 10 procesos que más memoria consumen:**\n\n"
                for i, (name, mem) in enumerate(top_10, 1):
                    status += f"{i}. {name}: {mem:.2f}%\n"
                status += "\n💡 Si ves procesos desconocidos, búscalos en Google antes de terminarlos."
            else:
                status += "📊 **Top 10 processes consuming most memory:**\n\n"
                for i, (name, mem) in enumerate(top_10, 1):
                    status += f"{i}. {name}: {mem:.2f}%\n"
                status += "\n💡 If you see unfamiliar processes, search them on Google before terminating."
            
            return status
        except Exception as e:
            return status + f"Error: {str(e)}"

    def _get_storage_education(self) -> str:
        if self.language == "es":
            return """📚 **GUÍA EDUCATIVA: ALMACENAMIENTO (DISCO DURO)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**¿QUÉ ES EL DISCO DURO?**
Es donde se almacenan permanentemente todos tus archivos, programas y el sistema operativo. Existen dos tipos principales.

**TIPOS DE DISCO:**

🔹 **HDD (Hard Disk Drive):**
   • Tecnología clásica con platos giratorios
   • MÁS LENTO
   • Más barato
   • Más duradero (vida útil: 5-10 años)
   • Capacidades grandes: 1TB, 2TB, 4TB
   • Típico en PCs viejas

🔹 **SSD (Solid State Drive):**
   • Sin partes móviles, usa chips de memoria
   • MÁS RÁPIDO (10x más rápido que HDD)
   • Más caro
   • Menos duradero por escrituras (pero suficiente)
   • Standard en computadoras modernas
   • Mejora significativamente Windows

**CAPACIDADES TÍPICAS:**
   • 256 GB: Mínimo para Windows + programas básicos
   • 512 GB: Recomendado para mayoría de usuarios
   • 1 TB (1000 GB): Bueno para gamers y creadores
   • 2 TB+: Para profesionales con muchos archivos

**CÓMO FUNCIONA:**
1. Instalar programa → Se guarda en disco
2. Ejecutar programa → Se copia a RAM y CPU lo ejecuta
3. Guardar archivo → Se escribe en disco permanentemente
4. Apagar PC → Datos siguen en disco (no se pierden)

**ESPACIO EN DISCO:**
   • < 10% libre: CRÍTICO - limpia inmediatamente
   • 10-20% libre: Bajo - pronto necesitarás limpiar
   • 20-50% libre: Aceptable - monitorea
   • > 50% libre: Excelente - tienes espacio

**POR QUÉ SE LLENA:**
   • Descargas acumuladas (navegador)
   • Archivos temporales de programas
   • Papelera de reciclaje sin vaciar
   • Archivos duplicados
   • Actualizaciones de Windows

**CÓMO LIBERAR ESPACIO:**
   • Usa nuestro limpiador de caché
   • Vacía la papelera de reciclaje
   • Desinstala programas que no usas
   • Mueve archivos viejos a disco externo
   • Comprime archivos grandes con 7-Zip

**CÓMO ELEGIR DISCO PARA UPGRADE:**
1. ¿SSD o HDD? → SSD SIEMPRE (es 2024)
2. ¿Capacidad? → Mínimo 512GB, mejor 1TB
3. ¿Marca? → Samsung, Crucial, WD, Kingston son confiables
4. Presupuesto: 512GB cuesta ~$40-70, 1TB ~$60-100

**SEÑALES DE DISCO DAÑADO:**
   ⚠️ Ruidos extraños (clic, sonido)
   ⚠️ Archivos corruptos frecuentes
   ⚠️ Windows se congela sin razón
   ⚠️ Mensajes de error de disco
   → Si ves estos síntomas, haz backup INMEDIATAMENTE"""
        else:
            return """📚 **EDUCATIONAL GUIDE: STORAGE (HARD DRIVE)**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**WHAT IS A HARD DRIVE?**
It's where all your files, programs, and operating system are permanently stored. Two main types exist.

**DISK TYPES:**

🔹 **HDD (Hard Disk Drive):**
   • Classic technology with spinning platters
   • SLOWER
   • Cheaper
   • More durable (lifespan: 5-10 years)
   • Large capacities: 1TB, 2TB, 4TB
   • Typical in older PCs

🔹 **SSD (Solid State Drive):**
   • No moving parts, uses memory chips
   • FASTER (10x faster than HDD)
   • More expensive
   • Less durable from writes (but sufficient)
   • Standard on modern computers
   • Significantly improves Windows

**TYPICAL CAPACITIES:**
   • 256 GB: Minimum for Windows + basic programs
   • 512 GB: Recommended for most users
   • 1 TB (1000 GB): Good for gamers and creators
   • 2 TB+: For professionals with many files

**HOW IT WORKS:**
1. Install program → Saved to disk
2. Run program → Copied to RAM and CPU executes it
3. Save file → Written permanently to disk
4. Turn off PC → Data remains on disk (not lost)

**DISK SPACE:**
   • < 10% free: CRITICAL - clean immediately
   • 10-20% free: Low - you'll need to clean soon
   • 20-50% free: Acceptable - monitor
   • > 50% free: Excellent - plenty of space

**WHY IT FILLS UP:**
   • Accumulated downloads (browser)
   • Temporary files from programs
   • Recycle bin not emptied
   • Duplicate files
   • Windows updates

**HOW TO FREE UP SPACE:**
   • Use our cache cleaner
   • Empty recycle bin
   • Uninstall unused programs
   • Move old files to external disk
   • Compress large files with 7-Zip

**HOW TO CHOOSE DISK FOR UPGRADE:**
1. SSD or HDD? → SSD ALWAYS (it's 2024)
2. Capacity? → Minimum 512GB, better 1TB
3. Brand? → Samsung, Crucial, WD, Kingston are reliable
4. Budget: 512GB costs ~$40-70, 1TB ~$60-100

**SIGNS OF DAMAGED DISK:**
   ⚠️ Strange noises (clicking, humming)
   ⚠️ Frequently corrupted files
   ⚠️ Windows freezes randomly
   ⚠️ Disk error messages
   → If you see these, backup IMMEDIATELY"""

    def _normalize_for_comparison(self, text: str) -> str:
        import unicodedata
        text = text.lower()
        text = unicodedata.normalize('NFD', text)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        text = re.sub(r'[^\w\s]', '', text)
        return text
    
    def _understand_user_needs(self, user_input: str, intent: str, confidence: float) -> dict:
        user_lower = user_input.lower()
        needs = {
            "wants_help": False,
            "wants_information": False,
            "wants_system_analysis": False,
            "has_problem": False,
            "wants_optimization": False,
            "wants_education": False,
            "is_confused": False,
            "primary_need": None,
            "secondary_needs": []
        }
        
        help_indicators = ["ayuda", "help", "necesito", "need", "puedo", "can", "cómo", "how", "me ayudas", "can you help"]
        analysis_indicators = ["análisis", "analysis", "estado", "status", "salud", "health", "cómo está", "how is"]
        problem_indicators = ["problema", "problem", "error", "fail", "no funciona", "doesn't work", "falla", "issue", "roto", "broken"]
        optimization_indicators = ["optimizar", "optimize", "limpiar", "clean", "acelerar", "speed up", "lento", "slow", "rápido", "fast"]
        education_indicators = ["aprendo", "learn", "explica", "explain", "qué es", "what is", "cómo funciona", "how it works", "educación", "education"]
        confused_indicators = ["no entiendo", "don't understand", "explica", "explain", "específicamente", "specifically", "clarifica", "clarify"]
        
        for ind in help_indicators:
            if ind in user_lower:
                needs["wants_help"] = True
                break
        
        for ind in analysis_indicators:
            if ind in user_lower:
                needs["wants_system_analysis"] = True
                break
        
        for ind in problem_indicators:
            if ind in user_lower:
                needs["has_problem"] = True
                break
        
        for ind in optimization_indicators:
            if ind in user_lower:
                needs["wants_optimization"] = True
                break
        
        for ind in education_indicators:
            if ind in user_lower:
                needs["wants_education"] = True
                break
        
        for ind in confused_indicators:
            if ind in user_lower:
                needs["is_confused"] = True
                break
        
        if needs["has_problem"]:
            needs["primary_need"] = "troubleshooting"
        elif needs["wants_optimization"]:
            needs["primary_need"] = "optimization"
        elif needs["wants_system_analysis"]:
            needs["primary_need"] = "analysis"
        elif needs["wants_education"]:
            needs["primary_need"] = "education"
        elif needs["wants_help"]:
            needs["primary_need"] = "assistance"
        else:
            needs["primary_need"] = intent
        
        if needs["is_confused"]:
            needs["secondary_needs"].append("clarification")
        
        if confidence < 0.6:
            needs["secondary_needs"].append("confirmation_needed")
        
        return needs

    def _fuzzy_match(self, input1: str, input2: str) -> bool:
        norm1 = self._normalize_for_comparison(input1)
        norm2 = self._normalize_for_comparison(input2)
        
        input1_words = set(norm1.split())
        input2_words = set(norm2.split())
        
        if not input2_words:
            return False
        
        match_ratio = len(input1_words & input2_words) / len(input2_words)
        return match_ratio >= 0.6

    def _smart_fallback(self, user_input: str) -> str:
        kb = self.knowledge_base
        lang = self.language
        
        if "sistema" in user_input.lower() or "system" in user_input.lower():
            return self._handle_system_query(user_input)
        
        if "archivo" in user_input.lower() or "file" in user_input.lower():
            if lang == "es":
                return "📁 Detecté una pregunta sobre archivos. Puedo ayudarte a listar, crear o eliminar archivos. ¿Qué necesitas?"
            else:
                return "📁 I detected a file question. I can help you list, create or delete files. What do you need?"
        
        if "consejo" in user_input.lower() or "tip" in user_input.lower() or "sugerencia" in user_input.lower():
            return self._give_tips()
        
        templates = kb.response_templates.get(lang, kb.response_templates.get("es"))
        curious = templates.get("curious", [])
        import random
        base_response = random.choice(curious) if curious else ("Interesante..." if lang == "es" else "Interesting...")
        
        return f"{base_response}\n\n{self._get_suggestion(user_input)}"

    def _handle_system_query(self, user_input: str) -> str:
        if not PSUTIL_AVAILABLE:
            if self.language == "es":
                return "⚠️ Necesito psutil para análisis del sistema. Instálalo con: pip install psutil"
            else:
                return "⚠️ I need psutil for system analysis. Install it with: pip install psutil"
        
        try:
            cpu = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            if self.language == "es":
                return f"""📊 **ESTADO ACTUAL DEL SISTEMA:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔴 CPU: {cpu}%
🟢 Memoria: {memory.percent}% ({memory.available // (1024**3)} GB libre)
💾 Disco: {disk.percent}% ({disk.free // (1024**3)} GB libre)

{'✅ Tu sistema está funcionando bien!' if cpu < 70 and memory.percent < 80 else '⚠️ Tu sistema necesita atención.'}"""
            else:
                return f"""📊 **CURRENT SYSTEM STATUS:**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔴 CPU: {cpu}%
🟢 Memory: {memory.percent}% ({memory.available // (1024**3)} GB free)
💾 Disk: {disk.percent}% ({disk.free // (1024**3)} GB free)

{'✅ Your system is running well!' if cpu < 70 and memory.percent < 80 else '⚠️ Your system needs attention.'}"""
        except Exception as e:
            return f"❌ Error: {str(e)}"

    def _give_tips(self) -> str:
        if not PSUTIL_AVAILABLE:
            return "⚠️ No puedo analizar tu sistema sin psutil" if self.language == "es" else "⚠️ I can't analyze your system without psutil"
        
        try:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            cpu = psutil.cpu_percent(interval=0.5)
            
            tips = []
            if memory.percent > 75:
                tips.append("💡 Tu memoria está muy llena. Cierra navegadores o aplicaciones innecesarias." if self.language == "es" 
                           else "💡 Your memory is very full. Close unnecessary browsers or applications.")
            
            if disk.percent > 85:
                tips.append("💡 Tu disco está casi lleno. Elimina archivos innecesarios." if self.language == "es"
                           else "💡 Your disk is almost full. Delete unnecessary files.")
            
            if cpu > 80:
                tips.append("💡 Tu CPU está muy ocupada. Cierra procesos pesados." if self.language == "es"
                           else "💡 Your CPU is very busy. Close heavy processes.")
            
            if not tips:
                tips.append("✅ Tu sistema está bien optimizado. ¡Continúa así!" if self.language == "es"
                           else "✅ Your system is well optimized. Keep it up!")
            
            return "\n".join(tips)
        except:
            return "❌ Error analizando"

    def _get_suggestion(self, user_input: str) -> str:
        suggestions = {
            "es": [
                "💡 Prueba preguntando: '¿Cómo está mi sistema?'",
                "💡 Puedo ayudarte con: 'información del sistema'",
                "💡 Intenta: 'Dame consejos de optimización'",
                "💡 O simplemente: '¿Qué puedes hacer?'"
            ],
            "en": [
                "💡 Try asking: 'How is my system?'",
                "💡 I can help with: 'system information'",
                "💡 Try: 'Give me optimization tips'",
                "💡 Or simply: 'What can you do?'"
            ]
        }
        suggestions_list = suggestions.get(self.language, suggestions.get("es", suggestions["en"]))
        import random
        return random.choice(suggestions_list)


class PatternLearner:
    def __init__(self):
        self.learned_patterns = defaultdict(list)
        self.user_preferences = {}
        self.response_effectiveness = defaultdict(lambda: {"positive": 0, "negative": 0, "neutral": 0})
    
    def learn_from_interaction(self, user_input: str, response: str, user_sentiment: str):
        input_words = set(user_input.lower().split())
        self.learned_patterns[frozenset(input_words)].append({
            "response": response,
            "sentiment": user_sentiment,
            "timestamp": datetime.now()
        })
        self.response_effectiveness[response][user_sentiment] += 1
    
    def get_learned_pattern(self, user_input: str) -> Optional[str]:
        input_words = set(user_input.lower().split())
        
        for pattern_words, interactions in self.learned_patterns.items():
            if len(input_words & set(pattern_words)) / max(len(pattern_words), 1) > 0.6:
                if interactions:
                    best_response = max(interactions, key=lambda x: (
                        self.response_effectiveness[x["response"]]["positive"] * 2 -
                        self.response_effectiveness[x["response"]]["negative"]
                    ))
                    return best_response["response"]
        return None
    
    def update_preference(self, topic: str, rating: int):
        if topic not in self.user_preferences:
            self.user_preferences[topic] = []
        self.user_preferences[topic].append(rating)
    
    def get_most_effective_responses(self, limit: int = 5) -> list:
        effectiveness_scores = [
            (response, pos * 2 - neg)
            for response, sentiments in self.response_effectiveness.items()
            for pos, neg in [(sentiments["positive"], sentiments["negative"])]
        ]
        return sorted(effectiveness_scores, key=lambda x: x[1], reverse=True)[:limit]


class AdaptiveExplainer:
    def __init__(self):
        self.expertise_levels = {
            "beginner": {
                "cpu": "El CPU es el cerebro de tu computadora. Cuanto más rápido (GHz), mejor funciona.",
                "ram": "RAM es la memoria rápida que tu PC usa ahora. Más RAM = más programas abiertos sin ralentización.",
                "algorithm": "Un algoritmo es un conjunto de pasos para hacer algo. Como seguir una receta para cocinar."
            },
            "intermediate": {
                "cpu": "El CPU ejecuta instrucciones. Su velocidad (GHz), cores y cache determinan rendimiento. Puede hacer varios cálculos por ciclo.",
                "ram": "RAM almacena datos activos en memoria de acceso rápido. El sistema operativo gestiona qué está en RAM según necesidad.",
                "algorithm": "Algoritmo es solución computacional con complejidad temporal/espacial. O(n log n) es mejor que O(n²) para grandes datasets."
            },
            "advanced": {
                "cpu": "CPU pipeline, branch prediction, instruction level parallelism. Arquitecturas modernas usan out-of-order execution y speculative execution.",
                "ram": "RAM DRAM con ciclos de refresh, latencia en nanosegundos, ancho de banda limitado. L1/L2/L3 caches optimizan accesos frecuentes.",
                "algorithm": "Análisis de algoritmos: Big O, amortized analysis, NP-completeness. Trade-offs entre tiempo/espacio. Estructura de datos adecuada es crítica."
            }
        }
    
    def explain_concept(self, concept: str, expertise_level: str, lang: str = "es") -> str:
        level = expertise_level if expertise_level in self.expertise_levels else "intermediate"
        explanations = self.expertise_levels[level]
        
        concept_lower = concept.lower()
        for key, explanation in explanations.items():
            if key in concept_lower:
                return explanation
        
        return None


class IntelligentErrorHandler:
    def __init__(self):
        self.error_patterns = {
            "es": {
                "command_not_found": "No reconocí ese comando exacto. ¿Quisiste decir: ",
                "insufficient_context": "Necesito más contexto para entender bien. ¿Puedes dar más detalles?",
                "ambiguous_input": "Tu pregunta podría significar varias cosas. ¿Específicamente ",
                "system_error": "Parece que hubo un error del sistema. ",
                "permission_denied": "No tengo permisos para hacer eso. "
            },
            "en": {
                "command_not_found": "I didn't recognize that exact command. Did you mean: ",
                "insufficient_context": "I need more context to understand. Can you provide more details?",
                "ambiguous_input": "Your question could mean several things. Specifically, ",
                "system_error": "Seems there was a system error. ",
                "permission_denied": "I don't have permission to do that. "
            }
        }
        self.common_mistakes = {
            "es": {
                "typo": {"detectar": ["detecta", "deteta", "dectecta"], "ayuda": ["ayud", "aydu"]},
                "misunderstanding": {"ram": ["aram", "raam"], "cpu": ["cpi", "ccu"]}
            },
            "en": {
                "typo": {"system": ["sytem", "sistem"], "help": ["hlep", "hepl"]},
                "misunderstanding": {"process": ["proces", "procces"], "memory": ["memori", "memorey"]}
            }
        }
    
    def suggest_correction(self, user_input: str, lang: str = "es") -> Optional[str]:
        patterns = self.common_mistakes.get(lang, self.common_mistakes["es"])
        user_lower = user_input.lower()
        
        for mistake_type, corrections in patterns.items():
            for correct, typos in corrections.items():
                for typo in typos:
                    if typo in user_lower:
                        error_msg = self.error_patterns.get(lang, self.error_patterns["es"])
                        if mistake_type == "typo":
                            return f"{error_msg['command_not_found']}'{correct}'?"
        return None
    
    def handle_ambiguity(self, user_input: str, possible_intents: list, lang: str = "es") -> str:
        error_msg = self.error_patterns.get(lang, self.error_patterns["es"])
        msg = error_msg["ambiguous_input"]
        
        if lang == "es":
            msg += "¿quieres saber acerca de: " + " o ".join(possible_intents) + "?"
        else:
            msg += "do you want to know about: " + " or ".join(possible_intents) + "?"
        
        return msg
    
    def create_helpful_error_response(self, error_type: str, error_details: str, lang: str = "es") -> str:
        error_msg = self.error_patterns.get(lang, self.error_patterns["es"])
        base_msg = error_msg.get(error_type, error_msg.get("system_error", "Hubo un error"))
        
        if lang == "es":
            return f"⚠️ {base_msg} Detalles: {error_details}. ¿Qué necesitas que haga?"
        else:
            return f"⚠️ {base_msg} Details: {error_details}. What would you like me to do?"


class AdvancedAIProcessor:
    AVAILABLE_MODELS = {
        "meta-llama/llama-4-scout-17b-16e-instruct": "Meta Llama 4 Scout 17B",
        "moonshotai/Kimi-K2-Thinking:novita": "Kimi K2 Thinking"
    }
    
    def __init__(self):
        self.groq_client = None
        self.api_key = self.load_groq_key()
        if self.api_key and GROQ_AVAILABLE:
            self.groq_client = Groq(api_key=self.api_key)
        self.last_output = ""
        self.conversation_history = []
        self.current_model = "meta-llama/llama-4-scout-17b-16e-instruct"
    
    def load_groq_key(self):
        try:
            if os.path.exists("groq_key.txt"):
                with open("groq_key.txt", "r") as f:
                    return f.read().strip()
        except:
            pass
        return None
    
    def save_groq_key(self, key):
        try:
            with open("groq_key.txt", "w") as f:
                f.write(key)
            self.api_key = key
            if GROQ_AVAILABLE:
                self.groq_client = Groq(api_key=key)
            return True
        except:
            return False
    
    def delete_groq_key(self):
        try:
            if os.path.exists("groq_key.txt"):
                os.remove("groq_key.txt")
            self.api_key = None
            self.groq_client = None
            return True
        except:
            return False
    
    def set_model(self, model_id):
        if model_id in self.AVAILABLE_MODELS:
            self.current_model = model_id
            return True
        return False
    
    def get_ai_response(self, user_message):
        if not self.groq_client:
            return None
        
        try:
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
            
            system_prompt = """Eres un asistente IA inteligente llamado DarKlinca que puede:
1. Entender comandos en CUALQUIER idioma
2. Ejecutar operaciones del sistema (archivos, carpetas, procesos)
3. Proporcionar información del sistema
4. Responder preguntas generales en el idioma del usuario

INSTRUCCIONES IMPORTANTES:
- Detecta automáticamente el idioma del usuario y responde en el MISMO idioma
- Si el usuario pide ejecutar comandos, sé ESPECÍFICO sobre qué harás
- Para operaciones del sistema, responde con formato: [COMANDO: descripción]
- Mantén respuestas concisas pero informativas
- Si no entiendes algo, pide aclaración
- Sé amable y profesional
"""
            
            response = self.groq_client.chat.completions.create(
                model=self.current_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *self.conversation_history
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            ai_response = response.choices[0].message.content
            self.conversation_history.append({
                "role": "assistant",
                "content": ai_response
            })
            
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return ai_response
        except Exception as e:
            return f"❌ Error con Groq: {str(e)}"


class AIChatThread(QThread):
    response_ready = pyqtSignal(str)
    
    def __init__(self, user_input, processor):
        super().__init__()
        self.user_input = user_input
        self.processor = processor
    
    def run(self):
        response = self.processor.process_input(self.user_input)
        self.response_ready.emit(response)


def create_ai_tab(language="es"):
    from translations import get_text
    
    widget = QWidget()
    main_layout = QVBoxLayout()
    main_layout.setContentsMargins(6, 6, 6, 6)
    main_layout.setSpacing(8)
    
    title_text = {
        "es": "🤖 DarKlinca AI - Super Inteligente",
        "en": "🤖 DarKlinca AI - Super Intelligent",
        "fr": "🤖 DarKlinca AI - Super Intelligent",
        "de": "🤖 DarKlinca AI - Super Intelligent",
        "ru": "🤖 DarKlinca AI - Супер Интеллектуальный",
        "pt": "🤖 DarKlinca AI - Super Inteligente",
        "ja": "🤖 DarKlinca AI - スーパーインテリジェント"
    }
    
    title = QLabel(title_text.get(language, title_text["es"]))
    title.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 14px;")
    main_layout.addWidget(title)
    
    mode_layout = QHBoxLayout()
    
    mode_label_text = {
        "es": "🤖 Modelo IA:",
        "en": "🤖 AI Model:",
        "fr": "🤖 Modèle IA:",
        "de": "🤖 KI-Modell:",
        "ru": "🤖 Модель ИИ:",
        "pt": "🤖 Modelo IA:",
        "ja": "🤖 AIモデル:"
    }
    
    mode_label = QLabel(mode_label_text.get(language, mode_label_text["es"]))
    mode_label.setStyleSheet("color: #FFD700; font-weight: bold;")
    mode_combo = QComboBox()
    
    for model_id, model_name in SuperInteligentAI.AVAILABLE_MODELS.items():
        mode_combo.addItem(model_name, model_id)
    
    mode_combo.setCurrentIndex(0)
    mode_combo.setStyleSheet("""
        QComboBox {
            background-color: rgba(30, 40, 60, 200);
            color: #00ff88;
            border: 1px solid #00ff88;
            border-radius: 4px;
            padding: 4px;
        }
    """)
    mode_layout.addWidget(mode_label)
    mode_layout.addWidget(mode_combo)
    mode_layout.addStretch()
    main_layout.addLayout(mode_layout)
    
    chat_display = QTextEdit()
    chat_display.setReadOnly(True)
    chat_display.setStyleSheet("""
        QTextEdit {
            background-color: rgba(20, 30, 50, 200);
            color: #00ff88;
            border: 1px solid #00ff88;
            border-radius: 6px;
            padding: 8px;
            font-family: 'Courier New';
            font-size: 11px;
        }
    """)
    
    initial_messages = {
        "es": """🤖 ¡BIENVENIDO A DARKLINCA AI SÚPER INTELIGENTE!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **AHORA MÁS INTELIGENTE QUE NUNCA:**

🧠 **MODO LOCAL (Recomendado):**
✓ Responde a CUALQUIER pregunta conversacional
✓ Entiende saludos, preguntas y solicitudes
✓ 100% privado - Sin datos en servidor
✓ Información detallada del sistema
✓ Análisis inteligente de procesos
✓ Respuestas instantáneas
✓ +50.000 parametros IA avanzado

🌐 **MODELOS HUGGINGFACE (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Requiere HF Token (GRATIS): Escribe "set hf_token [TU_TOKEN]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **PRUEBA ESTOS COMANDOS:**
  • "Hola" / "¿Cómo estás?"
  • "¿Cuál es mi uso de CPU?"
  • "Dame consejos de optimización"
  • "¿Quién eres?" / "¿Qué puedes hacer?"
  • "Ayuda" para ver el manual completo
  • ¡O simplemente escribe cualquier pregunta!

📌 **NOTA:** El modo local ahora entiende CONVERSACIÓN NATURAL.
¡Puedes preguntar casi cualquier cosa! 🚀
""",
        "en": """🤖 WELCOME TO DARKLINCA AI SUPER INTELLIGENT!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **NOW SMARTER THAN EVER:**

🧠 **LOCAL MODE (Recommended):**
✓ Responds to ANY conversational question
✓ Understands greetings, questions and requests
✓ 100% private - No server data
✓ Detailed system information
✓ Smart process analysis
✓ Instant responses
✓ +50,000 advanced AI parameters

🌐 **HUGGINGFACE MODELS (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Requires HF Token (FREE): Type "set hf_token [YOUR_TOKEN]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **TRY THESE COMMANDS:**
  • "Hello" / "How are you?"
  • "What is my CPU usage?"
  • "Give me optimization tips"
  • "Who are you?" / "What can you do?"
  • "Help" to see the full manual
  • Or simply ask any question!

📌 **NOTE:** Local mode now understands NATURAL CONVERSATION.
You can ask almost anything! 🚀
""",
        "fr": """🤖 BIENVENUE À DARKLINCA AI SUPER INTELLIGENT!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **MAINTENANT PLUS INTELLIGENT QUE JAMAIS:**

🧠 **MODE LOCAL (Recommandé):**
✓ Répond à TOUTE question conversationnelle
✓ Comprend les salutations, questions et demandes
✓ 100% privé - Aucune donnée sur serveur
✓ Informations système détaillées
✓ Analyse intelligente des processus
✓ Réponses instantanées
✓ +50 000 paramètres IA avancés

🌐 **MODÈLES HUGGINGFACE (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Nécessite un Token HF (GRATUIT): Tapez "set hf_token [VOTRE_TOKEN]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **ESSAYEZ CES COMMANDES:**
  • "Bonjour" / "Comment allez-vous?"
  • "Quel est mon utilisation CPU?"
  • "Donnez-moi des conseils d'optimisation"
  • "Qui êtes-vous?" / "Que pouvez-vous faire?"
  • "Aide" pour voir le manuel complet
  • Ou posez simplement n'importe quelle question!

📌 **REMARQUE:** Le mode local comprend maintenant CONVERSATION NATURELLE.
Vous pouvez demander presque n'importe quoi! 🚀
""",
        "de": """🤖 WILLKOMMEN ZU DARKLINCA AI SUPER INTELLIGENT!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **JETZT INTELLIGENTER DENN JE:**

🧠 **LOKALER MODUS (Empfohlen):**
✓ Antwortet auf JEDE Gesprächsfrage
✓ Versteht Grüße, Fragen und Anfragen
✓ 100% privat - Keine Serverdaten
✓ Detaillierte Systeminformationen
✓ Intelligente Prozessanalyse
✓ Sofortige Antworten
✓ +50.000 fortgeschrittene KI-Parameter

🌐 **HUGGINGFACE-MODELLE (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Benötigt HF Token (KOSTENLOS): Geben Sie "set hf_token [IHR_TOKEN]" ein

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **VERSUCHEN SIE DIESE BEFEHLE:**
  • "Hallo" / "Wie geht es Ihnen?"
  • "Wie ist meine CPU-Auslastung?"
  • "Geben Sie mir Optimierungstipps"
  • "Wer sind Sie?" / "Was können Sie tun?"
  • "Hilfe" um das vollständige Handbuch zu sehen
  • Oder stellen Sie einfach eine beliebige Frage!

📌 **HINWEIS:** Der lokale Modus versteht jetzt NATÜRLICHES GESPRÄCH.
Du kannst fast alles fragen! 🚀
""",
        "ru": """🤖 ДОБРО ПОЖАЛОВАТЬ В DARKLINCA AI СУПЕР ИНТЕЛЛЕКТУАЛЬНЫЙ!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **ТЕПЕРЬ ЕЩЕ УМНЕЕ:**

🧠 **ЛОКАЛЬНЫЙ РЕЖИМ (Рекомендуется):**
✓ Отвечает на ЛЮБОЙ разговорный вопрос
✓ Понимает приветствия, вопросы и запросы
✓ 100% приватно - Без данных на сервере
✓ Подробная информация о системе
✓ Умный анализ процессов
✓ Мгновенные ответы
✓ +50 000 продвинутых параметров ИИ

🌐 **МОДЕЛИ HUGGINGFACE (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Требует HF Token (БЕСПЛАТНО): Напишите "set hf_token [ВАШ_TOKEN]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **ПОПРОБУЙТЕ ЭТИ КОМАНДЫ:**
  • "Привет" / "Как дела?"
  • "Какое мое использование ЦП?"
  • "Дайте мне советы по оптимизации"
  • "Кто ты?" / "Что ты можешь делать?"
  • "Помощь" чтобы увидеть полное руководство
  • Или просто задайте любой вопрос!

📌 **ПРИМЕЧАНИЕ:** Локальный режим теперь понимает ЕСТЕСТВЕННЫЙ РАЗГОВОР.
Ты можешь спрашивать почти о чем угодно! 🚀
""",
        "pt": """🤖 BEM-VINDO AO DARKLINCA AI SUPER INTELIGENTE!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **AGORA MAIS INTELIGENTE DO QUE NUNCA:**

🧠 **MODO LOCAL (Recomendado):**
✓ Responde a QUALQUER pergunta conversacional
✓ Entende saudações, perguntas e solicitações
✓ 100% privado - Sem dados no servidor
✓ Informações detalhadas do sistema
✓ Análise inteligente de processos
✓ Respostas instantâneas
✓ +50.000 parâmetros avançados de IA

🌐 **MODELOS HUGGINGFACE (API):**
✓ Meta Llama 4 Scout 17B
✓ Kimi K2 Thinking
✓ Requer Token HF (GRÁTIS): Digite "set hf_token [SEU_TOKEN]"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **TENTE ESTES COMANDOS:**
  • "Olá" / "Como você está?"
  • "Qual é meu uso de CPU?"
  • "Dê-me dicas de otimização"
  • "Quem é você?" / "O que você pode fazer?"
  • "Ajuda" para ver o manual completo
  • Ou simplesmente faça qualquer pergunta!

📌 **NOTA:** O modo local agora entende CONVERSAÇÃO NATURAL.
Você pode perguntar quase qualquer coisa! 🚀
""",
        "ja": """🤖 DARKLINCAスーパーインテリジェントAIへようこそ！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✨ **これまで以上にスマート:**

🧠 **ローカルモード（推奨）:**
✓ ANY会話質問に答えます
✓ 挨拶、質問、リクエストを理解します
✓ 100％プライベート-サーバーデータなし
✓ 詳細なシステム情報
✓ インテリジェント分析プロセス
✓ 即座の応答
✓ +50,000高度なAIパラメータ

🌐 **META/GROQモード:**
✓ さらに高度な人工知能
✓ 自然言語理解の向上
✓ Groq APIキーが必要です（無料）

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💬 **これらのコマンドを試す:**
  • 「こんにちは」/「お元気ですか？」
  • 「私のCPU使用率はどのくらい？」
  • 「最適化のヒントをください」
  • 「あなたは誰ですか？」/「何ができますか？」
  • 「ヘルプ」完全なマニュアルを見る
  • またはただ何か質問してください！

📌 **注意:**ローカルモードは自然な会話を理解しています。
ほぼ何でも聞くことができます！🚀
"""
    }
    
    initial_message = initial_messages.get(language, initial_messages["es"])
    chat_display.setText(initial_message)
    main_layout.addWidget(chat_display)
    
    input_layout = QHBoxLayout()
    input_layout.setContentsMargins(0, 0, 0, 0)
    input_layout.setSpacing(4)
    
    placeholder_text = {
        "es": "Escribe lo que quieras... (saludos, preguntas, comandos)",
        "en": "Type whatever you want... (greetings, questions, commands)",
        "fr": "Tapez ce que vous voulez... (salutations, questions, commandes)",
        "de": "Geben Sie ein, was Sie möchten... (Grüße, Fragen, Befehle)",
        "ru": "Напишите что хотите... (приветствия, вопросы, команды)",
        "pt": "Digite o que você quer... (saudações, perguntas, comandos)",
        "ja": "好きなことを入力してください... (挨拶、質問、コマンド)"
    }
    
    input_field = QLineEdit()
    input_field.setPlaceholderText(placeholder_text.get(language, placeholder_text["es"]))
    input_field.setStyleSheet("""
        QLineEdit {
            background-color: rgba(30, 40, 60, 200);
            color: #ffffff;
            border: 1px solid #00ff88;
            border-radius: 4px;
            padding: 6px;
        }
        QLineEdit:focus {
            border: 2px solid #00ff88;
        }
    """)
    input_layout.addWidget(input_field)
    
    send_btn_text = {
        "es": "Enviar",
        "en": "Send",
        "fr": "Envoyer",
        "de": "Senden",
        "ru": "Отправить",
        "pt": "Enviar",
        "ja": "送信"
    }
    
    send_btn = QPushButton(send_btn_text.get(language, send_btn_text["es"]))
    send_btn.setStyleSheet("""
        QPushButton {
            background-color: #00ff88;
            color: #222;
            font-weight: bold;
            border-radius: 4px;
            padding: 6px 16px;
        }
        QPushButton:hover {
            background-color: #00dd77;
        }
    """)
    input_layout.addWidget(send_btn)
    
    main_layout.addLayout(input_layout)
    
    local_processor = SuperInteligentAI()
    
    you_text = {"es": "TÚ", "en": "YOU", "fr": "VOUS", "de": "SIE", "ru": "ТЫ", "pt": "VOCÊ", "ja": "あなた"}
    ai_text = {"es": "IA", "en": "AI", "fr": "IA", "de": "KI", "ru": "ИИ", "pt": "IA", "ja": "AI"}
    
    def send_message():
        user_text = input_field.text().strip()
        if not user_text:
            return
        
        chat_display.append(f"\n👤 {you_text.get(language, you_text['es'])}: {user_text}")
        input_field.clear()
        
        if user_text.lower().startswith("set hf_token "):
            hf_token = user_text[13:].strip()
            if hf_token:
                if local_processor.save_hf_token(hf_token):
                    response = {
                        "es": "[OK] HF Token configurado exitosamente. Ya puedes usar los modelos de HuggingFace.",
                        "en": "[OK] HF Token configured successfully. You can now use HuggingFace models.",
                        "fr": "[OK] Token HF configure avec succes. Vous pouvez maintenant utiliser les modeles HuggingFace.",
                        "de": "[OK] HF Token erfolgreich konfiguriert. Sie konnen nun HuggingFace-Modelle verwenden.",
                        "ru": "[OK] HF Token uspешno настроен. Теперь вы можете использовать модели HuggingFace.",
                        "pt": "[OK] Token HF configurado com sucesso. Voce pode usar os modelos HuggingFace.",
                        "ja": "[OK] HFトークンが正常に設定されました。HuggingFaceモデルを使用できます。"
                    }.get(language, "[OK] HF Token configured successfully.")
                else:
                    response = {
                        "es": "[ERROR] Error al guardar el HF Token. Intenta de nuevo.",
                        "en": "[ERROR] Error saving HF Token. Try again.",
                        "fr": "[ERROR] Erreur lors de l'enregistrement du Token HF. Reessayez.",
                        "de": "[ERROR] Fehler beim Speichern des HF Token. Versuchen Sie es erneut.",
                        "ru": "[ERROR] Ошибка при сохранении HF Token. Попробуйте снова.",
                        "pt": "[ERROR] Erro ao salvar o Token HF. Tente novamente.",
                        "ja": "[ERROR] HFトークンの保存エラー。もう一度やり直してください。"
                    }.get(language, "[ERROR] Error saving HF Token. Try again.")
            else:
                response = {
                    "es": "[ERROR] HF Token vacio. Usa: set hf_token [TU_TOKEN]",
                    "en": "[ERROR] Empty HF Token. Use: set hf_token [YOUR_TOKEN]",
                    "fr": "[ERROR] Token HF vide. Utilisez: set hf_token [VOTRE_TOKEN]",
                    "de": "[ERROR] Leerer HF Token. Verwenden Sie: set hf_token [IHR_TOKEN]",
                    "ru": "[ERROR] Пустой HF Token. Используйте: set hf_token [ВАШ_TOKEN]",
                    "pt": "[ERROR] Token HF vazio. Use: set hf_token [SEU_TOKEN]",
                    "ja": "[ERROR] HFトークンが空です。使用: set hf_token [あなたのトークン]"
                }.get(language, "[ERROR] Empty HF Token. Use: set hf_token [YOUR_TOKEN]")
            chat_display.append(f"\n🤖 {ai_text.get(language, ai_text['es'])}: {response}\n")
            chat_display.verticalScrollBar().setValue(chat_display.verticalScrollBar().maximum())
            return
        
        model_id = mode_combo.currentData()
        if model_id:
            local_processor.set_model(model_id)
        
        response = local_processor.process_input(user_text)
        
        chat_display.append(f"\n🤖 {ai_text.get(language, ai_text['es'])}: {response}\n")
        chat_display.verticalScrollBar().setValue(chat_display.verticalScrollBar().maximum())
    
    def on_model_changed():
        model_id = mode_combo.currentData()
        if model_id:
            local_processor.set_model(model_id)
            model_info = {
                "es": f"✓ Modelo cambiado a: {mode_combo.currentText()}",
                "en": f"✓ Model changed to: {mode_combo.currentText()}",
                "fr": f"✓ Modèle changé en: {mode_combo.currentText()}",
                "de": f"✓ Modell geändert in: {mode_combo.currentText()}",
                "ru": f"✓ Модель изменена на: {mode_combo.currentText()}",
                "pt": f"✓ Modelo alterado para: {mode_combo.currentText()}",
                "ja": f"✓ モデルが変更されました: {mode_combo.currentText()}"
            }
            chat_display.append(model_info.get(language, f"✓ Model changed to: {mode_combo.currentText()}"))
    
    send_btn.clicked.connect(send_message)
    input_field.returnPressed.connect(send_message)
    mode_combo.currentIndexChanged.connect(on_model_changed)
    
    widget.setLayout(main_layout)
    return widget
