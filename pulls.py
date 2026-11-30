from __future__ import annotations

import random
import time
from collections import defaultdict
from fractions import Fraction

CULLING_THRESHOLD: float = 1e-12

num_culled: int = 0
prob_culled: float = 0


class State:
    pity: int
    pulls: int

    def __init__(self, pity: int = 0, pulls: int = 0) -> None:
        self.pity: int = pity
        self.pulls: int = pulls

    def __repr__(self) -> str:
        return f'State(pity={self.pity}, pulls={self.pulls})'

    def __hash__(self) -> int:
        return self.pity + 100 * self.pulls

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, State)
            and self.pity == other.pity
            and self.pulls == other.pulls
        )

    def next_pull(self) -> dict[State, float]:
        numerator: int = max(1, self.pity - 48)
        odds: float = numerator / 50
        # odds = Fraction(numerator, 50)

        return {
            State(pity=0, pulls=self.pulls + 1): odds,
            State(pity=self.pity + 1, pulls=self.pulls): 1 - odds,
        }


class Possibilities:
    def __init__(self, odds: dict[State, float] | None = None) -> None:
        if odds is None:
            odds = {State(): 1.0}

        # assert sum(p for p in odds.values()) == 1
        self.odds = odds

    def next_pull(self) -> Possibilities:
        global num_culled, prob_culled

        results: dict[State, float] = {}

        for state, p1 in self.odds.items():
            for next_state, p2 in state.next_pull().items():
                prob: float = p1 * p2

                if prob <= CULLING_THRESHOLD:
                    num_culled += 1
                    prob_culled += prob
                    continue

                if next_state in results:
                    results[next_state] += prob
                else:
                    results[next_state] = prob

        return Possibilities(results)

    def reduced_odds(self) -> list[float]:
        max_pulls: int = max(state.pulls for state in self.odds)
        results: list[float] = [0] * (max_pulls + 1)
        for state, p in self.odds.items():
            results[state.pulls] += p
        return results


def test1():
    num_pulls: int = 5000

    start: float = time.perf_counter()

    results: Possibilities = Possibilities()
    i: int = 0
    try:
        for i in range(num_pulls):
            if i % 50 == 0:
                print(f'{i} pulls: {len(results.odds)} states')
            results: Possibilities = results.next_pull()
    except KeyboardInterrupt:
        num_pulls: int = i
        print(f'Recieved KeyboardInterrupt, exiting at {num_pulls} pulls')

    end = time.perf_counter()

    print(f'Finished in {end - start:.6f} seconds')
    print()

    print(f'Culled states: {num_culled}')
    print(f'Culled probability: {prob_culled:.6f}')

    total_prob = sum(results.odds.values())
    print(f'Remaining states: {len(results.odds)}')
    print(f'Remaining probability: {total_prob:.6f}')
    print()

    # print(results.reduced_odds())

    # for n, p in enumerate(results.reduced_odds()):
    #    if p >= 0.000001:
    #        print(f'{n}: {float(p):.6f}')
    #    print(f'{n}: {p:.6f}')

    probabilities: list[float] = results.reduced_odds()
    p_target: Fraction = Fraction(5, 60) * Fraction(3, 10)
    # p_target = Fraction(35,100)
    p_total: float = 0
    enum_six_stars: float = 0
    for n, p in enumerate(probabilities):
        p_case: Fraction = 1 - (1 - p_target) ** n
        # p_case = (1-p_target) ** n
        p_total += p * p_case
        enum_six_stars += n * p

    print(f'Target probability: {p_total:.6%}')
    print(f'Expected # of 6 stars: {enum_six_stars}')
    print(f'Rate: {enum_six_stars / num_pulls}')


def simulate_banner(rate_target: float, hard_pity: int) -> int:
    pity = 0

    for pull in range(1, hard_pity):
        rate_6star = max(1, pity - 48) / 50

        roll = random.random()
        if roll >= rate_6star:
            pity += 1
            continue

        pity = 0
        roll = random.random()
        if roll > rate_target:
            continue

        return pull

    return hard_pity

def simulate_banner_code(code):
    if code == 'c':
        return simulate_banner(rate_target=0.5, hard_pity=120)

    if code == 'l2':
        limited1 = simulate_banner(rate_target=0.70, hard_pity=300)
        limited2 = simulate_banner(rate_target=0.35, hard_pity=300-limited1)
        return limited1 + limited2

    if code == 'l1':
        limited1 = simulate_banner(rate_target=0.70, hard_pity=300)
        return limited1

    if code == 'ls':
        limited1 = simulate_banner(rate_target=0.35, hard_pity=300)
        return limited1

    raise ValueError(f'Invalid banner code: {code}')

def simulate_all(banners):
    return sum(
        simulate_banner_code(banner)
        for banner in banners.split(' ')
    )

def test_pull_chances():
    samples = 10000
    counts: dict[int, int] = defaultdict(int)
    highest = 0
    for _ in range(samples):
        pulls = simulate_all('c l2 c l2')
        counts[pulls] += 1
        highest = max(highest, pulls)

    cum_sum = 0
    for pulls in range(highest):
        if pulls in counts:
            cum_sum += counts[pulls]

        prob = cum_sum / samples

        in_range = prob > 0.5 and prob < 0.95
        visible = pulls % 10 == 0 or pulls in [402, 369]
        if visible and in_range:
            print(f'{pulls} pulls: {prob:.4f}')


def test_average_pulls():
    samples = 10000
    runs = [simulate_all('c l2 c l2') for _ in range(samples)]
    average = sum(runs) / samples
    print(f'Average pulls: {average:.4f}')

if __name__ == '__main__':
    test_pull_chances()
    test_average_pulls()
