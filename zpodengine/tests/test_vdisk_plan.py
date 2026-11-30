from zpodcommon.lib.vmware import vCenter


def test_vdisk_plan_adds_grows_and_never_shrinks():
    # Hard disk 1 is the OS disk; vdisks starts at Hard disk 2
    assert vCenter.vdisk_plan({1: 20}, [250]) == [("add", 2, 250)]
    assert vCenter.vdisk_plan({1: 20, 2: 40, 3: 100}, [60, 50, "30"]) == [
        ("grow", 2, 60),
        ("keep", 3, 100),
        ("add", 4, 30),
    ]
    assert vCenter.vdisk_plan({1: 20, 2: 60}, [60]) == [("keep", 2, 60)]
    assert vCenter.vdisk_plan({1: 20}, []) == []
