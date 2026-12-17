# -*- coding: UTF-8 -*-
"""
Name: cd_info.py
Porpose: view CD audio info and other informations
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyright: 2023 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.14.2026
Code checher: ruff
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
   along with Videomass.  If not, see <http://www.gnu.org/licenses/>.
"""

import datetime
import os

import wx


class Cue_CD_Info(wx.Dialog):
    """
    Modal dialog to view CD audio informations and other data.
    """

    def __init__(self, parent, cd_info=None, probedata=None, filecue=None, cue_enc=None):
        """
        constructor
        """
        get = wx.GetApp()
        appdata = get.appset
        colorscheme = appdata["colorscheme"]
        vidicon = get.iconset["videomass"]
        self.cd_info = cd_info
        self.probedata = probedata
        self.filecue = filecue
        self.cue_enc = cue_enc

        super().__init__(
            parent,
            wx.ID_ANY,
            title=_("Audio CD Informations"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        # ---------------------- Widgets ----------------------#
        size_base = wx.BoxSizer(wx.VERTICAL)

        self.tinfo = wx.TextCtrl(
            self,
            wx.ID_ANY,
            "",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.HSCROLL,
        )
        font_size = 12 if appdata["ostype"] == "Darwin" else 9
        self.tinfo.SetFont(
            wx.Font(
                font_size,
                wx.FONTFAMILY_MODERN,
                wx.FONTSTYLE_NORMAL,
                wx.FONTWEIGHT_NORMAL,
            )
        )
        size_base.Add(self.tinfo, 1, wx.ALL | wx.EXPAND, 5)

        self.tinfo.SetBackgroundColour(colorscheme["BACKGRD"])
        self.tinfo.SetDefaultStyle(wx.TextAttr(colorscheme["TXT3"]))

        # Bottom buttons sizer
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.button_close = wx.Button(self, wx.ID_CLOSE, "")
        btn_sizer.Add(self.button_close, 0, wx.ALL, 5)
        size_base.Add(btn_sizer, 0, wx.ALIGN_RIGHT | wx.RIGHT | wx.BOTTOM, 5)

        # ---------------------- Window Properties ----------------------#
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(vidicon, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetSizer(size_base)
        self.SetMinSize((700, 500))
        self.SetSize((700, 500))
        self.CentreOnParent()

        self.Bind(wx.EVT_BUTTON, self.on_close, self.button_close)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        if self.cd_info and self.probedata and self.filecue and self.cue_enc:
            self.load_data()

    def load_data(self):
        """Load data for CD information"""

        def _to_time(arg):
            """convert seconds to time format"""
            return str(datetime.timedelta(seconds=float(arg)))

        text = (
            "-------------------\n"
            "AUDIO CD PROPERTIES\n"
            "-------------------\n"
            f"Performer:  {self.cd_info.get('PERFORMER', 'N/A')}\n"
            f"Album:  {self.cd_info.get('ALBUM', 'N/A')}\n"
            f"Genre:  {self.cd_info.get('GENRE', 'N/A')}\n"
            f"Disc id:  {self.cd_info.get('DISCID', 'N/A')}\n"
            f"Date:  {self.cd_info.get('DATE', 'N/A')}\n"
            f"Disc Number:  {self.cd_info.get('DISCNUMBER', 'N/A')}\n"
            f"Total Disc:  {self.cd_info.get('TOTALDISC', 'N/A')}\n"
            f"Comment:  {self.cd_info.get('COMMENT', 'N/A')}\n\n"
            "--------\n"
            "CUE FILE\n"
            "--------\n"
            f'File name:  "{os.path.basename(self.filecue)}"\n'
            f'Position:  "{os.path.dirname(self.filecue)}"\n'
            f"Encoding:  {self.cue_enc.get('encoding', 'N/A')}\n"
            f"Confidence:  {self.cue_enc.get('confidence', 'N/A')}\n"
            f"Language:  {self.cue_enc.get('language', 'N/A')}\n\n"
        )
        self.tinfo.AppendText(text)

        for idx, data in enumerate(self.probedata, start=1):
            fname = os.path.basename(data["format"]["filename"])
            fpath = os.path.dirname(data["format"]["filename"])
            text = (
                f'---------------\nAUDIO FILE ({idx})\n---------------\nFile Name:  "{fname}"\nPosition:  "{fpath}"\n'
            )
            self.tinfo.AppendText(text)
            duration = data["format"].get("duration", "0")

            for stream in data["streams"]:
                if stream.get("codec_type") == "audio":
                    text = (
                        f"Codec:   {stream.get('codec_type')} "
                        f"({stream.get('codec_long_name', 'N/A')})\n"
                        f"Bit depth:  {stream.get('sample_fmt', 'N/A')}\n"
                        f"Sample rate:  {stream.get('sample_rate', 'N/A')}\n"
                        f"Channels:  {stream.get('channel_layout', 'N/A')}\n"
                        f"Duration seconds:  {duration}\n"
                        f"Time length:  {_to_time(duration)}\n\n"
                    )
                    self.tinfo.AppendText(text)

        self.tinfo.SetInsertionPoint(0)

    # ---------------------- Event Handlers ----------------------#
    def on_close(self, event):
        """
        Close modal dialog via button or window X
        """
        self.EndModal(wx.ID_CLOSE)
