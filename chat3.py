from friday.brain import ask
import os
os.environ["FRIDAY_PRIVATE"] = "1"
os.environ.pop("CLOUD_API_KEY", None)  # Make sure cloud is off


history = []
print("--- Offline Conversation Proof ---")

# Turn 1
history.append({"role": "user", "content": "Hello! Can you hear me?"})
reply1 = ask(history)
history.append({"role": "assistant", "content": reply1})
print(f"\nUser: {history[-2]['content']}\nBARBIE: {reply1}")

# Turn 2
history.append({"role": "user", "content": "What is 2 + 2?"})
reply2 = ask(history)
history.append({"role": "assistant", "content": reply2})
print(f"\nUser: {history[-2]['content']}\nBARBIE: {reply2}")

# Turn 3
history.append(
    {"role": "user", "content": "Write a short one-sentence story about a robot."})
reply3 = ask(history)
print(f"\nUser: {history[-2]['content']}\nBARBIE: {reply3}")
