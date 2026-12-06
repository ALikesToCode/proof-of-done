import { beforeEach, describe, expect, it, vi } from 'vitest';
import { DEFAULT_SETTINGS, appendAgentNote } from '../src/core/settings';
import { ProjectSettings } from '../src/core/types';

/**
 * A stand-in for Forge SQL that knows the one table these tests use. `beforeWrite` runs
 * just before an UPDATE or INSERT, where another invocation could write the same row.
 */
const db = vi.hoisted(() => ({
  rows: new Map<string, string>(),
  beforeWrite: null as (() => void) | null,
  writes: 0,
}));

vi.mock('@forge/sql', () => {
  const run = (query: string, params: unknown[]) => {
    const [first] = params;
    if (query.startsWith('SELECT settings_json')) {
      const stored = db.rows.get(String(first));
      return { rows: stored === undefined ? [] : [{ settings_json: stored }] };
    }
    const hook = db.beforeWrite;
    db.beforeWrite = null;
    hook?.();
    db.writes++;
    if (query.startsWith('INSERT IGNORE INTO pod_project_settings')) {
      if (db.rows.has(String(first))) return { rows: { affectedRows: 0 } };
      db.rows.set(String(first), String(params[1]));
      return { rows: { affectedRows: 1 } };
    }
    if (query.startsWith('UPDATE pod_project_settings')) {
      const [json, , , projectId, expected] = params.map(String);
      if (db.rows.get(projectId!) !== expected) return { rows: { affectedRows: 0 } };
      db.rows.set(projectId!, json!);
      return { rows: { affectedRows: 1 } };
    }
    throw new Error(`Unexpected query: ${query}`);
  };
  return {
    sql: { prepare: (query: string) => ({ bindParams: (...params: unknown[]) => ({ execute: async () => run(query, params) }) }) },
    migrationRunner: { enqueue: () => undefined, run: async () => undefined },
  };
});

const { SqlContractStore } = await import('../src/store/sql-store');

const addNote = (text: string) => (current: ProjectSettings) => appendAgentNote(current, text)?.settings ?? null;
const stored = (): ProjectSettings => JSON.parse(db.rows.get('10000')!) as ProjectSettings;

beforeEach(() => {
  db.rows.clear();
  db.beforeWrite = null;
  db.writes = 0;
});

describe('updating project settings in Forge SQL', () => {
  it('reads again and keeps a change someone else wrote first', async () => {
    db.rows.set('10000', JSON.stringify({ ...DEFAULT_SETTINGS, agentNotes: ['Run the integration tests too.'] }));
    db.beforeWrite = () => db.rows.set('10000', JSON.stringify({ ...stored(), gateMode: 'bounce', agentNotes: [...stored().agentNotes, 'Name the commit.'] }));
    const saved = await new SqlContractStore().updateSettings('10000', addNote('Link the run, not the branch.'), 'bob', 1);
    expect(saved).toMatchObject({ gateMode: 'bounce' });
    expect(stored()).toMatchObject({
      gateMode: 'bounce',
      agentNotes: ['Run the integration tests too.', 'Name the commit.', 'Link the run, not the branch.'],
    });
  });

  it('creates the row when the project has none, and reads again when another one got there first', async () => {
    db.beforeWrite = () => db.rows.set('10000', JSON.stringify({ ...DEFAULT_SETTINGS, gateMode: 'off' }));
    await new SqlContractStore().updateSettings('10000', addNote('Run the integration tests too.'), 'bob', 1);
    expect(stored()).toMatchObject({ gateMode: 'off', agentNotes: ['Run the integration tests too.'] });
  });

  it('writes nothing when the change has nothing to add', async () => {
    db.rows.set('10000', JSON.stringify({ ...DEFAULT_SETTINGS, agentNotes: ['Run the integration tests too.'] }));
    expect(await new SqlContractStore().updateSettings('10000', addNote('run the integration tests too.'), 'bob', 1)).toBeNull();
    expect(db.writes).toBe(0);
  });

  it('gives up with a conflict when the settings keep changing', async () => {
    db.rows.set('10000', JSON.stringify(DEFAULT_SETTINGS));
    let round = 0;
    const store = new SqlContractStore();
    const keepChanging = (current: ProjectSettings) => {
      db.beforeWrite = () => db.rows.set('10000', JSON.stringify({ ...DEFAULT_SETTINGS, rules: [], agentNotes: [`Other note ${round++}`] }));
      return { ...current, gateMode: 'bounce' as const };
    };
    await expect(store.updateSettings('10000', keepChanging, 'bob', 1)).rejects.toMatchObject({ code: 'conflict' });
    expect(db.writes).toBe(5);
  });
});
