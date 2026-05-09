from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app import rca_system
from app.schemas import AnalyzeRequest, IngestRequest, RCAOutput, SimilarResponse

app = FastAPI(title="RCA RAG System", version="0.1.0")


@app.post("/ingest_logs")
async def ingest_logs(request: IngestRequest):
    if request.file_path:
        try:
            processed = rca_system.ingest_from_file(request.file_path)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
    elif request.logs:
        processed = rca_system.ingest_logs([log.model_dump(by_alias=True) for log in request.logs])
    else:
        raise HTTPException(status_code=400, detail="Provide logs or file_path")
    return JSONResponse({"ingested": len(processed)})


@app.post("/analyze", response_model=RCAOutput)
async def analyze(request: AnalyzeRequest):
    result = rca_system.analyze(request.dict())
    return result


@app.get("/similar", response_model=SimilarResponse)
async def similar(query: str, top_k: int = 5):
    results = rca_system.get_similar(query, top_k=top_k)
    return {"query": query, "results": results}


@app.get("/incidents")
async def incidents():
    return {"incidents": rca_system.logs, "total": len(rca_system.logs)}
