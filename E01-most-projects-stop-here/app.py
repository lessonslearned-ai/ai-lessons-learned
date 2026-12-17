"""A small support assistant: find the policy, ask the model, check the answer."""
import json
import os
import re
import time

POLICIES = json.load(open("policies.json"))
STOP = set("a an and are can do does for from have how i if in is it my of on or "
           "should so the there to we what when where which will with you your".split())
HANDOFF = {"status": "handoff", "answer": "I'll pass this to a person on our team."}


def words(text):
    # Lower-case words, with a simple plural trim so "items" matches "item".
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}


def find_policies(question, limit=2):
    """Step 1. Our data: pick the policies that share the most words."""
    scored = [(len(words(question) & words(f"{name} {text}")), name)
              for name, text in POLICIES.items()]
    return [name for score, name in sorted(scored, reverse=True)[:limit] if score > 0]


def ask_model(question, names):
    """Step 2. The model: any server with an OpenAI-compatible API."""
    from openai import OpenAI
    # Defaults point at the local llama-server (Qwen4); set the env vars to use another server.
    client = OpenAI(base_url=os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8080/v1/"),
                    api_key=os.environ.get("LLM_API_KEY", "none"), timeout=120, max_retries=1)
    context = "\n".join(f"[{n}] {POLICIES[n]}" for n in names)
    reply = client.chat.completions.create(
        model=os.environ.get("LLM_MODEL", "qwen4"),
        messages=[
            {"role": "system", "content":
                "Answer the customer using only the policies below. Reply with JSON only: "
                '{"answer": "...", "source": "policy name", "quote": "exact words copied '
                'from that policy"}. If the policies do not answer the question, reply '
                '{"answer": null, "source": null, "quote": null}.\n\n' + context},
            {"role": "user", "content": question},
        ])
    tokens = reply.usage.total_tokens if reply.usage else None
    return reply.choices[0].message.content, tokens


def check(raw, names):
    """Step 3. Our rules: no valid quote from a real policy, no answer."""
    try:
        data = json.loads(re.search(r"\{.*\}", raw, re.S).group())
        answer, source, quote = data["answer"], data["source"], data["quote"]
    except (AttributeError, KeyError, TypeError, ValueError):
        return None, "reply was not valid JSON"
    if not answer:
        return None, "model found no answer"
    if source not in names:
        return None, "source was not one we supplied"
    if not isinstance(quote, str) or len(quote) < 8 or quote.lower() not in POLICIES[source].lower():
        return None, "quote is not in the policy"
    return {"status": "answered", "answer": answer, "source": source, "quote": quote}, "ok"


def handle(question, model=ask_model):
    """Step 4. The system: connect the steps, fail safely, log everything."""
    start, tokens, result = time.time(), None, None
    names = find_policies(question)
    if not names:
        reason = "no matching policy"
    else:
        try:
            raw, tokens = model(question, names)
            result, reason = check(raw, names)
        except Exception as error:
            reason = f"model call failed: {type(error).__name__}"
    result = result or dict(HANDOFF)
    with open("log.jsonl", "a") as log:
        log.write(json.dumps({"question": question, "policies": names, "reason": reason,
                              "tokens": tokens, "seconds": round(time.time() - start, 2),
                              **result}) + "\n")
    return {**result, "reason": reason}


if __name__ == "__main__":
    import sys
    print(json.dumps(handle(" ".join(sys.argv[1:])), indent=2))
