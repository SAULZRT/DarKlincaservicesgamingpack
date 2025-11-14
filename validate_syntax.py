import ast

try:
    with open("ai_chatbot.py", "r", encoding="utf-8") as f:
        ast.parse(f.read())
    print("[OK] Syntax validation passed - No errors found")
except SyntaxError as e:
    print(f"[ERROR] Syntax Error at line {e.lineno}: {e.msg}")
    print(f"   Text: {e.text}")
