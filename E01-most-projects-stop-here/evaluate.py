"""Run the same 12 questions through each version and count what happened."""
import json
import sys

from app import POLICIES, find_policies, handle

TESTS = json.load(open("tests.json"))


def rules(question):
    """Level 0. No AI: a few exact phrases mapped to a policy."""
    phrases = {"return an item": "returns", "standard shipping": "shipping",
               "damaged": "damaged", "cancel my order": "cancel", "invoice": "invoice"}
    for phrase, name in phrases.items():
        if phrase in question.lower():
            return {"status": "answered", "source": name, "quote": POLICIES[name]}
    return {"status": "handoff"}


def grade(test, result):
    if result["status"] == "handoff":
        return "right" if test["source"] is None else "handed off"
    good = test["source"] and result["source"] == test["source"] and test["fact"] in (
        result["quote"] + " " + result.get("answer", ""))
    return "right" if good else "WRONG"


def run(name, system, show_answers=False):
    counts = {"right": 0, "handed off": 0, "WRONG": 0}
    print(f"\n{name}")
    for test in TESTS:
        result = system(test["q"])
        outcome = grade(test, result)
        counts[outcome] += 1
        if outcome != "right" or show_answers:
            print(f"  {outcome:10}  {test['q']}  ({result.get('reason', 'no rule')})")
        if show_answers and "source" in result:
            print(f"{'':14}{result['answer']}")  # read these yourself: a real quote can sit beside a bad answer
    print(f"  {counts}")


known = [t for t in TESTS if t["source"]]
hits = [t for t in known if t["source"] in find_policies(t["q"])]
print(f"Search found the right policy for {len(hits)} of {len(known)} questions")
for t in known:
    if t not in hits:
        print(f"  missed: {t['q']}")

run("Level 0: rules only", rules)
if "--model" in sys.argv:
    run("Level 2: model + our policies + checks", handle, show_answers=True)
