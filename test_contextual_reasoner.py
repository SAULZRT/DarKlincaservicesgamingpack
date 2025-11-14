from ai_chatbot import AdvancedContextualReasoner

print("=== Advanced Contextual Reasoner Demo ===\n")

reasoner = AdvancedContextualReasoner()

test_conversations = [
    ("Quiero eliminar un archivo", "es"),
    ("La ruta es C:\\Users\\Documents\\viejo.txt", "es"),
    ("Ese archivo no lo necesito", "es"),
    ("Delete all temporary files", "en"),
    ("Where should I backup them", "en"),
]

print("Test 1: Spanish - Delete file conversation")
print("-" * 50)
for user_input, lang in test_conversations[:3]:
    print(f"\nUser: {user_input}")
    context = reasoner.build_contextual_understanding(user_input, lang)
    print(f"Detected Action: {context['action']} (confidence: {context['action_confidence']:.2f})")
    print(f"Extracted Data: {context['extracted_data']}")
    print(f"Referenced Entities: {reasoner.referenced_entities}")
    
    task_summary = reasoner.get_task_summary(lang)
    print(f"Task Summary: {task_summary}")
    print(f"Task Continuity: {reasoner._analyze_task_flow(list(reasoner.context_stack)[-3:])}")

print("\n" + "=" * 50)
print("Test 2: English - Backup files conversation")
print("-" * 50)

reasoner2 = AdvancedContextualReasoner()

for user_input, lang in test_conversations[3:]:
    print(f"\nUser: {user_input}")
    context = reasoner2.build_contextual_understanding(user_input, lang)
    print(f"Detected Action: {context['action']}")
    if context['action']:
        print(f"Confidence: {context['action_confidence']:.2f}")
    print(f"Extracted Data: {context['extracted_data']}")

print("\n" + "=" * 50)
print("Test 3: Contextual Enrichment")
print("-" * 50)

enriched = reasoner.generate_enriched_response_context()
print(f"\nEnriched Context:")
print(f"  Task History Length: {len(enriched.get('task_history', []))}")
print(f"  Current Objective: {enriched.get('current_objective', {}).get('action') if enriched.get('current_objective') else 'None'}")
print(f"  Known Entities: {enriched.get('known_entities', {})}")
print(f"  Task Continuity: {enriched.get('task_continuity')}")
