from ._anvil_designer import RowTemplate2Template
from anvil import Notification, confirm, get_open_form
import anvil.js
import anvil.server


class RowTemplate2(RowTemplate2Template):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.button_delete.visible = getattr(get_open_form(), 'user_role', None) == 'admin'

  def quantity_to_order(self):
    return max(0, (self.item['Minimum_Amt'] or 0) - (self.item['On_Hand'] or 0))

  def adjust_stock(self, change, prompt):
    reference = anvil.js.window.prompt(prompt)
    if not reference:
      return
    try:
      values = anvil.server.call('adjust_inventory_stock', self.item['id'], change, reference)
    except Exception as error:
      Notification(str(error), style="danger").show()
      return
    self.item.update(values)
    self.refresh_data_bindings()
    Notification("Stock updated.", style="success", timeout=2).show()

  def btn_plus_click(self, **event_args):
    self.adjust_stock(1, "Enter PO# for items received:")

  def btn_minus_click(self, **event_args):
    if (self.item['On_Hand'] or 0) == 0:
      Notification("Cannot remove an item when stock is zero.", style="warning").show()
      return
    self.adjust_stock(-1, "Enter Requisition/Request # for items issued:")

  def btn_delete_click(self, **event_args):
    if confirm(f"Delete {self.item['Item']}?"):
      try:
        anvil.server.call('delete_inventory_item', self.item['id'])
      except Exception as error:
        Notification(str(error), style="danger").show()
        return
      self.parent.raise_event('x-refresh')
