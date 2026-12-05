# Data

Days are indexed 0-4 (Sun-Thu) and slots 0..slots_per_day-1, so `[2, 1]` means Tue, second slot.

| File | Classes | Rooms | Weekly slots |
|---|---|---|---|
| `small_faculty.json` | 26 | 4 | 20 (5 days x 4) |
| `medium_faculty.json` | 63 | 8 | 30 (5 days x 6) |
| `itc2007/` | public benchmark instances (see folder) | | |

Fields:
- `rooms`: `id`, `capacity`, `type` (`lecture` or `lab`)
- `lecturers`: `id`, `name`, `unavailable` slots (hard), `preferred` slots (soft)
- `groups`: `id`, `size` (number of students)
- `courses`: `id`, `name`, `type`, `lecturer`, `groups` (list; a course can be shared by several groups, as in ITC-2007 curricula), `sessions` (classes per week)

Each session of a course is one class to place in a (slot, room).
