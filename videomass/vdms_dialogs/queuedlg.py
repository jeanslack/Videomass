# -*- coding: UTF-8 -*-
"""
Name: queuedlg.py
Purpose: A proper dialog for queue managements
Compatibility: Python >= 3.11, wxPython4
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Nov.31.2026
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

import os

import wx
import wx.lib.scrolledpanel as scrolled

from videomass.vdms_dialogs.queue_edit import Edit_Queue_Item
from videomass.vdms_utils.queue_utils import (
    extend_data_queue,
    load_json_file_queue,
    write_json_file_queue,
)


class QueueManager(wx.Dialog):
    """
    This class provides a graphical representation for
    managing file queues for viewing, redefining or
    modifying data before sending it to processing.
    """

    def __init__(self, parent, datalist, movetotrash, emptylist, removequeue):
        """
        `datalist` is a list of queue items.
        `movetotrash`, `emptylist`, `removequeue` are booleans.
        """
        get = wx.GetApp()
        self.appdata = get.appset
        colorscheme = self.appdata["colorscheme"]
        self.datalist = datalist
        self.movetotrash = movetotrash
        self.emptylist = emptylist
        self.delqueuefile = removequeue
        self.parent = parent

        super().__init__(
            parent,
            wx.ID_ANY,
            title=_("Videomass - Queue"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        sizer_base = wx.BoxSizer(wx.HORIZONTAL)

        # --- Left action buttons sidebar ---
        sizer_btn = wx.BoxSizer(wx.VERTICAL)
        self.btn_edit = wx.Button(self, wx.ID_ANY, _("Edit"))
        self.btn_remove = wx.Button(self, wx.ID_ANY, _("Remove"))
        self.btn_remall = wx.Button(self, wx.ID_ANY, _("Remove all"))
        self.btn_expqueue = wx.Button(self, wx.ID_ANY, _("Export\nqueue file"))
        self.btn_impqueue = wx.Button(self, wx.ID_ANY, _("Import\nqueue file"))

        sidebar_buttons = (
            self.btn_edit,
            self.btn_remove,
            self.btn_remall,
            self.btn_expqueue,
            self.btn_impqueue,
        )
        for btn in sidebar_buttons:
            sizer_btn.Add(btn, 0, wx.BOTTOM | wx.EXPAND, 6)

        sizer_base.Add(sizer_btn, 0, wx.ALL, 10)

        # --- Right main content area ---
        sizer_vert = wx.BoxSizer(wx.VERTICAL)

        self.quelist = wx.ListCtrl(
            self,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.BORDER_THEME | wx.LC_SINGLE_SEL,
        )
        self.quelist.InsertColumn(0, _("Destination file name"), width=700)

        for index, item in enumerate(self.datalist):
            dest_title = os.path.basename(item["destination"])
            self.quelist.InsertItem(index, dest_title)

        sizer_vert.Add(self.quelist, 1, wx.TOP | wx.RIGHT | wx.EXPAND, 10)

        # --- Details ScrolledPanel ---
        self.panelscroll = scrolled.ScrolledPanel(
            self,
            wx.ID_ANY,
            size=(700, 190),
            name="panelscr",
            style=wx.TAB_TRAVERSAL | wx.BORDER_THEME,
        )
        self.panelscroll.SetBackgroundColour(colorscheme["BACKGRD"])

        self.labkey = wx.StaticText(self.panelscroll, wx.ID_ANY, "")
        self.labval = wx.StaticText(self.panelscroll, wx.ID_ANY, "")
        self.labkey.SetForegroundColour(colorscheme["TXT3"])
        self.labval.SetForegroundColour(colorscheme["TXT1"])

        grid_pan = wx.BoxSizer(wx.HORIZONTAL)
        grid_pan.Add(self.labkey, 0, wx.ALL | wx.ALIGN_TOP, 8)
        grid_pan.Add(self.labval, 1, wx.ALL | wx.ALIGN_TOP, 8)

        self.panelscroll.SetSizer(grid_pan)
        self.panelscroll.SetupScrolling()
        sizer_vert.Add(self.panelscroll, 0, wx.TOP | wx.RIGHT | wx.EXPAND, 10)

        # --- Post-processing options ---
        lbl_done = wx.StaticText(
            self,
            wx.ID_ANY,
            _("When finished, once the operations have been completed successfully:"),
        )
        sizer_vert.Add(lbl_done, 0, wx.TOP | wx.RIGHT, 10)

        sizer_opt = wx.BoxSizer(wx.HORIZONTAL)
        self.ckbx_trash = wx.CheckBox(self, wx.ID_ANY, _("Trash the source files"))
        self.ckbx_trash.SetValue(self.movetotrash)

        self.ckbx_del = wx.CheckBox(self, wx.ID_ANY, _("Clear the File List"))
        self.ckbx_del.SetValue(self.emptylist)
        if self.movetotrash:
            self.ckbx_del.Disable()

        self.ckbx_queue = wx.CheckBox(self, wx.ID_ANY, _("Remove all items in the queue"))
        self.ckbx_queue.SetValue(self.delqueuefile)

        for cb in (self.ckbx_trash, self.ckbx_del, self.ckbx_queue):
            sizer_opt.Add(cb, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 12)

        sizer_vert.Add(sizer_opt, 0, wx.TOP | wx.RIGHT, 8)

        # --- Bottom Cancel / Run buttons ---
        btn_bottom = wx.BoxSizer(wx.HORIZONTAL)
        btncancel = wx.Button(self, wx.ID_CANCEL)
        btnok = wx.Button(self, wx.ID_OK, _("Run"))

        btn_bottom.AddStretchSpacer(1)
        btn_bottom.Add(btncancel, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        btn_bottom.Add(btnok, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_vert.Add(btn_bottom, 0, wx.ALL | wx.EXPAND, 10)

        sizer_base.Add(sizer_vert, 1, wx.EXPAND)

        # --- Layout & Sizing ---
        self.SetSizerAndFit(sizer_base)
        self.SetMinSize((840, 560))
        self.SetSize((840, 560))

        # --- Event Binding ---
        self.Bind(wx.EVT_BUTTON, self.on_edit_item, self.btn_edit)
        self.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_select, self.quelist)
        self.Bind(wx.EVT_LIST_ITEM_DESELECTED, self.on_deselect, self.quelist)
        self.Bind(wx.EVT_CHECKBOX, self.on_file_to_trash, self.ckbx_trash)
        self.Bind(wx.EVT_CHECKBOX, self.on_empty_list, self.ckbx_del)
        self.Bind(wx.EVT_BUTTON, self.on_remove_all, self.btn_remall)
        self.Bind(wx.EVT_CHECKBOX, self.on_keep_queuefile, self.ckbx_queue)
        self.Bind(wx.EVT_BUTTON, self.on_remove_item, self.btn_remove)
        self.Bind(wx.EVT_BUTTON, self.on_save_queue, self.btn_expqueue)
        self.Bind(wx.EVT_BUTTON, self.on_load_queue, self.btn_impqueue)
        self.Bind(wx.EVT_BUTTON, self.on_cancel, btncancel)
        self.Bind(wx.EVT_BUTTON, self.on_ok, btnok)

        if self.datalist:
            self.quelist.Focus(0)
            self.quelist.Select(0, on=True)

    # ------------------------- Callbacks --------------------------------

    def on_edit_item(self, event):
        """
        This allows editing a selected item.
        """
        if self.quelist.GetFirstSelected() == -1:
            return

        index = self.quelist.GetFocusedItem()
        if index == -1:
            return

        with Edit_Queue_Item(self, self.datalist[index]) as editsel:
            if editsel.ShowModal() == wx.ID_OK:
                write_json_file_queue(self.datalist)
                self.on_select(None)

    def on_load_queue(self, event):
        """
        Load a previously saved json queue file.
        """
        selidx = self.quelist.GetFirstSelected()
        newdata = load_json_file_queue()
        if not newdata:
            return

        update = extend_data_queue(self, self.datalist, newdata)
        if not update:
            return

        self.quelist.Freeze()
        try:
            self.quelist.DeleteAllItems()
            for index, item in enumerate(self.datalist):
                dest_title = os.path.basename(item["destination"])
                self.quelist.InsertItem(index, dest_title)
        finally:
            self.quelist.Thaw()

        write_json_file_queue(self.datalist)

        if 0 <= selidx < self.quelist.GetItemCount():
            self.quelist.Focus(selidx)
            self.quelist.Select(selidx, on=True)
        self.parent.queue_tool_counter()

    def on_save_queue(self, event):
        """
        Save a queue file locally.
        """
        if not self.datalist:
            return

        with wx.FileDialog(
            self,
            _("Export queue file"),
            defaultDir=os.path.expanduser("~"),
            wildcard="Queue files (*.json)|*.json",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as file_dialog:
            file_dialog.SetFilename("Videomass queue.json")
            if file_dialog.ShowModal() == wx.ID_CANCEL:
                return
            filename = file_dialog.GetPath()

        write_json_file_queue(self.datalist, filename)

    def on_remove_item(self, event):
        """
        Delete selected items; if nothing is selected return None.
        """
        if self.quelist.GetFirstSelected() == -1:
            return

        item, indexes = -1, []
        while True:
            item = self.quelist.GetNextItem(item, wx.LIST_NEXT_ALL, wx.LIST_STATE_SELECTED)
            if item == -1:
                break
            indexes.append(item)

        if self.quelist.GetItemCount() == len(indexes):
            self.on_remove_all(None)
            return

        for num in sorted(indexes, reverse=True):
            self.quelist.DeleteItem(num)
            self.datalist.pop(num)

        # Seleziona in modo sicuro la riga precedente (evitando indice -1)
        if indexes and self.quelist.GetItemCount() > 0:
            next_sel = max(0, min(indexes) - 1)
            self.quelist.Focus(next_sel)
            self.quelist.Select(next_sel, on=True)

        write_json_file_queue(self.datalist)
        self.parent.queue_tool_counter()

    def on_remove_all(self, event):
        """
        Clear the ListCtrl and datalist; if already empty, return None.
        """
        if self.quelist.GetItemCount() == 0:
            return

        self.quelist.DeleteAllItems()
        self.datalist.clear()
        self.on_deselect(None)

        queuebak = os.path.join(self.appdata["confdir"], "queue.backup")
        if os.path.exists(queuebak):
            os.remove(queuebak)

        self.parent.queue_tool_counter()

    def on_select(self, event):
        """
        Selecting a line with mouse or up/down keyboard buttons.
        """
        index = self.quelist.GetFocusedItem()
        if index == -1 or index >= len(self.datalist):
            return

        itemsel = self.datalist[index]
        passes = "1" if not itemsel["args"][1] else "2"

        if not itemsel["start-time"] or not itemsel["end-time"]:
            sst, endt = _("Same as source"), _("Same as source")
        else:
            sst = itemsel["start-time"].split()[1]
            endt = itemsel["end-time"].split()[1]

        keys = _(
            "Source\nFile destination\nAutomation/Preset\n"
            "Encoding passes\nOutput Format\nStart of segment\n"
            "Clip duration"
        )
        vals = (
            f"{itemsel['source']}\n{itemsel['destination']}\n"
            f"{itemsel['preset name']}\n{passes}\n{itemsel['extension']}\n"
            f"{sst}\n{endt}"
        )
        self.labkey.SetLabel(keys)
        self.labval.SetLabel(vals)
        self.panelscroll.Layout()
        self.panelscroll.SetupScrolling()

    def on_deselect(self, event):
        """
        Event to deselect a line when clicking in an empty space of the list control.
        """
        self.labkey.SetLabel("")
        self.labval.SetLabel("")
        self.panelscroll.Layout()
        self.panelscroll.SetupScrolling()

    def on_empty_list(self, event):
        """
        Enable/disable emptying the imported file list.
        """
        self.emptylist = self.ckbx_del.IsChecked()

    def on_file_to_trash(self, event):
        """
        Enable/disable "Move file to trash" after successful encoding.
        """
        trashdir = self.appdata["trashdir_loc"]
        if self.ckbx_trash.IsChecked():
            self.movetotrash = True
            self.ckbx_del.SetValue(True)
            self.ckbx_del.Disable()
            self.emptylist = True
            os.makedirs(trashdir, mode=0o777, exist_ok=True)
        else:
            self.movetotrash = False
            self.ckbx_del.Enable()
            self.ckbx_del.SetValue(False)
            self.emptylist = False

    def on_keep_queuefile(self, event):
        """
        Enable/disable keeping or removing the queue backup file.
        """
        self.delqueuefile = self.ckbx_queue.IsChecked()

    def on_cancel(self, event):
        """
        Exit from queue dialog.
        """
        event.Skip()

    def on_ok(self, event):
        """
        Get confirmation to proceed.
        """
        event.Skip()

    def getvalue(self):
        """
        Return values via the getvalue() interface to the caller.
        """
        return (
            self.datalist,
            self.movetotrash,
            self.emptylist,
            self.delqueuefile,
        )
