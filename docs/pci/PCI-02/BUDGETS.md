# PCI-02 Budgets for speed, memory and size

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md). Ticket: [10](../../../.scratch/pci-01r/issues/10-budgets-large-reports.md).
`tools/verify_report_budgets.py` measures, [`budgets.py`](../../../tests/contract/budgets.py) holds the limits. It is a gate of both Linux jobs of the CI.

## Measured

Synthetic account with security groups, interfaces, instances, volumes, snapshots and databases, a sixth each; every tenth has a mistake. Median of three runs with the range in brackets.
Windows 11, 16 logical processors, Python 3.14.4, Chromium 159, nothing else running.

| Measurement | 300 resources | 1,500 | 6,000 | Limit for 6,000 |
|---|---:|---:|---:|---:|
| Evaluate the rules, s | 0.91 (0.89-0.94) | 3.44 (3.20-4.11) | 12.27 (12.11-14.05) | 90 |
| Write the report, s | 0.19 (0.18-0.19) | 0.29 (0.29-0.34) | 0.84 (0.73-0.90) | 10 |
| Results file, MB | 1.77 | 8.05 | 31.59 | 45 |
| Peak memory of the process, MB | 193 | 208 | 371 | 1,000 |
| Open the report, s | 0.99 (0.97-1.02) | 2.06 (2.05-2.08) | 6.79 (6.69-6.97) | 50 |
| Filter the findings of a service, s | 0.05 | 0.18 (0.15-0.19) | 0.88 (0.85-0.91) | 8 |
| List all items of one finding (50, 250, 1,000), s | 0.12 | 0.86 (0.84-1.04) | 8.17 (8.00-8.18) | 60 |

Time limits are five to nine times the median, because runners are slower and other gates run beside this one. Size and memory hardly vary, so their limits are
closer. In addition, four times the resources may take at most eight times as long to evaluate and to write. That finds work that grows with the square.

A deliberate slowdown fails: [`test_budgets.py`](../../../tests/contract/test_budgets.py).

In the CI (4 processors, other gates running at the same time) 6,000 resources took 13 s with Python 3.14 and 25 s with 3.11 to evaluate, 8 to 10 s to open and 16 to 17 s to list 1,000 items.

**After [ticket 40](../../../.scratch/pci-01r/issues/40-results-writer.md), 2026-12-31**, same computer: writing takes 0.25, 0.59 and 1.86 s (1.82-1.87), because every value is looked at before a file is made. The
files have the same bytes, so what the browser needs does not depend on the ticket. Peak memory for 6,000 resources is 350 MB.

**After [ticket 41](../../../.scratch/pci-01r/issues/41-viewer-shell.md), 2027-01-01:** the new frame waited for the disk once for each copied file. That is 0.02 s on this computer, but 1.3 to 1.7 s
on a hosted Windows computer with four processes, so writing 300 resources took 2.0 s and once 4.6 s. Only files of the scan itself wait now, and it takes 0.3 s there. A test counts the waits. The limits are the same.

**After [ticket 46](../../../.scratch/pci-01r/issues/46-large-reports.md), 2027-01-01:** the limits are the same. Pages of resources with more than 100 entries show 100 at a time. 15,000 and 30,000 resources were
measured once as a stress test, without limits; the numbers are in the ticket.

## What it found

- **[D-17](../../../.scratch/pci-01r/issues/70-d17-large-report-does-not-open.md):** a report of 6,000 resources never opened. The limit was near 3,400 resources. Repaired.
- **[D-16](../../../.scratch/pci-01r/issues/69-d16-network-ranges-read-again.md):** security groups were compared with 5,700 ranges that were read again each time. 1,500 resources took
  41 s; now 3.4 s. Repaired.

## Compared with PCI-01

The [earlier numbers](../PCI-01/PCI-01-CURRENT-ARCHITECTURE.md#performance) had seven services and no security groups, so they cannot be compared one to one. The parts that PCI-02A
added cost little. In a profile of 1,500 resources, telling "not met" from "unknown" takes 7% of the evaluation. Copies made while the engine walks through the
data take 70%; the new engine of PCI-04 should not need them.

Listing 1,000 items takes 8 s and is the slowest step for a reader. Pages for long lists are part of PCI-07.

## Collection of AWS

Since 2026-12-26 ([ticket 104](../../../.scratch/pci-01r/issues/104-collection-reference.md)), with generated answers that need 50 ms each. `python -B -m tests.collection.speed`, same computer, three runs.

| Measurement | Value | Limit |
|---|---:|---:|
| 27 services in one scan, s | 10.7 (10.6-10.8) | 25 |
| Requests | 810 | as recorded |
| Most requests at once | 10 | 10 |
| Requests at once on average | 3.8 | |

These are the values after tickets 105 and 22. The old and the new base need the same time. Before ticket 105 it was 9.4 s for 703 requests: 107 requests more, because second pages are read now.

On 2026-12-29, after tickets 23 to 31: 807 requests in 8.5 s (8.3-10.2), 4.7 at once on average. The revision before the batch of tickets 106 and 31, measured in the same hour: 807 requests in 8.6 s (8.4-11.0).

Since 2027-01-01 the test measures again if a run is over the limit, at most three times, and fails if all of them are. A busy Linux
runner of the CI had needed 25.77 s with a collector that was faster in the runs before. The limit stays 25 s.

With ten at once all the time it would take 4.1 s. The services wait for each other's steps, so there is room for PCI-05. Real accounts differ: AWS answers faster or slower and limits requests.

A measurement of 0 fails now. On 2026-12-26 the stopwatch of the evaluation was not connected, and the gate passed with 0.00 s.

## Limits of the measurement

Collection from AWS itself is not measured, since it depends on the APIs. SQLite reports and the report server are not part of the gate; ticket 46 has measurements. Windows jobs do not run the gate.

**With the finding pages of [ticket 43](../../../.scratch/pci-01r/issues/43-finding-pages.md#the-pages-are-the-default-2027-01-01), 2027-01-01**, same computer, three runs: for 6,000 resources the report opens in 0.54 s, the
filter takes 0.05 s and the finding with 1,000 items 0.22 s. The last value is for the first page of 100 items, and the check also reads that the list names all 1,000. The limits are unchanged.
