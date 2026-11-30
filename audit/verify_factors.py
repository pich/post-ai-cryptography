#!/usr/bin/env python3
"""Check a claimed factorization of an RSA challenge number.

A real break of RSA is the easiest claim in computing to verify: two primes that multiply
back to a published number. This script does that multiplication and nothing else.

Usage: python3 verify_factors.py RSA-2048 <p> <q>
       python3 verify_factors.py --self-test          (checks the known factors of RSA-250)
       python3 verify_factors.py --list
"""
import json
import sys
from pathlib import Path

NUMBERS = json.loads((Path(__file__).resolve().parents[1] / 'data/rsa-challenge-numbers.json').read_text())


def is_probable_prime(n, rounds=24):
    """Miller-Rabin with fixed bases; enough to catch a composite 'factor'."""
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89)
    for p in small:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in small[:rounds]:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def check(name, p, q):
    n = int(NUMBERS[name]['n'])
    ok = p > 1 and q > 1 and p * q == n
    print(f'{name} ({NUMBERS[name]["bits"]} bits, {NUMBERS[name]["status"]})')
    print(f'  p x q equals N: {"YES" if ok else "NO"}')
    if ok:
        print(f'  p looks prime: {is_probable_prime(p)}   q looks prime: {is_probable_prime(q)}')
        print('  This is a valid factorization.')
    else:
        print('  Not a factorization of this number. One wrong digit anywhere fails the check.')
    return ok


def main():
    args = sys.argv[1:]
    if args == ['--list']:
        for name, v in NUMBERS.items():
            print(f'{name}: {v["bits"]} bits, {len(v["n"])} digits, {v["status"]}')
        return 0
    if args == ['--self-test']:
        v = NUMBERS['RSA-250']
        return 0 if check('RSA-250', int(v['p']), int(v['q'])) else 1
    if len(args) != 3 or args[0] not in NUMBERS:
        print(__doc__)
        return 2
    digits = lambda s: int(''.join(ch for ch in s if ch.isdigit()))
    return 0 if check(args[0], digits(args[1]), digits(args[2])) else 1


if __name__ == '__main__':
    sys.exit(main())
