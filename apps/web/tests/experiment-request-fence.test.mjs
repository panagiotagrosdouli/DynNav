import assert from "node:assert/strict";
import { test } from "node:test";
import { createExperimentRequestFence } from "../lib/experiment-request-fence.ts";

function deferred() {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return { promise, resolve };
}

for (const cancelFirst of [true, false]) {
  test(`stale poll cannot publish (cancel response first: ${cancelFirst})`, async () => {
    const fence = createExperimentRequestFence();
    const old = fence.begin();
    const poll = deferred();
    const cancel = deferred();
    const states = [];
    let scheduled = 0;
    const oldTask = poll.promise.then(value => {
      if (!fence.isCurrent(old)) return;
      states.push(value);
      scheduled++;
    });
    const active = fence.begin();
    const cancelTask = cancel.promise.then(value => {
      if (fence.isCurrent(active)) states.push(value);
    });
    assert.equal(old.signal.aborted, true);
    if (cancelFirst) {
      cancel.resolve("cancelled"); await cancelTask;
      poll.resolve("running"); await oldTask;
    } else {
      poll.resolve("running"); await oldTask;
      cancel.resolve("cancelled"); await cancelTask;
    }
    assert.deepEqual(states, ["cancelled"]);
    assert.equal(scheduled, 0);
  });
}

test("cancel failure can resume with a fresh request while old poll stays stale", () => {
  const fence = createExperimentRequestFence();
  const poll = fence.begin();
  const cancel = fence.begin();
  const recovery = fence.begin();
  assert.equal(fence.isCurrent(poll), false);
  assert.equal(fence.isCurrent(cancel), false);
  assert.equal(fence.isCurrent(recovery), true);
});

test("session reset or unmount prevents late success and error publication", () => {
  const fence = createExperimentRequestFence();
  const old = fence.begin();
  fence.invalidate();
  fence.invalidate();
  assert.equal(old.signal.aborted, true);
  assert.equal(fence.isCurrent(old), false);
  const next = fence.begin();
  assert.equal(fence.isCurrent(next), true);
  assert.equal(fence.isCurrent(old), false);
});
