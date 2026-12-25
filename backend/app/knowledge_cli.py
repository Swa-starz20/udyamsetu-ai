import argparse
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import engine
from .knowledge import Chunk, effective_availability, ingest, load_records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "preview", "publish", "embed", "audit"])
    args = parser.parse_args()
    records = load_records()
    if args.command == "validate":
        print(json.dumps({"valid_records": len(records)}))
    elif args.command == "audit":
        print(json.dumps([{"id": r.id, "verified_on": r.verified_on.isoformat(),
                           "availability": effective_availability(r)} for r in records], indent=2))
    elif args.command == "embed":
        from .config import settings
        from .provider import embedding
        with Session(engine()) as db:
            rows = db.scalars(select(Chunk).order_by(Chunk.id)).all()
            written = 0
            for row in rows:
                if row.embedding_model != settings().gemini_embedding_model or row.embedding is None:
                    row.embedding = embedding(row.text, "knowledge-ingestion", document=True)
                    row.embedding_model = settings().gemini_embedding_model
                    db.commit()
                    written += 1
            print(json.dumps({"embedded_chunks": written}))
    else:
        with Session(engine()) as db:
            print(json.dumps(ingest(db, records, publish=args.command == "publish")))


if __name__ == "__main__":
    main()
