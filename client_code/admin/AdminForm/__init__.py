from ._anvil_designer import AdminFormTemplate
from anvil import *
from anvil.js import await_promise, window
import anvil.users
import anvil.server

class AdminForm(AdminFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    try:
      pending = anvil.server.call('get_pending_signup_count')
      if pending:
        self.link_user_approvals.text = f"User Approvals ({pending})"
    except Exception as error:
      print(f"Could not load pending user approval count: {error}")

  def phone_setup_click(self, **event_args):
    try:
      url = anvil.server.call('get_inventory_phone_url')
    except Exception:
      Notification("Could not load the published Inventory link.", style="danger").show()
      return

    panel = LinearPanel()
    try:
      panel.add_component(Image(source=window.inventoryPhoneQr(url), height=240,
                                alt_text="Scan to open Inventory"))
      panel.add_component(Label(text="Scan the QR code with your phone’s camera, or open the link below."))
    except Exception:
      panel.add_component(Label(text="Open the link below on your phone or tablet."))

    panel.add_component(Link(text="Open live Inventory", url=url))
    panel.add_component(Label(text="iPhone and iPad", bold=True))
    panel.add_component(Label(text="In Safari, tap Share → Add to Home Screen. "
                                   "Leave Open as Web App on if shown, then tap Add."))
    panel.add_component(Label(text="Android", bold=True))
    panel.add_component(Label(text="In Chrome, tap ⋮ → Add to Home screen. "
                                   "If prompted, choose Install or Create shortcut."))
    panel.add_component(Label(text="Use the Inventory icon to open this same app and sign in as usual. "
                                   "No extra app is required."))
    alert(panel, title="Inventory on your phone", buttons=[("Done", None)])

  def machform_integration_click(self, **event_args):
    try:
      settings = anvil.server.call('get_machform_webhook_settings')
    except Exception:
      Notification("Unable to load MachForm settings.", style="danger").show()
      return

    panel = LinearPanel()
    panel.add_component(Label(text="In MachForm, open Notifications → Send Form Data to Another Website. "
                                   "Paste the URL for that form and send the submission fields. "
                                   "Anvil saves them in the MachForm inbox."))
    panel.add_component(Label(text="The MachForm admin must add the webhook credential "
                                   "as the X-MachForm-Token header or webhook_token POST field."))
    if not settings['enabled']:
      panel.add_component(Label(text="Inbox disabled. Set machform_webhook_secret in Anvil App Secrets."))

    for form_id, url in settings['urls']:
      button = Button(text=f"Copy URL for form {form_id}", icon="fa:clipboard")

      def copy_url(url=url, **event_args):
        try:
          await_promise(window.navigator.clipboard.writeText(url))
          Notification("Webhook URL copied.", style="success").show()
        except Exception:
          alert(TextBox(text=url), title="Copy webhook URL")

      button.set_event_handler('click', copy_url)
      panel.add_component(button)

    alert(panel, title="MachForm Integration", large=True)

  def file_loader_1_change(self, file, **event_args):
    """Import Excel file with chunked import options"""
    if file:
      # Ask user which import mode they want
      mode = alert(
        content="Choose import strategy:",
        title="Import Mode",
        buttons=[
          ("Quick (Calcs + Small Summaries)", 'quick'),
          ("Main Summary Only (2025-Summary)", 'main_summary'),
          ("Full Import (May Timeout)", 'full'),
          ("Cancel", None)
        ],
        large=True
      )

      if not mode:
        return  # User cancelled

      loading_notification = None
      try:
        # Show loading notification
        mode_text = {
          'quick': 'Quick import (calcs + small summaries)',
          'main_summary': 'Main summary (2025-Summary only)',
          'full': 'Full import (all sheets)'
        }.get(mode, mode)

        loading_notification = Notification(
          f"📥 {mode_text}... Please wait...", 
          style="info", 
          timeout=None
        )
        loading_notification.show()

        # Call server with selected mode
        result = anvil.server.call('process_excel_import', file, mode)

        # Hide loading notification
        if loading_notification:
          loading_notification.hide()
          loading_notification = None

        # Show results
        if result.get('success'):
          changes = result['changes']
          summary = "\n".join(
            f"{name.replace('_', ' ').title()}: {counts['add']} new, {counts['update']} updates"
            for name, counts in changes.items()
          )
          warnings = result['stats']['warnings']
          if warnings:
            summary += "\n\nWarnings:\n" + "\n".join(warnings[:8])
            if len(warnings) > 8:
              summary += f"\n{len(warnings) - 8} additional warnings."
          if not any(any(counts.values()) for counts in changes.values()):
            alert(summary, title="No changes to import")
            return
          if not alert(summary + "\n\nExisting rows will be kept.", title="Review import",
                       buttons=[("Apply changes", True), ("Cancel", False)]):
            return
          result = anvil.server.call('process_excel_import', file, mode, result['confirmation'])
        if result.get('success'):
          stats = result['stats']
          mode_used = result.get('import_mode', 'unknown')

          msg = f"✅ Import Complete ({mode_used} mode)!\n\n"
          msg += f"📊 Validated {result['total_items']} source rows:\n\n"

          if stats['office_calcs'] > 0:
            msg += f"  • Office Calcs: {stats['office_calcs']}\n"
          if stats['center_calcs'] > 0:
            msg += f"  • Center Calcs: {stats['center_calcs']}\n"
          if stats['summary_2025'] > 0:
            msg += f"  • Summary 2025: {stats['summary_2025']}\n"
          if stats['inventory_summary_office'] > 0:
            msg += f"  • Summary Office: {stats['inventory_summary_office']}\n"
          if stats['inventory_summary_center'] > 0:
            msg += f"  • Summary Center: {stats['inventory_summary_center']}\n"
          if stats['inventory_summary_internal'] > 0:
            msg += f"  • Summary Internal: {stats['inventory_summary_internal']}\n"

          if stats['warnings']:
            msg += f"\n⚠️ {len(stats['warnings'])} warnings"
          if stats['errors']:
            msg += f"\n❌ {len(stats['errors'])} errors"

          # Suggest next steps if not full import
          if mode_used == 'quick':
            msg += "\n\n💡 Next: Run 'Main Summary Only' to import 2025-Summary sheet"
          elif mode_used == 'main_summary':
            msg += "\n\n✅ Import complete! If you need calcs/other summaries, run 'Quick' import"

          alert(msg, title="Import Complete", large=True)

        else:
          alert(f"❌ Import failed: {result.get('error', 'Unknown error')}", title="Import Failed")

      except anvil.server.TimeoutError:
        if loading_notification:
          loading_notification.hide()
        alert(
          "⏱️ Import timed out.\n\n"
          "Try using 'Quick' mode first, then 'Main Summary Only' mode.\n"
          "This splits the import into two faster passes.",
          title="Timeout",
          large=True
        )

      except Exception as e:
        if loading_notification:
          loading_notification.hide()
        print(f"❌ Error in file_loader_1_change: {e}")
        alert(f"❌ Import error: {str(e)}", title="Error")

    else:
      Notification("Please select a file to upload.", style="warning").show()

  def btn_clear_inventory_click(self, **event_args):
    """Clear all inventory data"""
    if confirm("Are you sure you want to clear ALL inventory data?"):
      try:
        anvil.server.call('clear_inventory')
        Notification("✅ Inventory cleared successfully.", style="success", timeout=3).show()
      except Exception as e:
        print(f"❌ Error clearing inventory: {e}")
        Notification(f"❌ Error clearing inventory: {str(e)}", style="danger", timeout=5).show()

  def link_audit_logs_click(self, **event_args):
    get_open_form().show_audit_logs()

  def machform_inbox_click(self, **event_args):
    get_open_form().show_machform_inbox()


  def stock_count_setup_click(self, **event_args):
    try:
      setup = anvil.server.call('get_stock_count_setup')
    except Exception as error:
      alert(f"Could not load Stock Count Setup: {error}")
      return
    panel = LinearPanel()
    panel.add_component(Label(text="Choose how often items are due for a physical count. "
                                   "The schedule applies to all departments."))
    interval = DropDown(items=[(f"Every {days} days", days) for days in setup['options']],
                        selected_value=setup['interval_days'])
    panel.add_component(interval)
    if not alert(panel, title="Stock Count Setup", buttons=[('Save schedule', True), ('Cancel', False)]):
      return
    try:
      anvil.server.call('save_stock_count_setup', interval.selected_value)
    except Exception as error:
      alert(f"Could not save the schedule: {error}")
      return
    Notification(f"Stock counts are due every {interval.selected_value} days.", style='success').show()
    get_open_form().refresh_task_counts()


  def user_approvals_click(self, **event_args):
    get_open_form().show_user_approvals()
