# -*- coding: UTF-8 -*-
"""
Name: track_tag.py
Purpose: view and edit selected track tags for cuesplitter
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyright: 2023-2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.15.2026
Code checker: Ruff
########################################################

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
   along with Videomass.  If not, see <http://gnu.org>.
"""

import wx


try:
    from ffcuesplitter.utils import sanitize

    HAS_FFCUESPLITTER = True
except ImportError:
    sanitize = None


class TrackTag(wx.Dialog):
    """
    Show modal dialog to view or edit selected track tags.
    If ShowModal() == wx.ID_OK:
        getvalue() returns tuple: (author, album, metadata)
    """

    def __init__(self, parent, author=None, album=None, metadata=None, trackindex=-1):
        """
        metadata is a list of dicts containing audio CD track metadata.
        """
        self.author = author
        self.album = album
        self.metadata = metadata
        self.trackindex = trackindex
        if self.trackindex < 0:
            caption = _("No track selected (?)")
        else:
            caption = _("Edit tag on track {}").format(self.trackindex + 1)

        super().__init__(
            parent,
            wx.ID_ANY,
            caption,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        size_base = wx.BoxSizer(wx.VERTICAL)

        # ----- Row 0: Artist & Album
        size_line0 = wx.BoxSizer(wx.HORIZONTAL)
        size_base.Add(size_line0, 0, wx.EXPAND)

        box_artist = wx.StaticBoxSizer(wx.VERTICAL, self, _("Author"))
        size_line0.Add(box_artist, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_artist = wx.TextCtrl(box_artist.GetStaticBox(), wx.ID_ANY, "")
        box_artist.Add(self.txt_artist, 0, wx.ALL | wx.EXPAND, 5)

        box_album = wx.StaticBoxSizer(wx.VERTICAL, self, _("Album Name"))
        size_line0.Add(box_album, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_album = wx.TextCtrl(box_album.GetStaticBox(), wx.ID_ANY, "")
        self.txt_album.Disable()
        box_album.Add(self.txt_album, 0, wx.ALL | wx.EXPAND, 5)

        # ----- Row 1: Track Title & Genre
        size_line1 = wx.BoxSizer(wx.HORIZONTAL)
        size_base.Add(size_line1, 0, wx.EXPAND)

        box_title = wx.StaticBoxSizer(wx.VERTICAL, self, _("Title"))
        size_line1.Add(box_title, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_title = wx.TextCtrl(box_title.GetStaticBox(), wx.ID_ANY, "")
        box_title.Add(self.txt_title, 0, wx.ALL | wx.EXPAND, 5)

        box_genre = wx.StaticBoxSizer(wx.VERTICAL, self, _("Genre"))
        size_line1.Add(box_genre, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_genre = wx.TextCtrl(box_genre.GetStaticBox(), wx.ID_ANY, "")
        box_genre.Add(self.txt_genre, 0, wx.ALL | wx.EXPAND, 5)

        # ----- Row 2: Date & Disc ID
        size_line2 = wx.BoxSizer(wx.HORIZONTAL)
        size_base.Add(size_line2, 0, wx.EXPAND)

        box_date = wx.StaticBoxSizer(wx.VERTICAL, self, _("Date"))
        size_line2.Add(box_date, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_date = wx.TextCtrl(box_date.GetStaticBox(), wx.ID_ANY, "")
        box_date.Add(self.txt_date, 0, wx.ALL | wx.EXPAND, 5)

        box_discid = wx.StaticBoxSizer(wx.VERTICAL, self, _("Disc ID"))
        size_line2.Add(box_discid, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_discid = wx.TextCtrl(box_discid.GetStaticBox(), wx.ID_ANY, "")
        box_discid.Add(self.txt_discid, 0, wx.ALL | wx.EXPAND, 5)

        # ----- Row 3: Comment
        box_comment = wx.StaticBoxSizer(wx.VERTICAL, self, _("Comment"))
        size_base.Add(box_comment, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_comment = wx.TextCtrl(box_comment.GetStaticBox(), wx.ID_ANY, "", style=wx.TE_MULTILINE)
        box_comment.Add(self.txt_comment, 1, wx.ALL | wx.EXPAND, 5)

        # ----- Global Checkbox
        msg = _("Apply album-level tags globally to all tracks")
        self.ckbx_glob = wx.CheckBox(self, wx.ID_ANY, msg)
        size_base.Add(self.ckbx_glob, 0, wx.ALL, 10)

        # ----- Confirm Buttons Section
        grdbtn = wx.GridSizer(1, 2, 0, 0)
        grdhelp = wx.GridSizer(1, 1, 0, 0)
        btn_help = wx.Button(self, wx.ID_HELP, "")
        grdhelp.Add(btn_help, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        grdbtn.Add(grdhelp)

        grdexit = wx.BoxSizer(wx.HORIZONTAL)
        btn_cancel = wx.Button(self, wx.ID_CANCEL, "")
        grdexit.Add(btn_cancel, 0, wx.ALIGN_CENTER_VERTICAL)
        self.btn_save = wx.Button(self, wx.ID_OK, _("Apply"))
        self.btn_save.Disable()
        grdexit.Add(self.btn_save, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 5)
        grdbtn.Add(grdexit, flag=wx.ALL | wx.ALIGN_RIGHT, border=5)
        size_base.Add(grdbtn, 0, wx.EXPAND)

        # ----- Layout & Sizing
        self.SetMinSize((750, 550))
        self.SetSizer(size_base)
        self.Fit()
        self.Layout()

        # ----- Populate Fields (before binding EVT_TEXT to avoid false triggers)
        if self.metadata and 0 <= self.trackindex < len(self.metadata):
            self._load_track_data()

            # ----- Bindings
            for ctrl in (
                self.txt_artist,
                self.txt_album,
                self.txt_comment,
                self.txt_title,
                self.txt_genre,
                self.txt_date,
                self.txt_discid,
            ):
                self.Bind(wx.EVT_TEXT, self.on_text_event, ctrl)

            self.Bind(wx.EVT_CHECKBOX, self.on_global_toggle, self.ckbx_glob)

        self.Bind(wx.EVT_BUTTON, self.on_help, btn_help)
        self.Bind(wx.EVT_BUTTON, self.on_ok, self.btn_save)

    # --------------------- Helper Methods ----------------------#

    def _load_track_data(self):
        """Populate controls with current track metadata."""
        track = self.metadata[self.trackindex]
        self.txt_artist.ChangeValue(str(track.get("PERFORMER") or ""))
        self.txt_album.ChangeValue(str(track.get("ALBUM") or ""))
        self.txt_comment.ChangeValue(str(track.get("COMMENT") or ""))
        self.txt_title.ChangeValue(str(track.get("TITLE") or ""))
        self.txt_genre.ChangeValue(str(track.get("GENRE") or ""))
        self.txt_date.ChangeValue(str(track.get("DATE") or ""))
        self.txt_discid.ChangeValue(str(track.get("DISCID") or ""))

    def _clean_text(self, value):
        """Normalize whitespace in single-line text fields."""
        return " ".join(value.split())

    # --------------------- Event Handlers ----------------------#

    def on_global_toggle(self, event):
        """Enable or disable album-wide fields."""
        if self.ckbx_glob.IsChecked():
            self.txt_album.Enable()
        else:
            track = self.metadata[self.trackindex]
            self.txt_album.ChangeValue(str(track.get("ALBUM") or ""))
            self.txt_album.Disable()

    def on_text_event(self, event):
        """Enable Apply button and mark window title when edited."""
        if not self.btn_save.IsEnabled():
            self.btn_save.Enable()
            self.SetTitle(_("Edit tag on track {} (EDITED)*").format(self.trackindex + 1))

    def on_help(self, event):
        """Show help info."""
        wx.MessageBox(
            _("Not yet implemented"),
            _("Videomass - Information"),
            wx.ICON_INFORMATION,
            self,
        )

    def on_ok(self, event):
        """Ask confirmation before closing the dialog."""
        if self.ckbx_glob.IsChecked():
            msg = _("Do you really want to retag the entire album?")
        else:
            msg = _("Do you really want to retag the selected audio track?")

        res = wx.MessageBox(
            msg,
            _("Videomass - Confirm"),
            wx.ICON_QUESTION | wx.YES_NO,
            self,
        )
        if res == wx.YES:
            self.EndModal(wx.ID_OK)

    # --------------------- Data Application ----------------------#

    def _apply_per_track(self):
        """Apply changes only to the selected track."""
        track = self.metadata[self.trackindex]
        track["PERFORMER"] = self._clean_text(self.txt_artist.GetValue())
        track["ALBUM"] = self._clean_text(self.txt_album.GetValue())
        track["COMMENT"] = self.txt_comment.GetValue().strip()
        track["TITLE"] = self._clean_text(self.txt_title.GetValue())
        track["GENRE"] = self._clean_text(self.txt_genre.GetValue())
        track["DATE"] = self._clean_text(self.txt_date.GetValue())
        track["DISCID"] = self._clean_text(self.txt_discid.GetValue())

        title_clean = track["TITLE"]
        track["FILE_TITLE"] = sanitize(title_clean) if title_clean else "Unknown track"

        return self.author, self.album, self.metadata

    def _apply_global(self):
        """Apply album-level changes to all tracks, keeping title per-track."""
        artist = self._clean_text(self.txt_artist.GetValue())
        album = self._clean_text(self.txt_album.GetValue())
        comment = self.txt_comment.GetValue().strip()
        genre = self._clean_text(self.txt_genre.GetValue())
        date = self._clean_text(self.txt_date.GetValue())
        discid = self._clean_text(self.txt_discid.GetValue())

        for item in self.metadata:
            item["PERFORMER"] = artist
            item["ALBUM"] = album
            item["COMMENT"] = comment
            item["GENRE"] = genre
            item["DATE"] = date
            item["DISCID"] = discid

        track = self.metadata[self.trackindex]
        title_clean = self._clean_text(self.txt_title.GetValue())
        track["TITLE"] = title_clean
        track["FILE_TITLE"] = sanitize(title_clean) if title_clean else "Unknown track"
        self.author = sanitize(artist) if artist else "Unknown Author"
        self.album = sanitize(album) if album else "Unknown Album"

        return self.author, self.album, self.metadata

    def getvalue(self):
        """Return updated (author, album, metadata) tuple."""
        if self.ckbx_glob.IsChecked():
            return self._apply_global()
        return self._apply_per_track()
