# -*- coding: UTF-8 -*-
"""
Name: queue_ctrl.py
Purpose: Controller for queue persistence, startup recovery, and item management.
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

import wx

from videomass.vdms_utils.queue_utils import (
    extend_data_queue,
    load_json_file_queue,
    write_json_file_queue,
)


def restore_backup_queue(parent: wx.Window, appdata: dict) -> list | None:
    """Check for an incomplete queue.backup file at startup and prompt user."""
    fque = os.path.join(appdata["confdir"], "queue.backup")
    if not os.path.exists(fque):
        return None

    answer = wx.MessageBox(
        _("Not all items in the queue were completed.\n\nWould you like to keep them in the queue?"),
        _("Please confirm"),
        wx.ICON_QUESTION | wx.YES_NO,
        parent,
    )
    if answer != wx.YES:
        os.remove(fque)
        return None

    queue = load_json_file_queue(fque)
    if not queue:
        return None

    max_items = appdata["max_queue_items"]
    trimmed_queue = queue[:max_items]
    if len(queue) > max_items:
        write_json_file_queue(trimmed_queue)

    return trimmed_queue


def merge_loaded_queue(parent: wx.Window, current_queue: list | None) -> list | None:
    """Load a saved JSON queue file and merge it with the existing queue."""
    queue = load_json_file_queue()
    if not queue:
        return current_queue

    if not current_queue:
        updated = list(queue)
    else:
        if not extend_data_queue(parent, current_queue, queue):
            return current_queue
        updated = current_queue

    write_json_file_queue(updated)
    return updated


def append_to_queue(
    parent: wx.Window,
    current_queue: list | None,
    new_item: dict,
    max_items: int,
) -> list | None:
    """Append or replace an item in the queue, persisting changes to disk."""
    queue = list(current_queue) if current_queue else []

    dup_idx = next(
        (idx for idx, item in enumerate(queue) if item["destination"] == new_item["destination"]),
        None,
    )

    if dup_idx is not None:
        confirm = wx.MessageBox(
            _(
                "An item with the same destination file already exists.\n\n"
                "Do you want to replace it by adding the new item to the queue?"
            ),
            _("Please confirm"),
            wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
            parent,
        )
        if confirm != wx.YES:
            return current_queue
        queue[dup_idx] = new_item
    else:
        if len(queue) >= max_items:
            wx.MessageBox(
                _("Queue limit reached ({} items).\nPlease remove some items before adding more.").format(max_items),
                "Videomass",
                wx.OK | wx.ICON_INFORMATION,
                parent,
            )
            return current_queue
        queue.append(new_item)

    write_json_file_queue(queue)
    return queue
