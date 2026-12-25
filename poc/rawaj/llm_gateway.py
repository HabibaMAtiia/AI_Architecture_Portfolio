"""LLM gateway: the only place that knows which provider and model are used."""
import json
import time

import httpx

from . import config


class ModelUnavailable(Exception):
    pass


class GroqAdapter:
    url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str):
        self.client = httpx.Client(timeout=40, headers={"Authorization": f"Bearer {api_key}"})

    def complete(self, model, messages, schema=None, max_tokens=900):
        body = {"model": model, "messages": messages, "temperature": 0 if schema else 0.2,
                "max_completion_tokens": max_tokens, "reasoning_effort": "low", "include_reasoning": False}
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "result", "strict": True, "schema": schema}}
        for _ in range(4):
            try:
                r = self.client.post(self.url, json=body)
            except httpx.HTTPError as err:
                raise ModelUnavailable(f"network error: {type(err).__name__}") from err
            if r.status_code == 429:  # free tier limit: wait as told, then retry
                time.sleep(min(float(r.headers.get("retry-after", 5)) + 0.5, 60))
                continue
            if r.status_code == 400 and schema:  # the model missed the schema: retry in plain JSON mode
                body["response_format"] = {"type": "json_object"}
                continue
            if r.status_code != 200:
                raise ModelUnavailable(f"provider returned {r.status_code}: {r.text[:160]}")
            data = r.json()
            return data["choices"][0]["message"]["content"] or "", data["usage"]["total_tokens"]
        raise ModelUnavailable("no valid reply after 4 attempts")


class LLMGateway:
    def __init__(self, adapter=None):
        if adapter is None and not config.GROQ_API_KEY:
            raise ModelUnavailable("GROQ_API_KEY is missing in poc/.env")
        self.adapter = adapter or GroqAdapter(config.GROQ_API_KEY)
        self.simulate_answer_outage = False
        self.simulate_full_outage = False

    def gate(self, messages, schema) -> tuple[dict, dict]:
        text, info = self._call([config.GATE_MODEL, config.ANSWER_MODEL], messages, schema, 1200)
        try:
            return json.loads(text), info
        except json.JSONDecodeError as err:
            raise ModelUnavailable("the gate did not return JSON") from err

    def answer(self, messages) -> tuple[str, dict]:
        return self._call([config.ANSWER_MODEL, config.FALLBACK_MODEL], messages)

    def _call(self, models, messages, schema=None, max_tokens=900):
        errors = []
        for model in dict.fromkeys(models):
            if self.simulate_full_outage or (self.simulate_answer_outage and model == config.ANSWER_MODEL):
                errors.append(f"{model}: simulated outage")
                continue
            start = time.perf_counter()
            try:
                text, tokens = self.adapter.complete(model, messages, schema, max_tokens)
                return text, {"model": model, "tokens": tokens, "ms": round((time.perf_counter() - start) * 1000),
                              "failover": bool(errors)}
            except ModelUnavailable as err:
                errors.append(f"{model}: {err}")
        raise ModelUnavailable("; ".join(errors))
