"""Configured local server entry point; no anonymous or fake bearer fallback."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from fastapi import FastAPI
from openai import AsyncOpenAI

from .account_store import SQLiteAccountStore
from .account_deletion import SQLiteAccountDeletion
from .api import create_app
from .apple_account_service import AppleAccountService
from .apple_identity import AppleIdentityVerifier
from .apple_login_challenges import SQLiteAppleLoginChallenges
from .event_store import SQLiteEventStore
from .experiment_assignments import SQLiteExperimentAssignments
from .intent_response_metrics import SQLiteIntentResponseMetrics
from .gateway import IntentGateway, IntentProvider
from .memory_store import SQLiteMemoryStore
from .openai_provider import OpenAIIntentProvider
from .quota import MeteredIntentGateway, ModelPricing, SQLiteCallQuota


def _required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def _number(env: Mapping[str, str], name: str, *, minimum: int = 1) -> int:
    raw = _required(env, name)
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"{name} must be an integer") from error
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def create_runtime_app(*, env: Mapping[str, str] | None = None,
                       identity_verifier: AppleIdentityVerifier | None = None,
                       provider: IntentProvider | None = None) -> FastAPI:
    """Construct persistent stores and real bearer verification from explicit config.

    The injectable verifier/provider are for integration tests. The factory
    called by uvicorn uses Apple's public keys and the configured OpenAI model.
    """
    config = os.environ if env is None else env
    audience = _required(config, "WILDBOUND_APPLE_AUDIENCE")
    data_root = Path(_required(config, "WILDBOUND_DATA_DIR")).expanduser()
    if not data_root.is_absolute():
        raise ValueError("WILDBOUND_DATA_DIR must be absolute")
    key = config.get("OPENAI_API_KEY", "").strip()
    model = config.get("WILDBOUND_OPENAI_MODEL", "").strip()
    if bool(key) != bool(model):
        raise ValueError("OPENAI_API_KEY and WILDBOUND_OPENAI_MODEL must be set together")
    if provider is not None and not key:
        raise ValueError("a model provider requires model configuration")

    quota = None
    model_gateway = None
    response_metrics = None
    if key:
        daily_calls = _number(config, "WILDBOUND_DAILY_MODEL_CALLS")
        daily_exposure = _number(config, "WILDBOUND_DAILY_EXPOSURE_MICROS")
        per_call_exposure = _number(config, "WILDBOUND_PER_CALL_EXPOSURE_MICROS")
        input_price = _number(config, "WILDBOUND_INPUT_PRICE_MICROS_PER_MILLION")
        output_price = _number(config, "WILDBOUND_OUTPUT_PRICE_MICROS_PER_MILLION")
        cooldown = _number(config, "WILDBOUND_MODEL_COOLDOWN_SECONDS", minimum=0)
        if per_call_exposure > daily_exposure:
            raise ValueError("per-call exposure cannot exceed the daily exposure")

    data_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    legacy = [data_root / name for name in (
        "accounts.sqlite", "events.sqlite", "memories.sqlite", "model-calls.sqlite"
    ) if (data_root / name).exists()]
    if legacy:
        raise ValueError("split SQLite files require migration before using this runtime")
    state_file = data_root / "wildbound.sqlite"
    challenge_file = data_root / "apple-challenges.sqlite"
    # SQLite otherwise inherits the process umask, which commonly exposes
    # pet memories to other local users. The directory protects journal files.
    data_root.chmod(0o700)
    for database_file in (state_file, challenge_file):
        database_file.touch(mode=0o600, exist_ok=True)
        database_file.chmod(0o600)
    accounts = SQLiteAccountStore(state_file)
    challenges = SQLiteAppleLoginChallenges(challenge_file)
    identity = identity_verifier or AppleIdentityVerifier(audience=audience)
    apple = AppleAccountService(identity=identity, challenges=challenges,
                                accounts=accounts)
    events = SQLiteEventStore(state_file)
    assignments = SQLiteExperimentAssignments(state_file)
    if key:
        quota = SQLiteCallQuota(
            state_file, daily_limit=daily_calls,
            pricing=ModelPricing(input_micros_per_million=input_price,
                                 output_micros_per_million=output_price),
            minimum_interval_seconds=cooldown,
            daily_exposure_limit_micros=daily_exposure,
            max_exposure_per_call_micros=per_call_exposure)
        active_provider = provider or OpenAIIntentProvider(
            model=model, client=AsyncOpenAI(api_key=key, max_retries=0))
        model_gateway = MeteredIntentGateway(IntentGateway(active_provider), quota)
        response_metrics = SQLiteIntentResponseMetrics(state_file)
    memories = SQLiteMemoryStore(state_file, quota=quota)
    deletion = SQLiteAccountDeletion(state_file)
    app = create_app(verifier=accounts, events=events, memories=memories,
                     model_gateway=model_gateway, apple_accounts=apple,
                     account_deletion=deletion,
                     intent_response_metrics=response_metrics)
    # Internal only until research consent, recap exposure, and preregistration
    # are recorded. No public assignment route is mounted by this factory.
    app.state.experiment_assignments = assignments
    app.state.intent_response_metrics = response_metrics

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app
