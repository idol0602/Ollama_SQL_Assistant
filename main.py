import os
from dotenv import load_dotenv
from supabase import create_client
import ollama
import json

# Load env
load_dotenv(dotenv_path=".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
MODEL = os.getenv("OLLAMA_MODEL")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Load schema
with open("txt/schema.txt", "r", encoding="utf-8") as f:
    schema = f.read()
# Load prompt
with open("txt/prompt.txt", "r", encoding="utf-8") as f:
    PROMPT_TEMPLATE = f.read()

with open("txt/prompt_explain.txt", "r", encoding="utf-8") as f:
    EXPLAIN_PROMPT = f.read()

def compact_data(data, max_rows=10):
    if isinstance(data, list):
        return json.dumps(data[:max_rows], ensure_ascii=False, indent=2)
    return json.dumps(data, ensure_ascii=False)

def generate_sql(question: str) -> str:
    prompt = PROMPT_TEMPLATE.format(
        schema=schema,
        question=question
    )

    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={
            "temperature": 0,
            "num_ctx": 2048
        }
    )

    return response["message"]["content"].strip()

def explain_result_stream(question: str, data):
    data_str = compact_data(data)

    prompt = EXPLAIN_PROMPT.format(
        question=question,
        data=data_str
    )

    print("\n🤖 AI trả lời:\n")

    stream = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        options={"num_ctx": 2048}
    )

    full_text = ""
    for chunk in stream:
        if "message" not in chunk:
            continue

        content = chunk["message"].get("content", "")
        print(content, end="", flush=True)
        full_text += content

    print("\n" + "-" * 50)
    return full_text

def run_sql(sql: str):
    print("\n🧠 GENERATED SQL:")
    print(sql)
    print("-" * 50)

    # Supabase RPC raw SQL
    result = supabase.rpc("execute_sql", {"query": sql.rstrip().rstrip(";")}).execute()
    return result.data

if __name__ == "__main__":
    while True:
        question = input("\n❓ Câu hỏi (enter để thoát): ")
        if not question:
            break

        sql = generate_sql(question)

        try:
            data = run_sql(sql)
            explain_result_stream(question, data)
            print(data)
        except Exception as e:
            print("❌ ERROR:", e)
