# -*- coding: UTF-8 -*-
"""
Name: mediainfo.py
Purpose: show media streams information through ffprobe data
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.31.2026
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
from pubsub import pub


class MediaStreams(wx.Dialog):
    """
    Display streams information using ffprobe json data.
    """

    def __init__(self, data, selindx: int = 0):
        """
        data (list): contains ffprobe data from `MainFrame.self.state.data_files`.
        """
        self.data = data
        self.typelist = None

        get = wx.GetApp()
        dark_theme = get.appset.get("IS_DARK_THEME")
        if dark_theme is True:
            self.mark = "#174573"
        elif dark_theme is False:
            self.mark = "#3bbbe6"
        else:
            self.mark = "#808080"

        self.colorscheme = get.appset["colorscheme"]
        vidicon = get.iconset["videomass"]

        super().__init__(
            None,
            wx.ID_ANY,
            title=_("Source Stream Properties"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.DIALOG_NO_PARENT,
        )

        # Imposta icona finestra in modo diretto
        self.SetIcon(wx.Icon(vidicon, wx.BITMAP_TYPE_ANY))

        sizer_base = wx.BoxSizer(wx.VERTICAL)

        self.file_select = wx.ListCtrl(
            self,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.BORDER_THEME | wx.LC_SINGLE_SEL,
        )
        self.file_select.InsertColumn(0, _("FILE SELECTION"), width=650)
        self.file_select.SetMinSize((-1, 130))
        sizer_base.Add(self.file_select, 0, wx.ALL | wx.EXPAND, 10)

        # Notebook e creazione tab tramite helper
        self.notebook = wx.Notebook(self, wx.ID_ANY)
        self.format_ctrl = self._create_stream_tab(self.notebook, _("Format"), "format")
        self.video_ctrl = self._create_stream_tab(self.notebook, _("Video Stream"), "video")
        self.audio_ctrl = self._create_stream_tab(self.notebook, _("Audio Streams"), "audio")
        self.subt_ctrl = self._create_stream_tab(self.notebook, _("Subtitle Streams"), "subtitle")

        sizer_base.Add(self.notebook, 1, wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        # Barra pulsanti inferiore (Copy a sinistra, Close a destra)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_copyclip = wx.Button(self, wx.ID_ANY, _("Copy to clipboard"))
        self.btn_copyclip.Disable()
        btn_close = wx.Button(self, wx.ID_CLOSE)

        btn_sizer.Add(self.btn_copyclip, 0, wx.ALIGN_CENTER_VERTICAL)
        btn_sizer.AddStretchSpacer(1)
        btn_sizer.Add(btn_close, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer_base.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # Layout
        self.SetSizer(sizer_base)
        self.SetMinSize((700, 600))
        self.SetSize((700, 600))
        self.CentreOnScreen()

        # Populate file list
        flist = [x["format"]["filename"] for x in self.data if x.get("format", {}).get("filename")]
        for index, filename in enumerate(flist):
            self.file_select.InsertItem(index, filename)

        # Event Binding
        self.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self.on_page_changed, self.notebook)
        self.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_select, self.file_select)
        self.Bind(wx.EVT_BUTTON, self.on_copy_to_clipboard, self.btn_copyclip)
        self.Bind(wx.EVT_BUTTON, self.on_close, btn_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        # Initial selection
        if 0 <= selindx < len(flist):
            self.file_select.Focus(selindx)
            self.file_select.Select(selindx, on=True)

    def _create_stream_tab(self, parent_nb: wx.Notebook, title: str, name: str) -> wx.ListCtrl:
        """
        Helper function to create a Notebook page containing a standard
        wx.ListCtrl and to bind the selection/deselection events.
        """
        panel = wx.Panel(parent_nb, wx.ID_ANY)
        list_ctrl = wx.ListCtrl(
            panel,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.BORDER_THEME | wx.LC_SINGLE_SEL,
            name=name,
        )
        list_ctrl.InsertColumn(0, _("Properties"), width=200)
        list_ctrl.InsertColumn(1, _("Values"), width=430)

        list_ctrl.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_selected)
        list_ctrl.Bind(wx.EVT_LIST_ITEM_DESELECTED, self.on_deselected)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(list_ctrl, 1, wx.ALL | wx.EXPAND, 5)
        panel.SetSizer(sizer)

        parent_nb.AddPage(panel, title)
        return list_ctrl

    # ----------------------Event handler (callbacks)----------------------#

    def on_page_changed(self, event):
        """
        Update copy button state when switching notebook tabs.
        """
        page = self.notebook.GetCurrentPage()
        # Recupera il wx.ListCtrl figlio del pannello attivo
        list_ctrl = next(
            (child for child in page.GetChildren() if isinstance(child, wx.ListCtrl)),
            None,
        )
        if list_ctrl and list_ctrl.GetFirstSelected() != -1:
            self.typelist = list_ctrl.GetName()
            self.btn_copyclip.Enable()
        else:
            self.typelist = None
            self.btn_copyclip.Disable()

        event.Skip()

    def on_deselected(self, event):
        """
        Event on deselecting an item on the list.
        """
        self.btn_copyclip.Disable()
        self.typelist = None

    def on_selected(self, event):
        """
        Event on selecting an item on the list.
        """
        if not event.GetText():
            self.typelist = None
            self.btn_copyclip.Disable()
            return

        self.typelist = event.GetEventObject().GetName()
        self.btn_copyclip.Enable()

    def on_copy_to_clipboard(self, event):
        """
        Copy selected property and value from the active tab to the clipboard.
        """
        ctrl_map = {
            "format": (self.format_ctrl, _("Format")),
            "video": (self.video_ctrl, _("Video Stream")),
            "audio": (self.audio_ctrl, _("Audio Streams")),
            "subtitle": (self.subt_ctrl, _("Subtitle Streams")),
        }

        target = ctrl_map.get(self.typelist)
        if not target:
            return

        list_ctrl, tab_label = target
        item = list_ctrl.GetFocusedItem()
        if item == -1:
            return

        col0 = list_ctrl.GetItemText(item, col=0)
        col1 = list_ctrl.GetItemText(item, col=1)
        text = f"{col0}: {col1}"

        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(text))
            finally:
                wx.TheClipboard.Close()
        else:
            wx.MessageBox(
                _("Unable to open the clipboard on {} tab").format(tab_label),
                "Videomass",
                wx.ICON_ERROR,
                self,
            )

    def on_select(self, event):
        """
        Update and populate all listctrls during item selection
        on self.file_select list control.
        """
        stream_ctrls = {
            "video": self.video_ctrl,
            "audio": self.audio_ctrl,
            "subtitle": self.subt_ctrl,
        }
        all_ctrls = [self.format_ctrl, *stream_ctrls.values()]

        for ctrl in all_ctrls:
            ctrl.Freeze()
            ctrl.DeleteAllItems()

        try:
            sel_idx = self.file_select.GetFocusedItem()
            if sel_idx == -1:
                return

            selected_filename = self.file_select.GetItemText(sel_idx)

            # Find the dictionary corresponding to the selected file
            file_data = next(
                (x for x in self.data if x.get("format", {}).get("filename") == selected_filename),
                None,
            )
            if not file_data:
                return

            # Populate tab Format
            for row, (k, v) in enumerate(file_data.get("format", {}).items()):
                self.format_ctrl.InsertItem(row, str(k))
                self.format_ctrl.SetItem(row, 1, str(v))

            # Populate tab Video, Audio, Subtitle
            for stream in file_data.get("streams", []):
                target_ctrl = stream_ctrls.get(stream.get("codec_type"))
                if not target_ctrl:
                    continue

                for k, v in stream.items():
                    row = target_ctrl.GetItemCount()
                    target_ctrl.InsertItem(row, str(k))
                    target_ctrl.SetItem(row, 1, str(v))
                    if k == "index":
                        target_ctrl.SetItemBackgroundColour(row, self.mark)
        finally:
            for ctrl in all_ctrls:
                ctrl.Thaw()

        self.btn_copyclip.Disable()
        self.typelist = None

    def on_close(self, event):
        """
        Destroy this dialog via pubsub message.
        """
        pub.sendMessage("DESTROY_ORPHANED_WINDOWS", msg="MediaStreams")
