"""Optional example submission. Has the same contract as candidate.py."""
from intervals import intervals
from policy import HOLD, level, average, limit


def decide(observation):
    kind, axes = intervals(observation)
    if kind == 'ambiguous':
        return HOLD
    heights = level(observation)
    shift = average(observation.z) - average(heights)
    corrections = []
    for (status, low, high), height, pos in zip(axes, heights, observation.position):
        if status == 'fits':
            request = min(high, max(0., low))
        else:
            request = 5 - height - shift / 2
        corrections.append(limit(request, pos))
    return tuple(corrections)
