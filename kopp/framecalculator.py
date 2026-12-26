import gettext

import wx

from kopp.durationparser import format_duration, sum_durations

_ = gettext.gettext


class FrameCalculator(wx.Dialog):
    def __init__(self, parent):
        wx.Dialog.__init__(
            self,
            parent,
            id=wx.ID_ANY,
            title=_("Calculator"),
            pos=wx.DefaultPosition,
            size=wx.DefaultSize,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        self._create_controls()
        self.m_ctrl_entries.Bind(wx.EVT_TEXT, self.on_update_results)
        self._update_results()
        self.m_ctrl_entries.SetFocus()

    def on_update_results(self, event):
        self._update_results()
        event.Skip()

    def _update_results(self):
        result = sum_durations(self.m_ctrl_entries.GetValue())
        self.m_ctrl_total.ChangeValue(format_duration(result.total_minutes))

        if result.invalid_lines:
            lines = ", ".join(str(number) for number in result.invalid_lines)
            status = _("Ignored, not recognized: line(s) {}").format(lines)
        else:
            status = _("Entries: {}").format(result.count)
        self.m_ctrl_status.SetLabel(status)

    def _create_controls(self):
        sizer = wx.BoxSizer(wx.VERTICAL)

        help_text = wx.StaticText(self, wx.ID_ANY, _("One duration per line (8:30, -1:15, 2h30, 45m)"))
        sizer.Add(help_text, 0, wx.ALL, 5)

        self.m_ctrl_entries = wx.TextCtrl(self, wx.ID_ANY, size=wx.Size(350, 200), style=wx.TE_MULTILINE)
        sizer.Add(self.m_ctrl_entries, 1, wx.ALL | wx.EXPAND, 5)

        self.m_ctrl_status = wx.StaticText(self, wx.ID_ANY, style=wx.ST_NO_AUTORESIZE | wx.ST_ELLIPSIZE_END)
        sizer.Add(self.m_ctrl_status, 0, wx.ALL | wx.EXPAND, 5)

        total_sizer = wx.BoxSizer(wx.HORIZONTAL)
        total_label = wx.StaticText(self, wx.ID_ANY, _("Total (H:M)"))
        total_sizer.Add(total_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.m_ctrl_total = wx.TextCtrl(self, wx.ID_ANY, style=wx.TE_READONLY)
        total_sizer.Add(self.m_ctrl_total, 1, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        sizer.Add(total_sizer, 0, wx.EXPAND)

        button_sizer = wx.StdDialogButtonSizer()
        button_sizer.AddButton(wx.Button(self, wx.ID_OK))
        button_sizer.Realize()
        sizer.Add(button_sizer, 0, wx.ALL | wx.EXPAND, 5)

        self.SetSizerAndFit(sizer)
        self.Centre(wx.BOTH)
