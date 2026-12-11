"""
Performance testing for sparse_regex.py.

Compares, for different regex sizes (m) and string lengths (n):
  * position (Glushkov) automaton simulation
  * Thompson NFA simulation (epsilon-closure)
  * Python's built-in re.fullmatch (reference only)
and prints the density Delta of each case.

Two families of instances:
  * sparse: R = (ab)(ab)...(ab) inside a star, a deterministic regex; Delta is about n + 1
  * dense : R = a*a*...a* (m stars) on a^n; Delta = n*m + 1 (worst case)

Usage:  python benchmark.py        (times depend on your machine)
"""
import re
import time

from sparse_regex import (build_position_automaton, simulate,
                          build_thompson_nfa, simulate_thompson)


def sparse_instance(m, n):
    regex = "(" + "ab" * (m // 2) + ")*"
    text = ("ab" * (m // 2)) * (n // m)
    return regex, text


def dense_instance(m, n):
    return "a*" * m, "a" * n


def best_time_ms(fn, repeats=3):
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def run():
    sizes = [(10, 500), (20, 1000), (40, 2000)]
    header = (f"{'family':<7}{'m':>4}{'n':>6}{'n*m+1':>9}{'Delta':>9}{'Delta_T':>9}"
              f"{'Glushkov ms':>13}{'Thompson ms':>13}{'re ms':>9}")
    lines = [header, "-" * len(header)]
    for family, make in (("sparse", sparse_instance), ("dense", dense_instance)):
        for m, n in sizes:
            regex, text = make(m, n)
            a = build_position_automaton(regex)
            t = build_thompson_nfa(regex)
            r = simulate(a, text)
            rt = simulate_thompson(t, text)
            assert r.accepted == rt.accepted == (re.fullmatch(regex, text) is not None)
            ms_g = best_time_ms(lambda: simulate(a, text))
            ms_t = best_time_ms(lambda: simulate_thompson(t, text))
            ms_re = best_time_ms(lambda: re.fullmatch(regex, text))
            lines.append(f"{family:<7}{a.m:>4}{len(text):>6}{len(text) * a.m + 1:>9}"
                         f"{r.density:>9}{rt.density:>9}"
                         f"{ms_g:>13.2f}{ms_t:>13.2f}{ms_re:>9.3f}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(run())
