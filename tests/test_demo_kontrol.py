"""scripts/demo_kontrol.py testleri: Ollama gerekmez, sahte istemci kullanılır."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo_kontrol", ROOT / "scripts" / "demo_kontrol.py")
dk = importlib.util.module_from_spec(_spec)
sys.modules["demo_kontrol"] = dk  # dataclass, modülü sys.modules'te arar
_spec.loader.exec_module(dk)

GB = 1024 ** 3


@pytest.fixture(autouse=True)
def streamlit_installed(monkeypatch):  # testin koştuğu ortamda Streamlit olmayabilir
    monkeypatch.setattr(dk, "check_streamlit", lambda: dk.Check("Streamlit", dk.OK, "yüklü"))


class FakeClient:
    host = "http://test:11434"

    def __init__(self, alive=True, models=("qwen2.5:3b", "gemma2:2b", "nomic-embed-text:latest"), tps=105.0,
                 chat_error=None):
        self.alive, self.models, self.tps, self.chat_error = alive, models, tps, chat_error
        self.chats, self.embeds = [], []

    def is_alive(self):
        return self.alive

    def list_models(self):
        return sorted(self.models)

    def chat(self, messages, model, options=None):
        self.chats.append((model, messages[-1]["content"], options))
        if self.chat_error:
            raise self.chat_error
        return SimpleNamespace(stats=SimpleNamespace(tokens_per_second=self.tps, load_duration_s=2.0))

    def embed(self, texts, model):
        self.embeds.append((model, list(texts)))
        return [[0.0] * 4 for _ in texts]


def ps_with(*models):
    return lambda: SimpleNamespace(models=[SimpleNamespace(model=m, size=s * GB, size_vram=v * GB)
                                           for m, s, v in models])


FULL_GPU = ps_with(("qwen2.5:3b", 2, 2), ("gemma2:2b", 1.8, 1.8), ("nomic-embed-text:latest", 0.3, 0.3))


def run(client=None, **kw):
    kw.setdefault("ps", FULL_GPU)
    kw.setdefault("power", lambda: True)
    kw.setdefault("online", lambda: False)
    kw.setdefault("pdf", Path(__file__))
    return {c.name: c for c in dk.run_checks(client or FakeClient(), **kw)}


def test_all_good_and_warmup_avoids_demo_questions():
    client = FakeClient()
    checks = run(client)
    assert all(c.status == dk.OK for c in checks.values()), {n: c.detail for n, c in checks.items()}
    assert [m for m, *_ in client.chats] == list(dk.CHAT_MODELS)
    assert all(q == dk.WARMUP_PROMPT for _, q, _ in client.chats)
    demo = (ROOT / "docs" / "sunum" / "demo-senaryosu.md")
    if demo.exists():  # ısıtma sorusu demoda sorulmamalı (istem önbelleği)
        assert dk.WARMUP_PROMPT not in demo.read_text(encoding="utf-8")
    assert client.embeds == [(dk.EMBED_MODEL, ["ısınma"])]
    assert "tamamı GPU'da" in checks["Ekran kartı"].detail


def test_ollama_down_stops_early():
    checks = run(FakeClient(alive=False))
    assert checks["Ollama"].status == dk.FAIL and "ollama serve" in checks["Ollama"].fix
    assert "Modeller" not in checks


def test_missing_models_reported_with_pull_commands():
    client = FakeClient(models=("qwen2.5:3b",))
    checks = run(client)
    assert checks["Modeller"].status == dk.FAIL
    assert "gemma2:2b" in checks["Modeller"].detail and "ollama pull nomic-embed-text" in checks["Modeller"].fix
    assert client.chats == []


def test_battery_slow_model_and_partial_gpu_are_warnings():
    checks = run(FakeClient(tps=55.0), power=lambda: False,
                 ps=ps_with(("qwen2.5:3b", 2, 1.4), ("gemma2:2b", 1.8, 1.8)))
    assert checks["Şarj"].status == dk.WARN
    assert checks["Isıtma: qwen2.5:3b"].status == dk.WARN
    gpu = checks["Ekran kartı"]
    assert gpu.status == dk.WARN and "qwen2.5:3b %70" in gpu.detail


def test_offline_rehearsal_warns_when_online():
    assert run(online=lambda: True, expect_offline=True)["İnternet"].status == dk.WARN
    assert run(online=lambda: False, expect_offline=True)["İnternet"].status == dk.OK


def test_no_warmup_and_missing_pdf(tmp_path):
    client = FakeClient()
    checks = run(client, warm=False, pdf=tmp_path / "yok.pdf")
    assert checks["Demo PDF'i"].status == dk.FAIL
    assert client.chats == [] and "Ekran kartı" not in checks


def test_warmup_error_is_a_blocker_not_a_crash():
    checks = run(FakeClient(chat_error=RuntimeError("zaman aşımı")))
    assert checks["Isıtma: qwen2.5:3b"].status == dk.FAIL
    assert checks["Isıtma: nomic-embed-text"].status == dk.OK


@pytest.mark.parametrize("value, status", [(True, dk.OK), (False, dk.WARN), (None, dk.WARN)])
def test_power_states(value, status):
    assert dk.check_power(lambda: value).status == status


def test_power_plugged_never_raises():
    assert dk.power_plugged() in (True, False, None)
