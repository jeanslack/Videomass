# -*- coding: UTF-8 -*-
"""
Name: concatenate.py
Purpose: A simple concat demuxer UI
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.11.2026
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
import wx.lib.agw.hyperlink as hpl
from pubsub import pub

from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_io.checkup import check_files
from videomass.vdms_main.state import AppState
from videomass.vdms_utils.utils import integer_to_time
from videomass.vdms_utils.widget_utils import NormalTransientPopup


def compare_media_param(data):
    """
    Validate FFprobe JSON data to ensure all items in the list share
    the same codec, video dimensions, and audio sample rate before
    concatenating.
    """
    if len(data) == 1:
        return (
            "info",
            _("At least two files are required to perform concatenation."),
        )

    image_codecs = {"mjpeg", "png", "webp", "gif", "bmp", "tiff", "apng"}
    com = {}
    mediatype = []

    for streams in data:
        fmt = streams.get("format", {})
        name = fmt.get("filename")
        # it stop if is 0 (N/A) or <= 40 ms (single frame)
        if fmt.get("duration", 0) <= 40:
            return (
                "info",
                _(
                    "Static images or files without a valid duration "
                    "cannot be concatenated directly. "
                    'Please, use "Still Image Maker" for this task.'
                ),
            )
        com[name] = {}
        for items in streams.get("streams", []):
            codec_type = items.get("codec_type")
            codec_name = items.get("codec_name")
            mediatype.append(codec_type)

            if codec_type == "video":
                if codec_name in image_codecs:
                    return (
                        "info",
                        _("Image formats (static or animated) cannot be concatenated with stream copy."),
                    )
                size = f"{items.get('width')}x{items.get('height')}"
                com[name][items.get("index")] = [codec_name, size]
            elif codec_type == "audio":
                com[name][items.get("index")] = [
                    codec_name,
                    items.get("sample_rate"),
                ]

    if not com or not mediatype:
        return ("error", _("Invalid data found"))

    totest = next(iter(com.values()))
    if not all(val == totest for val in com.values()):
        return (
            "info",
            _(
                'The files do not have the same "codec_types", '
                'same "sample_rate" or same "width" or "height". '
                "Unable to proceed."
            ),
        )
    return None, mediatype[0]


class Conc_Demuxer(wx.Panel):
    """Concat demuxer UI to concatenate media files without re-encoding."""

    def __init__(self, parent: wx.Window, state: AppState):
        super().__init__(parent, -1, style=wx.BORDER_THEME)
        self.appdata = wx.GetApp().appset
        self.state = state
        self.cachedir = self.appdata["cachedir"]
        color_info = self.appdata["colorscheme"]["INFO"]

        self.args = ""
        self.duration = None
        self.ext = None
        self.mediatype = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add((20, 20))
        btn_quicktip = wx.Button(self, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(color_info))
        sizer.Add(btn_quicktip, 0, wx.ALL, 5)
        sizer.Add((20, 20))

        sizer_link2 = wx.BoxSizer(wx.HORIZONTAL)
        sizer.Add(sizer_link2)
        self.lbl_msg3 = wx.StaticText(self, wx.ID_ANY, label=_("Videomass Documentation:"))
        page = "https://github.ioUser_Interface_Overview_en.pdf"
        link2 = hpl.HyperLinkCtrl(self, -1, "User Interface Overview", URL=page)
        sizer_link2.Add(self.lbl_msg3, 0, wx.ALL | wx.EXPAND, 5)
        sizer_link2.Add(link2)

        sizer_link1 = wx.BoxSizer(wx.HORIZONTAL)
        sizer.Add(sizer_link1)
        self.lbl_msg2 = wx.StaticText(self, wx.ID_ANY, label=_("Official FFmpeg documentation:"))
        link1 = hpl.HyperLinkCtrl(
            self,
            -1,
            "Concat",
            URL="https://ffmpeg.org",
        )
        sizer_link1.Add(self.lbl_msg2, 0, wx.ALL | wx.EXPAND, 5)
        sizer_link1.Add(link1)
        self.SetSizer(sizer)

        font_size = 11 if self.appdata["ostype"] == "Darwin" else 8
        link_font = wx.Font(font_size, wx.SWISS, wx.NORMAL, wx.NORMAL)
        self.lbl_msg2.SetFont(link_font)
        self.lbl_msg3.SetFont(link_font)

        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)

    def on_help(self, event):
        """
        event on button help
        """
        msg = _(
            "- The concatenation function works only with "
            "audio files or only with video files."
            "\n\n- The order of concatenation depends on the order in "
            "which the files were added."
            "\n\n- The output file name will take the same name as the "
            "first file added (also depending on the "
            "settings made in the preferences dialog or the renaming "
            "functions used)."
            "\n\n- Video files must have the exact same streams, the same "
            "codecs, and the same width/height, though they can be wrapped in "
            "different container formats."
            "\n\n- Audio files must have the exact same formats, "
            "the same codecs, and an equal sample rate."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg, wrap=500)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()

    def on_start(self):
        """
        Builds FFmpeg command arguments
        """
        fsource = self.state.file_src
        ftext = os.path.join(self.cachedir, "tmp", "flist.txt")

        diff = compare_media_param(self.state.data_files)
        if diff[0] == "error":
            wx.MessageBox(diff[1], "Videomass", wx.ICON_ERROR, self)
            return
        if diff[0] == "info":
            wx.MessageBox(diff[1], "Videomass", wx.ICON_INFORMATION, self)
            return

        self.mediatype = diff[1]
        self.ext = os.path.splitext(fsource[0])[1].lstrip(".")
        self.duration = sum(self.state.duration)
        # need escaping some chars on textstr
        textstr = [f"file '{f.replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for f in fsource]
        self.args = (
            ftext,
            "-map 0:v? -map_chapters 0 -map 0:s? -map 0:a? -map_metadata 0 -c copy",
        )
        with open(ftext, "w", encoding="utf-8") as txt:
            txt.write("\n".join(textstr))

        checking = check_files(
            (fsource[0],),
            self.appdata["outputdir"],
            self.appdata["outputdir_asinput"],
            self.appdata["filesuffix"],
            self.ext,
            self.state.outputnames,
        )
        if not checking:
            return

        self.build_args(fsource, checking[1][0])

    def build_args(self, filesrc, newfile):
        """
        Redirect to processing
        """
        logname = "Concatenate Media File.log"
        kwargs = {
            "logname": logname,
            "type": "concat_demuxer",
            "source": filesrc,
            "destination": newfile,
            "args": self.args,
            "nmax": len(filesrc),
            "duration": self.duration,
            "start-time": "",
            "end-time": "",
            "preset name": "Concatenate media files",
        }
        keyval = self.update_dict(newfile)
        with Formula(
            self,
            (700, 170),
            self.state.movetotrash,
            self.state.emptylist,
            **keyval,
        ) as ending:
            if ending.ShowModal() == wx.ID_OK:
                self.state.movetotrash, self.state.emptylist = ending.getvalue()
                pub.sendMessage(
                    "START_PROCESSING",
                    proc_type=kwargs["type"],
                    logname=logname,
                    datalist=kwargs,
                )

    def update_dict(self, dest_path):
        """
        Update information before send to epilogue
        """
        lenfile = len(self.state.file_src)
        dur = integer_to_time(self.duration)
        keys = _("Items to concatenate\nFile destination\nOutput Format\nOutput multimedia type\nDuration")
        vals = f"{lenfile}\n{dest_path}\n{self.ext}\n{self.mediatype}\n{dur}"
        return {"key": keys, "val": vals}
