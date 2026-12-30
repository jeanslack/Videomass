# -*- coding: UTF-8 -*-
"""
Name: ffmpeg_formats.py
Purpose: Show the available formats on the FFmpeg
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.30.2026
Code checker: ruff

This file is part of Videomass.

   Videomass is free software: you can redistribute it and/or modify
   it under the terms of the GNU General Public License as published by
   the Free Software Foundation, either version 3 of the License, or
   (at your option) any later version.

   Videomass is distributed in the hope that it will be useful,
   but WITHOUT ANY WARRANTY; without even the implied warranty of
   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
   GNU General Public License for more details.

   You should have received a copy of the GNU General Public License
   along with Videomass.  If not, see <http://www.gnu.org/licenses/>.
"""

import wx
from pubsub import pub


class FFmpegFormats(wx.Dialog):
    """
    It shows a dialog box with a pretty kind of GUI to view
    the formats available on FFmpeg

    """

    def __init__(self, dict_formats):
        """
        Closing videomass also close parents window
        """
        get = wx.GetApp()  # get data from bootstrap
        vidicon = get.iconset["videomass"]
        super().__init__(
            None,
            wx.ID_ANY,
            title=_("FFmpeg file formats"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.DIALOG_NO_PARENT,
        )
        # add panel
        self.panel = wx.Panel(
            self,
            wx.ID_ANY,
            style=wx.TAB_TRAVERSAL | wx.BORDER_THEME,
        )
        sizer_base = wx.BoxSizer(wx.VERTICAL)
        notebook = wx.Notebook(self.panel, wx.ID_ANY)
        sizer_base.Add(notebook, 1, wx.ALL | wx.EXPAND, 5)

        flag_tabs = (
            ("demux", _("Demuxing only")),
            ("mux", _("Muxing only")),
            ("demux/mux", _("Demuxing/Muxing support")),
        )
        col_fmt = _("supported formats")
        col_desc = _("description")
        lists = {}

        for key, title_tab in flag_tabs:
            nb_panel = wx.Panel(notebook, wx.ID_ANY)
            lctrl = wx.ListCtrl(
                nb_panel,
                wx.ID_ANY,
                style=wx.LC_REPORT | wx.BORDER_THEME,
            )
            lctrl.InsertColumn(0, col_fmt, width=180)
            lctrl.InsertColumn(1, col_desc, width=450)

            sizer_tab = wx.BoxSizer(wx.VERTICAL)
            sizer_tab.Add(lctrl, 1, wx.ALL | wx.EXPAND, 5)
            nb_panel.SetSizer(sizer_tab)
            notebook.AddPage(nb_panel, title_tab)
            lists[key] = lctrl

        dmx, mx, dmx_mx = (
            lists["demux"],
            lists["mux"],
            lists["demux/mux"],
        )

        # ----- btns
        button_close = wx.Button(self.panel, wx.ID_CLOSE, "")
        grid_buttons = wx.GridSizer(1, 1, 0, 0)
        grid_buttons.Add(button_close, 0, wx.ALL, 5)
        sizer_base.Add(grid_buttons, flag=wx.ALIGN_RIGHT)

        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(vidicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((680, 450))
        dmx.SetMinSize((650, 350))

        self.panel.SetSizer(sizer_base)
        dlg_sizer = wx.BoxSizer(wx.VERTICAL)
        dlg_sizer.Add(self.panel, 1, wx.EXPAND)
        self.SetSizer(dlg_sizer)
        dlg_sizer.Fit(self)
        self.Layout()

        # populate listctrls output:
        formats_map = (
            (dmx, dict_formats.get("Demuxing Supported")),
            (mx, dict_formats.get("Muxing Supported")),
            (dmx_mx, dict_formats.get("Mux/Demux Supported")),
        )

        for lctrl, items in formats_map:
            if not items:
                continue
            for idx, line in enumerate(items):
                parts = line.split(None, 1)
                if not parts:
                    continue
                key = parts[0]
                value = parts[1] if len(parts) > 1 else ""
                lctrl.InsertItem(idx, key)
                lctrl.SetItem(idx, 1, value)

        # ----------------------Binding (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_close, button_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)  # controlla la chiusura (x)

    # ----------------------Event handler (callback)----------------------#

    def on_close(self, event):
        """
        Destroy this window
        """
        pub.sendMessage("DESTROY_ORPHANED_WINDOWS", msg="FFmpegFormats")
