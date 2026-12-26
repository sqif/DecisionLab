// The same random numbers as Python's random.Random(seed).random(), so the
// 5,000 runs give the same results here as in the Python app.
//
// The method is called the Mersenne Twister (MT19937). It is a published
// recipe: the odd-looking constants must be exactly these.
// Only for whole-number seeds from 0 to 4,294,967,295.

(function (lab) {
  "use strict";

  const SIZE = 624;

  function random_numbers(seed) {
    // Math.imul and >>> 0 keep every number a 32-bit whole number.
    const state = new Uint32Array(SIZE);
    state[0] = 19650218;
    for (let i = 1; i < SIZE; i++) {
      state[i] = Math.imul(1812433253, state[i - 1] ^ (state[i - 1] >>> 30)) + i;
    }

    // Mix the seed in (Python's "init_by_array" with a one-number key).
    let i = 1;
    function mix(factor, add) {
      const before = state[i - 1] ^ (state[i - 1] >>> 30);
      state[i] = (state[i] ^ Math.imul(before, factor)) + add;
      i++;
      if (i >= SIZE) {
        state[0] = state[SIZE - 1];
        i = 1;
      }
    }
    for (let k = 0; k < SIZE; k++) mix(1664525, seed);
    for (let k = 0; k < SIZE - 1; k++) mix(1566083941, -i);
    state[0] = 0x80000000;

    let used = SIZE;
    function next_whole_number() {
      if (used >= SIZE) {
        for (let k = 0; k < SIZE; k++) {
          const y = (state[k] & 0x80000000) | (state[(k + 1) % SIZE] & 0x7fffffff);
          state[k] = state[(k + 397) % SIZE] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
        }
        used = 0;
      }
      let y = state[used++];
      y ^= y >>> 11;
      y ^= (y << 7) & 0x9d2c5680;
      y ^= (y << 15) & 0xefc60000;
      y ^= y >>> 18;
      return y >>> 0;
    }

    // Each call gives the next number from 0 up to (not including) 1.
    return function () {
      const a = next_whole_number() >>> 5;
      const b = next_whole_number() >>> 6;
      return (a * 67108864 + b) / 9007199254740992;
    };
  }

  lab.random_numbers = random_numbers;
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
