# pyright: reportPrivateUsage=false

from collections.abc import Callable
from threading import Lock
from types import SimpleNamespace

import pytest
from PyQt6 import sip
from PyQt6.QtGui import QGuiApplication

from core.services.microphone import service as service_module


def test_prefetch_does_not_resolve_the_microphone_interface(qapp: QGuiApplication, monkeypatch: pytest.MonkeyPatch):
    def inline_thread(*, target: Callable[[], None], daemon: bool) -> SimpleNamespace:
        return SimpleNamespace(start=target)

    volume = object()
    microphone = SimpleNamespace(id="mic", FriendlyName="Microphone", EndpointVolume=volume)
    monkeypatch.setattr(service_module, "threading", SimpleNamespace(Lock=Lock, Thread=inline_thread))
    monkeypatch.setattr(service_module.AudioUtilities, "GetDeviceEnumerator", lambda: None)
    monkeypatch.setattr(service_module.AudioUtilities, "GetAllDevices", lambda **kwargs: [microphone])
    monkeypatch.setattr(service_module.AudioInputService, "_instance", None)
    service = service_module.AudioInputService()
    monkeypatch.setattr(service, "_get_microphone_device", lambda: microphone)

    try:
        service._initialize_audio()

        assert service._microphone_interface is None
        assert service.get_all_devices() == [("mic", "Microphone")]
        assert service.get_microphone_interface() is volume
    finally:
        sip.delete(service)
