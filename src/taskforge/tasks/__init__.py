from . import algos, dev, lists, text
from .accepts import ACCEPTS

# The published 15-task benchmark.
ALL_TASKS = lists.TASKS + text.TASKS + algos.TASKS
for _t in ALL_TASKS:
    _t.accepts = ACCEPTS[_t.id]

# Development set for the experiment in DESIGN.md: the 15 above plus 5 more.
DEV_TASKS = ALL_TASKS + dev.TASKS
