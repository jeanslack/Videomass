# -*- coding: UTF-8 -*-
"""
Name: choose_topic.py
Purpose: shows the topics available in the program
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.23.2026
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
from pubsub import pub

from videomass.vdms_main.controllers import services_ctrl
from videomass.vdms_panels.audiocuesplit import HAS_FFCUESPLITTER
from videomass.vdms_sys.about_app import VERSION
from videomass.vdms_utils.get_bmpfromsvg import get_bmp


class Choose_Topic(wx.Panel):
    """Home panel shown on startup to choose the contextual workflow."""

    def __init__(self, parent: wx.Window):
        """Initializing widgets"""
        super().__init__(parent, -1, style=wx.TAB_TRAVERSAL)
        app = wx.GetApp()
        self.appdata = app.appset
        icons = app.iconset
        colorscheme = self.appdata["colorscheme"]

        bmp_avconv = get_bmp(icons["A/V-Conv"], (48, 48))
        bmp_prstmng = get_bmp(icons["presets_manager"], (48, 48))
        bmp_concat = get_bmp(icons["concatenate"], (48, 48))
        bmp_acue = get_bmp(icons["audiocue"], (48, 48))
        bmp_slideshow = get_bmp(icons["slideshow"], (48, 48))
        bmp_topictures = get_bmp(icons["videotopictures"], (48, 48))
        bmp_paypal = get_bmp(icons["paypaldon"], (48, 48))

        welcome = wx.StaticText(self, wx.ID_ANY, _("Welcome to Videomass"), style=wx.ALIGN_CENTER)
        version = wx.StaticText(
            self,
            wx.ID_ANY,
            _("Version {}").format(VERSION),
            style=wx.ALIGN_CENTER,
        )

        sizer_base = wx.BoxSizer(wx.VERTICAL)
        # Top stretch spacer to vertically center the main block (1/2)
        sizer_base.AddStretchSpacer(1)

        sizer_base.Add(welcome, 0, wx.EXPAND | wx.TOP, 10)
        sizer_base.Add(version, 0, wx.BOTTOM | wx.ALIGN_CENTER, 10)

        btn_style = wx.BU_LEFT | wx.BORDER_NONE if self.appdata["ostype"] == "Windows" else wx.BU_LEFT

        topics_spec = [
            (
                _("Presets Manager"),
                bmp_prstmng,
                _(
                    "Create, edit and use quickly your favorite FFmpeg "
                    "presets and profiles with full formats support and "
                    "codecs."
                ),
                "Presets Manager",
            ),
            (
                _("AV-Conversions"),
                bmp_avconv,
                _(
                    "A set of useful tools for audio and video conversions. "
                    "Save your profiles and reuse them with Presets "
                    "Manager."
                ),
                "Audio/Video Conversions",
            ),
            (
                _("Concatenate media files"),
                bmp_concat,
                _("Concatenate multiple media files based on import order without re-encoding"),
                "Concatenate Demuxer",
            ),
            (
                _("Still Image Maker"),
                bmp_slideshow,
                _(
                    "Create video from a sequence of images, based on import "
                    "order, with the ability to add an audio file."
                ),
                "Image Sequence to Video",
            ),
            (
                _("From Movie to Pictures"),
                bmp_topictures,
                _("Extract images (frames) from your movies in JPG, PNG, BMP, GIF formats."),
                "Video to Pictures",
            ),
        ]

        # Single 3x2 GridSizer so all 6 buttons share the exact same width
        # based on the longest translated label (minimum 300px wide)
        grid_btns = wx.GridSizer(3, 2, 20, 20)

        for label, bmp, tip, topic_name in topics_spec:
            btn = wx.Button(self, wx.ID_ANY, label, style=btn_style)
            btn.SetBitmap(bmp, wx.LEFT)
            btn.SetBitmapMargins((8, 0))
            btn.SetMinSize((300, -1))
            btn.SetToolTip(tip)
            self.Bind(
                wx.EVT_BUTTON,
                lambda event, t=topic_name: self._select_topic(t),
                btn,
            )
            grid_btns.Add(btn, 0, wx.EXPAND)

        btn_cue = wx.Button(self, wx.ID_ANY, _("Audio CUE Splitter"), style=btn_style)
        btn_cue.SetBitmap(bmp_acue, wx.LEFT)
        btn_cue.SetBitmapMargins((8, 0))
        btn_cue.SetMinSize((300, -1))
        btn_cue.SetToolTip(
            _(
                "Split single audio tracks (FLAC, WAV, APE, MP3, etc.) into "
                "individual tracks using an associated CUE sheet."
            )
        )
        grid_btns.Add(btn_cue, 0, wx.EXPAND)

        self.Bind(
            wx.EVT_BUTTON,
            lambda event: pub.sendMessage("OPEN_PANEL_DIRECT", panel_key="audio_cue"),
            btn_cue,
        )
        if not HAS_FFCUESPLITTER:
            btn_cue.Disable()
            btn_cue.SetToolTip(_("FFcuesplitter library is not installed on your system."))

        sizer_base.Add(grid_btns, 0, wx.ALIGN_CENTER | wx.ALL, 20)

        # Bottom stretch spacer to vertically center the main block (1/2)
        sizer_base.AddStretchSpacer(1)

        # Fixed-height bottom donation section
        btn_don = wx.BitmapButton(self, wx.ID_ANY, bmp_paypal, size=wx.DefaultSize, style=wx.LEFT)
        btn_don.SetToolTip(_("Click here to make a donation to the Videomass project."))
        sizer_base.Add(btn_don, 0, wx.ALIGN_CENTER, 0)

        msg = _(
            "This is free and open-source software. If you find it "
            "useful, please consider making a donation to support "
            "its development. Thank you ❤️"
        )
        donations = wx.StaticText(self, wx.ID_ANY, msg, style=wx.ALIGN_CENTER)
        donations.Wrap(500)
        sizer_base.Add(donations, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 10)
        sizer_base.Add(0, 10)
        self.SetSizer(sizer_base)

        if self.appdata["ostype"] == "Darwin":
            welcome.SetFont(wx.Font(16, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
            version.SetFont(wx.Font(13, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        else:
            welcome.SetFont(wx.Font(14, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
            version.SetFont(wx.Font(11, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_LIGHT))

        self.SetBackgroundColour(colorscheme["BACKGRD"])
        welcome.SetForegroundColour(colorscheme["TXT0"])
        version.SetForegroundColour(colorscheme["TXT0"])
        donations.SetForegroundColour(colorscheme["TXT0"])

        self.Bind(wx.EVT_BUTTON, self.on_donate, btn_don)

    def on_donate(self, event):
        """Open donation page."""
        services_ctrl.open_web_link("donate")

    def _select_topic(self, topic: str) -> None:
        """Notify MainFrame to switch to file import with the chosen topic."""
        pub.sendMessage("SELECT_TOPIC", topic=topic)
