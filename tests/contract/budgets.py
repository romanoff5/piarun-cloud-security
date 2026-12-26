"""How long and how large a report may become. The limits are far above the measured values, see docs/pci/PCI-02/BUDGETS.md."""
import math
import statistics
import sys

from tests.contract import adapter_current as scanner
from tests.contract.accounts import large
from tests.contract.aws_account import SyntheticAccount


SIZES = (300, 1500, 6000)
# Seconds for evaluate (the default engine, with all that a scan needs to use it), inherited (the other engine), write, open,
# search and list; megabytes for results and memory.
BUDGETS = {
    300: {'evaluate': 3, 'inherited': 5, 'write': 2, 'results': 3, 'memory': 500, 'open': 6, 'search': 2, 'list': 3},
    1500: {'evaluate': 12, 'inherited': 25, 'write': 4, 'results': 12, 'memory': 600, 'open': 15, 'search': 3, 'list': 8},
    6000: {'evaluate': 45, 'inherited': 90, 'write': 10, 'results': 45, 'memory': 1000, 'open': 50, 'search': 8, 'list': 60},
}
# Four times the resources may take eight times as long. Work that grows with the square takes sixteen times as long.
GROWTH, GROWS = 8, ('evaluate', 'inherited', 'write')


def peak_memory():
    """The largest memory of this process so far, in megabytes."""
    if sys.platform != 'win32':
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == 'darwin' else 1 << 10)
    import ctypes
    from ctypes import wintypes
    counters = (ctypes.c_size_t * 10)()  # PROCESS_MEMORY_COUNTERS: two DWORDs, then sizes with the peak working set first.
    process = ctypes.windll.kernel32.GetCurrentProcess
    process.restype = wintypes.HANDLE
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = (wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD)
    if not query(process(), ctypes.byref(counters), ctypes.sizeof(counters)):
        raise ctypes.WinError()
    return counters[1] / (1 << 20)


def measure(resources, folder, runs=3):
    """Scan an account of this size and evaluate its report again with each engine. Returns a list of values for every
    measurement. The report that stays is one of the default engine."""
    values = {'evaluate': [], 'inherited': [], 'write': []}
    run = scanner.scan_aws(SyntheticAccount(large.answers(resources)), large.SERVICES, folder)
    assert run.exit_code in (0, 200), run.exit_code
    for engine, names in [('inherited', ['inherited']), (None, ['evaluate', 'write'])] * runs:
        with scanner.stopwatch() as seconds, scanner.chosen(engine):
            run = scanner.replay(folder)
        assert run.exit_code in (0, 200), run.exit_code
        for name in names:
            values[name].append(seconds[name])
    return {**values, 'results': [run.results_file().stat().st_size / 1e6], 'memory': [peak_memory()]}


def over_budget(measured):
    """Problems of {size: {measurement: [values]}}, judged by the median."""
    median = {size: {name: statistics.median(values) for name, values in rows.items()} for size, rows in measured.items()}
    problems = [f'{size} resources: {name} is {value:.1f}, the limit is {BUDGETS[size][name]}'
                for size, rows in median.items() for name, value in rows.items() if value > BUDGETS[size][name]]
    problems += [f'{size} resources: the default engine is slower than the inherited one'
                 for size, rows in median.items() if rows.get('evaluate', 0) > rows.get('inherited', math.inf)]
    if {1500, 6000} <= set(median):
        problems += [f'{name} takes {median[6000][name] / median[1500][name]:.1f} times as long for four times the resources'
                     for name in GROWS if name in median[1500] and median[6000][name] > GROWTH * median[1500][name]]
    return problems
