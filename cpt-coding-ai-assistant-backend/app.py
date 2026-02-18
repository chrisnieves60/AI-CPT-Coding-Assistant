import os
import re
from functools import lru_cache
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agentic_cpt_system import AgenticCPTSystem
from hcpcs_lookup import HCPCSLookup

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*_args, **_kwargs):
        return False

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="CPT Coding API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeReq(BaseModel):
    text: str

class Code(BaseModel):
    code: str
    desc: str


class CodeResponse(BaseModel):
    raw: str
    codes: List[Code]


@lru_cache(maxsize=1)
def get_agent_system() -> AgenticCPTSystem:
    load_dotenv(BASE_DIR / ".env")
    lookup = HCPCSLookup()
    lookup.load_from_csv(str(BASE_DIR / "PPRRVU23_JAN.csv"))
    return AgenticCPTSystem(lookup=lookup, openai_api_key=os.getenv("OPENAI_API_KEY"))


def run_agent(text: str) -> str:
    system = get_agent_system()
    result = system.agent.invoke({"input": text})
    if isinstance(result, dict):
        return str(result.get("output", "")).strip()
    return str(result).strip()


def parse_codes(raw_text: str) -> List[Code]:
    codes: List[Code] = []
    seen = set()

    for line in raw_text.splitlines():
        match = re.match(r"^\s*([A-Z]\d{4}|\d{5})\s*[-:]\s*(.+)$", line.strip())
        if not match:
            continue
        code = match.group(1).strip().upper()
        if code in seen:
            continue
        seen.add(code)
        codes.append(Code(code=code, desc=match.group(2).strip()))

    if codes:
        return codes

    lookup = get_agent_system().lookup
    for code in re.findall(r"\b([A-Z]\d{4}|\d{5})\b", raw_text.upper()):
        if code in seen:
            continue
        seen.add(code)
        codes.append(Code(code=code, desc=str(lookup.lookup(code))))

    return codes

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/chat", response_model=CodeResponse)
def chat(req: CodeReq):
    try:
        raw = run_agent(req.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc
    return CodeResponse(raw=raw, codes=parse_codes(raw))


@app.post("/codes", response_model=CodeResponse)
def generate_codes(req: CodeReq):
    return chat(req)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", 8000)), reload=True)
