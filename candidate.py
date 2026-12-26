"""Contributor example. Change only decide(). The input has no outcome or case ID."""
from policy import HOLD


def decide(observation):
    # A valid baseline: retain all three setpoints.
    return HOLD
