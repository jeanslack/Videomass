# -*- coding: UTF-8 -*-
"""
Name: filedrop.py
Purpose: files drag n drop interface
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.09.2026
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
import re

import wx
from pubsub import pub

from videomass.vdms_dialogs.list_warning import ListWarning
from videomass.vdms_dialogs.renamer import Renamer
from videomass.vdms_main import theme
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.ffprobe import ffprobe
from videomass.vdms_threads.probe_worker import GenericTaskWorker
from videomass.vdms_utils.utils import time_to_integer, to_bytes


def _probe_batch(items, appdata):
    """Helper function for thread target"""
    results = []
    for path, newname in items:
        probe = ffprobe(
            path,
            cmd=appdata["ffprobe_cmd"],
            txtenc=appdata["encoding"],
            hide_banner=None,
            pretty=None,
        )
        results.append((path, newname, probe))
    return results


def get_primary_codec_type(index):
    """
    Inspect main streams (ignoring attached pictures) and return
    the primary "codec_type" with format long name (prioritizing
    "video", then "audio", then other streams).
    Falls back to format information or "Unknown".
    """
    if not isinstance(index, dict):
        return _("Unknown")

    fmt = index.get("format") if isinstance(index.get("format"), dict) else {}
    streams = index.get("streams") if isinstance(index.get("streams"), list) else []
    format_name = fmt.get("format_long_name") or fmt.get("format_name")

    main_streams = [
        s
        for s in streams
        if isinstance(s, dict) and s.get("codec_type") and not s.get("disposition", {}).get("attached_pic", 0)
    ]

    primary_type = None
    for target in ("video", "audio"):
        if any(s.get("codec_type") == target for s in main_streams):
            primary_type = target
            break

    if not primary_type and main_streams:
        primary_type = main_streams[0]["codec_type"]

    if primary_type:
        return f"{primary_type}: {format_name}" if format_name else primary_type

    if format_name:
        return f"format: {format_name}"

    return _("Unknown")


def fullpathname_sanitize(fullpathfilename):
    """
    Check for 'full path file name' sanitize.
    return message `string` if warning, `None` otherwise
    """
    illegal = '^` ~ " # % & * : < > ? / \\ { | }'
    illegalchars = _("File has illegal characters like:")
    invalidpath = _('Invalid character found in path name: (")')
    justfile = _("Directories are not allowed, just add files, please.")
    noext = _(
        "File without format extension: please give an "
        "appropriate extension to the file name, example "
        "'.mkv', '.avi', '.mp3', etc."
    )

    check = bool(
        re.search(
            r"^(?:[^\^\`\~\"\#\%\&\*\:\<\>\?\/\\\{\|\}])*$",
            os.path.basename(fullpathfilename),
        )
    )
    if not check:
        return f"{illegalchars} {illegal}"
    if '"' in fullpathfilename:
        return invalidpath
    if os.path.isdir(fullpathfilename):
        return justfile
    if os.path.splitext(os.path.basename(fullpathfilename))[1] == "":
        return noext
    return None


def filename_sanitize(newname, outputnames):
    """
    Check for 'filename' sanitize. Ensure output files do NOT have
    the same name or illegal chars. Max length is 255 characters.
    """
    illegal = '^` ~ " # % & * : < > ? / \\ { | }'
    msg_invalid = _("Name has illegal characters like: {0}").format(illegal)
    msg_inuse = _("Name already in use:")

    check = bool(
        re.search(
            r"^(?:[^\^\`\~\"\#\%\&\*\:\<\>\?\/\\\{\|\}]{1,255}$)*$",
            newname,
        )
    )
    if not check:
        return f"{msg_invalid}"
    if newname in outputnames:
        return f"{msg_inuse} {newname}"
    return None


class MyListCtrl(wx.ListCtrl):
    """
    ListControl widget for media items. Parent is FileDnD panel.
    """

    def __init__(self, parent: "FileDnD", state: AppState):
        """
        WARNING to avoid segmentation error on removing items by
        listctrl, style must be wx.LC_SINGLE_SEL here.
        """
        super().__init__(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.appdata = wx.GetApp().appset
        self.parent = parent
        self.state = state
        self.index = None
        self.errors = {}

    def dropUpdateBatch(self, items):
        """
        Validate paths on the main thread and run ffprobe
        in a worker thread.
        """
        current_count = self.GetItemCount()
        available_slots = self.appdata["max_total_files"] - current_count

        if available_slots <= 0:
            wx.MessageBox(
                _(
                    "The file list has reached its maximum limit of {0} "
                    "files.\nPlease remove some items before adding new ones."
                ).format(self.appdata["max_total_files"]),
                "Videomass",
                wx.ICON_WARNING,
                self,
            )
            return

        existing_paths = {x["format"]["filename"] for x in self.state.data_files}
        to_probe = []

        for path, newname in items:
            warn = fullpathname_sanitize(path)
            if warn:
                self.errors[f'"{path}"'] = warn
                continue

            if path in existing_paths:
                self.errors[f'"{path}"'] = _("Duplicate file, it has already been added to the list.")
                continue

            existing_paths.add(path)
            to_probe.append((path, newname))

        if len(to_probe) > available_slots:
            wx.MessageBox(
                _(
                    "Only {0} of {1} new files will be added to stay within the maximum limit of {2} files in the list."
                ).format(
                    available_slots,
                    len(to_probe),
                    self.appdata["max_total_files"],
                ),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            to_probe = to_probe[:available_slots]

        if not to_probe:
            self._finalize_drop()
            return

        if not wx.IsBusy():
            wx.BeginBusyCursor()

        worker = GenericTaskWorker(
            target=_probe_batch,
            callback=self._on_probe_done,
            items=to_probe,
            appdata=self.appdata,
        )
        worker.start()

    def insert_probe_item(self, data_probe, newname=None):
        """
        Insert an already probed item into wx.ListCtrl and update state.
        """
        fmt = data_probe.get("format", {})
        path = fmt.get("filename", "")

        self.index = self.GetItemCount()
        self.InsertItem(self.index, str(self.index + 1))
        self.SetItem(self.index, 1, path)

        if "duration" not in fmt:
            self.SetItem(self.index, 2, "N/A")
            fmt["time"] = "00:00:00.000"
            fmt["duration"] = 0
        elif "time" not in fmt:
            tdur = fmt["duration"].split(":")
            sec, msec = tdur[2].split(".")[0], tdur[2].split(".")[1]
            self.SetItem(self.index, 2, f"{tdur[0]}h : {tdur[1]}m : {sec} : {msec}")
            fmt["time"] = fmt.pop("duration")
            fmt["duration"] = time_to_integer(fmt["time"])
        else:
            tdur = fmt["time"].split(":")
            sec, msec = tdur[2].split(".")[0], tdur[2].split(".")[1]
            self.SetItem(self.index, 2, f"{tdur[0]}h : {tdur[1]}m : {sec} : {msec}")

        codectype = get_primary_codec_type(data_probe)
        self.SetItem(self.index, 3, f"{codectype}")
        self.SetItem(self.index, 4, fmt.get("size", "N/A"))

        out_name = newname if newname else os.path.splitext(os.path.basename(path))[0]
        self.SetItem(self.index, 5, out_name)
        self.state.outputnames.append(out_name)

        self.index += 1
        self.state.data_files.append(data_probe)
        self.state.file_src.append(path)
        self.state.duration.append(fmt["duration"])

    def _on_probe_done(self, results, _):
        """
        Populate wx.ListCtrl safely on the main thread when probing finishes.
        """
        if wx.IsBusy():
            wx.EndBusyCursor()

        added = 0
        self.Freeze()
        try:
            for path, newname, probe in results:
                if probe[1]:
                    self.errors[f'"{path}"'] = probe[1]
                    continue
                self.insert_probe_item(probe[0], newname)
                added += 1
        finally:
            self.Thaw()

        if added > 0:
            self.parent.changes_in_progress()
        self.rejected_files()

    def _finalize_drop(self):
        """
        Notify parent of changes and display ListWarning
        for any rejected files.
        """
        if self.state.data_files:
            self.parent.changes_in_progress()
        self.rejected_files()

    def rejected_files(self):
        """
        Display ListWarning dialog for any rejected files.
        """
        if self.errors:
            with ListWarning(
                self,
                self.errors,
                caption=_("Error list"),
                header=_("Rejected files"),
                buttons="OK",
            ) as log:
                log.ShowModal()
            self.errors.clear()


class FileDrop(wx.FileDropTarget):
    """File drop target for MyListCtrl."""

    def __init__(self, window: MyListCtrl):
        """File Drop targets are subsets of windows"""
        super().__init__()
        self.maxdropfiles = wx.GetApp().appset["max_drop_files"]
        self.window = window

    def OnDropFiles(self, x, y, filenames):
        """
        When files are dropped, pass them as a batch to MyListCtrl
        Reject drop if the number of dragged files exceeds maxdropfiles
        """
        if len(filenames) > self.maxdropfiles:
            wx.MessageBox(
                _("Too many files dropped at once ({0}).\nMaximum allowed per drop is {1} files.").format(
                    len(filenames), self.maxdropfiles
                ),
                "Videomass",
                wx.ICON_WARNING,
            )
            return False

        items = [(filepath, None) for filepath in filenames]
        self.window.dropUpdateBatch(items)
        return True


class FileDnD(wx.Panel):
    """
    Panel hosting a ListCtrl for Drag & Drop actions.
    FileDnD is a graphical widget (wx.Panel). It manages the layout,
    sizers, buttons, and the wx.ListCtrl within the main window.
    """

    YELLOW = theme.YELLOW
    BLACK = theme.BLACK
    ORANGE = theme.ORANGE

    def __init__(self, parent: wx.Window, state: AppState):
        """
        Communicates with MainFrame exclusively via AppState and pubsub.
        """
        super().__init__(parent, -1)
        self.appdata = wx.GetApp().appset
        self.state = state
        self.sortingstate = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add((0, 25))

        self.flCtrl = MyListCtrl(self, self.state)
        self.flCtrl.SetDropTarget(FileDrop(self.flCtrl))

        colw = self.appdata["filedrop_column_width"]
        self.flCtrl.InsertColumn(0, "#", width=colw[0])
        self.flCtrl.InsertColumn(1, _("Source file"), width=colw[1])
        self.flCtrl.InsertColumn(2, _("Duration"), width=colw[2])
        self.flCtrl.InsertColumn(3, _("Media type"), width=colw[3])
        self.flCtrl.InsertColumn(4, _("Size"), width=colw[4])
        self.flCtrl.InsertColumn(5, _("Destination file name"), width=colw[5])

        self.lbl_info = wx.StaticText(self, wx.ID_ANY, label=_("Drag one or more files below"))
        sizer.Add(self.lbl_info, 0, wx.ALL | wx.EXPAND, 5)
        sizer.Add((0, 10))
        sizer.Add(self.flCtrl, 1, wx.EXPAND | wx.ALL, 2)
        sizer.Add((0, 10))

        sizer_outdir = wx.BoxSizer(wx.HORIZONTAL)
        lblsave = wx.StaticText(self, wx.ID_ANY, label=_("Save to:"))
        sizer_outdir.Add(lblsave, 0, wx.LEFT | wx.RIGHT | wx.CENTRE, 2)
        self.btn_destpath = wx.Button(self, wx.ID_OPEN, _("Change"), name="button destpath filedrop")
        self.text_path_save = wx.TextCtrl(self, wx.ID_ANY, "", style=wx.TE_PROCESS_ENTER | wx.TE_READONLY)
        sizer_outdir.Add(self.text_path_save, 1, wx.LEFT | wx.RIGHT | wx.EXPAND, 2)
        sizer_outdir.Add(self.btn_destpath, 0, wx.LEFT | wx.CENTER, 2)
        sizer.Add(sizer_outdir, 0, wx.ALL | wx.EXPAND, 5)
        self.SetSizer(sizer)

        font_size = 13 if self.appdata["ostype"] == "Darwin" else 10
        self.lbl_info.SetFont(wx.Font(font_size, wx.DEFAULT, wx.NORMAL, wx.BOLD))
        lblsave.SetFont(wx.Font(font_size, wx.SWISS, wx.NORMAL, wx.BOLD))

        self.btn_destpath.SetToolTip(_("Set a new destination folder for encodings"))
        self.text_path_save.SetToolTip(_("Encodings destination folder"))

        self.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_select, self.flCtrl)
        self.Bind(wx.EVT_LIST_ITEM_DESELECTED, self.on_deselect, self.flCtrl)
        self.Bind(wx.EVT_LIST_COL_CLICK, self.on_col_click, self.flCtrl)
        self.Bind(wx.EVT_CONTEXT_MENU, self.onContext)

        self._popup_ids = {  # Initialize the ID map and the binding only once
            wx.NewIdRef(): self.renaming_file,
            wx.NewIdRef(): self.renaming_batch_files,
            wx.NewIdRef(): lambda: self.on_delete_selected(None),
            wx.NewIdRef(): lambda: self.delete_all(True),
        }
        for pid in self._popup_ids:
            self.Bind(wx.EVT_MENU, self.onPopup, id=pid)

        self.on_file_save(self.appdata["outputdir"])
        pub.subscribe(self.text_information, "SET_DRAG_AND_DROP_TOPIC")

    def _notify_ui_sync(self, destroy_orphans: bool = False) -> None:
        """
        This method communicate via pubsub protocol sending
        a "FILEDROP_UI_SYNC" message
        """
        has_items = bool(self.state.outputnames)
        has_multiple = len(self.state.outputnames) > 1
        has_selection = self.state.filedropselected is not None
        pub.sendMessage(
            "FILEDROP_UI_SYNC",
            rename=has_selection,
            batch=has_multiple,
            clear=has_items,
            destroy_orphans=destroy_orphans,
        )

    def _notify_status(self, msg: str, bcolor=None, fcolor=None) -> None:
        """Notify on the status bar messages"""
        pub.sendMessage("UPDATE_STATUSBAR", msg=msg, bcolor=bcolor, fcolor=fcolor)

    def onContext(self, event):
        """Event by right clicking on TextCtrl"""
        ids = list(self._popup_ids.keys())
        menu = wx.Menu()
        rename = menu.Append(ids[0], _("Rename selected file\tCtrl+R"))
        rename_batch = menu.Append(ids[1], _("Batch rename files\tCtrl+B"))
        menu.AppendSeparator()
        delfile = menu.Append(ids[2], _("Remove selected entry\tDEL"))
        clearall = menu.Append(ids[3], _("Clear list\tShift+DEL"))

        has_items = bool(self.state.outputnames)
        clearall.Enable(has_items)
        rename_batch.Enable(len(self.state.outputnames) > 1)
        has_sel = has_items and bool(self.state.filedropselected)
        rename.Enable(has_sel)
        delfile.Enable(has_sel)

        self.PopupMenu(menu)
        menu.Destroy()

    def onPopup(self, event):
        """Get ID event by clicking on some popup item"""
        handler = self._popup_ids.get(event.GetId())
        if handler:
            handler()

    def text_information(self, topic):
        """
        Set informative properties on selected topic.
        This method is called using pub/sub protocol
        "SET_DRAG_AND_DROP_TOPIC".
        """
        labels = {
            "Presets Manager": _("Drag one or more files below"),
            "Audio/Video Conversions": _("Drag one or more files below"),
            "Concatenate Demuxer": _("Drag two or more files below (audio only or video only)"),
            "Image Sequence to Video": _("Drag one or more image files below (JPEG, JPG, PNG, TIFF, TIF, BMP)"),
            "Video to Pictures": _("Drag video files below (including animated images such as APNG, WebP, GIF)"),
        }
        if topic in labels:
            self.lbl_info.SetLabel(labels[topic])

    def on_col_click(self, event):
        """
        Sort items by LEFT clicking on column headers
        (from ascending to descending and back to ascending).
        """
        count = self.flCtrl.GetItemCount()
        if count <= 1 or event.GetColumn() in (0, -1):
            return

        cached_probes = {item["format"]["filename"]: item for item in self.state.data_files}
        curritems = [tuple(self.flCtrl.GetItemText(x, col=c) for c in range(1, 6)) for x in range(count)]

        col = event.GetColumn()
        if col == 4:
            curritems.sort(key=lambda item: to_bytes("".join(item[3].split())))
        else:
            curritems.sort(key=lambda item: item[col - 1])

        self.delete_all(None, setstate=False)

        self.sortingstate = "descending" if self.sortingstate == "ascending" else "ascending"
        if self.sortingstate == "descending":
            curritems.reverse()

        self.flCtrl.Freeze()
        try:
            for data in curritems:
                probe_data = cached_probes.get(data[0])
                if probe_data:
                    self.flCtrl.insert_probe_item(probe_data, data[4])
        finally:
            self.flCtrl.Thaw()

        if self.state.data_files:
            self.changes_in_progress()

    def changes_in_progress(self, setfocus=True):
        """
        Routine operations on changes: receiving new files by
        opening, drag&drop, or removing files or sorting items by
        LEFT clicking on column headers in the ListCtrl.

        This method notifies subscribers of changes received
        using the pub/sub protocol "RESET_ON_CHANGED_LIST".
        """
        self._notify_ui_sync(destroy_orphans=True)

        selitem = None
        if setfocus and self.flCtrl.GetItemCount() > 0:
            sel = self.flCtrl.GetFocusedItem()
            selitem = sel if sel != -1 else 0
            self.flCtrl.Focus(selitem)
            self.flCtrl.Select(selitem, on=1)

        pub.sendMessage("RESET_ON_CHANGED_LIST", msg=selitem)

    def on_delete_selected(self, event):
        """
        Delete a selected file and update state data. i
        If nothing is selected return None
        """
        if self.flCtrl.GetFirstSelected() == -1:
            return

        item, indexes = -1, []
        while True:
            item = self.flCtrl.GetNextItem(item, wx.LIST_NEXT_ALL, wx.LIST_STATE_SELECTED)
            if item == -1:
                break
            indexes.append(item)

        if self.flCtrl.GetItemCount() == len(indexes):
            self.delete_all(self)
            return

        for num in sorted(indexes, reverse=True):
            self.flCtrl.DeleteItem(num)
            self.state.data_files.pop(num)
            self.state.outputnames.pop(num)
            self.state.file_src.pop(num)
            self.state.duration.pop(num)
            self.flCtrl.Select(num - 1)

        self.changes_in_progress(setfocus=True)

        for x in range(self.flCtrl.GetItemCount()):
            self.flCtrl.SetItem(x, 0, str(x + 1))

    def delete_all(self, event, setstate=True):
        """
        Delete all items and update state data.
        If no items return None.
        """
        if self.flCtrl.GetItemCount() == 0:
            return

        self.flCtrl.DeleteAllItems()
        self.state.data_files.clear()
        self.state.outputnames.clear()
        self.state.file_src.clear()
        self.state.duration.clear()

        if event:
            self.state.filedropselected = None
            self.changes_in_progress(setfocus=False)
        if setstate:
            self.sortingstate = None

    def on_select(self, event):
        """
        The line is selected or selected by scrolling up/down
        keyboard buttons.
        """
        index = self.flCtrl.GetFocusedItem()
        self.state.filedropselected = self.flCtrl.GetItemText(index, 1)
        self._notify_ui_sync()
        pub.sendMessage("RESET_ON_CHANGED_LIST", msg=index)

    def on_deselect(self, event):
        """
        Event to deselect a line when clicking
        in an empty space of the control list
        """
        self.state.filedropselected = None
        self._notify_ui_sync()
        pub.sendMessage("RESET_ON_CHANGED_LIST", msg=None)

    def on_file_save(self, path):
        """
        Set a specific directory for files saving
        """
        if self.appdata["outputdir_asinput"]:
            self.text_path_save.SetValue(_("Same destination paths as source files"))
            return
        self.text_path_save.SetValue(path)

    def renaming_file(self):
        """
        This method is responsible for renaming the selected
        output file.
        Names consisting of only whitespaces or tabs or matching
        same name as outputnames are rejected silently.
        """
        if self.flCtrl.GetFirstSelected() == -1:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        row_id = self.flCtrl.GetFocusedItem()
        oldname = self.flCtrl.GetItemText(row_id, 5)

        with Renamer(
            self,
            nameprop=oldname,
            caption=_("Rename the file destination"),
            message=_("Rename the selected file to:"),
            mode=0,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            newname = dlg.getvalue()

        if not newname or newname == oldname or newname.isspace():
            self._notify_status(_("Add Files"), None)
            return

        sanitize = filename_sanitize(newname, self.state.outputnames)
        if sanitize:
            self._notify_status(sanitize, theme.YELLOW, theme.BLACK)
            return

        self.flCtrl.SetItem(row_id, 5, newname)
        self.state.outputnames[row_id] = newname
        self._notify_status(_("Add Files"), None)

    # -----------------------------------------------------------------------

    def renaming_batch_files(self):
        """
        This method is responsible for batch file renaming.
        """
        with Renamer(
            self,
            nameprop=_("New Name #"),
            caption=_("Rename in batch"),
            message=_("Rename the {0} items to:").format(len(self.state.outputnames)),
            mode=len(self.state.outputnames),
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            newname = dlg.getvalue()

        for name in newname:
            sanitize = filename_sanitize(name, self.state.outputnames)
            if sanitize:
                self._notify_status(sanitize, theme.YELLOW, theme.BLACK)
                return

        for num, name in enumerate(newname):
            self.flCtrl.SetItem(num, 5, name)
            self.state.outputnames[num] = name

        self._notify_status(_("Add Files"), None)
