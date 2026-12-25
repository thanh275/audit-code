// Executes a reviewed module in a disposable fixture, under the Mac sandbox.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {isDeepStrictEqual} = require('node:util');
const spec = JSON.parse(fs.readFileSync(0, 'utf8'));
const write = process.stdout.write.bind(process.stdout);
process.stdout.write = process.stderr.write = () => true;
async function main() {
  const mod = await import(pathToFileURL(path.resolve(spec.target)).href);
  const fn = Object.hasOwn(mod, spec.function) ? mod[spec.function] : mod.default?.[spec.function];
  if (typeof fn !== 'function') throw Error('Missing function');
  const stats = {total: 1, failed: 0, skipped: 0, errors: 0};
  try {
    const value = await fn(...(spec.args || []));
    stats.failed = Number(Object.hasOwn(spec, 'raises') || !isDeepStrictEqual(value, spec.expect));
    if (stats.failed) stats.actualType = typeof value;
  } catch (err) {
    if (spec.raises) stats.failed = Number(err.name !== spec.raises);
    else stats.errors = 1;
  }
  write(JSON.stringify(stats));
}
main().catch(() => { process.exitCode = 2; });
