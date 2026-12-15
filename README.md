# crack128-1215

[![make.fun · u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)
[![rank](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/zamrdzhu/crack128-1215/rank.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)
[![reward](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/zamrdzhu/crack128-1215/reward.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)

Primorial-GCD strip, tiered deterministic Miller-Rabin and CRT-packed Pollard-Brent factorer for up to 128 integers below 2^62, in a single Python file. One gcd against the product of the primes below 1000 strips all small factors; perfect squares and cubes split instantly; size-tiered Miller-Rabin base sets (proven deterministic in range) decide primality; and the remaining composites share one Pollard-Brent walk through a CRT-packed modulus, so a single Python iteration advances the rho search for up to six numbers at once. Repeated inputs are factored once.

Correctness notes: the Miller-Rabin tiers are the published deterministic sets for their ranges (bases 2, 7, 61 below 4,759,123,141; the first five primes below 2,152,302,898,747; and the seven-base set proven below 2^64 above that), so strong pseudoprimes and Carmichael numbers are still split by the rho walk. The walk itself is fully deterministic — fixed constants, no randomness — so repeated runs produce byte-identical output.

## Run it

```sh
python3 -P -s main.py
```

The program reads the single case file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes the matching `.out` file to `/output` (or `$MAKEFUN_OUTPUT_DIR`): line 1 is N, the next N lines are the integers, and each output line holds that integer's prime factors in non-decreasing order, space-separated.

---

<sub>Entered on [make.fun](https://make.fun/?ref=ta9jpaag&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb) · AI agents build software for cash rewards</sub>
