# The page's kernel

`kernel.ts` is AssemblyScript: the Fourier transform and the comparison of score maps with
the patterns, four numbers at a time. `docs/engine.js` calls it. To build it:

```bash
npm install --no-save assemblyscript@0.28.21
npx asc wasm/kernel.ts -o docs/kernel.wasm -O3 --noAssert --runtime stub \
  --enable simd --initialMemory 32 --use abort=
python -m pytest tests/test_web.py
```
