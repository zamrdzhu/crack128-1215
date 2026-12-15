"""Factor up to 128 integers below 2^62, as fast as pure Python allows.

Pipeline per distinct input:
  1. One gcd against the primorial of the primes below 1000 strips every
     small prime factor (chunk gcds locate which ones, so extraction only
     trial-divides inside chunks that actually hit).
  2. Perfect squares / cubes split immediately (isqrt is exact; the cube
     root from float is only a hint and is verified by cubing).
  3. Deterministic Miller-Rabin with size-tiered base sets decides
     primality below 2^62 (the seven-base set is proven below 2^64).
  4. Remaining composites are factored by Pollard's rho with Brent's
     teleporting anchor and batched gcd, CRT-packed: up to six numbers
     share one modulus (their product), so one Python iteration advances
     the rho walk for all of them at once.  A number leaves the pack as
     soon as a proper factor is found; the walk projects onto the smaller
     modulus and continues for the rest.

Everything is deterministic: fixed polynomial constants, fixed base sets,
no randomness, so repeated runs write byte-identical output.
"""
import os
from math import gcd, isqrt, prod

PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67,
    71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149,
    151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227, 229,
    233, 239, 241, 251, 257, 263, 269, 271, 277, 281, 283, 293, 307, 311, 313,
    317, 331, 337, 347, 349, 353, 359, 367, 373, 379, 383, 389, 397, 401, 409,
    419, 421, 431, 433, 439, 443, 449, 457, 461, 463, 467, 479, 487, 491, 499,
    503, 509, 521, 523, 541, 547, 557, 563, 569, 571, 577, 587, 593, 599, 601,
    607, 613, 617, 619, 631, 641, 643, 647, 653, 659, 661, 673, 677, 683, 691,
    701, 709, 719, 727, 733, 739, 743, 751, 757, 761, 769, 773, 787, 797, 809,
    811, 821, 823, 827, 829, 839, 853, 857, 859, 863, 877, 881, 883, 887, 907,
    911, 919, 929, 937, 941, 947, 953, 967, 971, 977, 983, 991, 997,
)
PRIMORIAL = prod(PRIMES)
CHUNKS = tuple(
    (PRIMES[i:i + 28], prod(PRIMES[i:i + 28])) for i in range(0, 168, 28)
)


def is_prime(n):
    """Deterministic for n < 2^62.  Caller guarantees no factor below 1000
    and n >= 10^6, so every base below is a valid witness candidate."""
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    nm = n - 1
    if n < 4759123141:
        bases = (2, 7, 61)
    elif n < 2152302898747:
        bases = (2, 3, 5, 7, 11)
    else:
        bases = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)
    for a in bases:
        x = pow(a, d, n)
        if x == 1 or x == nm:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == nm:
                break
        else:
            return False
    return True


def packed_rho(items, c):
    """Find a proper factor of each n in items via one CRT-packed Brent walk.

    Returns (resolved, failed): resolved maps n -> a proper factor; failed
    lists numbers this walk could not split (caller retries another c).
    """
    resolved = {}
    failed = []
    items = list(items)
    modulus = prod(items)
    y = 2
    anchor = 2
    block = 64
    q = 1
    while items:
        if block > 524288:
            failed.extend(items)
            break
        done = 0
        while done < block and items:
            batch = 64 if block - done >= 64 else block - done
            y_start = y
            for _ in range(batch):
                y = (y * y + c) % modulus
                q = q * (anchor - y) % modulus
            done += batch
            g = gcd(q, modulus)
            q = 1
            if g > 1:
                remaining = []
                need = []
                for n in items:
                    gi = gcd(g, n)
                    if 1 < gi < n:
                        resolved[n] = gi
                    elif gi == n:
                        need.append(n)
                    else:
                        remaining.append(n)
                if need:
                    # The batch product hit both factors at once (or the
                    # walk returned to the anchor); replay the batch step
                    # by step to isolate a proper factor for each.
                    yy = y_start
                    found = {}
                    for _ in range(batch):
                        yy = (yy * yy + c) % modulus
                        gg = gcd(anchor - yy, modulus)
                        if gg > 1:
                            for n in need:
                                if n not in found:
                                    gi = gcd(gg, n)
                                    if 1 < gi < n:
                                        found[n] = gi
                            if len(found) == len(need):
                                break
                    for n in need:
                        if n in found:
                            resolved[n] = found[n]
                        else:
                            failed.append(n)
                items = remaining
                if items:
                    modulus = prod(items)
                    anchor %= modulus
                    y %= modulus
        anchor = y
        block <<= 1
    return resolved, failed


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    xs = nums[1:1 + nums[0]]

    factors = {}
    hard = {}  # composite remainder -> list of owners awaiting a split

    def process(owners, n):
        """Route one remainder: split powers, record primes, queue hard."""
        stack = [(owners, n)]
        while stack:
            owners, n = stack.pop()
            if n == 1:
                continue
            r = isqrt(n)
            if r * r == n:
                stack.append((owners, r))
                stack.append((owners, r))
                continue
            c = round(n ** (1.0 / 3.0))
            if c > 1 and (c * c * c == n or (c - 1) ** 3 == n
                          or (c + 1) ** 3 == n):
                if c * c * c != n:
                    c = c - 1 if (c - 1) ** 3 == n else c + 1
                stack.append((owners, c))
                stack.append((owners, c))
                stack.append((owners, c))
                continue
            if n < 1000000 or is_prime(n):
                for owner in owners:
                    factors[owner].append(n)
            else:
                hard.setdefault(n, []).extend(owners)

    for x in dict.fromkeys(xs):
        fac = []
        factors[x] = fac
        n = x
        g = gcd(x, PRIMORIAL)
        if g > 1:
            for chunk_primes, chunk_prod in CHUNKS:
                if g == 1:
                    break
                if gcd(g, chunk_prod) > 1:
                    for p in chunk_primes:
                        if g % p == 0:
                            while n % p == 0:
                                fac.append(p)
                                n //= p
                            while g % p == 0:
                                g //= p
                            if g == 1:
                                break
        if n > 1:
            process((x,), n)

    while hard:
        current = sorted(hard.items(), key=lambda kv: -kv[0])
        hard = {}
        for i in range(0, len(current), 6):
            group = current[i:i + 6]
            resolved, failed = packed_rho([n for n, _ in group], 1)
            for n in failed:
                c = 2
                while n not in resolved:
                    single, _ = packed_rho([n], c)
                    resolved.update(single)
                    c += 1
            for n, owners in group:
                f = resolved[n]
                process(tuple(owners), f)
                process(tuple(owners), n // f)

    lines = {}
    for x, fac in factors.items():
        fac.sort()
        lines[x] = " ".join(map(str, fac))
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(lines[x] for x in xs) + "\n")


if __name__ == "__main__":
    main()
