"""Offline regression for observed-free navigation commissioning geometry."""
import importlib.util
import math
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "probe_navigation", Path(__file__).resolve().parents[1] / "scripts" / "probe_navigation.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
choose_goal = module.choose_goal


def test_open_space():
    assert choose_goal([0]*1600, 40, 40, .1, (0,0,0), (2,2)) == (2.8,2,0)


@pytest.mark.parametrize('bad', [-1, 100, 50])
def test_nonfree_start(bad):
    a=[0]*1600
    a[20*40+20]=bad
    assert choose_goal(a,40,40,.1,(0,0,0),(2,2)) is None


def test_boundary():
    assert choose_goal([0]*1600,40,40,.1,(0,0,0),(.1,2)) is None


def test_rotated():
    assert choose_goal([0]*1600,40,40,.1,(4,0,math.pi/2),(2,2)) == (2.8,2,0)


def test_unknown_blocks_east():
    a=[0]*1600
    a[20*40+26]=-1
    p=choose_goal(a,40,40,.1,(0,0,0),(2,2),distances=(.8,))
    assert p is not None and p[2]!=0


def test_shorter_observed_corridor():
    a=[-1]*1600
    for y in range(16,25):
        for x in range(16,29):
            a[y*40+x]=0
    p=choose_goal(a,40,40,.1,(0,0,0),(2,2))
    assert p is not None and .3 <= math.dist(p[:2],(2,2)) < .8
