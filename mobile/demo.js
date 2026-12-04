export function createDemo() {
  return {
    items: {
      crayons: { name: 'TEST Crayons', onHand: 4 },
      paper: { name: 'TEST Copy paper', onHand: 10 },
      markers: { name: 'TEST Markers', onHand: 5 },
    },
    orders: [
      {
        id: 'TEST-101',
        destination: 'TEST North Center · Classroom A',
        lines: [
          { item: 'crayons', requested: 6, filled: 0 },
          { item: 'paper', requested: 3, filled: 0 },
        ],
      },
      {
        id: 'TEST-102',
        destination: 'TEST River Center · All 4 classrooms',
        lines: [
          { item: 'markers', requested: 8, filled: 0, basis: '2 per classroom × 4 classrooms' },
          { item: 'paper', requested: 6, filled: 0 },
        ],
      },
      {
        id: 'TEST-103',
        destination: 'TEST South Location · Office',
        lines: [{ item: 'paper', requested: 2, filled: 0 }],
      },
    ],
    purchases: [
      {
        id: 'TEST-PO-201',
        lines: [
          { item: 'markers', ordered: 8, receipts: [{ slip: 'TEST-SLIP-1', quantity: 3 }] },
          { item: 'crayons', ordered: 12, receipts: [] },
        ],
      },
    ],
    counts: {},
  };
}

export const received = line => line.receipts.reduce((sum, receipt) => sum + receipt.quantity, 0);

export function recordTask(state, task, input, reference) {
  const amount = /^\d+$/.test(input.trim()) ? Number(input.trim()) : NaN;
  const minimum = task.kind === 'count' ? 0 : 1;
  if (!Number.isSafeInteger(amount) || amount < minimum || amount > 1000000) {
    throw new Error(minimum ? 'Enter a positive whole quantity.' : 'Enter a whole quantity of zero or more.');
  }

  const item = state.items[task.item];
  if (task.kind === 'count') {
    return {
      ...state,
      counts: { ...state.counts, [task.item]: { expected: item.onHand, counted: amount } },
    };
  }

  if (task.kind === 'fill') {
    const order = state.orders.find(row => row.id === task.group);
    const line = order.lines.find(row => row.item === task.item);
    const maximum = Math.min(item.onHand, line.requested - line.filled);
    if (amount > maximum) throw new Error(`You can fill up to ${maximum} from TEST stock.`);
    return {
      ...state,
      items: { ...state.items, [task.item]: { ...item, onHand: item.onHand - amount } },
      orders: state.orders.map(row => row.id === order.id ? {
        ...row,
        lines: row.lines.map(entry => entry === line ? { ...entry, filled: entry.filled + amount } : entry),
      } : row),
    };
  }

  const purchase = state.purchases.find(row => row.id === task.group);
  const line = purchase.lines.find(row => row.item === task.item);
  const rawSlip = reference.trim().toUpperCase();
  if (!rawSlip) throw new Error('Enter the packing-slip reference.');
  const slip = rawSlip.startsWith('TEST-') ? rawSlip : `TEST-${rawSlip}`;
  if (line.receipts.some(receipt => receipt.slip === slip)) {
    throw new Error('That TEST packing slip is already recorded for this item.');
  }
  const due = line.ordered - received(line);
  if (amount > due) throw new Error(`Only ${due} are due on this TEST PO.`);
  return {
    ...state,
    items: { ...state.items, [task.item]: { ...item, onHand: item.onHand + amount } },
    purchases: state.purchases.map(row => row.id === purchase.id ? {
      ...row,
      lines: row.lines.map(entry => entry === line ? {
        ...entry, receipts: [...entry.receipts, { slip, quantity: amount }],
      } : entry),
    } : row),
  };
}
