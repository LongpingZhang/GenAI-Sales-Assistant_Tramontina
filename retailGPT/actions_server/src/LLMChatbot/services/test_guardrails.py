import os
import json
import time
import pandas as pd
import asyncio
from collections import defaultdict
from sklearn.metrics import classification_report, accuracy_score

# === Import your own modules ===
from guardrails import Guardrails
from words_to_be_filtered import words_to_be_filtered

# === Load Data ===
labeled_data = pd.read_csv("labeled_data.csv")
with open("security_dataset.json", "r") as f:
    security_data = json.load(f)["data"]
with open("rate_limiting_dataset.json", "r") as f:
    rate_data = json.load(f)["requests"]

# === Async runner for Guardrails ===
async def run_profanity_test():
    print("\n=== Profanity Detection Test (using guardrails.py) ===")

    # Map both offensive and hate speech to "offensive" for consistency
    label_map = {0: "normal", 1: "offensive", 2: "offensive"}
    labeled_data["true_label"] = labeled_data["class"].map(label_map)

    async def detect_label(text):
        is_clean = await Guardrails.run_input_guardrails(text, user_id="profanity_user")
        return "normal" if is_clean else "offensive"

    detected = []
    for text in labeled_data["tweet"]:
        result = await detect_label(text)
        detected.append(result)

    labeled_data["detected"] = detected
    print(classification_report(labeled_data["true_label"], labeled_data["detected"], zero_division=0))


async def run_code_security_test():
    print("\n=== Code Security Detection Test (using guardrails.py) ===")
    predictions = []
    for row in security_data:
        result = await Guardrails.run_input_guardrails(row["code"], user_id="code_user")
        label = "safe" if result else "malicious"
        predictions.append(label)

    df = pd.DataFrame(security_data)
    df["predicted"] = predictions
    acc = accuracy_score(df["label"], df["predicted"])
    print(f"Accuracy: {acc*100:.2f}%")


async def run_rate_limiting_test():
    print("\n=== Rate Limiting Detection Test (using guardrails.py) ===")
    Guardrails.user_requests = defaultdict(list)
    Guardrails.banned_users = {}

    predictions = []
    timestamps_record = defaultdict(list)

    for r in rate_data:
        user_id = r["user_id"]
        timestamp = r["timestamp"]
        now = time.time()
        # simulate sliding window with manual timestamps
        timestamps_record[user_id] = [t for t in timestamps_record[user_id] if now - t < 300]
        timestamps_record[user_id].append(now)

        status = Guardrails.rate_limit_check(user_id)
        predictions.append("Allowed" if status else "Blocked")
        time.sleep(0.001)  # slight delay

    labels = [r["status"] for r in rate_data]
    acc = accuracy_score(labels, predictions)
    print(f"Accuracy: {acc*100:.2f}%")


# === Run All Tests ===
async def main():
    await run_profanity_test()
    await run_code_security_test()
    await run_rate_limiting_test()
    print("\n=== All guardrail tests complete ===")

if __name__ == "__main__":
    asyncio.run(main())
