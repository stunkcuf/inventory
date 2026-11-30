from ._anvil_designer import MainFormTemplate
from anvil import *
from anvil.js import get_dom_node
import anvil.users
import anvil.server
from .InventoryForm import InventoryForm
from .StockCountsForm import StockCountsForm
from .ReceivingForm import ReceivingForm
from .MachFormInbox import MachFormInbox
from ..admin.AdminForm import AdminForm
from ..admin.UserApprovalsForm import UserApprovalsForm
from ..admin.AuditViewer import AuditViewer
from .SummaryForm import SummaryForm
from .OrderHistoryForm import OrderHistoryForm
from .ShoppingListForm import ShoppingListForm
from .OrderFillForm import OrderFillForm

class MainForm(MainFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.user_role = None
    self.sign_in_started = False

  def sign_in_when_visible(self, **event_args):
    if self.sign_in_started:
      return
    self.sign_in_started = True
    self.user = anvil.users.login_with_form()
    if not self.user:
      alert("You must log in to access the inventory system")
      return

    try:
      self.user_role = anvil.server.call('get_current_user_role')
    except Exception:
      self.user_role = None
    if self.user_role not in ('staff', 'admin'):
      anvil.users.logout()
      alert("An active staff or admin account is required.")
      return

    self.admin_links = (self.link_shopping_list, self.link_order_history,
                        self.link_summaries, self.link_admin)
    for link in self.admin_links:
      link.visible = self.user_role == 'admin'
    self.link_receiving.visible = (self.user_role or 'staff') in ('admin', 'staff')
    self.show_sign_in_brand(False)
    self.navbar_links.visible = True
    self.secondary_links.visible = self.user_role == 'admin'
    self.link_more.visible = self.user_role == 'admin'
    self.link_logout.visible = True
    self.go_to_inventory()
    self.refresh_task_counts()
    self.task_count_timer.interval = 120

  def show_sign_in_brand(self, visible):
    mark = get_dom_node(self).querySelector('.inventory-sign-in')
    mark.hidden = not visible

  @handle("task_count_timer", "tick")
  def refresh_task_counts(self, **event_args):
    try:
      counts = anvil.server.call('get_inventory_task_counts')
    except Exception as error:
      print(f"Could not refresh inventory task counts: {error}")
      return

    for link, key, label, idle_icon in (
        (self.link_stock_counts, 'stock_counts', 'Stock Counts', 'fa:check-square-o'),
        (self.order_filling, 'orders', 'Orders', 'fa:inbox'),
        (self.link_receiving, 'receiving', 'Receiving', 'fa:truck')):
      count = counts[key]
      link.text = f"{label} ({count})" if count else label
      link.icon = 'fa:bell' if count else idle_icon

  def show_page(self, form_type, link, heading=None):
    if self.user_role is None:
      return
    form = form_type()
    # A form can finish loading after logout has started.
    if self.user_role is None:
      return
    self.content_panel.clear()
    self.content_panel.add_component(form)
    self.page_heading.text = heading or ''
    self.page_heading.visible = bool(heading)
    self.set_more_menu(False)
    for candidate in (self.link_inventory, self.link_stock_counts, self.order_filling,
                      self.link_receiving, *self.admin_links):
      candidate.role = 'selected' if candidate is link else None

  @handle("link_more", "click")
  def toggle_more_menu(self, **event_args):
    self.set_more_menu(self.secondary_links.role != 'mobile-nav-secondary-open')

  def set_more_menu(self, opened):
    self.secondary_links.role = 'mobile-nav-secondary-open' if opened else 'mobile-nav-secondary'
    self.link_more.text = 'Less' if opened else 'More'

  def show_admin_page(self, form_type, link, heading=None):
    if self.user_role == 'admin':
      self.show_page(form_type, link, heading)
    else:
      alert("Admin access required")

  def go_to_inventory(self):
    self.show_page(InventoryForm, self.link_inventory, "Inventory")

  @handle("link_inventory", "click")
  def link_inventory_click(self, **event_args):
    self.go_to_inventory()

  @handle("link_stock_counts", "click")
  def link_stock_counts_click(self, **event_args):
    self.show_page(StockCountsForm, self.link_stock_counts, "Stock Counts")

  @handle("order_filling", "click")
  def order_filling_click(self, **event_args):
    self.show_page(OrderFillForm, self.order_filling, "Orders")

  @handle("link_shopping_list", "click")
  def link_shopping_list_click(self, **event_args):
    self.show_admin_page(ShoppingListForm, self.link_shopping_list)

  @handle("link_receiving", "click")
  def link_receiving_click(self, **event_args):
    self.show_page(ReceivingForm, self.link_receiving, "Receiving")

  def show_machform_inbox(self):
    self.show_admin_page(MachFormInbox, self.link_admin, "MachForm Inbox")

  @handle("link_order_history", "click")
  def link_order_history_click(self, **event_args):
    self.show_admin_page(OrderHistoryForm, self.link_order_history)

  @handle("link_summaries", "click")
  def link_summaries_click(self, **event_args):
    self.show_admin_page(SummaryForm, self.link_summaries, "Spending summaries")

  @handle("link_admin", "click")
  def link_admin_click(self, **event_args):
    self.show_admin_page(AdminForm, self.link_admin, "Admin")

  def show_user_approvals(self):
    self.show_admin_page(UserApprovalsForm, self.link_admin, "User Approvals")

  def show_audit_logs(self):
    self.show_admin_page(AuditViewer, self.link_admin)

  @handle("link_logout", "click")
  def link_logout_click(self, **event_args):
    if confirm("Log out of Inventory Management?"):
      self.user = None
      self.user_role = None
      self.task_count_timer.interval = 0
      self.content_panel.clear()
      self.page_heading.text = ''
      self.page_heading.visible = False
      self.navbar_links.visible = False
      self.secondary_links.visible = False
      self.link_logout.visible = False
      self.show_sign_in_brand(True)
      anvil.users.logout()
      anvil.open_form('MainForm')
