from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel


class SemanticInterviewBody(BaseModel):
    interview_notes: str
    target_table: str = "rpt_east5_xdjj"
    department: str = "公司金融部/科技部"


class VerifyCorpusBody(BaseModel):
    gold_reference_text: str
    new_wrong: str = ""
    new_right: str = ""


def build_phase2_router(ctx: Dict[str, Any]) -> APIRouter:
    """SDD Phase 2 (v89-v92): 双模 LLM 语义引擎、音频 ASR 适配器、本地 RAG 检索与语料校对台路由。"""
    r = APIRouter()
    ai_eng = ctx["ai_intelligence"]
    audit = ctx["audit"]

    @r.get("/ai/capabilities")
    def ai_capabilities() -> Dict[str, Any]:
        return ai_eng.get_capabilities()

    @r.post("/ai/interview/semantic-extract")
    def ai_semantic_extract(body: SemanticInterviewBody) -> Dict[str, Any]:
        res = ai_eng.semantic_extract_interview(body.interview_notes, body.target_table, body.department)
        audit.record("02_metadata_analyst", "SEMANTIC_LLM_EXTRACT", body.target_table, res["engine_mode"], {"count": res["extracted_count"]})
        return res

    @r.post("/ai/asr/transcribe-audio")
    async def ai_transcribe_audio(
        file: UploadFile = File(...),
        target_table: str = Form("rpt_east5_xdjj"),
    ) -> Dict[str, Any]:
        raw = await file.read()
        res = ai_eng.transcribe_audio_pipeline(file.filename or "meeting.wav", raw, target_table=target_table)
        audit.record("02_metadata_analyst", "AUDIO_ASR_PIPELINE", res["audio_filename"], res["asr_backend"], {"fixes": res["asr_correction"]["correction_count"]})
        return res

    @r.get("/ai/rag/search")
    def ai_rag_search(q: str = "", top_k: int = 6) -> Dict[str, Any]:
        return ai_eng.rag_search_precedents(query=q, top_k=top_k)

    @r.post("/ai/asr/corpus/{sample_id}/verify")
    def ai_verify_corpus(sample_id: str, body: VerifyCorpusBody) -> Dict[str, Any]:
        try:
            res = ai_eng.verify_corpus_sample(sample_id, body.gold_reference_text, body.new_wrong, body.new_right)
            audit.record("desktop-user", "VERIFY_ASR_CORPUS", sample_id, "VERIFIED", {"learned_rule": bool(res["learned_rule"])})
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    return r
