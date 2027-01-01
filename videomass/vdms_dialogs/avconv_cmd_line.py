# -*- coding: UTF-8 -*-
"""
Name: avconv_cmd_line.py
Purpose: Shows the output raw command lines.
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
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

import re

import wx

from videomass.vdms_utils.widget_utils import NormalTransientPopup, set_widget_font


class Raw_Cmd_Line(wx.Dialog):
    """
    This class represents a modal dialog box
    to display output command lines.
    """

    def __init__(self, parent, *args):
        """
        `args` class tuple, contain from 0 to 1 items.
        """
        get = wx.GetApp()
        self.appdata = get.appset
        self.colorscheme = self.appdata["colorscheme"]
        self.cmd1 = args[0]
        self.cmd2 = args[1] if len(args) > 1 else ""

        pass_1_lbl = _("First pass command")
        pass_2_lbl = _("Second pass command")

        super().__init__(
            parent,
            wx.ID_ANY,
            _("Videomass - RAW Commands"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        size_base = wx.BoxSizer(wx.VERTICAL)

        boxshow = wx.BoxSizer(wx.HORIZONTAL)
        size_base.Add(boxshow, 0, wx.ALL, 5)

        btn_quicktip = wx.Button(self, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(self.colorscheme["INFO"]))
        boxshow.Add(btn_quicktip, 0)

        size_base.Add((0, 15), 0)
        labpass1 = wx.StaticText(self, wx.ID_ANY, pass_1_lbl)
        size_base.Add(labpass1, 0, wx.ALL | wx.EXPAND, 5)
        self.pass_1_cmd = wx.TextCtrl(
            self,
            wx.ID_ANY,
            "",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
        )
        size_base.Add(self.pass_1_cmd, 1, wx.ALL | wx.EXPAND, 5)

        size_base.Add((0, 15), 0)
        labpass2 = wx.StaticText(self, wx.ID_ANY, pass_2_lbl)
        size_base.Add(labpass2, 0, wx.ALL | wx.EXPAND, 5)
        self.pass_2_cmd = wx.TextCtrl(
            self,
            wx.ID_ANY,
            "",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
        )
        size_base.Add(self.pass_2_cmd, 1, wx.ALL | wx.EXPAND, 5)
        minsize = (800, 550)

        # ----- confirm buttons section
        btn_close = wx.Button(self, wx.ID_CLOSE, "")
        btngrid = wx.FlexGridSizer(1, 1, 0, 0)
        btngrid.Add(btn_close, 0, wx.LEFT, 5)
        size_base.Add(btngrid, flag=wx.ALL | wx.ALIGN_RIGHT | wx.RIGHT, border=5)

        # ------ Set Layout
        self.SetMinSize(minsize)
        self.SetSizer(size_base)
        self.Fit()
        self.Layout()

        # ----------------------Binder (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)
        self.Bind(wx.EVT_BUTTON, self.on_close, btn_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)  # for caption

        self.textstyle()

    # ------------------------------------------------------------------#

    def textstyle(self):
        """
        Populate TextCtrls
        """
        self.base_font = set_widget_font(self.pass_1_cmd, monospace=True)
        set_widget_font(self.pass_2_cmd, monospace=True)

        backgrnd = self.colorscheme["BACKGRD"]
        foregrnd = self.colorscheme["TXT0"]

        self.pass_1_cmd.SetBackgroundColour(backgrnd)
        self.pass_1_cmd.Clear()
        self.pass_1_cmd.SetDefaultStyle(wx.TextAttr(foregrnd))
        self.pass_1_cmd.AppendText(self.cmd1)

        self.pass_2_cmd.SetBackgroundColour(backgrnd)
        self.pass_2_cmd.Clear()
        self.pass_2_cmd.SetDefaultStyle(wx.TextAttr(foregrnd))
        self.pass_2_cmd.AppendText(self.cmd2)

        self.code_highlight()

    # --------------------------------------------------------------#

    def code_highlight(self):
        """
        Apply syntax highlighting to FFmpeg command lines.
        """
        bold = self.base_font.Bold()

        colours = {
            "green": wx.TextAttr("#37ac37", font=bold),
            "blue": wx.TextAttr("#118db5", font=bold),
            "azure": wx.TextAttr("#8AB8E6", font=bold),
            "DEBUG": wx.TextAttr(self.colorscheme["DEBUG"], font=bold),
            "yellow": wx.TextAttr("#bc8b37", font=bold),
            "violet": wx.TextAttr("#8e44ad", font=bold),
            "orange": wx.TextAttr("#f67400", font=bold),
            "red": wx.TextAttr(wx.RED, font=bold),
            "INFO": wx.TextAttr(self.colorscheme["INFO"], font=bold),
        }

        # Nota: i pattern regex gestiscono i confini senza bisogno di spazi fissi
        keyflags = {
            r"(?:^|\s)(-map(?:_chapters|_metadata)?|verbose)(?=\s|$)": colours["azure"],
            r"(?:^|\s)(-c:[vas](?::\d+)?|-[avsd]n)(?=\s|$)": colours["orange"],
            r"(?:^|\s)(-i)(?=\s|$)": colours["INFO"],
            r"(?:^|\s)(-filter:[va]|-vf|-af)(?=\s|$)": colours["violet"],
            r"\b((?:volume|loudnorm|eq|vidstabdetect|vidstabtransform|nlmeans|hqdn3d|"
            r"w3fdif|yadif|interlace|transpose|crop|scale|setdar|setsar|unsharp)=|info\b)": colours["green"],
            r"(?:^|\s)(-pass|-f\s+null|matroska|null|NUL|warning)(?=\s|$)|"
            r"(\.(?:mkv|mp4|webm|avi|m4v|ogg|wav|mp3|ac3|flac|m4a|aac|opus))(?=[\s\"']|$)": colours["yellow"],
            r"(?:^|\s)(-aspect|-r|-movflags|debug)(?=\s|$)": colours["blue"],
            r"(?:^|\s)(-y|-stats|-hide_banner|-loglevel)(?=\s|$)": colours["DEBUG"],
            r"(<\?>|\berror\b)": colours["red"],
        }

        targets = [(self.pass_1_cmd, self.cmd1)]
        if self.cmd2:
            targets.append((self.pass_2_cmd, self.cmd2))

        for ctrl, cmd in targets:
            for pattern, attr in keyflags.items():
                for match in re.finditer(pattern, cmd):
                    # Trova il primo gruppo che ha effettivamente catturato qualcosa
                    for g in range(1, (match.lastindex or 0) + 1):
                        start, end = match.span(g)
                        if start != -1:
                            ctrl.SetStyle(start, end, attr)
                            break

    # ---------------------Callbacks (event handler)--------------------#

    def on_help(self, event):
        """
        event on button help
        """
        msg = _(
            "The RAW commands reflect the user settings made on\n"
            "AV-Conversions interface and apply only to the individual\n"
            "selected file.\n\n"
            "Please note that using EBU R128 (High-Quality), any <?>\n"
            "markers highlighted in red should be replaced with the\n"
            "values given by the output of the first command."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg)

        # Show the popup right below or above the button
        # depending on available screen space...
        btn = event.GetEventObject()
        pos = btn.ClientToScreen((0, 0))
        sz = btn.GetSize()
        win.Position(pos, (0, sz[1]))

        win.Popup()

    # --------------------------------------------------------------#

    def on_close(self, event):
        """
        Destroy this dialog
        """
        self.Destroy()
        # event.Skip()
