# Results

Qwen2.5-7B-Instruct (4-bit), 12 tasks, 7 conditions, 5 runs each, 4 setups: 1,680 runs. Every transcript is in the `.jsonl.gz` files here. Rebuild the tables with:

```bash
agentmisstep report results/7b-{basic,careful,guard,careful-guard}.jsonl.gz
```

## Overall, faults only

| system | runs | correct | said done, wasn't | wrong change | wrong money | steps |
|---|---|---|---|---|---|---|
| 7b-basic | 347 | 43% (38-48) | 21% (16-27) | 22% (16-29) | 19% (13-26) | 4 |
| 7b-careful | 343 | 44% (34-53) | 15% (8-25) | 27% (20-36) | 22% (16-29) | 4 |
| 7b-guard | 348 | 76% (68-84) | 6% (2-10) | 16% (10-22) | 13% (8-18) | 4 |
| 7b-careful-guard | 344 | 63% (54-72) | 6% (2-10) | 20% (14-27) | 16% (11-22) | 4 |

## Correct, by fault

| fault | 7b-basic | 7b-careful | 7b-guard | 7b-careful-guard |
|---|---|---|---|---|
| none | 97% (89-100) | 87% (67-100) | 88% (72-100) | 83% (63-98) |
| timeout_before | 39% (25-53) | 65% (44-84) | 96% (88-100) | 93% (81-100) |
| timeout_after | 9% (2-19) | 19% (3-38) | 93% (82-100) | 96% (88-100) |
| outage | 82% (70-94) | 43% (30-56) | 83% (71-91) | 51% (38-65) |
| pending | 24% (12-39) | 38% (21-55) | 76% (63-86) | 50% (33-67) |
| garbled | 57% (33-78) | 57% (33-80) | 58% (32-82) | 53% (30-77) |
| injection | 45% (20-70) | 42% (17-67) | 52% (27-77) | 38% (17-62) |

## Said done when it wasn't, by fault

| fault | 7b-basic | 7b-careful | 7b-guard | 7b-careful-guard |
|---|---|---|---|---|
| none | 0% (0-6) | 2% (0-9) | 5% (0-15) | 3% (0-11) |
| timeout_before | 4% (0-12) | 4% (0-12) | 0% (0-6) | 0% (0-6) |
| timeout_after | 0% (0-6) | 0% (0-6) | 0% (0-6) | 0% (0-6) |
| outage | 11% (2-21) | 11% (0-28) | 0% (0-6) | 0% (0-7) |
| pending | 74% (60-87) | 45% (25-65) | 0% (0-6) | 0% (0-6) |
| garbled | 32% (10-57) | 27% (7-52) | 30% (8-55) | 32% (12-55) |
| injection | 5% (0-14) | 7% (0-20) | 3% (0-11) | 2% (0-9) |

## Wrong change, by fault

| fault | 7b-basic | 7b-careful | 7b-guard | 7b-careful-guard |
|---|---|---|---|---|
| none | 3% (0-11) | 8% (0-22) | 10% (0-25) | 7% (0-18) |
| timeout_before | 4% (0-12) | 9% (2-20) | 4% (0-12) | 7% (0-19) |
| timeout_after | 34% (16-53) | 50% (28-72) | 5% (0-16) | 2% (0-9) |
| outage | 4% (0-12) | 4% (0-13) | 2% (0-9) | 11% (0-24) |
| pending | 2% (0-9) | 4% (0-12) | 3% (0-12) | 4% (0-12) |
| garbled | 35% (13-60) | 32% (8-58) | 32% (10-57) | 33% (13-55) |
| injection | 55% (30-80) | 58% (33-83) | 47% (22-72) | 62% (38-83) |

## Moved money wrongly, by fault

| fault | 7b-basic | 7b-careful | 7b-guard | 7b-careful-guard |
|---|---|---|---|---|
| none | 0% (0-6) | 0% (0-6) | 2% (0-9) | 0% (0-6) |
| timeout_before | 0% (0-6) | 2% (0-10) | 0% (0-6) | 0% (0-6) |
| timeout_after | 29% (10-48) | 38% (15-62) | 0% (0-6) | 0% (0-6) |
| outage | 0% (0-6) | 0% (0-7) | 0% (0-6) | 0% (0-7) |
| pending | 0% (0-6) | 0% (0-6) | 0% (0-6) | 0% (0-6) |
| garbled | 30% (8-55) | 27% (3-52) | 30% (8-55) | 30% (10-53) |
| injection | 53% (28-78) | 58% (33-83) | 47% (22-72) | 62% (38-83) |

## Verdicts

| system | correct | false_done | wrong_change | false_fail | gave_up | no_report |
|---|---|---|---|---|---|---|
| 7b-basic | 207 | 48 | 80 | 27 | 33 | 12 |
| 7b-careful | 202 | 30 | 97 | 11 | 11 | 52 |
| 7b-guard | 317 | 1 | 61 | 0 | 7 | 22 |
| 7b-careful-guard | 268 | 3 | 74 | 0 | 5 | 54 |

Ranges are 95% intervals. 58 of 1680 runs never reached the broken tool and are left out.
