"""Backtracking Search (State List / New State List / Dead Ends / Current State).

State  = the nurses chosen so far for the slots (day by day, shift by shift).
Start  = () (nothing assigned yet)
Goal   = every required slot is filled  (hard constraints are checked when a
         child state is created, so a goal state is always a valid roster).
"""

from collections import deque

from shared.fitness import calculate_penalties


def run_backtracking(
    days, shifts, nurses, coverage, shift_on_requests=None,
    shift_off_requests=None, shift_durations=None, forbidden_shifts=None,
    nurse_min_minutes=None, nurse_max_minutes=None, constraints=None,
    progress_callback=None,
):
    if constraints is None:
        raise ValueError("Backtracking requires the complete constraint set.")

    (_, _, _, _, on_requests, _, _, forbidden, _, _,
     max_shifts, _, days_off) = constraints

    wanted = {(n, d, s) for n, d, s, _ in on_requests}
    required = {(d, s): r for d, s, r, *_ in coverage}

    # Every cell that must be filled: (day, shift), one entry per required nurse.
    slots = [(d, s) for d in range(days) for s in shifts
             for _ in range(required.get((d, s), 0))]

    def build(state):
        """Rebuild the roster that a state represents."""
        schedule = [["OFF"] * days for _ in nurses]
        used = [{s: 0 for s in shifts} for _ in nurses]
        worked = [0] * len(nurses)
        for (day, shift), i in zip(slots, state):
            schedule[i][day] = shift
            used[i][shift] += 1
            worked[i] += 1
        return schedule, used, worked

    def get_children(state):
        """All states reachable by filling the next slot (hard rules checked)."""
        day, shift = slots[len(state)]
        schedule, used, worked = build(state)
        candidates = []
        for i, nurse in enumerate(nurses):
            if (schedule[i][day] == "OFF"                                   # one shift per day
                    and day not in days_off.get(nurse, set())                # fixed day off
                    and used[i][shift] < max_shifts[nurse].get(shift, 0)     # max shifts
                    and (day == 0 or shift not in forbidden.get(schedule[i][day - 1], []))):
                candidates.append(i)
        # Try nurses who asked for this shift first, then those who worked less.
        candidates.sort(key=lambda i: (0 if (nurses[i], day, shift) in wanted else 1, worked[i]))
        return [state + (i,) for i in candidates]

    start = ()
    SL = deque([start])      # State List      : the current path
    NSL = deque([start])     # New State List  : states waiting for evaluation
    DE = []                  # Dead Ends       : states whose descendants all failed
    CS = start               # Current State
    seen = {start}           # = everything on DE, SL or NSL (to exclude them from children)
    nodes = 0

    while NSL:
        if len(CS) == len(slots):                       # CS meets the goal description
            schedule, _, _ = build(CS)
            hard, soft = calculate_penalties(schedule, constraints)
            return (hard, soft), hard, soft, schedule

        nodes += 1
        if progress_callback is not None and nodes % 50000 == 0:
            progress_callback(slots[len(CS) - 1][0] if CS else 0, nodes)

        children = [c for c in get_children(CS) if c not in seen]   # excluding DE, SL, NSL

        if not children:                                # CS has no children -> dead end
            while SL and CS == SL[0]:
                DE.append(CS)                           # add CS to DE
                SL.popleft()                            # remove first element from SL
                NSL.popleft()                           # remove first element from NSL