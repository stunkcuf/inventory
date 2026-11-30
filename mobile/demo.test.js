import { strict as assert } from 'node:assert';
import { test } from 'node:test';
import { createDemo, received, recordTask } from './demo.js';

test('partial fulfillment reduces stock and retains the balance', () => {
  const initial = createDemo();
  const task = { kind: 'fill', group: 'TEST-101', item: 'crayons' };
  const next = recordTask(initial, task, '4', '');
  assert.equal(next.orders[0].lines[0].filled, 4);
  assert.equal(next.items.crayons.onHand, 0);
  assert.equal(initial.items.crayons.onHand, 4);
  assert.throws(() => recordTask(next, task, '1', ''), /up to 0/);
});

test('partial receipts update stock and reject duplicate packing slips', () => {
  const task = { kind: 'receive', group: 'TEST-PO-201', item: 'markers' };
  const next = recordTask(createDemo(), task, '2', 'slip-2');
  assert.equal(received(next.purchases[0].lines[0]), 5);
  assert.equal(next.items.markers.onHand, 7);
  assert.throws(() => recordTask(next, task, '2', 'TEST-SLIP-2'), /already recorded/);
  assert.throws(() => recordTask(next, task, '4', 'slip-3'), /Only 3/);
});

test('a physical count records a discrepancy without changing stock', () => {
  const task = { kind: 'count', item: 'paper' };
  const next = recordTask(createDemo(), task, '0', '');
  assert.deepEqual(next.counts.paper, { expected: 10, counted: 0 });
  assert.equal(next.items.paper.onHand, 10);
  for (const value of ['', '2.5', '-1']) {
    assert.throws(() => recordTask(next, task, value, ''), /whole quantity/);
  }
});
