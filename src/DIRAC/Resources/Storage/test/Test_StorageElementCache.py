"""Test the status cache of the StorageElementCache"""

# pylint: disable=protected-access, missing-docstring

import threading
from unittest.mock import MagicMock

from DIRAC import S_ERROR
from DIRAC.Resources.Storage import StorageElement as StorageElementModule
from DIRAC.Resources.Storage.StorageElement import INVALID_SE_STATUS, StorageElementCache


def _mockItem(mocker):
    """Replace StorageElementItem by a mock returning a status depending on the SE name"""

    def makeItem(name, vo=None, **kwargs):
        item = MagicMock()
        item.status.return_value = {"Read": name != "Banned-SE", "DiskSE": True, "VO": vo}
        return item

    return mocker.patch.object(StorageElementModule, "StorageElementItem", side_effect=makeItem)


def test_getSEStatus_is_shared_between_threads(mocker):
    """The status is computed once per SE and VO, whatever the thread, and no SE is kept in the cache"""
    mockItem = _mockItem(mocker)
    cache = StorageElementCache()

    results = []

    def worker():
        for se in ("SE-1", "SE-2", "Banned-SE"):
            results.append((se, cache.getSEStatus(se, vo="myvo")))

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(results) == 30
    for se, status in results:
        assert status == {"Read": se != "Banned-SE", "DiskSE": True, "VO": "myvo"}
    # One StorageElementItem per SE (racing threads may create a few more), not one per thread
    assert 3 <= mockItem.call_count < 30
    # The StorageElementItem are not kept in the per thread cache
    assert not cache.seCache.getKeys()

    # Another VO is another entry
    assert cache.getSEStatus("SE-1", vo="othervo")["VO"] == "othervo"


def test_getSEStatus_returns_a_copy(mocker):
    _mockItem(mocker)
    cache = StorageElementCache()
    cache.getSEStatus("SE-1", vo="myvo")["Read"] = False
    assert cache.getSEStatus("SE-1", vo="myvo")["Read"] is True


def test_getSEStatus_expires(mocker):
    mockItem = _mockItem(mocker)
    cache = StorageElementCache()
    cache.STATUS_CACHE_LIFETIME = 1
    cache.getSEStatus("SE-1", vo="myvo")
    # Entries valid for less than a second are considered expired
    cache.statusCache.purgeExpired(expiredInSeconds=2)
    cache.getSEStatus("SE-1", vo="myvo")
    assert mockItem.call_count == 2


def test_getSEStatus_without_vo(mocker):
    mockItem = _mockItem(mocker)
    mocker.patch.object(StorageElementModule, "getVOfromProxyGroup", return_value=S_ERROR("No proxy"))
    cache = StorageElementCache()
    assert cache.getSEStatus("SE-1") == INVALID_SE_STATUS
    mockItem.assert_not_called()
