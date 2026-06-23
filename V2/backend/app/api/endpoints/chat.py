import json
import logging
import os
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from openai import AsyncOpenAI

from app.database import get_db
from app.services.search_orchestrator import SearchOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]

# We support OpenRouter via standard OpenAI client
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "moonshotai/kimi-k2.5")

# Tools definition for Function Calling
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_jobs",
            "description": "Busca posiciones de trabajo en la base de datos basándose en el título, rol, o industria. Soporta filtrado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Término de búsqueda semántica (ej. 'Account Executive', 'Backend Developer', 'Ventas')"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Cantidad máxima de resultados (default 5, max 10)",
                        "default": 5
                    },
                    "eligibility_flag": {
                        "type": "string",
                        "enum": ["accessible", "us_citizen_clearance_required", "sponsorship_unlikely"],
                        "description": "Filtro de elegibilidad de visa. 'accessible' para internacionales, 'us_citizen_clearance_required' si solo piden ciudadanos USA."
                    },
                    "remote_scope": {
                        "type": "string",
                        "enum": ["worldwide", "region_eu", "us_only", "remote_unknown_scope"],
                        "description": "Donde se puede trabajar remotamente. 'worldwide' para todo el mundo, 'us_only' solo USA, etc."
                    }
                },
                "required": ["query"]
            }
        }
    }
]

@router.post("/")
async def chat_endpoint(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not configured on server")

    # Initialize client locally per request (safe for async)
    client = AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
    )

    # Convert Pydantic models to dicts
    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    # Inject system prompt
    system_prompt = {
        "role": "system", 
        "content": "Eres un asistente de reclutamiento brillante. Tu trabajo es ayudar al usuario a encontrar posiciones de trabajo en la base de datos usando la herramienta `search_jobs`. Responde siempre en Español de forma amigable. Al devolver resultados, incluye siempre la empresa, el título y el enlace markdown al `apply_url`."
    }
    messages.insert(0, system_prompt)

    try:
        response = await client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )
        
        message = response.choices[0].message
        
        # Check if the LLM wants to call our tool
        if message.tool_calls:
            # We append the assistant's request to call tools
            messages.append(message)
            
            for tool_call in message.tool_calls:
                if tool_call.function.name == "search_jobs":
                    args = json.loads(tool_call.function.arguments)
                    query = args.get("query", "")
                    limit = args.get("limit", 5)
                    filters = {}
                    if "eligibility_flag" in args:
                        filters["eligibility_flag"] = args["eligibility_flag"]
                    if "remote_scope" in args:
                        filters["remote_scope"] = args["remote_scope"]
                        
                    logger.info(f"LLM triggered search: {query} filters={filters}")
                    
                    orchestrator = SearchOrchestrator(db)
                    results = await orchestrator.search(query=query, filters=filters, limit=limit)
                    
                    # Serialize results for the LLM
                    serialized_results = []
                    for job in results:
                        serialized_results.append({
                            "title": job.title,
                            "company": job.company,
                            "location": job.location_raw,
                            "remote_scope": job.remote_scope,
                            "eligibility": job.eligibility_flag,
                            "apply_url": job.apply_url,
                            "semantic_match_score": job.semantic_score
                        })
                    
                    # Append the tool result
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": "search_jobs",
                        "content": json.dumps(serialized_results)
                    })
            
            # Second call to LLM with the search results
            second_response = await client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=messages
            )
            return {"role": "assistant", "content": second_response.choices[0].message.content}
            
        else:
            return {"role": "assistant", "content": message.content}
            
    except Exception as e:
        logger.error(f"Error calling LLM: {e}")
        raise HTTPException(status_code=500, detail=str(e))
