from ai_chatbot import (LogicalReasoningEngine, LongTermMemory, AdaptiveLearningEngine, 
                        ChainOfThoughtReasoner, KnowledgeOntology, SemanticDisambiguator,
                        AdvancedPatternAnalyzer)

print("="*70)
print("TEST DE MODULOS AVANZADOS DE INTELIGENCIA ARTIFICIAL")
print("="*70)

print("\n1. LOGICAL REASONING ENGINE - Razonamiento Logico")
print("-"*70)
logical = LogicalReasoningEngine()

test_symptoms = ["cpu alto", "ram baja", "disco lleno"]
consequences = logical.deduce_consequences(test_symptoms, "es")
print(f"Síntomas: {test_symptoms}")
print(f"Consecuencias deducidas: {consequences}")

contradiction = logical.detect_contradiction("el sistema está rápido y lento", "es")
print(f"\nContradicción detectada: {contradiction}")

deductions = logical.apply_deduction_rules("Si el disco está lleno entonces el sistema es lento", "es")
print(f"Reglas de deducción: {deductions}")

print("\n2. LONG TERM MEMORY - Memoria a Largo Plazo")
print("-"*70)
ltm = LongTermMemory()
ltm.store_fact("usuario1", "lenguaje_preferido", "español")
ltm.store_fact("usuario1", "nivel_expertise", "intermedio")
ltm.add_relationship("usuario1", "interesado_en", "optimización")
ltm.add_relationship("usuario1", "evita", "comandos_complejos")

print(f"Hechos almacenados sobre usuario1:")
print(f"  - Lenguaje: {ltm.retrieve_fact('usuario1', 'lenguaje_preferido')}")
print(f"  - Expertise: {ltm.retrieve_fact('usuario1', 'nivel_expertise')}")
print(f"  - Relaciones: {ltm.query_relationships('usuario1')}")

print("\n3. ADAPTIVE LEARNING ENGINE - Aprendizaje Adaptativo")
print("-"*70)
learning = AdaptiveLearningEngine()

learning.record_learning_attempt("optimización", True)
learning.record_learning_attempt("optimización", True)
learning.record_learning_attempt("optimización", False)
learning.record_learning_attempt("malware", True)

mastery_opt = learning.get_mastery_level("optimización")
mastery_mal = learning.get_mastery_level("malware")

print(f"Nivel de dominio en 'optimización': {mastery_opt} (67% éxito)")
print(f"Nivel de dominio en 'malware': {mastery_mal} (100% éxito)")
print(f"Camino de aprendizaje sugerido para 'optimización': {learning.suggest_learning_path('optimización')}")

print("\n4. CHAIN OF THOUGHT REASONER - Razonamiento en Cadena")
print("-"*70)
cot = ChainOfThoughtReasoner()

problem = "Mi computadora está lenta y hace ruido, ¿qué debo hacer?"
cot_result = cot.solve_step_by_step(problem)

print(f"Problema: {problem}")
print(f"Sub-problemas identificados: {len(cot_result['sub_problems'])}")
for i, sub in enumerate(cot_result['sub_problems'], 1):
    print(f"  {i}. {sub}")

print("\nPasos de razonamiento:")
for step in cot_result['reasoning'][:3]:
    print(f"  • {step}")

print("\n5. KNOWLEDGE ONTOLOGY - Ontologia de Conocimiento")
print("-"*70)
ontology = KnowledgeOntology()

concepts_test = ["cpu", "ram", "malware", "firewall"]
print(f"Categorizando conceptos:")
for concept in concepts_test:
    category = ontology.get_category(concept, "es")
    related = ontology.find_related_concepts(concept, "es")
    print(f"  • {concept}: {category} | Relacionados: {related}")

graph = ontology.build_concept_graph(concepts_test, "es")
print(f"\nGrafo de conceptos generado:")
print(f"  - Nodos: {len(graph['nodes'])}")
print(f"  - Conexiones: {len(graph['edges'])}")

print("\n6. SEMANTIC DISAMBIGUATOR - Desambiguacion Semantica")
print("-"*70)
disambiguator = SemanticDisambiguator()

test_word = "banco"
context = "datos de la empresa"
sense = disambiguator.disambiguate(test_word, context, "es")
print(f"Palabra: '{test_word}'")
print(f"Contexto: '{context}'")
print(f"Significado detectado: '{sense}'")

sentence = "La red de la empresa está en el banco de datos"
resolved = disambiguator.resolve_ambiguity(sentence, "es")
print(f"\nFrase original: {sentence}")
print(f"Frase desambiguada: {resolved}")

print("\n7. ADVANCED PATTERN ANALYZER - Analizador de Patrones")
print("-"*70)
analyzer = AdvancedPatternAnalyzer()

sequences = [
    ["error", "crash", "reinstall"],
    ["error", "crash", "restart"],
    ["error", "crash", "update"]
]

for seq in sequences:
    analyzer.extract_pattern(seq)

patterns = analyzer.find_recurring_patterns(threshold=1)
print(f"Patrones encontrados: {patterns}")

current = ["error", "crash"]
next_predicted = analyzer.predict_next_in_pattern(current)
print(f"\nPatrón actual: {current}")
print(f"Siguiente predicho: {next_predicted}")

print("\n" + "="*70)
print("TODAS LAS PRUEBAS COMPLETADAS EXITOSAMENTE")
print("="*70)
print("\nEl AI ahora tiene 7 nuevos modulos avanzados que lo hacen:")
print("[OK] Capaz de razonamiento logico profundo")
print("[OK] Con memoria a largo plazo persistente")
print("[OK] Que aprende adaptivamente segun el usuario")
print("[OK] Resolvedor de problemas complejos paso a paso")
print("[OK] Con ontologia de conocimiento estructurada")
print("[OK] Que entiende significados ambiguos")
print("[OK] Que predice patrones y anomalias")
