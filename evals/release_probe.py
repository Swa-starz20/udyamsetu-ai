import json
from pathlib import Path
from time import sleep

from sqlalchemy.orm import Session

from app.db import engine
from app.knowledge import search
from app.provider import ProviderError, embedding, generate
from app.schemas import Extraction

FAILED_ENGLISH_PROMPT = (
    "Return in English. Synthetic founder in rural Maharashtra, pickling skills, 2 years experience, "
    "INR 18000, millet snacks interest, shared kitchen, 12 hours weekly, no fridge."
)


def probe():
    try:
        result = generate("release-validation", "onboarding", FAILED_ENGLISH_PROMPT, Extraction)
        print("Exact original English probe:", "profile" if result.profile else "follow_up", flush=True)
    except ProviderError as error:
        print("Exact original English probe:", error.category, flush=True)


def benchmark():
    data = json.loads(Path(__file__).with_name("personas.json").read_text(encoding="utf-8"))
    total = 0
    for i, item in enumerate(data):
        if i in (4, 8):
            sleep(60)
        query, target = item["query"], item["target"]
        try:
            vector = embedding(query, "release-validation")
        except ProviderError as error:
            print(json.dumps({"case": i + 1, "error": error.category}), flush=True)
            continue
        with Session(engine()) as db:
            hybrid = search(db, query, vector=vector)
            lexical = search(db, query)
            semantic = search(db, "", vector=vector)
        def ids(response):
            return [record["id"] for record in response["results"]]
        hit = hybrid["mode"] == "hybrid" and target in ids(hybrid)
        total += hit
        print(json.dumps({"case": i + 1, "target": target, "mode": hybrid["mode"], "hybrid": ids(hybrid),
                          "lexical": ids(lexical), "vector": ids(semantic), "hit": hit}), flush=True)
    print(f"Hybrid hits: {total}/{len(data)}", flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Send only the fixed synthetic cases through the production provider and ranker.")
    parser.add_argument("mode", choices=["probe", "hybrid"])
    parser.add_argument("--confirm-free-tier", action="store_true", required=True)
    args = parser.parse_args()
    (probe if args.mode == "probe" else benchmark)()
