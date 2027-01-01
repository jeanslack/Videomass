# -*- coding: UTF-8 -*-
"""
Name: shownormlist.py
Purpose: Show audio volume data list (PEAK/RMS only)
Compatibility: Python >= 3.11, wxPython4
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Nov.01.2026
Code checker: flake8, pylint, ruff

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

from videomass.vdms_utils.widget_utils import NormalTransientPopup, set_widget_font


class AudioVolNormal(wx.Dialog):
    """
    It shows the target volume offset and the volume
    result obtained from the audio normalization process,
    as well as some statistics given by the volumedetect
    command.
    """

    def __init__(self, parent, title, data, OS):
        """
        data contains volume list per-track.
        """
        get = wx.GetApp()  # get data from bootstrap
        vidicon = get.iconset["videomass"]
        if get.appset["IS_DARK_THEME"] is True:
            self.red = "#600E0D"
            self.yellow = "#66640A"
            self.blue = "#174573"
            self.foregroundcolor = "#FFFFFF"
        elif get.appset["IS_DARK_THEME"] is False:
            self.red = "#FF3348"
            self.yellow = "#E6D039"
            self.blue = "#3BBBE6"
            self.foregroundcolor = "#050505"

        super().__init__(
            parent,
            wx.ID_ANY,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.panel = wx.Panel(
            self,
            wx.ID_ANY,
            style=wx.TAB_TRAVERSAL | wx.BORDER_THEME,
        )
        normlist = wx.ListCtrl(
            self.panel,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.BORDER_THEME,
        )
        normlist.SetMinSize((850, 250))
        normlist.InsertColumn(0, _("File name"), width=300)
        normlist.InsertColumn(1, _("Max volume dBFS"), width=150)
        normlist.InsertColumn(2, _("Mean volume dBFS"), width=150)
        normlist.InsertColumn(3, _("Offset dBFS"), width=100)
        normlist.InsertColumn(4, _("Result dBFS"), width=120)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(normlist, 1, wx.EXPAND | wx.ALL, 5)
        descript = wx.StaticText(self.panel, wx.ID_ANY, _("Post-normalization references:"))
        sizer.Add(descript, 0, wx.ALL, 10)
        grid_list = wx.FlexGridSizer(1, 6, 0, 0)
        sizer.Add(grid_list, 0, wx.ALL, 5)

        # Configurazione: (name, colore_sfondo, testo_etichetta)
        legend_items = [
            ("RED", self.red, _("=  Clipped peaks")),
            ("BLUE", self.blue, _("=  No changes")),
            ("YELLOW", self.yellow, _("=  Below max peak")),
        ]
        for name, bg_color, label_text in legend_items:
            btn = wx.Button(self.panel, wx.ID_ANY, _("?"), size=(40, -1), name=name)
            btn.SetBackgroundColour(wx.Colour(bg_color))
            set_widget_font(btn, bold=True, fg_color=self.foregroundcolor)
            btn.Bind(wx.EVT_BUTTON, self.on_btn_colours)
            grid_list.Add(btn, 1, wx.ALL, 5)

            txt = wx.StaticText(self.panel, wx.ID_ANY, label_text)
            set_widget_font(txt, size_prop=(10, 8))
            grid_list.Add(
                txt,
                1,
                wx.ALL | wx.ALIGN_CENTER_VERTICAL | wx.ALIGN_CENTER_HORIZONTAL,
                5,
            )
        # bottm btns
        gridbtn = wx.GridSizer(1, 1, 0, 0)
        sizer.Add(gridbtn, flag=wx.ALIGN_RIGHT | wx.RIGHT, border=0)
        btn_ok = wx.Button(self.panel, wx.ID_OK, "")
        gridbtn.Add(btn_ok, 1, wx.ALL, 5)

        # ----------------------Properties----------------------#
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(vidicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((850, 400))
        self.panel.SetSizer(sizer)
        sizer.Fit(self)
        self.Layout()

        set_widget_font(normlist, monospace=True, size_mono=(12, 10))
        set_widget_font(descript, bold=True, size_prop=(14, 12))

        # ----------------------Binding (EVT)------------------------#
        self.Bind(wx.EVT_BUTTON, self.on_ok, btn_ok)
        self.Bind(wx.EVT_CLOSE, self.on_ok)  # controlla la chiusura (x)

        for index, items in enumerate(data):
            normlist.InsertItem(index, items[0])
            normlist.SetItem(index, 1, items[1])
            normlist.SetItem(index, 2, items[2])
            normlist.SetItem(index, 3, items[3])
            normlist.SetItem(index, 4, items[4])

            max_vol = float(items[1])
            offset = float(items[3])
            result = float(items[4])

            if title == _("RMS-based volume statistics"):
                if result > 0.0:  # clipped
                    normlist.SetItemBackgroundColour(index, self.red)
                    normlist.SetItemTextColour(index, self.foregroundcolor)
                elif result < max_vol:  # target below max peak
                    normlist.SetItemBackgroundColour(index, self.yellow)
                    normlist.SetItemTextColour(index, self.foregroundcolor)
                elif offset == 0.0:  # no changes
                    normlist.SetItemBackgroundColour(index, self.blue)
                    normlist.SetItemTextColour(index, self.foregroundcolor)

            elif title == _("PEAK-based volume statistics"):
                if result == max_vol:  # no changes
                    normlist.SetItemBackgroundColour(index, self.blue)
                    normlist.SetItemTextColour(index, self.foregroundcolor)
                elif result < max_vol:  # target below max peak
                    normlist.SetItemBackgroundColour(index, self.yellow)
                    normlist.SetItemTextColour(index, self.foregroundcolor)

    def on_btn_colours(self, event):
        """Button Events"""
        obj = event.GetEventObject()
        info_map = {
            "RED": (
                _(
                    "...It means the resulting audio will be clipped,\n"
                    "because its volume is higher than the maximum 0 db\n"
                    "level. This results in data loss and the audio may\n"
                    "sound distorted."
                ),
                self.red,
            ),
            "BLUE": (
                _("...It means the resulting audio will not change,\nbecause it's equal to the source."),
                self.blue,
            ),
            "YELLOW": (
                _("...It means an audio signal will be produced with\na lower volume than the source."),
                self.yellow,
            ),
        }

        msg, bcolor = info_map[obj.GetName()]
        win = NormalTransientPopup(
            self,
            wx.SIMPLE_BORDER,
            msg,
            bcolor,
            self.foregroundcolor,
        )
        # Show the popup right below or above the button
        # depending on available screen space...
        pos = obj.ClientToScreen((0, 0))
        sz = obj.GetSize()
        win.Position(pos, (0, sz[1]))
        win.Popup()

    def on_ok(self, event):
        """
        Destroy this window
        """
        event.Skip()
