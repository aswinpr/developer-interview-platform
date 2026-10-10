
import json
import os
import random
import time

from google import genai
from google.genai import types


class GeminiClient:
    MAX_RETRIES = 4
    INITIAL_DELAY = 2
    MAX_DELAY = 20

    def __init__(self):
        raw_keys = (
            os.getenv("GEMINI_API_KEYS", "")
            or os.getenv("GEMINI_API_KEY", "")
        )

        self.api_keys = list(dict.fromkeys(
            key.strip()
            for key in raw_keys.split(",")
            if key.strip()
        ))

        self.models = [
            model.strip()
            for model in os.getenv(
                "GEMINI_MODELS",
                os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            ).split(",")
            if model.strip()
        ]

        if not self.api_keys:
            raise ValueError(
                "Set GEMINI_API_KEY or GEMINI_API_KEYS in the root .env."
            )

        if not self.models:
            raise ValueError("No Gemini models configured.")

    def generate_json(
        self,
        prompt,
        temperature=0.3,
        max_output_tokens=8192,
        response_schema=None,
    ):
        errors = []

        for model in self.models:
            for key_index, api_key in enumerate(self.api_keys):
                client = genai.Client(api_key=api_key)

                for attempt in range(self.MAX_RETRIES):
                    try:
                        config_args = {
                            "temperature": temperature,
                            "max_output_tokens": max_output_tokens,
                            "response_mime_type": "application/json",
                        }

                        if response_schema is not None:
                            config_args["response_schema"] = response_schema

                        response = client.models.generate_content(
                            model=model,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                **config_args
                            ),
                        )

                        text = getattr(response, "text", None)

                        if not text:
                            raise ValueError(
                                "Gemini returned an empty response."
                            )

                        try:
                            data = json.loads(text)
                        except json.JSONDecodeError as exc:
                            raise ValueError(
                                f"Gemini returned invalid JSON: {exc}"
                            ) from exc

                        return {
                            "data": data,
                            "metadata": {
                                "provider": "Google",
                                "model": model,
                                "api_key_index": key_index + 1,
                            },
                        }

                    except Exception as exc:
                        message = str(exc)
                        errors.append(
                            f"{model}, key {key_index + 1}: {message}"
                        )

                        upper = message.upper()
                        retryable = any(marker in upper for marker in (
                            "429",
                            "RESOURCE_EXHAUSTED",
                            "503",
                            "UNAVAILABLE",
                            "500",
                            "INTERNAL",
                            "TIMEOUT",
                            "DEADLINE_EXCEEDED",
                            "INVALID JSON",
                            "EMPTY RESPONSE",
                        ))

                        if not retryable:
                            # Try the next key/model for authentication,
                            # configuration, or other provider errors.
                            break

                        if attempt < self.MAX_RETRIES - 1:
                            delay = min(
                                self.INITIAL_DELAY * (2 ** attempt),
                                self.MAX_DELAY,
                            )
                            time.sleep(delay + random.uniform(0, 0.5))

        raise RuntimeError(
            "Gemini generation failed for all configured model/key "
            "combinations. Last errors: " + " | ".join(errors[-5:])
        )
