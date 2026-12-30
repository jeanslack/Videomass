# -*- coding: UTF-8 -*-
"""
Name: ffmpeg_conf.py
Purpose: Shows the features of the FFmpeg build configuration
Compatibility: Python >= 3.11, wxPython4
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

import os
from shutil import which

import wx
from pubsub import pub


class FFmpegConf(wx.Dialog):
    """
    Shows a graphical representation of the FFmpeg configuration
    sorted by topic

    """

    def __init__(self, out, FFMPEG_LINK, FFPROBE_LINK, FFPLAY_LINK, OS):
        """
        Closing videomass also close parents window
        """
        get = wx.GetApp()  # get data from bootstrap
        vidicon = get.iconset["videomass"]
        super().__init__(
            None,
            wx.ID_ANY,
            title=_("FFmpeg configuration"),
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
        # -- nb 1
        nb_panel_1 = wx.Panel(notebook, wx.ID_ANY)
        txtinfo = wx.StaticText(nb_panel_1, wx.ID_ANY)
        sizer_tab1 = wx.BoxSizer(wx.VERTICAL)
        sizer_tab1.Add(txtinfo, 1, wx.ALL | wx.EXPAND, 10)
        nb_panel_1.SetSizer(sizer_tab1)
        notebook.AddPage(nb_panel_1, _("Information"))

        # -- nb 2, 3, 4 (Flags)
        flag_tabs = (
            ("others", _("Flags settings")),
            ("enabled", _("Flags enabled")),
            ("disabled", _("Flags disabled")),
        )
        lists = {}
        for key, title_tab in flag_tabs:
            nb_panel = wx.Panel(notebook, wx.ID_ANY)
            lctrl = wx.ListCtrl(
                nb_panel,
                wx.ID_ANY,
                style=wx.LC_REPORT | wx.BORDER_THEME,
            )
            sizer_tab = wx.BoxSizer(wx.VERTICAL)
            sizer_tab.Add(lctrl, 1, wx.ALL | wx.EXPAND, 5)
            nb_panel.SetSizer(sizer_tab)
            notebook.AddPage(nb_panel, title_tab)
            lists[key] = lctrl

        others_opt, enable_opt, disabled_opt = (
            lists["others"],
            lists["enabled"],
            lists["disabled"],
        )
        # -- btns
        button_close = wx.Button(self.panel, wx.ID_CLOSE, "")
        grid_buttons = wx.FlexGridSizer(1, 1, 0, 0)
        grid_buttons.Add(button_close, 0)
        sizer_base.Add(grid_buttons, flag=wx.ALL | wx.ALIGN_RIGHT, border=5)
        # -- set layout
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(vidicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((700, 500))
        others_opt.SetMinSize((700, 400))
        self.panel.SetSizer(sizer_base)
        dlg_sizer = wx.BoxSizer(wx.VERTICAL)
        dlg_sizer.Add(self.panel, 1, wx.EXPAND)
        self.SetSizer(dlg_sizer)
        dlg_sizer.Fit(self)
        self.Layout()

        # ----------------------Properties----------------------#
        others_opt.InsertColumn(0, _("flags"), width=300)
        others_opt.InsertColumn(1, _("options"), width=450)
        enable_opt.SetMinSize((700, 400))
        enable_opt.InsertColumn(0, _("status"), width=300)
        enable_opt.InsertColumn(1, _("options"), width=450)
        disabled_opt.SetMinSize((700, 400))
        disabled_opt.InsertColumn(0, _("status"), width=300)
        disabled_opt.InsertColumn(1, _("options"), width=450)

        # create lists by out:
        info, others, enable, disable = out

        def _check_bin(exe_name: str, link: str, label: str) -> str:
            bin_file = f"{exe_name}.exe" if OS == "Windows" else exe_name
            if which(bin_file) or os.path.exists(link):
                return f"{label}:  {link}"
            not_found = _("not found!")
            return f"{label}:  ...{not_found}"

        ffmpeg = _check_bin("ffmpeg", FFMPEG_LINK, "FFmpeg")
        ffprobe = _check_bin("ffprobe", FFPROBE_LINK, "FFprobe")
        ffplay = _check_bin("ffplay", FFPLAY_LINK, "FFplay")

        path_hdr = _("Path to executables:")
        info_0 = info[0].strip() if len(info) > 0 else ""
        info_1 = info[1].strip() if len(info) > 1 else ""

        # populate txtinfo StaticText output:
        txtinfo.SetLabel(f"\n\n{info_0}\n\n{info_1}\n\n\n{path_hdr}\n- {ffmpeg}\n- {ffprobe}\n- {ffplay}\n")
        txtinfo.Wrap(600)

        # populate others_opt listctrl output:
        if others:
            idx = 0
            for item in others:
                if "=" in item:
                    key, value = item.strip().split("=", 1)
                    others_opt.InsertItem(idx, key)
                    others_opt.SetItem(idx, 1, value)
                    idx += 1

        # populate enable_opt listctrl output:
        if enable:
            lbl_enabled = _("Enabled")
            for idx, item in enumerate(enable):
                enable_opt.InsertItem(idx, lbl_enabled)
                enable_opt.SetItem(idx, 1, item)

        # populate disabled_opt listctrl output:
        if disable:
            lbl_disabled = _("Disabled")
            for idx, item in enumerate(disable):
                disabled_opt.InsertItem(idx, lbl_disabled)
                disabled_opt.SetItem(idx, 1, item)

        # ----------------------Binding (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_close, button_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)

    # ----------------------Event handler (callback)----------------------#

    def on_close(self, event):
        """
        Destroy this window
        """
        pub.sendMessage("DESTROY_ORPHANED_WINDOWS", msg="FFmpegConf")
