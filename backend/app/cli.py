import argparse
import asyncio
import json

from app.infrastructure.database.seeds.ai_catalog import seed_catalog
from app.infrastructure.database.seeds.demo_data import seed_demo
from app.infrastructure.database.session import async_session_factory


async def _run_command(command: str) -> None:
    async with async_session_factory() as session:
        if command == "seed-catalog":
            result = await seed_catalog(session)
        elif command == "seed-demo":
            result = await seed_demo(session)
        else:
            raise ValueError(f"Unknown CLI command: {command}")
    print(json.dumps({"command": command, "status": "ok", "result": result}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="ZORIVA IoT AI Harness CLI")
    parser.add_argument("command", choices=["seed-catalog", "seed-demo"])
    args = parser.parse_args()
    asyncio.run(_run_command(args.command))


if __name__ == "__main__":
    main()
