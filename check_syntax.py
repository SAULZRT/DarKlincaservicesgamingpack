import py_compile
import sys

try:
    py_compile.compile('ai_chatbot.py', doraise=True)
    print("✅ Syntax is correct!")
except SyntaxError as e:
    print(f"❌ Syntax Error: {e}")
    sys.exit(1)
