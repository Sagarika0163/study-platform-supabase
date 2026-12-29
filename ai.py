import json, os
import anthropic

SIZES = {"short": 700, "medium": 1500, "long": 3000}

def generate(topic, subject, level, length):
    prompt = f"""Write study notes on the topic "{topic}" (subject: {subject}) for a {level} student, about {SIZES[length]} words, in simple language.
Cover, where applicable: definition, introduction, meaning, explanation, features, characteristics, advantages, disadvantages, types, components, working principle, architecture (as a text flow), applications, examples, comparison table, conclusion, exam points, FAQs.
Reply with JSON only:
{{"sections":[{{"heading":"","paragraphs":[""],"bullets":[""],"table":[["header"],["cell"]]}}]}}
Use empty lists where not needed."""
    msg = anthropic.Anthropic().messages.create(
        model=os.getenv("AI_MODEL", "claude-sonnet-5-6"), max_tokens=12000,
        messages=[{"role": "user", "content": prompt}])
    if msg.stop_reason == "max_tokens":
        raise ValueError("Notes were cut off. Choose a shorter length.")
    text = "".join(b.text for b in msg.content if b.type == "text")
    return json.loads(text[text.find("{"):text.rfind("}") + 1])["sections"]
