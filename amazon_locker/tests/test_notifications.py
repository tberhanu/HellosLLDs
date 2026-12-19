from datetime import datetime

import pytest

from locker_system import ConsoleNotifier, Notification, PackageEvent


def test_arrival_message_has_everything_needed_for_pickup(make_package, capsys):
    ConsoleNotifier().send(
        Notification(
            PackageEvent.ARRIVED,
            make_package("P1"),
            key_code="1234",
            expires_at=datetime(2026, 1, 4, 12, 0),
        )
    )

    output = capsys.readouterr().out
    assert "Alice" in output
    assert "P1" in output
    assert "1234" in output
    assert "2026-01-04 12:00" in output


@pytest.mark.parametrize(
    "event", [PackageEvent.PICKED_UP, PackageEvent.EXPIRED, PackageEvent.RETURNED]
)
def test_other_messages_name_customer_and_package(make_package, capsys, event):
    ConsoleNotifier().send(Notification(event, make_package("P1")))

    output = capsys.readouterr().out
    assert "Alice" in output
    assert "P1" in output
    assert "None" not in output


def test_each_event_has_its_own_message(make_package, capsys):
    outputs = set()
    for event in PackageEvent:
        ConsoleNotifier().send(Notification(event, make_package()))
        outputs.add(capsys.readouterr().out)

    assert len(outputs) == len(PackageEvent)
