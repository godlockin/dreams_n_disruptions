from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Callable, Optional

from .base import AIProvider


Validator = Callable[[str], bool]


def _default_validator(text: str) -> bool:
    if not text:
        return False
    stripped = text.strip()
    if len(stripped) < 20:
        return False
    return True


def _score_text(text: str) -> int:
    if not text:
        return -10_000
    t = text.strip()
    score = 0
    score += min(len(t), 2000)
    if any(t.endswith(p) for p in ("。", "！", "？", ".", "!", "?")):
        score += 80
    if "\n" in t:
        score += 20
    if "[生成失败" in t or "Error:" in t or "失败" in t[:20]:
        score -= 200
    return score


@dataclass(frozen=True)
class ProviderCandidate:
    label: str
    provider: AIProvider


class ProviderGroup(AIProvider):
    def __init__(
        self,
        candidates: list[ProviderCandidate],
        mode: str = "fallback",
        validators: Optional[list[Validator]] = None,
        judge_provider: Optional[AIProvider] = None,
        max_vote_candidates: int = 3,
    ):
        if not candidates:
            raise ValueError("candidates must not be empty")
        if mode not in {"fallback", "vote"}:
            raise ValueError(f"Unsupported mode: {mode}")
        self.candidates = candidates
        self.mode = mode
        self.validators = validators or [_default_validator]
        self.judge_provider = judge_provider
        self.max_vote_candidates = max_vote_candidates

    def _is_valid(self, text: str) -> bool:
        return all(v(text) for v in self.validators)

    def _choose_by_heuristic(self, outputs: list[tuple[ProviderCandidate, str]]) -> str:
        ranked = sorted(outputs, key=lambda x: _score_text(x[1]), reverse=True)
        return ranked[0][1]

    def _choose_by_judge(self, system_prompt: str, user_message: str, outputs: list[tuple[ProviderCandidate, str]]) -> str:
        if not self.judge_provider:
            return self._choose_by_heuristic(outputs)

        options = []
        for i, (cand, text) in enumerate(outputs, 1):
            options.append(f"【候选 {i}】({cand.label})\n{text}\n")
        options_text = "\n".join(options)

        judge_system = (
            "你是一位严格的内容评审，擅长比较不同模型输出并选出更好的一个。"
            "你只需要选择最好的候选，并说明理由。"
        )
        judge_user = f"""请对比以下候选输出，选择最好的一个。

评分维度：
1) 角色/任务贴合度
2) 逻辑连贯性
3) 信息完整性
4) 表达清晰度
5) 是否明显空泛/套话

原始输入（供参考）：
SYSTEM:
{system_prompt}

USER:
{user_message}

候选输出：
{options_text}

请输出：
- 最佳候选编号（仅输出数字）
"""
        try:
            judge_out = self.judge_provider.generate(
                system_prompt=judge_system, user_message=judge_user, max_tokens=64, temperature=0.0
            ).strip()
            idx = int("".join(ch for ch in judge_out if ch.isdigit()) or "0")
            if 1 <= idx <= len(outputs):
                return outputs[idx - 1][1]
        except Exception:
            pass
        return self._choose_by_heuristic(outputs)

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        last_error: Optional[Exception] = None

        if self.mode == "fallback":
            for cand in self.candidates:
                try:
                    out = cand.provider.generate(
                        system_prompt=system_prompt,
                        user_message=user_message,
                        max_tokens=max_tokens,
                        temperature=temperature,
                    )
                    if self._is_valid(out):
                        return out
                    last_error = RuntimeError("Output did not pass validators")
                except Exception as e:
                    last_error = e
            raise RuntimeError(f"All providers failed. Last error: {last_error}")

        outputs: list[tuple[ProviderCandidate, str]] = []
        for cand in self.candidates[: self.max_vote_candidates]:
            try:
                out = cand.provider.generate(
                    system_prompt=system_prompt,
                    user_message=user_message,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                if self._is_valid(out):
                    outputs.append((cand, out))
            except Exception:
                continue

        if outputs:
            return self._choose_by_judge(system_prompt, user_message, outputs)

        for cand in self.candidates:
            try:
                out = cand.provider.generate(
                    system_prompt=system_prompt,
                    user_message=user_message,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                return out
            except Exception as e:
                last_error = e
        raise RuntimeError(f"All providers failed. Last error: {last_error}")

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        last_error: Optional[Exception] = None

        if self.mode == "fallback":
            for cand in self.candidates:
                try:
                    out = await cand.provider.generate_async(
                        system_prompt=system_prompt,
                        user_message=user_message,
                        max_tokens=max_tokens,
                        temperature=temperature,
                    )
                    if self._is_valid(out):
                        return out
                    last_error = RuntimeError("Output did not pass validators")
                except Exception as e:
                    last_error = e
            raise RuntimeError(f"All providers failed. Last error: {last_error}")

        tasks = [
            cand.provider.generate_async(
                system_prompt=system_prompt,
                user_message=user_message,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            for cand in self.candidates[: self.max_vote_candidates]
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        outputs: list[tuple[ProviderCandidate, str]] = []
        for cand, res in zip(self.candidates[: self.max_vote_candidates], results, strict=False):
            if isinstance(res, Exception):
                continue
            if self._is_valid(res):
                outputs.append((cand, res))

        if outputs:
            return self._choose_by_judge(system_prompt, user_message, outputs)

        for cand in self.candidates:
            try:
                out = await cand.provider.generate_async(
                    system_prompt=system_prompt,
                    user_message=user_message,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                return out
            except Exception as e:
                last_error = e
        raise RuntimeError(f"All providers failed. Last error: {last_error}")
