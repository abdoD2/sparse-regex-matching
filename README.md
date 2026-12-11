# Sparse Regular Expression Matching (Python)

CS311: Introduction to Theoretical Computer Science, Individual Final Project (Phase 2).

## Paper

- **Title:** Sparse Regular Expression Matching
- **Authors:** Philip Bille, Inge Li Gørtz
- **Venue:** ACM-SIAM Symposium on Discrete Algorithms (SODA 2024), pp. 3354-3375
- **DOI:** [10.1137/1.9781611977912.120](https://doi.org/10.1137/1.9781611977912.120)
- **arXiv:** https://arxiv.org/abs/1907.04752

## What the paper is about

Regular expression matching asks whether a string `Q` of length `n` matches a regular
expression `R` with `m` characters. The textbook solution builds an NFA and simulates it
in `O(nm)` time. The paper introduces the **density** `Δ`, the total number of active NFA
states over the whole simulation, and shows how to solve the problem in
`O(Δ log log(nm/Δ) + n + m)` time. It works on the **position (Glushkov) automaton**,
an ε-free NFA with one state per character position of the regex.

## What this project implements

`sparse_regex.py` implements the CS311 parts of the paper:

1. **Parser:** regex (characters, concatenation, `|`, `*`, parentheses) to a parse tree.
2. **Position automaton:** computes `first`, `last` and `follow` sets (Section 2 of the
   paper) and builds the ε-free NFA with `m + 1` states.
3. **NFA simulation:** computes the state sets `S_0, ..., S_n` and decides match / no match.
4. **Density:** computes `Δ = |S_0| + ... + |S_n|` (Section 1.1 of the paper).
5. **Thompson NFA (extra):** the classic regex → NFA construction with ε-transitions
   (union / concatenation / star fragments, as in the course lectures), simulated with
   ε-closure. It is used as a baseline to compare against the position automaton.
6. **Benchmark:** `benchmark.py` measures running time and density for sparse and dense
   instances of different sizes.

## Connection to the course (CS311)

| Course topic | Where it appears |
|---|---|
| Regular expressions (union, concatenation, star, precedence) | `Parser` |
| Regex → NFA with ε-transitions | `build_thompson_nfa` |
| ε-closure and the "active-state set" tracing recipe | `epsilon_closure`, `simulate_thompson` |
| NFA without ε (position / Glushkov automaton, used by the paper) | `build_position_automaton` |
| Accept iff the final active set contains an accepting state | `simulate`, `simulate_thompson` |

Note on notation: the lectures write union as `∪` (JFLAP: `+`); this project writes it as
`|`, as in the paper.

## Simplifications compared to the paper

- The paper's main contribution is a **fast** algorithm for each state-set transition
  (transition trees, internal transitions, range minimum queries, predecessor queries,
  linear-space data structure). This project **does not implement** that data structure.
  Each step simply takes the union of the transitions out of the active states, which is
  the straightforward simulation the paper compares against.
- The implementation therefore returns the same answers and the same `Δ`, but does not
  reach the `O(Δ log log(nm/Δ) + n + m)` running time.
- The benchmark therefore compares the position automaton with the Thompson NFA (both
  plain simulations); it does **not** compare against the paper's fast algorithm.
- The conditional lower bound (Theorem 2) is theoretical and is not implemented.
- The syntax supports only the operators used in the paper: concatenation, `|`, `*`.
  The empty regex is not allowed (the paper uses non-empty regexes).

## How to run

No external libraries are needed (Python 3.8+, standard library only).

```bash
python sparse_regex.py                  # run the 5 built-in demo cases
python sparse_regex.py "ab*a" "abba"    # one regex and one string
python -m unittest -v                   # run the tests
python benchmark.py                     # performance testing (times depend on the machine)
```

## Sample input and output

```
$ python sparse_regex.py "ab*a" "abba"
Regex: ab*a   (m = 3 positions)
Positions: p1='a', p2='b', p3='a'
first  = {p1}
last   = {p3}
follow(p1) = {p2, p3}
follow(p2) = {p2, p3}
follow(p3) = {}
Transitions (state --char--> state):
  0 --a--> 1
  1 --a--> 3
  1 --b--> 2
  2 --a--> 3
  2 --b--> 2
Accepting states: {3}
String: "abba"  (n = 4)
  S_0 (start): {0}
  S_1 (after 'a'): {1}
  S_2 (after 'b'): {2}
  S_3 (after 'b'): {2}
  S_4 (after 'a'): {3}
Result: MATCH
Density Delta = 5   (n+1 = 5, n*m+1 = 13)
Thompson NFA (epsilon-closure): 8 states, MATCH, density Delta_T = 15
```

All demo outputs are in [`sample_outputs.txt`](sample_outputs.txt).

## Test cases

`test_sparse_regex.py` checks:

- invalid regexes raise `ValueError`;
- the Thompson NFA agrees with the position automaton on random regexes, and its density
  is never smaller (the paper notes `Δ` w.r.t. the position automaton is a lower bound);
- the `first` / `last` / `follow` sets match **Figure 2 of the paper**
  (`a(a*)(aba)*(b|c)`, positions `p1..p7`);
- the automaton has `m + 1` states;
- match / no match on hand-written examples (including the empty string);
- **cross-check against Python's `re.fullmatch`** on 150 random regexes and all strings
  over `{a, b}` up to length 6;
- density: `Δ = n + 1` for a deterministic regex, `Δ = nm + 1` for the dense case
  `a*a*a*a*` on `a^n`, and `Δ ≤ nm + 1` in general (matches the bounds in the paper).

## Performance testing

`python benchmark.py` runs two families of instances. *Sparse*: a deterministic regex,
so `Δ ≈ n + 1`. *Dense*: `a*a*...a*` on `a^n`, so `Δ = nm + 1` (worst case).
Times are the best of 3 runs for the simulation only (the automaton is already built).
Results on one machine (also in `benchmark_results.txt`):

```
family    m     n    n*m+1    Delta  Delta_T  Glushkov ms  Thompson ms    re ms
sparse   10   500     5001      501     1053         0.08         0.22    0.002
sparse   20  1000    20001     1001     2053         0.16         0.47    0.002
sparse   40  2000    80001     2001     4053         0.32         0.94    0.003
dense    10   500     5001     5001    19530         0.50         2.90    0.001
dense    20  1000    20001    20001    79060         2.88        12.88    0.001
dense    40  2000    80001    80001   318120        16.97        49.92    0.001
```

What it shows:

- The running time follows the density `Δ`: sparse instances are much faster than dense
  ones of the same size, which is the motivation of the paper.
- `Δ` for the position automaton is smaller than for the Thompson NFA (about half in
  the sparse case), so the position automaton is faster here.
- Python's built-in `re` is shown only as a reference; it is implemented in C, so the
  comparison is not fair.
- A plain simulation costs about `Δ` times a small factor. The paper's algorithm aims at
  `O(Δ log log(nm/Δ) + n + m)` in the worst case, but is not implemented here.

## Project files

| File | Purpose |
|---|---|
| `sparse_regex.py` | Parser, position automaton, Thompson NFA, simulations, density, demo |
| `test_sparse_regex.py` | Unit tests |
| `benchmark.py` | Performance testing |
| `benchmark_results.txt` | Output of one benchmark run |
| `sample_outputs.txt` | Output of the demo cases |

## References

- P. Bille, I. L. Gørtz, *Sparse Regular Expression Matching*, SODA 2024 (link above).
- V. M. Glushkov, *The abstract theory of automata*, Russian Math. Surveys 16(5), 1961.
- K. Thompson, *Regular expression search algorithm*, CACM 11, 1968.
