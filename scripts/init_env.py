from pathlib import Path
from secrets import token_urlsafe


root = Path(__file__).resolve().parents[1]
password = token_urlsafe(30)
database = f"udyamsetu:{password}@127.0.0.1:5434/udyamsetu"
values = {
    "POSTGRES_PASSWORD": password,
    "DATABASE_URL": f"postgresql+psycopg://{database}",
    "CHECKPOINT_DATABASE_URL": f"postgresql://{database}",
    "SESSION_SECRET": token_urlsafe(48),
    "DEMO_ACCESS_CODE": token_urlsafe(18),
}
lines = (root / ".env.example").read_text().splitlines()
try:
    with (root / ".env").open("x", encoding="utf-8") as target:
        for line in lines:
            key = line.partition("=")[0]
            target.write(f"{key}={values[key]}\n" if key in values else f"{line}\n")
except FileExistsError:
    print("Existing .env preserved.")
else:
    print("Created .env with unique local secrets. See docs/LOCAL_SETUP.md.")
