# main.py
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from models import Verifier
import uvicorn

app = FastAPI(title="Fake News Detector API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

verifier = Verifier()  # loads models & small fact-check DB

class ArticleIn(BaseModel):
    title: str
    body: str
    url: str = None

@app.post("/check")
async def check_article(a: ArticleIn):
    """
    Returns:
    {
        "label": "false"|"true"|"unverified"|"mixed",
        "score": float,
        "explanation": str,
        "matched_claims": [{claim,label,source,similarity}, ...]
    }
    """
    result = verifier.verify(a.title, a.body, a.url)
    return result

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
