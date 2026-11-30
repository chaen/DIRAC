"""Test how the ExecutorReactor limits the number of threads processing the tasks"""

# pylint: disable=protected-access, missing-docstring

from unittest.mock import MagicMock

import pytest

from DIRAC import S_OK
from DIRAC.Core.Base import ExecutorReactor as ExecutorReactorModule
from DIRAC.Core.Base.ExecutorReactor import ExecutorReactor


def _executorClass(options):
    exeClass = MagicMock()
    exeClass.ex_getOption.side_effect = lambda name, default=None: options.get(name, default)
    return exeClass


@pytest.mark.parametrize(
    "modulesOptions, expected",
    [
        # Not set: the default of the message broker is kept
        ([{}, {}], None),
        # The largest value of the modules is used
        ([{"MaxThreads": 10}, {"MaxThreads": 20}], 20),
        ([{"MaxThreads": 10}, {}], 10),
        # Never fewer threads than tasks, plus some for the other messages
        ([{"MaxThreads": 3, "MaxTasks": 5}], 7),
        ([{"MaxThreads": 20, "MaxTasks": 5}], 20),
    ],
)
def test_configureMessageThreads(monkeypatch, modulesOptions, expected):
    setMaxThreads = MagicMock(return_value=S_OK())
    monkeypatch.setattr(ExecutorReactorModule, "setGlobalMessageBrokerMaxThreads", setMaxThreads)
    monkeypatch.setattr(ExecutorReactorModule, "ModuleLoader", MagicMock())

    reactor = ExecutorReactor()
    mind = ExecutorReactor.MindCluster("WorkloadManagement/OptimizationMind", reactor._ExecutorReactor__aliveLock)
    for i, options in enumerate(modulesOptions):
        mind.addModule(f"Module{i}", _executorClass(options))
    reactor._ExecutorReactor__minds = {"WorkloadManagement/OptimizationMind": mind}

    reactor._ExecutorReactor__configureMessageThreads()

    if expected is None:
        setMaxThreads.assert_not_called()
    else:
        setMaxThreads.assert_called_once_with(expected)
