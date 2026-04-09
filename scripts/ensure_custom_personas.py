#!/usr/bin/env python3
import argparse
import asyncio
import os
from dataclasses import dataclass
from pathlib import Path

from src.ai_provider import create_provider
from src.config import load_config
from src.persona_repository import PersonaRepository


@dataclass(frozen=True)
class FoundPersona:
    table: str
    id: int
    name: str
    country: str
    occupation: str


def _normalize_name_for_like(name: str) -> str:
    return (
        name.replace("·", "")
        .replace("•", "")
        .replace("．", "")
        .replace(".", "")
        .strip()
    )


def _find_persona(repo: PersonaRepository, name: str) -> FoundPersona | None:
    assert repo.conn is not None

    for table in ("custom_personas", "personas"):
        row = repo.conn.execute(
            f"SELECT id, name, country, occupation FROM {table} WHERE name = ? COLLATE NOCASE",
            (name,),
        ).fetchone()
        if row:
            return FoundPersona(
                table=table,
                id=int(row[0]),
                name=str(row[1] or ""),
                country=str(row[2] or ""),
                occupation=str(row[3] or ""),
            )

    key = _normalize_name_for_like(name)
    if key:
        like = f"%{key}%"
        for table in ("custom_personas", "personas"):
            row = repo.conn.execute(
                f"SELECT id, name, country, occupation FROM {table} "
                "WHERE replace(replace(replace(replace(name,'·',''),'•',''),'．',''),'.','') LIKE ?",
                (like,),
            ).fetchone()
            if row:
                return FoundPersona(
                    table=table,
                    id=int(row[0]),
                    name=str(row[1] or ""),
                    country=str(row[2] or ""),
                    occupation=str(row[3] or ""),
                )
    return None


async def _create_missing(repo: PersonaRepository, provider, name: str, save_to_custom: bool) -> bool:
    from scripts.simulate_persona import generate_celebrity_persona, generate_persona_by_description

    persona = await generate_celebrity_persona(provider, name, target_id=None)
    if not persona:
        persona = await generate_persona_by_description(provider, f"生成一个叫{name}的人物档案。", target_id=None)
    if not persona:
        return False

    if save_to_custom:
        repo.save_custom(persona)
    else:
        repo.save(persona)
    return True


async def main() -> int:
    if os.environ.get("DND_DEBUG_ENSURE_PERSONAS") == "1":
        print("ensure_custom_personas: start")
    parser = argparse.ArgumentParser(description="Ensure custom personas exist in database by name")
    parser.add_argument("--config", type=str, default="config.yaml")
    parser.add_argument("--provider", type=str, default=None, choices=["vertexai", "anthropic", "openrouter", "zhipu", "multi", "mock"])
    parser.add_argument("--db", type=str, default="./data/personas.db")
    parser.add_argument("--save-to-custom", action="store_true", help="Save created personas to custom_personas (recommended)")
    parser.add_argument("--names", type=str, nargs="+", required=True)
    parser.add_argument("--create-missing", action="store_true", help="Create missing personas automatically")
    args = parser.parse_args()

    config = load_config(args.config)
    provider_name = args.provider or config.ai.provider
    ai_provider = create_provider(config.ai, provider_override=provider_name)

    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    missing: list[str] = []
    with PersonaRepository(str(db_path), ai_provider=ai_provider) as repo:
        for name in args.names:
            found = _find_persona(repo, name)
            if found:
                print(f"OK      {name}  ({found.table})  id={found.id}  {found.country}  {found.occupation}")
            else:
                print(f"MISSING {name}")
                missing.append(name)

        if args.create_missing and missing:
            print("\nCreating missing personas...\n")
            for name in missing:
                ok = await _create_missing(repo, ai_provider, name, save_to_custom=args.save_to_custom)
                if ok:
                    found = _find_persona(repo, name)
                    if found:
                        print(f"CREATED {name}  ({found.table})  id={found.id}  {found.country}  {found.occupation}")
                    else:
                        print(f"FAILED  {name}  (created but not found after save)")
                else:
                    print(f"FAILED  {name}  (generation failed)")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
