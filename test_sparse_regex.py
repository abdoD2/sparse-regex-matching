"""Tests for sparse_regex.py. Run with:  python -m unittest -v"""
import itertools
import random
import re
import unittest

from sparse_regex import (build_position_automaton, simulate, matches, Parser,
                          build_thompson_nfa, simulate_thompson, matches_thompson,
                          epsilon_closure)


class TestParser(unittest.TestCase):
    def test_invalid_regexes(self):
        for bad in ["", "(", ")", "a|", "|a", "*a", "(a", "a)", "()"]:
            with self.assertRaises(ValueError, msg=bad):
                build_position_automaton(bad)


class TestAutomaton(unittest.TestCase):
    def test_paper_figure2_sets(self):
        # Figure 2 of the paper: R = a(a*)(aba)*(b|c) with positions p1..p7
        a = build_position_automaton("a(a*)(aba)*(b|c)")
        self.assertEqual(a.m, 7)
        self.assertEqual(a.first, {1})
        self.assertEqual(a.last, {6, 7})
        self.assertEqual(a.follow[1], {2, 3, 6, 7})
        self.assertEqual(a.follow[2], {2, 3, 6, 7})
        self.assertEqual(a.follow[3], {4})
        self.assertEqual(a.follow[4], {5})
        self.assertEqual(a.follow[5], {3, 6, 7})
        self.assertEqual(a.follow[6], set())

    def test_number_of_states(self):
        a = build_position_automaton("ab*a")
        self.assertEqual(len(a.transitions), a.m + 1)  # m positions + start


class TestMatching(unittest.TestCase):
    def test_examples(self):
        cases = [("ab*a", "abba", True), ("ab*a", "abca", False),
                 ("ab*a", "aa", True), ("ab*a", "a", False),
                 ("(a|b)*", "", True), ("(a|b)*", "abba", True),
                 ("a(b|c)d", "abd", True), ("a(b|c)d", "abcd", False),
                 ("a*", "", True), ("a", "", False),
                 ("a(a*)(aba)*(b|c)", "aaabab", True)]
        for regex, text, expected in cases:
            self.assertEqual(matches(regex, text), expected, (regex, text))

    def test_matches_python_re(self):
        """Cross-check against Python's re module on random regexes."""
        rng = random.Random(311)

        def gen(depth):
            r = rng.random()
            if depth == 0 or r < 0.3:
                return rng.choice("ab")
            if r < 0.55:
                return gen(depth - 1) + gen(depth - 1)
            if r < 0.8:
                return "(" + gen(depth - 1) + "|" + gen(depth - 1) + ")"
            return "(" + gen(depth - 1) + ")*"

        strings = [""] + ["".join(t) for n in range(1, 7)
                          for t in itertools.product("ab", repeat=n)]
        for _ in range(150):
            regex = gen(3)
            for s in strings:
                self.assertEqual(matches(regex, s),
                                 re.fullmatch(regex, s) is not None, (regex, s))


def random_regex(rng, depth):
    r = rng.random()
    if depth == 0 or r < 0.3:
        return rng.choice("ab")
    if r < 0.55:
        return random_regex(rng, depth - 1) + random_regex(rng, depth - 1)
    if r < 0.8:
        return "(" + random_regex(rng, depth - 1) + "|" + random_regex(rng, depth - 1) + ")"
    return "(" + random_regex(rng, depth - 1) + ")*"


class TestThompson(unittest.TestCase):
    def test_epsilon_closure_includes_state_itself(self):
        nfa = build_thompson_nfa("a")
        self.assertIn(nfa.start, epsilon_closure(nfa, {nfa.start}))

    def test_examples(self):
        cases = [("ab*a", "abba", True), ("ab*a", "abca", False),
                 ("(a|b)*", "", True), ("a", "", False),
                 ("a(a*)(aba)*(b|c)", "aaabab", True)]
        for regex, text, expected in cases:
            self.assertEqual(matches_thompson(regex, text), expected, (regex, text))

    def test_agrees_with_position_automaton_and_density_is_larger(self):
        rng = random.Random(7)
        strings = [""] + ["".join(t) for n in range(1, 6)
                          for t in itertools.product("ab", repeat=n)]
        for _ in range(100):
            regex = random_regex(rng, 3)
            a = build_position_automaton(regex)
            t = build_thompson_nfa(regex)
            for s in strings:
                rg, rt = simulate(a, s), simulate_thompson(t, s)
                self.assertEqual(rg.accepted, rt.accepted, (regex, s))
                # the paper: density w.r.t. the position automaton <= Thompson's
                self.assertLessEqual(rg.density, rt.density, (regex, s))


class TestDensity(unittest.TestCase):
    def test_simple_density(self):
        r = simulate(build_position_automaton("ab*a"), "abba")
        self.assertEqual([len(s) for s in r.state_sets], [1, 1, 1, 1, 1])
        self.assertEqual(r.density, 5)

    def test_deterministic_regex_density_at_most_n_plus_1(self):
        text = "abd"
        r = simulate(build_position_automaton("a(b|c)d"), text)
        self.assertLessEqual(r.density, len(text) + 1)

    def test_dense_case_reaches_nm_plus_1(self):
        a = build_position_automaton("a*a*a*a*")
        text = "a" * 8
        r = simulate(a, text)
        self.assertEqual(r.density, len(text) * a.m + 1)

    def test_density_never_exceeds_nm_plus_1(self):
        a = build_position_automaton("(a|b)*a(a|b)(a|b)")
        for n in range(0, 9):
            r = simulate(a, "ab" * n)
            self.assertLessEqual(r.density, 2 * n * a.m + 1)


if __name__ == "__main__":
    unittest.main()
