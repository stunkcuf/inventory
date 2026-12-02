from ._anvil_designer import InventoryFormTemplate
from anvil import *
import anvil.users
import anvil.server

class InventoryForm(InventoryFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.repeating_panel_1.set_event_handler('x-refresh', self.refresh_inventory)
    self.drop_down_filter.items = [("All Inventory", "All"), ("Center", "Center"), ("Office", "Office")]
    self.drop_down_filter.selected_value = "All"
    self.refresh_inventory(reset_subcategories=True)

  def refresh_inventory(self, reset_subcategories=False, **event_args):
    try:
      category = self.drop_down_filter.selected_value or "All"
      search = (self.tb_search.text or "").strip()
      if reset_subcategories:
        view = anvil.server.call('get_inventory_view', category, search)
        self.drop_down_subcategory.items = [("All Subcategories", "All")] + [
          (name, name) for name in view['subcategories']
        ]
        self.drop_down_subcategory.selected_value = "All"
        items = view['items']
      else:
        items = anvil.server.call(
          'get_inventory_fast', category, search,
          self.drop_down_subcategory.selected_value, limit=None
        )
      self.repeating_panel_1.items = items
    except Exception as e:
      Notification(f"Error loading inventory: {e}", style="danger", timeout=5).show()

  def tb_search_pressed_enter(self, **event_args):
    self.refresh_inventory()

  def drop_down_filter_change(self, **event_args):
    self.refresh_inventory(reset_subcategories=True)

  def drop_down_subcategory_change(self, **event_args):
    self.refresh_inventory()

  def button_add_click(self, **event_args):
    n_box, oh_box, ma_box = TextBox(), TextBox(type="number"), TextBox(type="number")
    cat_dd = DropDown(items=["Office", "Center"])
    subcat_box = TextBox(placeholder="Optional subcategory")
    layout = LinearPanel()
    for label, comp in [("Item:", n_box), ("Category:", cat_dd), ("Subcategory:", subcat_box), ("On Hand:", oh_box), ("Min Amt:", ma_box)]:
      layout.add_component(Label(text=label))
      layout.add_component(comp)
    if alert(content=layout, title="Add New Product", buttons=[("Save", True), ("Cancel", False)], large=True):
      if n_box.text:
        oh, ma = oh_box.text, ma_box.text
        try:
          anvil.server.call('save_inventory_item', None, n_box.text, cat_dd.selected_value,
                            subcat_box.text or None, oh, ma)
        except Exception as error:
          Notification(str(error), style="danger").show()
          return
        self.refresh_inventory(reset_subcategories=True)

  def button_update_stock_click(self, **event_args):
    all_items = anvil.server.call('get_inventory_fast', limit=None)
    item_sel = DropDown(items=[(f"{r['Item']} · {r['Category']}", r) for r in all_items])
    oh_box, ma_box = TextBox(type="number"), TextBox(type="number")
    cat_dd = DropDown(items=["Office", "Center"])
    subcat_box = TextBox(placeholder="Optional subcategory")
    def selector_change(**event_args):
      row = item_sel.selected_value
      if row:
        oh_box.text = row['On_Hand']
        ma_box.text = row['Minimum_Amt']
        cat_dd.selected_value = row['Category']
        subcat_box.text = row.get('Subcategory') or ""
    item_sel.set_event_handler('change', selector_change)
    if item_sel.items: selector_change()
    layout = LinearPanel()
    for label, comp in [("Select:", item_sel), ("Category:", cat_dd), ("Subcategory:", subcat_box), ("On Hand:", oh_box), ("Min Amt:", ma_box)]:
      layout.add_component(Label(text=label))
      layout.add_component(comp)
    if alert(content=layout, title="Update Stock", buttons=[("Save", True), ("Cancel", False)], large=True):
      row = item_sel.selected_value
      if row:
        oh, ma = oh_box.text, ma_box.text
        try:
          anvil.server.call('save_inventory_item', row['id'], None, cat_dd.selected_value,
                            subcat_box.text or None, oh, ma,
                            [row[key] for key in ('On_Hand', 'Minimum_Amt', 'Category', 'Subcategory')])
        except Exception as error:
          Notification(str(error), style="danger").show()
          return
        self.refresh_inventory(reset_subcategories=True)
