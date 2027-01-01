# -*- coding: UTF-8 -*-
"""
Name: singlechoice.py
Purpose: shows a single choice dialog box
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.31.2026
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


class SingleChoice(wx.Dialog):
    """
    Shows a custom dialog for single-choice actions.
    This simple dialog box asks the user to select an item
    from the available options.
    Return index (int) of selected item.
    """

    def __init__(
        self,
        parent,
        caption="Single Choice dialog",
        message="Test message",
        choices=("1", "2", "3", "4"),
        setsel=0,
    ):
        """
        caption: the text dialog caption to display (str)
        message: message head to display on top of this dialog (str)
        choices: Two or more choice items to list (list)
        setsel: Sets the index of the initially selected item (int)

        """
        get = wx.GetApp()
        appicon = get.iconset["videomass"]
        super().__init__(
            parent,
            wx.ID_ANY,
            title=caption,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        panel = wx.Panel(self)
        sizbase = wx.BoxSizer(wx.VERTICAL)

        lab = wx.StaticText(panel, label=message)
        sizbase.Add(lab, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.EXPAND, 12)

        self.listchoice = wx.ListBox(
            panel,
            wx.ID_ANY,
            choices=choices,
            name="ListBox",
        )
        if choices and 0 <= setsel < len(choices):
            self.listchoice.SetSelection(setsel)
        sizbase.Add(self.listchoice, 1, wx.ALL | wx.EXPAND, 10)

        # Bottom layout buttons
        sizbott = wx.BoxSizer(wx.HORIZONTAL)
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, "")
        sizbott.Add(btn_cancel, 0)
        btn_ok = wx.Button(panel, wx.ID_OK, "")
        btn_ok.SetDefault()
        sizbott.Add(btn_ok, 0, wx.LEFT, 5)
        sizbase.Add(sizbott, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        # Properties
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(appicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((620, 270))
        panel.SetSizer(sizbase)
        sizbase.Fit(self)
        self.Layout()
        self.listchoice.SetFocus()

        # Binding
        self.Bind(wx.EVT_LISTBOX_DCLICK, self.on_double_click, self.listchoice)

    def getvalue(self):
        """
        Return index (int) of selected item.
        This method return values via the interface getvalue()
        by the caller. See the caller for more info and usage.
        """
        return self.listchoice.GetSelection()

    def on_double_click(self, event):
        """
        Confirm selection on double-click.
        """
        self.EndModal(wx.ID_OK)
