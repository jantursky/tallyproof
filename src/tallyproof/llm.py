"""Provider neutral access to a model. The checks never call it."""

from __future__ import annotations

import base64
import json
import subprocess
import urllib.request
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from .document import Document
from .model import Extraction


class Complete(Protocol):
    """Takes a prompt, and page images if there are any, and returns the answer."""

    def __call__(self, prompt: str, images: Sequence[Path] = (), /) -> str: ...


_TIMEOUT = 300


class Extractor(Protocol):
    def extract(self, document: Document, country: str) -> Extraction: ...


def chat_completions(base_url: str, model: str, api_key: str | None = None) -> Complete:
    """A model behind the widely used ``/chat/completions`` HTTP interface.

    Hosted services and local servers offer it. The key is sent only to
    ``base_url``.
    """
    if not base_url.startswith(("http://", "https://")):
        raise ValueError(f"not an HTTP address: {base_url!r}")

    def complete(prompt: str, images: Sequence[Path] = ()) -> str:
        content: str | list[dict[str, object]] = prompt
        if images:
            content = [{"type": "text", "text": prompt}]
            for path in images:
                data = base64.b64encode(path.read_bytes()).decode()
                url = f"data:image/png;base64,{data}"
                content.append({"type": "image_url", "image_url": {"url": url}})
        body = {"model": model, "messages": [{"role": "user", "content": content}]}
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        request = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(), headers
        )
        with urllib.request.urlopen(request, timeout=_TIMEOUT) as response:
            return str(json.load(response)["choices"][0]["message"]["content"])

    return complete


def command(arguments: Sequence[str]) -> Complete:
    """A program that reads the prompt on standard input and prints the answer.

    Page images are not sent: the prompt names their files and the program opens them.
    """

    def complete(prompt: str, images: Sequence[Path] = ()) -> str:
        done = subprocess.run(
            list(arguments),
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=_TIMEOUT,
            check=True,
        )
        return done.stdout

    return complete
