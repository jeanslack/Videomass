# -*- coding: UTF-8 -*-
"""
Name: video_to_sequence.py
Purpose: A simple images extractor UI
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
import wx.lib.agw.floatspin as FS
import wx.lib.agw.hyperlink as hpl
from pubsub import pub

from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_dialogs.filter_scale import Scale
from videomass.vdms_io.checkup import check_files
from videomass.vdms_main.state import AppState
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.media_stream_utils import extract_video_stream
from videomass.vdms_utils.utils import (
    trailing_name_with_prog_digit,
    update_timeseq_duration,
)
from videomass.vdms_utils.widget_utils import NormalTransientPopup


class VideoToSequence(wx.Panel):
    """
    UI for extracting frames, tiled mosaics, or animated GIFs
    from videos.
    """

    VIOLET = "#D64E93"

    def __init__(self, parent: wx.Window, state: AppState):
        """Widgets Initializing"""
        super().__init__(parent, -1, style=wx.BORDER_THEME)
        app = wx.GetApp()
        self.appdata = app.appset
        self.state = state
        icons = app.iconset
        color_info = self.appdata["colorscheme"]["INFO"]

        self.opt = {"Scale": "scale=w=320:h=-1", "Setdar": "", "Setsar": ""}
        bmpresize = get_bmp(icons["scale"], (16, 16))
        self.bmpreset = get_bmp(icons["clear"], (16, 16))

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add((20, 20))
        btn_quicktip = wx.Button(self, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(color_info))
        sizer.Add(btn_quicktip, 0, wx.ALL, 5)
        sizer.Add((20, 20))

        choices = [
            _("Create thumbnails"),
            _("Create tiled mosaics"),
            _("Create animated GIF"),
        ]
        self.rdbx_opt = wx.RadioBox(
            self,
            wx.ID_ANY,
            _("Options"),
            choices=choices,
            majorDimension=1,
            style=wx.RA_SPECIFY_ROWS,
        )
        self.rdbx_opt.SetSelection(0)
        sizer.Add(self.rdbx_opt, 0, wx.ALL | wx.EXPAND, 5)

        sbox = wx.StaticBox(self, wx.ID_ANY)
        boxctrl = wx.StaticBoxSizer(sbox, wx.VERTICAL)
        sizer.Add(boxctrl, 0, wx.ALL | wx.EXPAND, 5)

        siz_ctrl = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_ctrl)
        self.lbl_rate = wx.StaticText(sbox, wx.ID_ANY, label="FPS:")
        siz_ctrl.Add(self.lbl_rate, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 5)
        self.spin_rate = FS.FloatSpin(
            sbox,
            wx.ID_ANY,
            min_val=0.1,
            max_val=30.0,
            increment=0.1,
            value=0.2,
            agwStyle=FS.FS_LEFT,
            size=(120, -1),
        )
        self.spin_rate.SetFormat("%f")
        self.spin_rate.SetDigits(1)
        siz_ctrl.Add(self.spin_rate, 0, wx.ALL, 5)

        self.btn_resize = wx.Button(sbox, wx.ID_ANY, _("Resize"))
        self.btn_resize.SetBitmap(bmpresize, wx.LEFT)
        siz_ctrl.Add(self.btn_resize, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.lbl_frmt = wx.StaticText(sbox, wx.ID_ANY, label=_("Output format:"))
        siz_ctrl.Add(self.lbl_frmt, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 5)
        self.cmb_frmt = wx.ComboBox(
            sbox,
            wx.ID_ANY,
            choices=["jpeg", "png", "bmp", "gif"],
            size=(160, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self.cmb_frmt.SetSelection(2)
        siz_ctrl.Add(self.cmb_frmt, 0, wx.ALL, 5)

        siz_tile = wx.FlexGridSizer(4, 4, 0, 0)
        boxctrl.Add(siz_tile, 0, wx.TOP | wx.BOTTOM, 10)

        tile_specs = [
            ("lbl_rows", _("Rows:"), "spin_rows", "4", 2, 32),
            ("lbl_cols", _("Columns:"), "spin_cols", "4", 2, 32),
            ("lbl_pad", "Padding:", "spin_pad", "2", 0, 32),
            ("lbl_marg", "Margin:", "spin_marg", "2", 0, 32),
        ]
        for lbl_attr, lbl_text, spin_attr, default_val, min_v, max_v in tile_specs:
            lbl = wx.StaticText(sbox, wx.ID_ANY, label=lbl_text)
            lbl.Disable()
            siz_tile.Add(lbl, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 5)
            setattr(self, lbl_attr, lbl)

            spin = wx.SpinCtrl(
                sbox,
                wx.ID_ANY,
                default_val,
                min=min_v,
                max=max_v,
                style=wx.TE_PROCESS_ENTER,
            )
            spin.Disable()
            siz_tile.Add(spin, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
            setattr(self, spin_attr, spin)

        siz_addparams = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_addparams, 0, wx.EXPAND, 0)
        self.ckbx_edit = wx.CheckBox(sbox, wx.ID_ANY, _("Edit"))
        siz_addparams.Add(self.ckbx_edit, 0, wx.ALL | wx.EXPAND, 5)
        self.txt_args = wx.TextCtrl(sbox, wx.ID_ANY, size=(700, -1))
        self.txt_args.Disable()
        siz_addparams.Add(self.txt_args, 1, wx.ALL | wx.EXPAND, 5)

        sizer.Add((20, 20))
        fgs1 = wx.BoxSizer(wx.VERTICAL)
        sizer_link1 = wx.BoxSizer(wx.HORIZONTAL)
        fgs1.Add(sizer_link1)
        lbl_msg1 = wx.StaticText(self, wx.ID_ANY, label=_("Official FFmpeg documentation:"))
        link1 = hpl.HyperLinkCtrl(
            self,
            -1,
            "image2",
            URL="https://ffmpeg.org/ffmpeg-formats.html#image2",
        )
        link2 = hpl.HyperLinkCtrl(
            self,
            -1,
            "FFmpeg FAQ",
            URL="https://ffmpeg.org/faq.html#How-do-I-encode-movie-to-single-pictures_003f",
        )
        link3 = hpl.HyperLinkCtrl(
            self,
            -1,
            "FFmpeg Wiki",
            URL="https://trac.ffmpeg.org/wiki/Create%20a%20thumbnail%20image%20every%20X%20seconds%20of%20the%20video",
        )
        sizer_link1.Add(lbl_msg1, 0, wx.ALL | wx.EXPAND, 5)
        sizer_link1.Add(link1)
        sizer_link1.Add((20, 20))
        sizer_link1.Add(link2)
        sizer_link1.Add((20, 20))
        sizer_link1.Add(link3)

        sizer_link2 = wx.BoxSizer(wx.HORIZONTAL)
        fgs1.Add(sizer_link2)
        lbl_msg2 = wx.StaticText(self, wx.ID_ANY, label=_("Other unofficial resources:"))
        link4 = hpl.HyperLinkCtrl(
            self,
            -1,
            "Help Tile filter",
            URL="http://underpop.online.fr/f/ffmpeg/help/tile.htm.gz",
        )
        link5 = hpl.HyperLinkCtrl(
            self,
            -1,
            "High quality gif",
            URL="http://blog.pkh.me/p/21-high-quality-gif-with-ffmpeg.html",
        )
        sizer_link2.Add(lbl_msg2, 0, wx.ALL | wx.EXPAND, 5)
        sizer_link2.Add(link4)
        sizer_link2.Add((20, 20))
        sizer_link2.Add(link5)
        sizer.Add(fgs1, 0, wx.ALL | wx.EXPAND, 5)
        self.SetSizer(sizer)

        font_size = 11 if self.appdata["ostype"] == "Darwin" else 8
        link_font = wx.Font(font_size, wx.SWISS, wx.NORMAL, wx.NORMAL)
        lbl_msg1.SetFont(link_font)
        lbl_msg2.SetFont(link_font)

        self.spin_rate.SetToolTip(
            _("Set FPS control from 0.1 to 30.0 fps. The higher this value, the more images will be extracted.")
        )
        self.spin_pad.SetToolTip(_("Spaces around the mosaic tiles. From 0 to 32 pixels"))
        self.spin_marg.SetToolTip(_("Spaces around the mosaic borders. From 0 to 32 pixels"))

        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)
        self.Bind(wx.EVT_CHECKBOX, self.on_edit, self.ckbx_edit)
        self.Bind(wx.EVT_RADIOBOX, self.on_options, self.rdbx_opt)
        self.Bind(wx.EVT_BUTTON, self.on_resizing, self.btn_resize)

    def _set_tile_controls_enabled(self, enable: bool) -> None:
        """ "Enable/disable tile controls"""
        for ctrl in (
            self.lbl_rows,
            self.lbl_cols,
            self.lbl_pad,
            self.lbl_marg,
            self.spin_rows,
            self.spin_cols,
            self.spin_pad,
            self.spin_marg,
        ):
            ctrl.Enable(enable)

    def on_help(self, event):
        """
        event on button help
        """
        msg = _(
            "1. Select an imported video file or an animated image."
            "\n\n2. (Optional, recommended) To extract frames from a specific "
            "slice of time, use the Timeline editor (CTRL+T) by adjusting the "
            '"Start" and "End" duration values—otherwise, all frames from the '
            "entire file will be extracted."
            "\n\n3. Select an output format (jpg, png, bmp)."
            "\n\n4. Start the conversion."
            "\n\nThe images produced will be saved in a folder "
            "named 'Movie_to_Pictures' with a sequential number, "
            "in the path you specify."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg, wrap=500)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()

    def on_edit(self, event):
        """
        edit in place with additional paramemeters
        """
        if self.ckbx_edit.IsChecked():
            self.spin_rate.Disable()
            self.cmb_frmt.Disable()
            self.lbl_rate.Disable()
            self.lbl_frmt.Disable()
            self.btn_resize.Disable()
            self._set_tile_controls_enabled(False)
            self.txt_args.Enable()
            arg = self.update_arguments(self.cmb_frmt.GetValue())
            self.txt_args.write(arg[1])
            return

        sel = self.rdbx_opt.GetSelection()
        if sel == 0:
            self.spin_rate.Enable()
            self.lbl_rate.Enable()
        if sel in (0, 1):
            self.cmb_frmt.Enable()
            self.lbl_frmt.Enable()
            self.btn_resize.Enable()
            self._set_tile_controls_enabled(sel == 1)
        elif sel == 2:
            self.btn_resize.Enable()

        self.txt_args.Clear()
        self.txt_args.Disable()

    def on_options(self, event):
        """
        Available user options
        """
        sel = self.rdbx_opt.GetSelection()
        self.txt_args.Clear()

        if sel == 0:
            self.cmb_frmt.SetSelection(2)
            self._set_tile_controls_enabled(False)
        elif sel == 1:
            self.cmb_frmt.SetSelection(1)
            self.lbl_rate.Disable()
            self.spin_rate.Disable()
            self._set_tile_controls_enabled(True)
        elif sel == 2:
            self.cmb_frmt.SetSelection(3)
            self.cmb_frmt.Disable()
            self.lbl_frmt.Disable()
            self.lbl_rate.Disable()
            self.spin_rate.Disable()
            self._set_tile_controls_enabled(False)

        self.on_edit(self)

    def file_selection(self):
        """
        Gets the selected file on files list and returns an object
        of type list [int(index)), (str('selected file name')].
        Returns None if no files are selected.
        """
        if len(self.state.file_src) == 1:
            return (0, self.state.file_src[0])

        if not self.state.filedropselected:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return None

        selected = self.state.filedropselected
        return (self.state.file_src.index(selected), selected)

    def on_resizing(self, event):
        """
        Enable or disable scale, setdar and setsar filters
        """
        selected = self.file_selection()
        if not selected:
            return

        kwa = extract_video_stream(self.state.data_files[selected[0]])
        if not kwa:
            wx.MessageBox(
                _("The selected file is not a frame or a video file"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        with Scale(
            self,
            self.opt["Scale"],
            self.opt["Setdar"],
            self.opt["Setsar"],
            self.bmpreset,
            **kwa,
        ) as sizing:
            if sizing.ShowModal() == wx.ID_OK:
                data = sizing.getvalue()
                if not any(data.values()):
                    self.btn_resize.SetBackgroundColour(wx.NullColour)
                    self.opt["Setdar"] = ""
                    self.opt["Setsar"] = ""
                    self.opt["Scale"] = "scale=w=320:h=-2"
                else:
                    self.btn_resize.SetBackgroundColour(wx.Colour(self.VIOLET))
                    self.opt["Scale"] = data["scale"]
                    self.opt["Setdar"] = data["setdar"]
                    self.opt["Setsar"] = data["setsar"]

    def update_arguments(self, fmt):
        """
        Given a image format return the corresponding
        ffmpeg argument
        """
        sel = self.rdbx_opt.GetSelection()
        if sel == 1:
            rows = self.spin_rows.GetValue()
            cols = self.spin_cols.GetValue()
            pad = self.spin_pad.GetValue()
            marg = self.spin_marg.GetValue()
            scale = self.opt["Scale"]
            if self.opt["Setdar"]:
                scale = f"{scale},{self.opt['Setdar']}"
            if self.opt["Setsar"]:
                scale = f"{scale},{self.opt['Setsar']}"
            return (
                "-skip_frame nokey",
                f'-vf "{scale},tile={rows}x{cols}:padding={pad}:margin={marg}:color=White" -an -fps_mode vfr',
            )

        if sel == 2:
            setf = ""
            if self.opt["Setdar"]:
                setf = f",{self.opt['Setdar']}"
            if self.opt["Setsar"]:
                setf = f"{setf},{self.opt['Setsar']}"
            flt = (
                f"fps=10,{self.opt['Scale']}:flags=lanczos,split=2 "
                f"[a][b]; [a] palettegen [pal]; [b] "
                f"[pal] paletteuse{setf}"
            )
            return ("", f'-vf "{flt}" -loop 0')

        scale = self.opt["Scale"]
        if self.opt["Setdar"]:
            scale = f"{scale},{self.opt['Setdar']}"
        if self.opt["Setsar"]:
            scale = f"{scale},{self.opt['Setsar']}"

        fps = self.spin_rate.GetValue()
        pix_fmts = {
            "jpeg": " -pix_fmt yuvj420p",
            "png": " -pix_fmt rgb24",
            "bmp": " -pix_fmt bgr24",
            "gif": "",
        }
        return ("", f'-fps_mode cfr -r {fps} -vf "{scale}"{pix_fmts[fmt]}')

    def on_start(self):
        """
        Check before Builds FFmpeg command arguments
        """
        selected = self.file_selection()
        if not selected:
            return

        index, clicked = selected
        if not extract_video_stream(self.state.data_files[index]):
            wx.MessageBox(
                _("Invalid file: '{}'").format(clicked),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        checking = check_files(
            (clicked,),
            self.appdata["outputdir"],
            self.appdata["outputdir_asinput"],
            self.appdata["filesuffix"],
            self.cmb_frmt.GetValue(),
            self.state.outputnames,
        )
        if not checking:
            return

        self.build_args(clicked, checking[1])

    def build_args(self, filename, outfile):
        """
        Save as files image the selected video input. The saved
        images are named as file name + a progressive number + .jpg
        and placed in a folder with the same file name + a progressive
        number in the chosen output path.
        """
        destdir = os.path.dirname(outfile[0])
        outputdir = trailing_name_with_prog_digit(destdir, "Movie_to_Pictures")

        if self.cmb_frmt.GetValue() != "gif":
            namesplit = os.path.splitext(outfile[0])
            fileout = f"{namesplit[0]}_%d{namesplit[1]}"
        else:
            fileout = outfile[0]

        outfilename = os.path.join(outputdir, os.path.basename(fileout))
        arg = self.update_arguments(self.cmb_frmt.GetValue())
        preargs = arg[0]

        if self.txt_args.IsEnabled():
            user_txt = f"{self.txt_args.GetValue()} -y".strip()
        else:
            user_txt = f"{arg[1]} {self.txt_args.GetValue()} -y".strip()

        dur, ss, et = update_timeseq_duration(self.state.time_seq, self.state.duration)
        kwargs = {
            "logname": "From Movie to Pictures.log",
            "type": "video_to_sequence",
            "duration": dur,
            "start-time": ss,
            "end-time": et,
            "filename": filename,
            "outputdir": outputdir,
            "args": (user_txt, outfilename),
            "pre-input-1": preargs,
            "preset name": "From Movies to Pictures",
        }
        keyval = self.update_dict(filename, outputdir)
        with Formula(
            self,
            (700, 280),
            self.state.movetotrash,
            self.state.emptylist,
            **keyval,
        ) as ending:
            if ending.ShowModal() != wx.ID_OK:
                return
            self.state.movetotrash, self.state.emptylist = ending.getvalue()

        try:
            os.makedirs(outputdir, mode=0o777)
        except OSError as err:
            wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
            return

        pub.sendMessage(
            "START_PROCESSING",
            proc_type=kwargs["type"],
            logname=kwargs["logname"],
            datalist=kwargs,
        )

    def update_dict(self, filename, outputdir):
        """
        Update information before send to epilogue
        """
        if not self.state.time_seq:
            sst = endt = _("Same as source")
        else:
            parts = self.state.time_seq.split()
            sst, endt = parts[1], parts[3]

        if self.txt_args.IsEnabled():
            args = _("Enabled")
            rate = "Disabled"
            resize = rows = cols = pad = marg = ""
        else:
            args = _("Disabled")
            resize = f"{self.opt['Scale']} {self.opt['Setdar']} {self.opt['Setsar']}"
            sel = self.rdbx_opt.GetSelection()
            if sel == 0:
                rate = self.spin_rate.GetValue()
                rows = cols = pad = marg = ""
            elif sel == 1:
                rate = ""
                rows = self.spin_rows.GetValue()
                cols = self.spin_cols.GetValue()
                pad = self.spin_pad.GetValue()
                marg = self.spin_marg.GetValue()
            else:
                rate = rows = cols = pad = marg = ""

        keys = _(
            "Selected File\nOutput Format\n"
            "Destination\nRate (fps)\nResizing\n"
            "Mosaic rows\nMosaic columns\nMosaic padding\n"
            "Mosaic margin\nCustom Arguments\n"
            "Start of segment\nDuration"
        )
        vals = (
            f"{filename}\n{self.cmb_frmt.GetValue()}\n{outputdir}"
            f"\n{rate}\n{resize}\n{rows}\n{cols}\n{pad}\n{marg}"
            f"\n{args}\n{sst}\n{endt}"
        )
        return {"key": keys, "val": vals}
