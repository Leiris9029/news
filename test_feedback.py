from main import PharmaNewsBot
import traceback

bot = PharmaNewsBot()

try:
    bot.collect_feedback()
    print("\nSuccess!")
except Exception as e:
    print(f"\nError: {e}")
    traceback.print_exc()
