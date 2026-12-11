"""Swappable LLM backends for the Planner and Writer agents.

Providers:
  hf-local    free, runs a small open model on your machine (default)
  anthropic   Claude, needs ANTHROPIC_API_KEY (or `ant auth login`)
  openai      needs OPENAI_API_KEY
  gemini      needs GEMINI_API_KEY
  extractive  no LLM at all: the agent quotes verified evidence sentences
"""
from __future__ import annotations

import os
from typing import Protocol


class LLM(Protocol):
    name: str

    def generate(self, system: str, prompt: str, max_tokens: int = 1024) -> str: ...


class HFLocalLLM:
    def __init__(self, model: str):
        from transformers import pipeline

        self.name = f"hf-local:{model}"
        self.pipe = pipeline("text-generation", model=model, torch_dtype="auto")

    def generate(self, system, prompt, max_tokens=1024):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        out = self.pipe(msgs, max_new_tokens=max_tokens, do_sample=False)
        return out[0]["generated_text"][-1]["content"]


class AnthropicLLM:
    def __init__(self, model: str):
        import anthropic

        self.name = f"anthropic:{model}"
        self.model = model
        self.client = anthropic.Anthropic()

    def generate(self, system, prompt, max_tokens=4096):
        # Server-side fallback: if the model declines, the API retries on a
        # fallback model inside the same call.
        resp = self.client.beta.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": prompt}],
        )
        if resp.stop_reason == "refusal":
            raise RuntimeError("The model declined this request.")
        return "".join(b.text for b in resp.content if b.type == "text")


class OpenAILLM:
    def __init__(self, model: str):
        from openai import OpenAI

        self.name = f"openai:{model}"
        self.model = model
        self.client = OpenAI()

    def generate(self, system, prompt, max_tokens=4096):
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content or ""


class GeminiLLM:
    def __init__(self, model: str):
        from google import genai

        self.name = f"gemini:{model}"
        self.model = model
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

    def generate(self, system, prompt, max_tokens=4096):
        from google.genai import types

        resp = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system),
        )
        return resp.text or ""


def make_llm(provider: str, model: str) -> LLM | None:
    provider = provider.lower()
    if provider == "extractive":
        return None
    if provider == "hf-local":
        return HFLocalLLM(model)
    if provider == "anthropic":
        return AnthropicLLM(model)
    if provider == "openai":
        return OpenAILLM(model)
    if provider == "gemini":
        return GeminiLLM(model)
    raise ValueError(f"Unknown LLM provider: {provider}")
