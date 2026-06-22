import asyncio
import yaml
from pathlib import Path
from app.database import async_session_maker
from app.models.pipeline import KanbanStage
from sqlalchemy.future import select

async def seed_stages():
    yaml_path = Path(__file__).parent.parent / "data" / "kanban_stages_seed.yaml"
    with open(yaml_path, "r", encoding="utf-8") as f:
        stages = yaml.safe_load(f)
    
    async with async_session_maker() as session:
        for stage_data in stages:
            stmt = select(KanbanStage).where(KanbanStage.slug == stage_data["slug"])
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if not existing:
                new_stage = KanbanStage(
                    position=stage_data["position"],
                    slug=stage_data["slug"],
                    name=stage_data["name"],
                    is_terminal=stage_data.get("is_terminal", False)
                )
                session.add(new_stage)
                print(f"Added stage: {stage_data['name']}")
            else:
                existing.position = stage_data["position"]
                existing.name = stage_data["name"]
                existing.is_terminal = stage_data.get("is_terminal", False)
                print(f"Updated stage: {stage_data['name']}")
        
        await session.commit()
        print("Kanban stages seed complete.")

if __name__ == "__main__":
    asyncio.run(seed_stages())
