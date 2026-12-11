
import os
import hmac
import chess
import chess.engine

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

ENGINE_PATH = os.getenv("STOCKFISH_PATH", "/usr/games/stockfish")
API_TOKEN = os.getenv("API_TOKEN", "")

class Position(BaseModel):
    fen: str = Field(min_length=10, max_length=120)
    depth: int = Field(default=14, ge=8, le=18)

@app.get("/")
def home():
    return {"status": "Park Chess Engine is running"}

@app.post("/analyze")
def analyze(
    position: Position,
    x_api_key: str = Header(default="")
):
    if not API_TOKEN or not hmac.compare_digest(x_api_key, API_TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        board = chess.Board(position.fen)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid FEN")

    if not board.is_valid():
        raise HTTPException(status_code=400, detail="Invalid chess position")

    engine = None

    try:
        engine = chess.engine.SimpleEngine.popen_uci(ENGINE_PATH)
        engine.configure({"Threads": 1, "Hash": 32})

        result = engine.analyse(
            board,
            chess.engine.Limit(depth=position.depth)
        )

        score = result["score"].white()

        if score.is_mate():
            evaluation = {"mate": score.mate()}
        else:
            evaluation = {"cp": score.score()}

        best_move = result.get("pv", [None])[0]

        return {
            "ok": True,
            "evaluation": evaluation,
            "bestMove": best_move.uci() if best_move else None,
            "depth": result.get("depth"),
            "pv": [move.uci() for move in result.get("pv", [])]
        }

    except Exception:
        raise HTTPException(status_code=500, detail="Engine analysis failed")

    finally:
        if engine:
            engine.quit()
          
