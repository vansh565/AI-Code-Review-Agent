# test_imports.py
try:
    from prompts.review_prompts import get_review_prompt
    print("✅ get_review_prompt imported")
except Exception as e:
    print(f"❌ get_review_prompt: {e}")

try:
    from src.llm_reviewer import LLMReviewer
    print("✅ LLMReviewer imported")
except Exception as e:
    print(f"❌ LLMReviewer: {e}")

try:
    from src.orchestrator import CodeReviewOrchestrator
    print("✅ CodeReviewOrchestrator imported")
except Exception as e:
    print(f"❌ CodeReviewOrchestrator: {e}")

print("\nAll imports checked!")