# -*- coding: UTF-8 -*-
"""
Name: ffmpeg_codecs.py
Purpose: Dialog to show the available decoders/encoders on the FFmpeg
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


class FFmpegCodecs(wx.Dialog):
    """
    It shows a dialog box with a pretty kind of GUI to view
    the encoders and decoders available on FFmpeg
    """

    def __init__(self, dict_decoders, option):
        """
        Closing videomass also close parents window
        """
        self.option = option
        if self.option == "-encoders":
            title = _("FFmpeg encoders")
            header = _("supported encoders")
        else:
            title = _("FFmpeg decoders")
            header = _("supported decoders")
        get = wx.GetApp()  # get data from bootstrap
        vidicon = get.iconset["videomass"]

        super().__init__(
            None,
            wx.ID_ANY,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.DIALOG_NO_PARENT,
        )
        # add panel
        self.panel = wx.Panel(
            self,
            wx.ID_ANY,
            style=wx.TAB_TRAVERSAL | wx.BORDER_THEME,
        )
        sizer_base = wx.BoxSizer(wx.VERTICAL)
        notebook = wx.Notebook(
            self.panel,
            wx.ID_ANY,
        )
        sizer_base.Add(notebook, 1, wx.ALL | wx.EXPAND, 5)

        lists = {}
        tabs = (
            ("video", _("Video")),
            ("audio", _("Audio")),
            ("subtitle", _("Subtitle")),
        )
        for key, label in tabs:
            nb_panel = wx.Panel(notebook, wx.ID_ANY)
            lctrl = wx.ListCtrl(
                nb_panel,
                wx.ID_ANY,
                style=wx.LC_REPORT | wx.BORDER_THEME,
            )
            sizer_tab = wx.BoxSizer(wx.VERTICAL)
            sizer_tab.Add(lctrl, 1, wx.ALL | wx.EXPAND, 5)
            nb_panel.SetSizer(sizer_tab)
            notebook.AddPage(nb_panel, label)
            lists[key] = lctrl

        vid, aud, sub = lists["video"], lists["audio"], lists["subtitle"]

        # ----- text
        stext = wx.StaticText(self.panel, wx.ID_ANY, "")
        sizer_base.Add(stext, 0, wx.ALL | wx.EXPAND, 5)
        # ----- btns
        button_close = wx.Button(self.panel, wx.ID_CLOSE, "")
        grid_buttons = wx.GridSizer(1, 1, 0, 0)
        grid_buttons.Add(button_close, 0)
        sizer_base.Add(grid_buttons, flag=wx.ALL | wx.ALIGN_RIGHT, border=5)

        # ----------------------Properties----------------------#
        columns = (
            (header, 200),
            ("F", 40),
            ("S", 40),
            ("X", 40),
            ("B", 40),
            ("D", 40),
            (_("description"), 450),
        )
        tabs_data = (
            (vid, dict_decoders.get("Video")),
            (aud, dict_decoders.get("Audio")),
            (sub, dict_decoders.get("Subtitle")),
        )

        for lctrl, codlist in tabs_data:
            for col_idx, (col_title, col_width) in enumerate(columns):
                lctrl.InsertColumn(col_idx, col_title, width=col_width)

            if not codlist:
                continue

            for idx, line in enumerate(codlist):
                # Formato output FFmpeg: " VFSXBD nome_codec   Descrizione..."
                flags = line[1:6]
                parts = line[6:].split(None, 1)
                codec_name = parts[0] if parts else ""
                desc = parts[1] if len(parts) > 1 else ""

                lctrl.InsertItem(idx, codec_name)
                for flag_idx, flag_char in enumerate(("F", "S", "X", "B", "D"), start=1):
                    if flags[flag_idx - 1] == flag_char:
                        lctrl.SetItem(idx, flag_idx, "YES")
                lctrl.SetItem(idx, 6, desc)

        leg = (
            "F = frame-level multithreading\n"
            "S = slice-level multithreading\n"
            "X = Codec is experimental\n"
            "B = Supports draw_horiz_band\n"
            "D = Supports direct rendering method 1"
        )
        stext.SetLabel(leg)

        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(vidicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((750, 500))
        vid.SetMinSize((700, 300))

        self.panel.SetSizer(sizer_base)
        dlg_sizer = wx.BoxSizer(wx.VERTICAL)
        dlg_sizer.Add(self.panel, 1, wx.EXPAND)
        self.SetSizer(dlg_sizer)
        dlg_sizer.Fit(self)
        self.Layout()

        # ----------------------Binding (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_close, button_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)

    def on_close(self, event):
        """
        Destroy this window
        """
        if self.option == "-encoders":
            pub.sendMessage("DESTROY_ORPHANED_WINDOWS", msg="FFmpegCodecs")

        elif self.option == "-decoders":
            pub.sendMessage("DESTROY_ORPHANED_WINDOWS", msg="FFmpegDecoders")
