import { describe, expect, it } from 'vitest';
import { EXIT, Io, run } from '../src/local/cli';

async function cli(argv: string[]): Promise<{ code: number; out: string; err: string }> {
  const out: string[] = [];
  const err: string[] = [];
  const io: Io = {
    out: (line) => out.push(line),
    err: (line) => err.push(line),
    // No .proof-of-done folder exists at or above /, so a command that needs one would fail.
    cwd: '/',
    env: {},
    interactive: false,
  };
  const code = await run(argv, io);
  return { code, out: out.join('\n'), err: err.join('\n') };
}

describe('demo', () => {
  it('runs without a folder and ends with the gate passing', async () => {
    const result = await cli(['demo']);
    expect(result.err).toBe('');
    expect(result.code).toBe(EXIT.ok);
    expect(result.out).toContain('1. The agent reports done and shows nothing.');
    expect(result.out).toContain('check failed: 2 tests failed');
    expect(result.out.trimEnd().split('\n').at(-1)).toBe('   agent: "done".  gate: PASS. All 2 criteria are proven.');
  });
});
