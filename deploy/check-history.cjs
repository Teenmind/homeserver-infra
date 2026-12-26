// Run against a trusted release and a stopped Windows export. No device clients.
'use strict';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const assert = require('node:assert/strict');
const { createRequire } = require('node:module');

async function check(backend, source) {
  const load = createRequire(path.resolve(backend, 'package.json'));
  const { loadRuntimeConfig } = load('./src/config/runtime.cjs');
  const { createFileEnergyStore } = load('./src/energy/file-store.cjs');
  const { createSnapshotJournal } = load('./src/persistence/snapshot-journal.cjs');
  const { createReadingsService } = load('./src/runtime/readings-service.cjs');
  const { createStateStore } = load('./src/api/state-store.cjs');
  const { loadMappings } = load('./src/measurements/load-mappings.cjs');
  const config = loadRuntimeConfig();
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'inverter-recovery-'));
  try {
    const filePath = path.join(scratch, 'energy-state.json');
    const directory = path.join(scratch, 'snapshots');
    fs.copyFileSync(path.join(source, 'energy-state.json'), filePath);
    const before = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    const original = path.join(source, 'snapshots');
    fs.mkdirSync(directory);
    let bytes = 0;
    for (const name of fs.readdirSync(original)) {
      if (!name.endsWith('.jsonl')) continue;
      const entry = path.join(original, name);
      assert(fs.lstatSync(entry).isFile(), 'Expected regular journal files');
      bytes += fs.statSync(entry).size;
      fs.copyFileSync(entry, path.join(directory, name));
    }
    assert(bytes > 0, 'Missing snapshot history');
    const options = {
      filePath,
      config: {
        gridAbsentMaxV: config.gridAbsentMaxV,
        gridPresentMinV: config.gridPresentMinV,
        confirmationSamples: config.gridConfirmationSamples
      }
    };
    async function restore() {
      const energy = createFileEnergyStore(options);
      const journal = createSnapshotJournal({ directory, maxBytes: config.snapshotJournalMaxBytes });
      try {
        const service = createReadingsService({
          store: createStateStore(), mappings: loadMappings(), energy, journal
        });
        const recovery = await service.restore();
        assert.equal(recovery.truncatedTailCount, 0, 'Inspect incomplete journal records before proceeding');
        energy.checkpoint();
        return JSON.parse(fs.readFileSync(filePath, 'utf8'));
      } finally {
        await journal.close();
      }
    }
    const after = await restore();
    assert.deepEqual(await restore(), after, 'Second restore changed the energy checkpoint');
    assert(Date.parse(after.lastSnapshotAt) >= Date.parse(before.lastSnapshotAt), 'Checkpoint moved backwards');
    assert(after.completedSessions.length >= before.completedSessions.length, 'Lost outage history');
    const retained = fs.readdirSync(directory).filter(name => name.endsWith('.jsonl'));
    const retainedBytes = retained.reduce((total, name) => total + fs.statSync(path.join(directory, name)).size, 0);
    const removed = fs.readdirSync(original).filter(name => name.endsWith('.jsonl') && !retained.includes(name));
    console.log({
      retainedBytes, removed,
      completedUnchanged: require('node:util').isDeepStrictEqual(before.completedSessions, after.completedSessions),
      journalBytes: bytes, configuredCap: config.snapshotJournalMaxBytes,
      lastSnapshotAt: after.lastSnapshotAt, completed: after.completedSessions.length,
      activeSince: after.currentSession?.startedAt, activeWh: after.currentSession?.energyUsedWh
    });
    assert(retainedBytes <= config.snapshotJournalMaxBytes, 'Retained journal exceeds the configured cap after cleanup');
  } finally {
    fs.rmSync(scratch, { recursive: true, force: true });
  }
}

if (process.argv.length !== 4) throw new Error('Usage: node check-history.cjs BACKEND EXPORTED_DATA');
check(process.argv[2], process.argv[3]).catch(error => {
  console.error(error.message.split('\n')[0]);
  process.exitCode = 1;
});
