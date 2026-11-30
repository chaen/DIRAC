"""Test the number of threads of the global message broker"""

# pylint: disable=protected-access, missing-docstring

import pytest

from DIRAC.Core.DISET.private import MessageBroker as MessageBrokerModule


@pytest.fixture
def noGlobalMessageBroker(monkeypatch):
    """Make sure the global message broker is not created yet, and restore it afterwards"""
    monkeypatch.setattr(MessageBrokerModule, "gMessageBroker", False)
    monkeypatch.setattr(MessageBrokerModule, "gMessageBrokerMaxThreads", MessageBrokerModule.DEFAULT_MAX_THREADS)
    monkeypatch.setattr(MessageBrokerModule, "getGlobalTransportPool", lambda: object())


def test_default_max_threads(noGlobalMessageBroker):
    broker = MessageBrokerModule.getGlobalMessageBroker()
    assert broker._MessageBroker__threadPool._max_workers == MessageBrokerModule.DEFAULT_MAX_THREADS


def test_set_max_threads(noGlobalMessageBroker):
    assert MessageBrokerModule.setGlobalMessageBrokerMaxThreads(12)["OK"]
    broker = MessageBrokerModule.getGlobalMessageBroker()
    assert broker._MessageBroker__threadPool._max_workers == 12
    # Once created, it cannot be changed anymore
    assert not MessageBrokerModule.setGlobalMessageBrokerMaxThreads(50)["OK"]
    assert MessageBrokerModule.getGlobalMessageBroker() is broker
    assert broker._MessageBroker__threadPool._max_workers == 12
