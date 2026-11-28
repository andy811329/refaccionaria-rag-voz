import os
from dotenv import load_dotenv

load_dotenv()

APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
DATABASE_URL: str = os.getenv(
"DATABASE_URL",
"postgresql://usuario:password@localhost:5432/refaccionaria_db",
)
