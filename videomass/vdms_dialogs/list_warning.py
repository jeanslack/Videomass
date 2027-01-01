# -*- coding: UTF-8 -*-
"""
Name: list_warning.py
Purpose: A custom multipurpose dialog for listing alert messages and confirms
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

import wx

from videomass.vdms_utils.widget_utils import set_widget_font


class ListWarning(wx.Dialog):
    """
    Modal dialog that shows a list of items associated with a warning
    message, with a choice of wx.OK or wx.YES / wx.NO / wx.CANCEL buttons
    arranged according to the native OS layout.

    Usage examples:
        with ListWarning(
            None,
            dict.fromkeys(file_list, "message string"),
            caption="Non-existing file list",
            header="Source files are missing ...",
            color_header=wx.RED
            buttons="OK",
        ) as log:
            log.ShowModal()

        with ListWarning(
            self,
            dict.fromkeys(file_list, "message string"),
            caption="Please confirm",
            header="Files that will be overwritten ...",
            buttons="CONFIRM",
        ) as log:
            if log.ShowModal() == wx.ID_YES:
                print("You clicked Yes button")
    """

    def __init__(
        self,
        parent,
        items: dict,
        caption: str = "Warning List",
        header: str = "",
        color_header: str | wx.Colour | None = None,
        buttons: str = "OK",
    ):
        get = wx.GetApp()
        colorscheme = get.appset["colorscheme"]

        super().__init__(
            parent,
            wx.ID_ANY,
            title=caption,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Make bold and native the header text
        if header:
            lab_header = wx.StaticText(self, wx.ID_ANY, label=header)
            set_widget_font(lab_header, bold=True, size_prop=(12, 10), fg_color=color_header)
            lab_header.Wrap(650)
            main_sizer.Add(lab_header, 0, wx.ALL | wx.EXPAND, 10)

        # list text area
        textlist = wx.TextCtrl(
            self,
            wx.ID_ANY,
            value="",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.HSCROLL,
        )
        textlist.SetMinSize((680, 280))
        textlist.SetBackgroundColour(colorscheme["BACKGRD"])
        main_sizer.Add(textlist, 1, wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        # Populates the elements
        attr_item = wx.TextAttr(colorscheme["TXT3"])
        attr_msg = wx.TextAttr(colorscheme["ERR0"])

        for index, (fname, msg) in enumerate(items.items(), start=1):
            textlist.SetDefaultStyle(attr_item)
            textlist.AppendText(f"{index}   {fname}   ")
            textlist.SetDefaultStyle(attr_msg)
            textlist.AppendText(f"{msg}\n")

        textlist.SetInsertionPoint(0)

        # native operative sistem buttons layout
        if buttons == "CONFIRM":
            btn_sizer = self.CreateStdDialogButtonSizer(wx.YES | wx.NO | wx.CANCEL)
            self.Bind(wx.EVT_BUTTON, lambda evt: self.EndModal(wx.ID_NO), id=wx.ID_NO)
        else:
            btn_sizer = self.CreateStdDialogButtonSizer(wx.OK)

        main_sizer.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        self.SetSizerAndFit(main_sizer)
        self.SetMinSize(self.GetSize())
