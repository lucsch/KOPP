import gettext
import os
from datetime import date, datetime

import wx
import wx.aui
import wx.dataview
import wx.svg

from kopp.bitmaps import BitmapGeneral
from kopp.database import ProjectDatabase
from kopp.database_model import Records, Tags, Tagsmix
from kopp.frameabout import FrameAbout
from kopp.framecalculator import FrameCalculator
from kopp.framegraph import FrameGraph
from kopp.frameinfo import FrameInfo
from kopp.framemainlist import FrameMainListView
from kopp.framerecord import FrameRecord
from kopp.framesettings import FrameSettings
from kopp.framesupport import FrameSupport
from kopp.record_totals import (
    RecordCumulativeTotalsCalculator,
    RecordTotals,
    RecordTotalsCalculator,
)
from kopp.timeconverter import TimeConverter
from kopp.version import COMMIT_NUMBER, PROG_NAME, VERSION_MAJOR_MINOR
from kopp.xlsx_exporter import XlsxExporter

_ = gettext.gettext


class FrameMain(wx.Frame):
    def __init__(self, parent):
        wx.Frame.__init__(
            self,
            parent,
            id=wx.ID_ANY,
            title=PROG_NAME,
            pos=wx.DefaultPosition,
            size=wx.Size(1000, 600),
            style=wx.DEFAULT_FRAME_STYLE | wx.TAB_TRAVERSAL,
        )

        self.m_support_windows = []
        self.m_status_bar = self.CreateStatusBar(3, wx.STB_DEFAULT_STYLE, wx.ID_ANY)
        self.m_status_bar.SetStatusWidths([200, -1, 150])
        self.SetStatusBarPane(-1)
        self.m_status_bar.SetStatusText(f"version {VERSION_MAJOR_MINOR}.{COMMIT_NUMBER}", 2)

        self._create_menubar()
        self._create_toolbar()
        self._create_controls()

        # set titlebar icon
        icon = wx.Icon()
        icon_size = wx.Size(16, 16)
        bmp_main = wx.svg.SVGimage.CreateFromBytes(BitmapGeneral.ICON_MAIN.encode("utf-8")).ConvertToScaledBitmap(
            icon_size
        )
        icon.CopyFromBitmap(bmp_main)
        self.SetIcon(icon)

        self.m_prj_database = ProjectDatabase()
        self.m_prj_modified = False
        self.m_prj_in_memory = False
        self.m_config = wx.FileConfig(PROG_NAME)

        self.Bind(wx.EVT_MENU, self.on_new_project, id=self.m_menui_file_new.GetId())
        self.Bind(wx.EVT_MENU, self.on_open_project, id=self.m_menui_file_open.GetId())
        self.Bind(wx.EVT_MENU, self.on_save_project, id=self.m_menui_file_save.GetId())
        self.Bind(wx.EVT_MENU, self.on_add_record, id=self.m_menui_rec_add.GetId())
        self.Bind(wx.EVT_MENU, self.on_edit_record, id=self.m_menui_rec_edit.GetId())
        self.Bind(wx.EVT_MENU, self.on_delete_record, id=self.m_menui_rec_delete.GetId())
        self.Bind(wx.EVT_MENU, self.on_export_xlsx, id=self.m_menui_rec_export_xlsx.GetId())
        self.Bind(wx.EVT_MENU, self.on_view_info, id=self.m_menui_view_info.GetId())
        self.Bind(wx.EVT_MENU, self.on_view_graph, id=self.m_menui_view_graph.GetId())
        self.Bind(wx.EVT_MENU, self.on_new_support_window, id=self.m_menui_new_support_window.GetId())
        self.Bind(wx.EVT_MENU, self.on_about, id=self.m_menui_help_about.GetId())
        self.Bind(wx.EVT_MENU, self.on_website, id=self.m_menui_help_web.GetId())
        self.Bind(wx.EVT_MENU, self.on_settings, id=self.m_menui_settings.GetId())
        self.Bind(wx.EVT_MENU, self.on_calculator, id=self.m_menui_calculator.GetId())
        self.Bind(wx.aui.EVT_AUI_PANE_CLOSE, self.on_pane_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.m_list.Bind(wx.dataview.EVT_DATAVIEW_ITEM_ACTIVATED, self.on_list_item_activated)
        self.m_list.Bind(wx.dataview.EVT_DATAVIEW_SELECTION_CHANGED, self.on_list_selection_changed)
        self.m_ctrl_search.Bind(wx.EVT_TEXT, self.on_search)
        self.m_ctrl_search.Bind(wx.EVT_TEXT_ENTER, self.on_search)
        self.m_ctrl_search.Bind(wx.EVT_SEARCHCTRL_SEARCH_BTN, self.on_search)
        self.m_ctrl_search.Bind(wx.EVT_SEARCHCTRL_CANCEL_BTN, self.on_search)

        # open a new project or load the last one depending on the config
        auto_load_project = self.m_config.Read("auto_load_project", "")
        if auto_load_project != "" and os.path.exists(auto_load_project):
            self.open_project(auto_load_project)
        else:
            self.on_new_project(None)

    def on_new_project(self, event):
        self.m_prj_database.new_project()
        self.m_list.DeleteAllItems()
        self._update_info_window()
        self._update_graph_window()
        self.m_status_bar.SetStatusText(wx.EmptyString, 1)
        self.m_prj_modified = False
        self.m_prj_in_memory = True

    def on_open_project(self, event):
        with wx.FileDialog(
            self,
            _("Open Project"),
            defaultDir="",
            defaultFile="",
            wildcard="Kopp project files (*.kdb)|*.kdb|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            filename = dlg.GetPath()
            self.open_project(filename)

    def open_project(self, filename: str):
        if not self.m_prj_database.open_project(filename):
            wx.MessageBox(_("Failed to open project {}").format(filename), _("Error"), wx.OK | wx.ICON_ERROR)
            return
        self.m_status_bar.SetStatusText(filename, 1)
        self._reload_records_list()
        self._update_info_window()
        self._update_graph_window()
        self.m_prj_modified = False
        self.m_prj_in_memory = False

    def on_save_project(self, event):
        default_dir = ""
        default_file = "project.kdb"

        if self.m_prj_database.database_filename:
            default_dir = os.path.dirname(self.m_prj_database.database_filename)
            default_file = os.path.basename(self.m_prj_database.database_filename)

        with wx.FileDialog(
            self,
            _("Save Project"),
            defaultDir=default_dir,
            defaultFile=default_file,
            wildcard="Kopp project files (*.kdb)|*.kdb|All files (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as fileDialog:
            if fileDialog.ShowModal() != wx.ID_OK:
                return
            filename = fileDialog.GetPath()

            # do not save the project on the same file (endless loop)
            if self.m_prj_database.database_filename == filename:
                wx.LogMessage(_("Project already saved to {}").format(filename))
                return

            if not self.m_prj_database.save_project(filename):
                wx.MessageBox(_("Failed to save project {}").format(filename), _("Error"), wx.OK | wx.ICON_ERROR)
                return
            self.open_project(filename)

    def on_add_record(self, event):
        frame = FrameRecord(self)
        frame.data.database_handle = self.m_prj_database.database
        frame.TransferDataToWindow()
        if frame.ShowModal() == wx.ID_CANCEL:
            return
        frame.TransferDataFromWindow()

        self._save_record_data(frame.data)
        self._reload_records_list()
        self._update_info_window()
        self._update_graph_window()
        self.m_prj_modified = True

    def on_edit_record(self, event):
        selection = self._get_selected_record()
        if not selection:
            return

        _row, record = selection
        frame = FrameRecord(self)
        frame.data.database_handle = self.m_prj_database.database
        frame.data.date = self._datetime_to_wx_date(record.date)
        frame.data.hr_done = record.hr_base or 0
        frame.data.hr_increased = record.hr_maj or 0
        frame.data.a_total = record.annual or 0
        frame.data.piquet_total = record.piquet or 0
        frame.data.vac_total = record.vac or 0
        frame.data.comment = record.comment or ""
        frame.data.tags_id = [
            tag_mix.tag.id for tag_mix in Tagsmix.select(Tagsmix, Tags).join(Tags).where(Tagsmix.record == record)
        ]
        frame.TransferDataToWindow()

        if frame.ShowModal() == wx.ID_CANCEL:
            return
        frame.TransferDataFromWindow()

        self._save_record_data(frame.data, record)
        self._reload_records_list()
        self._update_info_window()
        self._update_graph_window()
        self.m_prj_modified = True

    def on_delete_record(self, event):
        selection = self._get_selected_record()
        if not selection:
            return

        row, record = selection
        with self.m_prj_database.database.db.atomic():
            Tagsmix.delete().where(Tagsmix.record == record).execute()
            record.delete_instance()

        self.m_list.DeleteItem(row)
        self._update_info_window()
        self._update_graph_window()
        self.m_prj_modified = True

    def on_export_xlsx(self, event):
        rows = self._xlsx_export_rows()
        if not rows:
            wx.LogWarning(_("No records to export."))
            return

        with wx.FileDialog(
            self,
            _("Export to xlsx"),
            defaultDir="",
            defaultFile="records.xlsx",
            wildcard="Excel workbook (*.xlsx)|*.xlsx",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return

            filename = dlg.GetPath()
            if not filename.lower().endswith(".xlsx"):
                filename += ".xlsx"

            try:
                XlsxExporter.export(filename, rows)
            except OSError as error:
                wx.LogError(_("Failed to export to {}: {}").format(filename, error))
                return

        wx.LogMessage(_("Exported to {}").format(filename))

    def _xlsx_export_rows(self):
        return [
            {
                "day": self._weekday_name(record.date),
                "date": record.date.date() if record.date else None,
                "hr": (record.hr_base or 0) + (record.hr_maj or 0),
                "annual": record.annual or 0,
                "piquet": record.piquet or 0,
                "vac": record.vac or 0,
                "tags": self._format_record_tags(record),
                "comment": record.comment or "",
            }
            for record in Records.select().order_by(Records.date, Records.record_id)
        ]

    def on_list_item_activated(self, event):
        self.on_edit_record(event)

    def on_list_selection_changed(self, event):
        self._update_info_window()
        event.Skip()

    def on_search(self, event):
        if event and event.GetEventType() == wx.wxEVT_SEARCHCTRL_CANCEL_BTN:
            self.m_ctrl_search.ChangeValue("")
        self._reload_records_list()
        self._update_info_window()
        if event:
            event.Skip()

    def _get_selected_record(self, show_message=True):
        if self.m_list.GetSelectedItemsCount() != 1:
            if show_message:
                wx.MessageBox(_("Select one record first."), _("Info"), wx.OK | wx.ICON_INFORMATION)
            return None

        row = self.m_list.GetSelectedRow()
        if row == wx.NOT_FOUND:
            if show_message:
                wx.MessageBox(_("Select one record first."), _("Info"), wx.OK | wx.ICON_INFORMATION)
            return None

        record_id = self.m_list.GetItemData(self.m_list.RowToItem(row))
        try:
            return row, Records.get_by_id(record_id)
        except Records.DoesNotExist:
            if show_message:
                wx.MessageBox(_("Selected record no longer exists."), _("Error"), wx.OK | wx.ICON_ERROR)
            self.m_list.DeleteItem(row)
            return None

    def _update_info_window(self):
        if not self.m_prj_database.database:
            self.m_info.update_data(RecordTotals(), _("Selection"), RecordTotals())
            return

        total = RecordTotalsCalculator.all()
        selection = self._get_selected_record(show_message=False)
        if selection:
            _row, record = selection
            selected = RecordTotalsCalculator.until_record_id(record.record_id)
            selected_title = self._format_record_date(record.date)
        else:
            selected = RecordTotals()
            selected_title = _("Selection")

        self.m_info.update_data(selected, selected_title, total)

    def _update_graph_window(self):
        if not self.m_prj_database.database:
            self.m_graph.update_display([])
            return

        self.m_graph.update_display(RecordCumulativeTotalsCalculator.all())

    def _save_record_data(self, data, record=None):
        db_date = self._wx_date_to_datetime(data.date)
        with self.m_prj_database.database.db.atomic():
            if record is None:
                record = Records.create(
                    date=db_date,
                    hr_base=data.hr_done,
                    hr_maj=data.hr_increased,
                    annual=data.a_total,
                    piquet=data.piquet_total,
                    vac=data.vac_total,
                    comment=data.comment,
                )
            else:
                record.date = db_date
                record.hr_base = data.hr_done
                record.hr_maj = data.hr_increased
                record.annual = data.a_total
                record.piquet = data.piquet_total
                record.vac = data.vac_total
                record.comment = data.comment
                record.save()

            Tagsmix.delete().where(Tagsmix.record == record).execute()
            for tag_id in data.tags_id:
                Tagsmix.get_or_create(record=record, tag=tag_id)

        return record

    def _reload_records_list(self):
        self.m_list.DeleteAllItems()
        search_text = self._current_search_text()
        for record in Records.select().order_by(Records.date, Records.record_id):
            if self._record_matches_search(record, search_text):
                self._append_record_to_list(record)

    def _append_record_to_list(self, record):
        self.m_list.AppendItem(self._record_to_list_values(record), record.record_id)

    def _current_search_text(self):
        if not hasattr(self, "m_ctrl_search"):
            return ""
        return self.m_ctrl_search.GetValue().strip().lower()

    def _record_matches_search(self, record, search_text):
        if not search_text:
            return True

        tags = self._format_record_tags(record).lower()
        comment = (record.comment or "").lower()
        return search_text in tags or search_text in comment

    def _update_record_list_row(self, row, record):
        for column, value in enumerate(self._record_to_list_values(record)):
            self.m_list.SetTextValue(value, row, column)
        self.m_list.SetItemData(self.m_list.RowToItem(row), record.record_id)

    def _record_to_list_values(self, record):
        return [
            self._format_record_date(record.date),
            self._format_minutes((record.hr_base or 0) + (record.hr_maj or 0)),
            self._format_minutes(record.annual or 0),
            self._format_minutes(record.piquet or 0),
            self._format_minutes(record.vac or 0),
            self._format_record_tags(record),
            record.comment or "",
        ]

    def _format_record_tags(self, record):
        tags = Tags.select().join(Tagsmix).where(Tagsmix.record == record).order_by(Tags.desc)
        return ", ".join(tag.desc for tag in tags)

    def _format_minutes(self, total_minutes):
        if total_minutes == 0:
            return ""

        sign = "-" if total_minutes < 0 else ""
        hours, minutes = TimeConverter.from_total_minutes(abs(total_minutes))
        return f"{sign}{hours}:{minutes:02d}"

    def _format_record_date(self, value):
        value = self._date_to_datetime(value)
        if not value:
            return ""

        return f"{self._weekday_name(value)} {value.day:02d}.{value.month:02d}.{value.year % 100:02d}"

    def _weekday_name(self, value):
        value = self._date_to_datetime(value)
        if not value:
            return ""

        weekdays = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        return weekdays[value.weekday()]

    def _wx_date_to_datetime(self, value):
        return self._date_to_datetime(value)

    def _date_to_datetime(self, value):
        # Calendar dates stay naive to match database records and Excel exports.
        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime(value.year, value.month, value.day)
        if isinstance(value, wx.DateTime) and value.IsValid():
            return datetime(value.GetYear(), value.GetMonth() + 1, value.GetDay())
        return None

    def _datetime_to_wx_date(self, value):
        if isinstance(value, wx.DateTime):
            return value
        if isinstance(value, datetime):
            return wx.DateTime.FromDMY(value.day, value.month - 1, value.year)
        return None

    def on_about(self, event):
        frame = FrameAbout(self, program_name=PROG_NAME)
        frame.Show()

    def on_website(self, event):
        wx.LaunchDefaultBrowser("https://github.com/lucsch/KOPP")

    def on_calculator(self, event):
        frame = FrameCalculator(self)
        frame.Show()

    def on_settings(self, event):
        my_auto_load_project_path = self.m_config.Read("auto_load_project", "")
        frame = FrameSettings(self)
        frame.m_auto_load_project_path = my_auto_load_project_path
        if frame.ShowModal() != wx.ID_OK:
            return
        self.m_config.Write("auto_load_project", frame.m_auto_load_project_path)

    def on_view_info(self, event):
        pane = self.m_aui_manager.GetPane(self.m_info)
        show_action = not pane.IsShown()
        self.m_menui_view_info.Check(show_action)
        pane.Show(show_action)
        self.m_aui_manager.Update()

    def on_view_graph(self, event):
        pane = self.m_aui_manager.GetPane(self.m_graph)
        show_action = not pane.IsShown()
        self.m_menui_view_graph.Check(show_action)
        pane.Show(show_action)
        self.m_aui_manager.Update()

    def on_new_support_window(self, event):
        # prompt for a name for the new support window
        with wx.TextEntryDialog(self, _("Enter a name for the support window:"), _("New support window"), "") as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            name = dlg.GetValue().strip()
            if not name:
                wx.MessageBox(_("Window name cannot be empty."), _("Info"), wx.OK | wx.ICON_INFORMATION)
                return

        # create and show a non-modal support frame; keep a reference to avoid GC
        frame = FrameSupport(self)
        frame.SetTitle(name)
        self.m_support_windows.append(frame)
        frame.Show()

    def on_pane_close(self, event):
        if event.GetPane().window == self.m_info:
            self.m_menui_view_info.Check(False)
        if event.GetPane().window == self.m_graph:
            self.m_menui_view_graph.Check(False)
        event.Skip()

    def on_close(self, event):
        self.m_aui_manager.UnInit()
        event.Skip()

    def _create_menubar(self):
        self.m_menubar = wx.MenuBar(0)
        self.m_menu_file = wx.Menu()
        self.m_menui_file_new = wx.MenuItem(self.m_menu_file, wx.ID_NEW, _("New"), wx.EmptyString, wx.ITEM_NORMAL)
        self.m_menu_file.Append(self.m_menui_file_new)

        self.m_menui_file_open = wx.MenuItem(
            self.m_menu_file, wx.ID_OPEN, _("Open...") + "\t" + "Ctrl+O", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_file.Append(self.m_menui_file_open)

        self.m_menui_file_save = wx.MenuItem(
            self.m_menu_file, wx.ID_ANY, _("Save as...") + "\t" + "Ctrl+S", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_file.Append(self.m_menui_file_save)

        self.m_menu_file.AppendSeparator()

        self.m_menui_settings = wx.MenuItem(
            self.m_menu_file, wx.ID_ANY, _("Settings...") + "\t" + "Ctrl+,", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_file.Append(self.m_menui_settings)

        self.m_menu_file.AppendSeparator()

        self.m_menui_file_exit = wx.MenuItem(self.m_menu_file, wx.ID_EXIT, _("Quit"), wx.EmptyString, wx.ITEM_NORMAL)
        self.m_menu_file.Append(self.m_menui_file_exit)

        self.m_menubar.Append(self.m_menu_file, _("&File"))

        self.m_menu_rec = wx.Menu()
        self.m_menui_rec_add = wx.MenuItem(
            self.m_menu_rec, wx.ID_ANY, _("Add...") + "\t" + "Ctrl+N", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_rec.Append(self.m_menui_rec_add)

        self.m_menui_rec_delete = wx.MenuItem(self.m_menu_rec, wx.ID_ANY, _("Delete"), wx.EmptyString, wx.ITEM_NORMAL)
        self.m_menu_rec.Append(self.m_menui_rec_delete)

        # No ENTER accelerator: on macOS it would steal the key from text controls in other windows.
        # The record list already handles Enter through EVT_DATAVIEW_ITEM_ACTIVATED.
        self.m_menui_rec_edit = wx.MenuItem(self.m_menu_rec, wx.ID_ANY, _("Edit..."), wx.EmptyString, wx.ITEM_NORMAL)
        self.m_menu_rec.Append(self.m_menui_rec_edit)

        self.m_menu_rec.AppendSeparator()

        self.m_menui_rec_export_xlsx = wx.MenuItem(
            self.m_menu_rec, wx.ID_ANY, _("Export to xlsx..."), wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_rec.Append(self.m_menui_rec_export_xlsx)

        self.m_menubar.Append(self.m_menu_rec, _("Records"))

        self.m_menu_view = wx.Menu()
        self.m_menui_view_info = wx.MenuItem(
            self.m_menu_view, wx.ID_ANY, _("Info window") + "\t" + "Ctrl+I", wx.EmptyString, wx.ITEM_CHECK
        )
        self.m_menu_view.Append(self.m_menui_view_info)
        self.m_menui_view_info.Check(True)

        self.m_menui_view_graph = wx.MenuItem(
            self.m_menu_view, wx.ID_ANY, _("Graph Window...") + "\t" + "Ctrl+G", wx.EmptyString, wx.ITEM_CHECK
        )
        self.m_menu_view.Append(self.m_menui_view_graph)
        self.m_menui_view_graph.Check(True)

        self.m_menu_view.AppendSeparator()

        self.m_menui_new_support_window = wx.MenuItem(
            self.m_menu_view, wx.ID_ANY, _("New support window...") + "\t" + "Ctrl+V", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_view.Append(self.m_menui_new_support_window)

        self.m_menui_calculator = wx.MenuItem(
            self.m_menu_view, wx.ID_ANY, _("Calculator...") + "\t" + "Ctrl+K", wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menu_view.Append(self.m_menui_calculator)

        self.m_menubar.Append(self.m_menu_view, _("View"))

        self.m_menui_help = wx.Menu()
        self.m_menui_help_about = wx.MenuItem(
            self.m_menui_help, wx.ID_ABOUT, _("About"), wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menui_help.Append(self.m_menui_help_about)

        self.m_menui_help_web = wx.MenuItem(
            self.m_menui_help, wx.ID_ANY, _("Website..."), wx.EmptyString, wx.ITEM_NORMAL
        )
        self.m_menui_help.Append(self.m_menui_help_web)

        self.m_menubar.Append(self.m_menui_help, _("Help"))

        self.SetMenuBar(self.m_menubar)

    def _create_toolbar(self):
        # load bitmaps
        bmp_color = "#000000"
        if wx.SystemSettings.GetAppearance().IsDark():
            bmp_color = "#FFFFFF"
        size = wx.Size(24, 24)

        bmp_record_add = wx.svg.SVGimage.CreateFromBytes(
            BitmapGeneral.TOOLBAR_ADD_RECORD.format(bmp_color).encode("utf-8")
        ).ConvertToScaledBitmap(size)
        bmp_graph = wx.svg.SVGimage.CreateFromBytes(
            BitmapGeneral.TOOLBAR_GRAPH.format(bmp_color).encode("utf-8")
        ).ConvertToScaledBitmap(size)
        bmp_stat = wx.svg.SVGimage.CreateFromBytes(
            BitmapGeneral.TOOLBAR_STAT.format(bmp_color).encode("utf-8")
        ).ConvertToScaledBitmap(size)
        bmp_view_import = wx.svg.SVGimage.CreateFromBytes(
            BitmapGeneral.TOOLBAR_VIEW_IMPORT.format(bmp_color).encode("utf-8")
        ).ConvertToScaledBitmap(size)
        bmp_calculator = wx.svg.SVGimage.CreateFromBytes(
            BitmapGeneral.TOOLBAR_CALCULATOR.format(bmp_color).encode("utf-8")
        ).ConvertToScaledBitmap(size)

        # create toolbar
        toolbar_style = wx.TB_HORIZONTAL
        # if platform.system() == "Darwin":
        #     toolbar_style = wx.TB_HORIZONTAL | wx.TB_TEXT
        self.m_toolbar = self.CreateToolBar(toolbar_style, wx.ID_ANY)
        self.m_toolbar.SetToolBitmapSize(wx.Size(24, 24))
        self.m_toolbar.AddTool(self.m_menui_rec_add.GetId(), "Add Record", bmp_record_add, "Add Record")
        self.m_toolbar.AddTool(self.m_menui_view_graph.GetId(), "Graph", bmp_graph, "Graph")
        self.m_toolbar.AddTool(self.m_menui_view_info.GetId(), "Info", bmp_stat, "Info")
        self.m_toolbar.AddTool(self.m_menui_new_support_window.GetId(), "Import", bmp_view_import, "Import")
        self.m_toolbar.AddTool(self.m_menui_calculator.GetId(), "Calculator", bmp_calculator, "Calculator")
        self.m_toolbar.AddStretchableSpace()

        self.m_ctrl_search = wx.SearchCtrl(
            self.m_toolbar, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.Size(300, -1), style=wx.TE_PROCESS_ENTER
        )
        self.m_ctrl_search.ShowSearchButton(True)
        self.m_ctrl_search.ShowCancelButton(True)
        self.m_toolbar.AddControl(self.m_ctrl_search)
        self.m_toolbar.Realize()

    def _create_controls(self):
        self.SetSizeHints(wx.DefaultSize, wx.DefaultSize)

        self.m_aui_manager = wx.aui.AuiManager(self)
        self.m_list = FrameMainListView(self, wx.ID_ANY)
        self.m_info = FrameInfo(self)
        self.m_graph = FrameGraph(self)

        self.m_aui_manager.AddPane(
            self.m_list,
            wx.aui.AuiPaneInfo().Name("records").CenterPane().PaneBorder(False),
        )
        self.m_aui_manager.AddPane(
            self.m_info,
            wx.aui.AuiPaneInfo()
            .Name("info")
            .Caption(_("Info window"))
            .Right()
            .BestSize(wx.Size(300, -1))
            .MinSize(wx.Size(200, -1))
            .CloseButton(True)
            .MaximizeButton(False)
            .PaneBorder(False)
            .Dockable(True),
        )
        self.m_aui_manager.AddPane(
            self.m_graph,
            wx.aui.AuiPaneInfo()
            .Name("graph")
            .Caption(_("Graph"))
            .Bottom()
            .BestSize(wx.Size(-1, 150))
            .MinSize(wx.Size(200, 100))
            .CloseButton(True)
            .MaximizeButton(False)
            .PaneBorder(False)
            .Dockable(True),
        )

        self.m_aui_manager.Update()
        self.Centre(wx.BOTH)
