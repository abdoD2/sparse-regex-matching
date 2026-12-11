"""
Sparse Regular Expression Matching - simplified Python implementation.

Based on: P. Bille and I. L. Gørtz, "Sparse Regular Expression Matching",
SODA 2024, pp. 3354-3375. DOI: 10.1137/1.9781611977912.120
arXiv: https://arxiv.org/abs/1907.04752

What this file does (CS311 topics: Regex -> NFA, NFA simulation):
  1. Parse a regular expression (characters, concatenation, '|', '*', parentheses).
  2. Build the position (Glushkov) automaton: an epsilon-free NFA with one
     state per character position of the regex, plus a start state 0.
  3. Simulate the NFA on a string, keeping the set of active states S_i.
  4. Compute the density  Delta = |S_0| + |S_1| + ... + |S_n|  (Section 1.1 of the paper).
  5. Also build the classic Thompson NFA (with epsilon-transitions, as in the lecture)
     and simulate it with epsilon-closure, to compare with the position automaton.

Usage:
    python sparse_regex.py                    # run the built-in demo cases
    python sparse_regex.py "ab*a" "abba"      # run one regex on one string
"""

import sys
from dataclasses import dataclass

SPECIAL = set("|*()")  # characters with a special meaning in the regex syntax


# --------------------------------------------------------------------------
# 1. Parsing: regex string -> parse tree (leaves are numbered positions)
# --------------------------------------------------------------------------
@dataclass
class Char:
    pos: int      # position of the character in the regex (1..m, left to right)
    label: str    # the character itself


@dataclass
class Cat:        # concatenation
    left: object
    right: object


@dataclass
class Alt:        # union  (a|b)
    left: object
    right: object


@dataclass
class Star:       # Kleene star  (a)*
    child: object


class Parser:
    """Recursive-descent parser.

    Grammar:  expr   -> term ('|' term)*
              term   -> factor+
              factor -> atom '*'*
              atom   -> CHAR | '(' expr ')'
    """

    def __init__(self, regex):
        self.s = regex
        self.i = 0
        self.labels = {}  # position -> character

    def parse(self):
        if not self.s:
            raise ValueError("empty regular expression is not allowed")
        node = self._expr()
        if self.i != len(self.s):
            raise ValueError(f"unexpected '{self.s[self.i]}' at index {self.i}")
        return node, self.labels

    def _peek(self):
        return self.s[self.i] if self.i < len(self.s) else None

    def _expr(self):
        node = self._term()
        while self._peek() == "|":
            self.i += 1
            node = Alt(node, self._term())
        return node

    def _term(self):
        if self._peek() is None or self._peek() in "|)*":
            raise ValueError(f"expected a character or '(' at index {self.i}")
        node = self._factor()
        while self._peek() is not None and self._peek() not in "|)":
            node = Cat(node, self._factor())
        return node

    def _factor(self):
        node = self._atom()
        while self._peek() == "*":
            self.i += 1
            node = Star(node)
        return node

    def _atom(self):
        c = self._peek()
        if c == "(":
            self.i += 1
            node = self._expr()
            if self._peek() != ")":
                raise ValueError("missing ')'")
            self.i += 1
            return node
        if c is None or c in SPECIAL:
            raise ValueError(f"unexpected '{c}' at index {self.i}")
        self.i += 1
        pos = len(self.labels) + 1
        self.labels[pos] = c
        return Char(pos, c)


# --------------------------------------------------------------------------
# 2. Position (Glushkov) automaton
# --------------------------------------------------------------------------
@dataclass
class PositionAutomaton:
    regex: str
    m: int                  # number of positions (states are 0..m, 0 = start)
    labels: dict            # position -> character
    first: set              # positions that can start a string
    last: set               # positions that can end a string
    follow: dict            # position -> set of positions that can come next
    nullable: bool          # does the regex match the empty string?
    transitions: dict       # state -> {character -> set of next states}
    accepting: set


def _analyze(node, follow):
    """Return (nullable, first, last) of `node` and fill in `follow`.

    This is the standard first/last/follow computation used to build the
    Glushkov automaton (Section 2 of the paper).
    """
    if isinstance(node, Char):
        return False, {node.pos}, {node.pos}
    if isinstance(node, Alt):
        n1, f1, l1 = _analyze(node.left, follow)
        n2, f2, l2 = _analyze(node.right, follow)
        return n1 or n2, f1 | f2, l1 | l2
    if isinstance(node, Cat):
        n1, f1, l1 = _analyze(node.left, follow)
        n2, f2, l2 = _analyze(node.right, follow)
        for p in l1:                       # anything ending the left part
            follow[p] |= f2                # can be followed by the right start
        first = f1 | (f2 if n1 else set())
        last = l2 | (l1 if n2 else set())
        return n1 and n2, first, last
    if isinstance(node, Star):
        _, f, l = _analyze(node.child, follow)
        for p in l:                        # the loop of the star
            follow[p] |= f
        return True, f, l
    raise TypeError(node)


def build_position_automaton(regex):
    """Build the position automaton (epsilon-free NFA) of `regex`."""
    root, labels = Parser(regex).parse()
    follow = {p: set() for p in labels}
    nullable, first, last = _analyze(root, follow)

    transitions = {0: {}}
    for q in first:
        transitions[0].setdefault(labels[q], set()).add(q)
    for p in labels:
        transitions[p] = {}
        for q in follow[p]:
            transitions[p].setdefault(labels[q], set()).add(q)

    accepting = set(last) | ({0} if nullable else set())
    return PositionAutomaton(regex, len(labels), labels, first, last, follow,
                             nullable, transitions, accepting)


# --------------------------------------------------------------------------
# 3. NFA simulation and density
# --------------------------------------------------------------------------
@dataclass
class SimulationResult:
    accepted: bool
    state_sets: list   # S_0, S_1, ..., S_n (stops early if the set becomes empty)
    density: int       # Delta = sum of |S_i|


def simulate(automaton, text):
    """Simulate the NFA on `text`; S_0 = {0}, S_i = delta(S_{i-1}, text[i])."""
    current = {0}
    sets = [current]
    for ch in text:
        nxt = set()
        for p in current:
            nxt |= automaton.transitions[p].get(ch, set())
        current = nxt
        sets.append(current)
        if not current:        # no active state left: the string cannot match
            break
    accepted = bool(current & automaton.accepting)
    density = sum(len(s) for s in sets)
    return SimulationResult(accepted, sets, density)


def matches(regex, text):
    """True iff the whole string `text` matches `regex`."""
    return simulate(build_position_automaton(regex), text).accepted


# --------------------------------------------------------------------------
# 3b. Thompson NFA (epsilon-transitions + epsilon-closure), as in the lecture
# --------------------------------------------------------------------------
@dataclass
class ThompsonNFA:
    regex: str
    start: int
    accept: int
    trans: list            # trans[state] = list of (label, target); label None = epsilon


def build_thompson_nfa(regex):
    """Build the classic Thompson NFA: one start and one accept state per fragment,
    joined with epsilon-transitions (union, concatenation, star fragments)."""
    root, _ = Parser(regex).parse()
    trans = []

    def new_state():
        trans.append([])
        return len(trans) - 1

    def build(node):
        if isinstance(node, Char):
            s, f = new_state(), new_state()
            trans[s].append((node.label, f))
            return s, f
        if isinstance(node, Cat):
            s1, f1 = build(node.left)
            s2, f2 = build(node.right)
            trans[f1].append((None, s2))
            return s1, f2
        if isinstance(node, Alt):
            s1, f1 = build(node.left)
            s2, f2 = build(node.right)
            s, f = new_state(), new_state()
            trans[s] += [(None, s1), (None, s2)]
            trans[f1].append((None, f))
            trans[f2].append((None, f))
            return s, f
        if isinstance(node, Star):
            s1, f1 = build(node.child)
            s, f = new_state(), new_state()
            trans[s] += [(None, s1), (None, f)]       # enter R or skip it
            trans[f1] += [(None, s1), (None, f)]      # repeat R or leave
            return s, f
        raise TypeError(node)

    start, accept = build(root)
    return ThompsonNFA(regex, start, accept, trans)


def epsilon_closure(nfa, states):
    """All states reachable from `states` using zero or more epsilon-transitions."""
    closure = set(states)
    stack = list(states)
    while stack:
        p = stack.pop()
        for label, q in nfa.trans[p]:
            if label is None and q not in closure:
                closure.add(q)
                stack.append(q)
    return closure


def simulate_thompson(nfa, text):
    """Tracing recipe from the lecture: closure({start}); then for each symbol
    move, then take the epsilon-closure; accept iff the final set contains accept."""
    current = epsilon_closure(nfa, {nfa.start})
    sets = [current]
    for ch in text:
        moved = {q for p in current for label, q in nfa.trans[p] if label == ch}
        current = epsilon_closure(nfa, moved)
        sets.append(current)
        if not current:
            break
    accepted = nfa.accept in current
    return SimulationResult(accepted, sets, sum(len(x) for x in sets))


def matches_thompson(regex, text):
    """Same as matches(), but using the Thompson NFA."""
    return simulate_thompson(build_thompson_nfa(regex), text).accepted


# --------------------------------------------------------------------------
# 4. Pretty printing and demo
# --------------------------------------------------------------------------
def describe_automaton(a):
    lines = [f"Regex: {a.regex}   (m = {a.m} positions)"]
    lines.append("Positions: " + ", ".join(f"p{p}='{c}'" for p, c in a.labels.items()))
    lines.append("first  = " + _fmt(a.first))
    lines.append("last   = " + _fmt(a.last))
    for p in sorted(a.follow):
        lines.append(f"follow(p{p}) = {_fmt(a.follow[p])}")
    lines.append("Transitions (state --char--> state):")
    for p in sorted(a.transitions):
        for ch in sorted(a.transitions[p]):
            for q in sorted(a.transitions[p][ch]):
                lines.append(f"  {p} --{ch}--> {q}")
    lines.append("Accepting states: " + _fmt(a.accepting, state=True))
    return "\n".join(lines)


def _fmt(s, state=False):
    items = sorted(s)
    return "{" + ", ".join(str(x) if state else f"p{x}" for x in items) + "}"


def run_case(regex, text, show_automaton=True):
    a = build_position_automaton(regex)
    r = simulate(a, text)
    n = len(text)
    out = []
    if show_automaton:
        out.append(describe_automaton(a))
    out.append(f'String: "{text}"  (n = {n})')
    for i, s in enumerate(r.state_sets):
        shown = "start" if i == 0 else f"after '{text[i - 1]}'"
        out.append(f"  S_{i} ({shown}): {{{', '.join(map(str, sorted(s)))}}}")
    out.append(f"Result: {'MATCH' if r.accepted else 'NO MATCH'}")
    out.append(f"Density Delta = {r.density}   (n+1 = {n + 1}, n*m+1 = {n * a.m + 1})")
    t = build_thompson_nfa(regex)
    rt = simulate_thompson(t, text)
    out.append(f"Thompson NFA (epsilon-closure): {len(t.trans)} states, "
               f"{'MATCH' if rt.accepted else 'NO MATCH'}, density Delta_T = {rt.density}")
    return "\n".join(out)


DEMO_CASES = [
    ("ab*a", "abba"),                  # simple example, one active state each step
    ("ab*a", "abca"),                  # no match
    ("a(a*)(aba)*(b|c)", "aaabab"),    # the regex from Figure 2 of the paper
    ("a(b|c)d", "abd"),                # deterministic regex: Delta <= n+1
    ("a*a*a*a*", "aaaaaaaa"),          # dense case: Delta = n*m + 1
]


def main(argv):
    if len(argv) == 3:
        print(run_case(argv[1], argv[2]))
        return
    for k, (regex, text) in enumerate(DEMO_CASES, 1):
        print(f"===== Demo {k} =====")
        print(run_case(regex, text))
        print()


if __name__ == "__main__":
    main(sys.argv)
