from ._anvil_designer import TestOrderPreviewTemplate
from anvil import Button, DropDown, Label, LinearPanel, Notification, TextBox, alert


class TestOrderPreview(TestOrderPreviewTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.requests = [
      {
        'title': 'TEST-101 · One classroom',
        'destination': 'TEST North Center · Classroom A',
        'form': 'Classroom form',
        'classrooms': 1,
        'lines': [
          self.new_line('TEST Crayons', 6, 4),
          self.new_line('TEST Glue sticks', 12, 18),
          self.new_line('TEST Construction paper', 3, 3),
        ],
      },
      {
        'title': 'TEST-102 · Whole location',
        'destination': 'TEST River Center · All 4 classrooms',
        'form': 'Classroom form',
        'classrooms': 4,
        'lines': [
          self.new_line('TEST Markers', 2, 5, per_classroom=True),
          self.new_line('TEST Paper towels', 6, 8),
          self.new_line('TEST Scissors', 3, 0, per_classroom=True),
        ],
      },
      {
        'title': 'TEST-103 · Office',
        'destination': 'TEST South Location · Main Office',
        'form': 'Office form',
        'classrooms': 1,
        'lines': [
          self.new_line('TEST Copy paper', 4, 10),
          self.new_line('TEST Envelopes', 20, 12),
        ],
      },
    ]
    self.add_component(Label(
      text="TEST PREVIEW · Practice orders and quantities. Closing this window resets the examples.",
      bold=True,
    ))
    self.selector = DropDown(items=[(request['title'], index) for index, request in enumerate(self.requests)],
                             selected_value=0, tooltip='Choose a TEST request')
    self.selector.set_event_handler('change', self.show_request)
    self.add_component(self.selector)
    self.details = LinearPanel()
    self.add_component(self.details)
    self.show_request()

  def new_line(self, name, requested, available, per_classroom=False):
    return {'name': name, 'requested': requested, 'available': available,
            'filled': 0, 'per_classroom': per_classroom}

  def show_request(self, **event_args):
    request = self.requests[self.selector.selected_value]
    self.details.clear()
    self.details.add_component(Label(text=request['destination'], bold=True, font_size=20))
    self.details.add_component(Label(text=request['form'], role='workspace-status'))

    remaining = [self.total_requested(request, line) - line['filled'] for line in request['lines']]
    open_lines = sum(quantity > 0 for quantity in remaining)
    status = ('Filled' if not open_lines else 'Partially filled'
              if any(line['filled'] for line in request['lines']) else 'Pending')
    self.details.add_component(Label(
      text=f"{status} · {open_lines} of {len(remaining)} item lines open",
      role='workspace-status',
    ))

    for line, due in zip(request['lines'], remaining):
      card = LinearPanel(role=['workspace-surface', 'supply-task-card'])
      card.add_component(Label(text=line['name'], bold=True))
      if line['per_classroom']:
        basis = (f"{line['requested']} per classroom × {request['classrooms']} classrooms "
                 f"= {self.total_requested(request, line)} total")
      else:
        basis = f"{line['requested']} total for this request"
      card.add_component(Label(text=basis))
      card.add_component(Label(
        text=f"Filled {line['filled']} · Still due {due} · TEST stock {line['available']}"
      ))

      shortage = max(0, due - line['available'])
      if shortage:
        card.add_component(Label(text=f"Short by {shortage} with current TEST stock", bold=True))
      if due and line['available']:
        maximum = min(due, line['available'])
        record = Button(text="Fill TEST item", icon="fa:check",
                        role=['workspace-primary', 'supply-task-action'])
        record.set_event_handler('click', self.fill_handler(line, maximum))
        card.add_component(record)
      self.details.add_component(card)

  def total_requested(self, request, line):
    return line['requested'] * (request['classrooms'] if line['per_classroom'] else 1)

  def fill_handler(self, line, maximum):
    def record_fill(**event_args):
      quantity = TextBox(type='number', text=maximum, tooltip='Quantity to fill')
      if not alert(quantity, title=f"Fill {line['name']}",
                   buttons=[('Record TEST fill', True), ('Cancel', False)]):
        return
      value = quantity.text
      if (not isinstance(value, (int, float)) or not 1 <= value <= maximum
          or value != int(value)):
        Notification(f"Enter a whole quantity from 1 to {maximum}.", style='warning').show()
        return
      line['filled'] += int(value)
      line['available'] -= int(value)
      self.show_request()
    return record_fill
