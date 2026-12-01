"""vCenter.get_network() without a name: only a network this session may assign.

The OVA staging import attaches its template to it; a restricted vCenter account
without Network.Assign there failed the whole staging.
"""

from types import SimpleNamespace

import pytest

from zpodcommon.lib import vmware


def net(moid, name):
    return SimpleNamespace(_moId=moid, name=name)


def make_vc(monkeypatch, networks, granted):
    asked = []

    def has_privilege(entity, sessionId, privId):
        assert type(entity) is list  # pyVmomi refuses a container view's array
        asked.append((sessionId, privId))
        return [
            SimpleNamespace(
                entity=e,
                privAvailability=[SimpleNamespace(isGranted=e._moId in granted)],
            )
            for e in entity
        ]

    vc = object.__new__(vmware.vCenter)
    vc.si = SimpleNamespace(
        content=SimpleNamespace(
            authorizationManager=SimpleNamespace(HasPrivilegeOnEntities=has_privilege),
            sessionManager=SimpleNamespace(currentSession=SimpleNamespace(key="s1")),
        )
    )
    monkeypatch.setattr(vc, "get_obj_list", lambda vimtype: networks, raising=False)
    return vc, asked


NETS = [
    net("network-1", "pg-a"),
    net("network-2", "VM Network"),
    net("network-3", "pg-b"),
]


@pytest.mark.parametrize(
    "granted, expected",
    [
        ({"network-1", "network-2", "network-3"}, "VM Network"),  # preferred
        ({"network-1", "network-3"}, "pg-a"),  # preferred not assignable
        ({"network-3"}, "pg-b"),
        (set(), None),
    ],
)
def test_only_an_assignable_network_is_returned(monkeypatch, granted, expected):
    vc, asked = make_vc(monkeypatch, NETS, granted)
    found = vc.get_network()
    assert (found.name if found else None) == expected
    assert asked == [("s1", ["Network.Assign"])]  # one call for every network


def test_no_network_at_all(monkeypatch):
    vc, asked = make_vc(monkeypatch, [], set())
    assert vc.get_network() is None
    assert asked == []
