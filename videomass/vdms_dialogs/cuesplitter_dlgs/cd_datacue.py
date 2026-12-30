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

import os

import wx

from videomass.vdms_utils.utils import integer_to_time
from videomass.vdms_utils.widget_utils import set_widget_font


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
        set_widget_font(self.tinfo, monospace=True, size_mono=(12, 10))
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

        hdr_cd = _("AUDIO CD METADATA")
        hdr_cue = _("CUE FILE PROPERTIES")
        hdr_audio = _("AUDIO FILE PROPERTIES")

        lbl = {
            "performer": _("Performer"),
            "album": _("Album"),
            "genre": _("Genre"),
            "disc_id": _("Disc id"),
            "date_day": _("Date"),
            "disc_num": _("Disc Number"),
            "total_disc": _("Total Disc"),
            "comment": _("Comment"),
            "filename": _("File Name"),
            "position": _("Position"),
            "encoding": _("Encoding"),
            "confidence": _("Confidence"),
            "language": _("Language"),
            "codec_type": _("Codec type"),
            "bit_depth": _("Bit depth"),
            "sample_rate": _("Sample rate (Hz)"),
            "channels": _("Channels"),
            "time_clock": _("Duration (hh:mm:ss)"),
            "duration_seconds": _("Total duration (s)"),
        }

        # Calc dynamic column width based on choosed language
        pad = max(len(text) for text in lbl.values()) + 3

        def _row(key, value):
            """align all values ​​in the column vertically"""
            label_colon = f"{lbl[key]}:"
            return f"{label_colon.ljust(pad)}{value}\n"

        sections = [
            f"\n--- {hdr_cd} ---\n\n"
            + _row("performer", self.cd_info.get("PERFORMER", "N/A"))
            + _row("album", self.cd_info.get("ALBUM", "N/A"))
            + _row("genre", self.cd_info.get("GENRE", "N/A"))
            + _row("disc_id", self.cd_info.get("DISCID", "N/A"))
            + _row("date_day", self.cd_info.get("DATE", "N/A"))
            + _row("disc_num", self.cd_info.get("DISCNUMBER", "N/A"))
            + _row("total_disc", self.cd_info.get("TOTALDISC", "N/A"))
            + _row("comment", self.cd_info.get("COMMENT", "N/A")),
            f"\n--- {hdr_cue} ---\n\n"
            + _row("filename", f'"{os.path.basename(self.filecue)}"')
            + _row("position", f'"{os.path.dirname(self.filecue)}"')
            + _row("encoding", self.cue_enc.get("encoding", "N/A"))
            + _row("confidence", self.cue_enc.get("confidence", "N/A"))
            + _row("language", self.cue_enc.get("language", "N/A")),
        ]

        for idx, data in enumerate(self.probedata, start=1):
            fname = os.path.basename(data["format"]["filename"])
            fpath = os.path.dirname(data["format"]["filename"])

            raw_dur = data["format"].get("duration", "N/A")
            try:
                dur_ms = round(float(raw_dur) * 1000)
                time_str = integer_to_time(dur_ms, mills=False, rnd=True)
                dur_str = raw_dur
            except (ValueError, TypeError):
                time_str = "N/A"
                dur_str = "N/A"

            audio_block = (
                f"\n--- {hdr_audio} ({idx}) ---\n\n" + _row("filename", f'"{fname}"') + _row("position", f'"{fpath}"')
            )

            for stream in data["streams"]:
                if stream.get("codec_type") == "audio":
                    srate = stream.get("sample_rate", "N/A")
                    srate_str = f"{srate}" if srate != "N/A" else "N/A"
                    codec_str = f"{stream.get('codec_type')} {stream.get('codec_long_name', 'N/A')}"
                    audio_block += (
                        _row("codec_type", codec_str)
                        + _row("bit_depth", stream.get("sample_fmt", "N/A"))
                        + _row("sample_rate", srate_str)
                        + _row("channels", stream.get("channel_layout", "N/A"))
                        + _row("time_clock", time_str)
                        + _row("duration_seconds", dur_str)
                    )
            sections.append(audio_block)

        self.tinfo.SetValue("\n".join(sections) + "\n")
        self.tinfo.SetInsertionPoint(0)

    # ---------------------- Event Handlers ----------------------#
    def on_close(self, event):
        """
        Destroy modal dialog clicking on title bar X
        """
        self.EndModal(wx.ID_CLOSE)
