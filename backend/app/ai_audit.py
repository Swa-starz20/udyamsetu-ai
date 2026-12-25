"""Display aggregate local observability without returning prompts or personal details."""
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import AiRunEvent, engine
from .knowledge import Chunk


if __name__ == "__main__":
    with Session(engine()) as db:
        events = Counter((event.workflow, event.model, event.details.get("outcome", "unknown"))
                         for event in db.scalars(select(AiRunEvent)))
        for (workflow, model, outcome), count in sorted(events.items()):
            print(workflow, model, outcome, count)
        chunks = db.scalars(select(Chunk).where(Chunk.embedding.is_not(None))).all()
        vectors = Counter((item.embedding_model, len(item.embedding)) for item in chunks)
        for (model, dimension), count in vectors.items():
            print("vectors", model, dimension, count)
