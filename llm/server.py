import logging
import os
import threading
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, Literal

import torch
from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("llm_server")

MODEL_PATH = os.getenv("MODEL_PATH", "/app/model")
SERVED_MODEL_NAME = os.getenv("SERVED_MODEL_NAME", "qwen2.5-1.5b-ecommerce")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
DTYPE_NAME = os.getenv("LLM_DTYPE", "bfloat16").lower()

_DTYPE_MAP = {
    "bfloat16": torch.bfloat16,
    "float16": torch.float16,
    "float32": torch.float32,
}

_generate_lock = threading.Lock()
_state: dict[str, Any] = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    dtype = _DTYPE_MAP.get(DTYPE_NAME, torch.bfloat16)
    logger.info("Loading model from %s (dtype=%s)", MODEL_PATH, dtype)
    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=dtype)
    model.eval()
    _state["tokenizer"] = tokenizer
    _state["model"] = model
    logger.info("Model loaded in %.1fs", time.perf_counter() - started)
    yield
    _state.clear()


app = FastAPI(
    title="YouExpress Support LLM Server",
    version="1.0.0",
    lifespan=lifespan,
)


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = SERVED_MODEL_NAME
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=400, ge=1, le=2048)
    stream: bool = False


def _verify_auth(authorization: str | None) -> None:
    if not LLM_API_KEY:
        return
    if authorization != f"Bearer {LLM_API_KEY}":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )


@app.get("/health")
def health() -> dict[str, str]:
    ready = "model" in _state and "tokenizer" in _state
    return {"status": "ok" if ready else "loading", "model": SERVED_MODEL_NAME}


@app.get("/v1/models")
def list_models(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _verify_auth(authorization)
    return {
        "object": "list",
        "data": [
            {
                "id": SERVED_MODEL_NAME,
                "object": "model",
                "owned_by": "youexpress",
            }
        ],
    }


@app.post("/v1/chat/completions")
def chat_completions(
    payload: ChatCompletionRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_auth(authorization)
    if payload.stream:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Streaming is not supported by this server",
        )

    tokenizer = _state["tokenizer"]
    model = _state["model"]

    messages = [{"role": m.role, "content": m.content} for m in payload.messages]
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(prompt, return_tensors="pt")
    input_len = inputs["input_ids"].shape[1]

    gen_kwargs: dict[str, Any] = {
        "max_new_tokens": payload.max_tokens,
        "pad_token_id": tokenizer.pad_token_id or tokenizer.eos_token_id,
        "eos_token_id": tokenizer.eos_token_id,
    }
    if payload.temperature <= 0:
        gen_kwargs["do_sample"] = False
    else:
        gen_kwargs["do_sample"] = True
        gen_kwargs["temperature"] = payload.temperature
        gen_kwargs["top_p"] = 0.8

    started = time.perf_counter()
    with _generate_lock, torch.no_grad():
        output_ids = model.generate(**inputs, **gen_kwargs)

    new_tokens = output_ids[0][input_len:]
    answer = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
    logger.info(
        "Generated %s tokens in %.2fs",
        len(new_tokens),
        time.perf_counter() - started,
    )

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": payload.model or SERVED_MODEL_NAME,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": answer},
                "finish_reason": "stop",
            }
        ],
    }
