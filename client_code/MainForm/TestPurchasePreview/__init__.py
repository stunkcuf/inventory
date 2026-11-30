from ._anvil_designer import TestPurchasePreviewTemplate
from anvil import Button, DropDown, Label, LinearPanel, Notification, TextBox, alert


# Shared only by the TEST dialogs in this browser session.
TEST_PURCHASES = [
  {
    'number': 'TEST-PO-201',
    'destination': 'TEST River Center · All classrooms',
    'lines': [
      {'item': 'TEST Markers', 'ordered': 8, 'receipts': [('TEST-SLIP-01', 3)]},
      {'item': 'TEST Paper towels', 'ordered': 6, 'receipts': []},
      {'item': 'TEST Scissors', 'ordered': 12, 'receipts': []},
    ],
  },
  {
    'number': 'TEST-PO-202',
    'destination': 'TEST South Location · Main Office',
    'lines': [
      {'item': 'TEST Copy paper', 'ordered': 4, 'receipts': [('TEST-SLIP-02', 4)]},
      {'item': 'TEST Envelopes', 'ordered': 20, 'receipts': [('TEST-SLIP-02', 20)]},
    ],
  },
]


class TestPurchasePreview(TestPurchasePreviewTemplate):
  def __init__(self, history=False, **properties):
    self.init_components(**properties)
    self.history = history
    self.add_component(Label(
      text="TEST PREVIEW · Sample POs only. Changes reset when you reload the app.", bold=True
    ))
    self.selector = DropDown(
      items=[(po['number'], index) for index, po in enumerate(TEST_PURCHASES)],
      selected_value=0, tooltip='Select a TEST purchase order',
    )
    self.selector.set_event_handler('change', self.show_purchase)
    self.add_component(self.selector)
    self.details = LinearPanel()
    self.add_component(self.details)
    self.show_purchase()

  def show_purchase(self, **event_args):
    purchase = TEST_PURCHASES[self.selector.selected_value]
    self.details.clear()
    self.details.add_component(Label(text=purchase['destination'], bold=True, font_size=20))
    for line in purchase['lines']:
      received = sum(amount for _, amount in line['receipts'])
      due = line['ordered'] - received
      card = LinearPanel(role=['workspace-surface', 'supply-task-card'])
      card.add_component(Label(text=line['item'], bold=True))
      card.add_component(Label(text=f"Ordered {line['ordered']} · Received {received} · Due {due}"))
      if self.history:
        for slip, amount in line['receipts']:
          card.add_component(Label(text=f"{slip} · Received {amount}"))
      if self.history and not line['receipts']:
        card.add_component(Label(text="No TEST receipts recorded."))
      if not self.history and due:
        self.add_receipt_controls(card, line, due)
      self.details.add_component(card)

  def add_receipt_controls(self, card, line, due):
    receive = Button(text="Receive TEST item", icon="fa:check",
                     role=['workspace-primary', 'supply-task-action'])

    def record_receipt(**event_args):
      fields = LinearPanel()
      fields.add_component(Label(text="Quantity received"))
      quantity = TextBox(type='number', text=min(2, due))
      reference = TextBox(placeholder='Packing slip reference', tooltip='Packing slip reference')
      fields.add_component(quantity)
      fields.add_component(reference)
      if not alert(fields, title=f"Receive {line['item']}",
                   buttons=[('Record TEST receipt', True), ('Cancel', False)]):
        return
      amount = quantity.text
      slip = (reference.text or '').strip().upper()
      if (not isinstance(amount, (int, float)) or not 1 <= amount <= due
          or amount != int(amount)):
        Notification(f"Enter a whole quantity from 1 to {due}.", style='warning').show()
        return
      if not slip:
        Notification("Enter a packing slip reference.", style='warning').show()
        return
      if not slip.startswith('TEST-'):
        slip = 'TEST-' + slip
      if any(previous == slip for previous, _ in line['receipts']):
        Notification("This TEST slip is already recorded for this item.", style='warning').show()
        return
      line['receipts'].append((slip, int(amount)))
      self.show_purchase()

    receive.set_event_handler('click', record_receipt)
    card.add_component(receive)
