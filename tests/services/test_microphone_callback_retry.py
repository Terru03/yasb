# pyright: reportPrivateUsage=false

from collections.abc import Iterator
from unittest.mock import Mock

import pytest
from PyQt6 import sip
from PyQt6.QtGui import QGuiApplication

from core.services.microphone import service as service_module


@pytest.fixture
def microphone_service(
    qapp: QGuiApplication, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[service_module.AudioInputService, Mock, Mock]]:
    enumerator = Mock()
    volume = Mock()
    mic = Mock(EndpointVolume=volume)
    monkeypatch.setattr(service_module.AudioUtilities, "GetDeviceEnumerator", lambda: enumerator)
    monkeypatch.setattr(service_module, "_SharedDeviceCallback", Mock(side_effect=lambda service: object()))
    monkeypatch.setattr(service_module, "_SharedVolumeCallback", Mock(side_effect=lambda service: object()))
    monkeypatch.setattr(service_module.AudioInputService, "_instance", None)
    microphone = service_module.AudioInputService()
    monkeypatch.setattr(microphone, "_initialize_audio", Mock())
    monkeypatch.setattr(microphone, "_get_microphone_device", lambda: mic)

    try:
        yield microphone, enumerator, volume
    finally:
        sip.delete(microphone)


def test_device_callback_failure_does_not_skip_volume_callback(microphone_service):
    microphone, enumerator, volume = microphone_service
    enumerator.RegisterEndpointNotificationCallback.side_effect = [OSError("Device not ready"), None]
    microphone.register_widget(Mock())
    volume.RegisterControlChangeNotify.assert_called_once()

    microphone.register_widget(Mock())
    assert enumerator.RegisterEndpointNotificationCallback.call_count == 2
    volume.RegisterControlChangeNotify.assert_called_once()


def test_failed_volume_registration_retries_when_another_widget_joins(microphone_service):
    microphone, enumerator, volume = microphone_service
    volume.RegisterControlChangeNotify.side_effect = [OSError("Microphone not ready"), None]
    microphone.register_widget(Mock())
    microphone.register_widget(Mock())
    assert volume.RegisterControlChangeNotify.call_count == 2
    enumerator.RegisterEndpointNotificationCallback.assert_called_once()


def test_device_callback_cleanup_failure_does_not_skip_volume_cleanup(microphone_service):
    microphone, enumerator, volume = microphone_service
    widget = Mock()
    microphone.register_widget(widget)
    enumerator.UnregisterEndpointNotificationCallback.side_effect = OSError("Device went away")
    microphone.unregister_widget(widget)

    volume.UnregisterControlChangeNotify.assert_called_once()
