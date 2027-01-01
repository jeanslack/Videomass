# -*- coding: UTF-8 -*-
"""
Name: audiocuesplit.py
Porpose: audio CUE splitter interface
Compatibility: Python3, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyright: 2023 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.12.2026
Code checker: ruff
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
from codecs import lookup

import wx
import wx.lib.scrolledpanel as scrolled
from pubsub import pub

from videomass.vdms_dialogs.cuesplitter_dlgs.cd_datacue import Cue_CD_Info
from videomass.vdms_dialogs.cuesplitter_dlgs.track_tag import TrackTag
from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.probe_worker import GenericTaskWorker
from videomass.vdms_utils.get_bmpfromsvg import get_bmp


try:
    from ffcuesplitter.cuesplitter import FFCueSplitter
    from ffcuesplitter.exceptions import FFCueSplitterError
    from ffcuesplitter.utils import sanitize

    HAS_FFCUESPLITTER = True
except ImportError:
    FFCueSplitter = None
    FFCueSplitterError = Exception
    sanitize = None
    HAS_FFCUESPLITTER = False


import logging

from videomass.vdms_dialogs.list_warning import ListWarning


class CueWarningCollector(logging.Handler):
    """Collects WARNING+ messages from ffcuesplitter during CUE probing."""

    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.warnings: dict[str, str] = {}

    def emit(self, record: logging.LogRecord) -> None:
        msg = record.getMessage()
        # Es. "Skipping track 2 ('New Pony'): start time exceeds audio file duration."
        if ":" in msg:
            head, detail = msg.split(":", maxsplit=1)
            self.warnings[head.strip()] = detail.strip()
        else:
            self.warnings[f"Warning {len(self.warnings) + 1}"] = msg


def _get_codec_quality_items(_format_):
    """
    Given an audio format, it returns the corresponding
    audio compression references,if available.
    """
    qualities = {
        "wav": {"Auto": ""},
        "flac": {
            "Auto": "",
            "very high quality": "-compression_level 0",
            "quality 1": "-compression_level 1",
            "quality 2": "-compression_level 2",
            "quality 3": "-compression_level 3",
            "quality 4": "-compression_level 4",
            "Standard quality": "-compression_level 5",
            "quality 6": "-compression_level 6",
            "quality 7": "-compression_level 7",
            "low quality": "-compression_level 8",
        },
        "ogg": {
            "Auto": "",
            "very poor quality": "-aq 1",
            "VBR 92 kbit/s": "-aq 2",
            "VBR 128 kbit/s": "-aq 3",
            "VBR 160 kbit/s": "-aq 4",
            "VBR 175 kbit/s": "-aq 5",
            "VBR 192 kbit/s": "-aq 6",
            "VBR 220 kbit/s": "-aq 7",
            "VBR 260 kbit/s": "-aq 8",
            "VBR 320 kbit/s": "-aq 9",
            "very good quality": "-aq 10",
        },
        "opus": {
            "Auto": "",
            "low quality 0": "-compression_level 0",
            "low quality 1": "-compression_level 1",
            "quality 2": "-compression_level 2",
            "quality 3": "-compression_level 3",
            "quality 4": "-compression_level 4",
            "medium quality 5": "-compression_level 5",
            "quality 6": "-compression_level 6",
            "quality 7": "-compression_level 7",
            "quality 8": "-compression_level 8",
            "high quality 9": "-compression_level 9",
            "highest quality 10 (default)": "-compression_level 10",
        },
        "mp3": {
            "Auto": "",
            "VBR 128 kbit/s (low quality)": "-b:a 128k",
            "VBR 160 kbit/s": "-b:a 160k",
            "VBR 192 kbit/s": "-b:a 192k",
            "VBR 260 kbit/s": "-b:a 260k",
            "CBR 320 kbit/s (very good quality)": "-b:a 320k",
        },
    }
    return qualities[_format_]


class CueSplitterGui(wx.Panel):
    """Main panel for CUE sheet audio track splitting via FFcuesplitter."""

    def __init__(self, parent: wx.Window, state: AppState):
        super().__init__(parent, -1, style=wx.TAB_TRAVERSAL)
        self.state = state
        get = wx.GetApp()
        self.appdata = get.appset
        icons = get.iconset

        self.data = None
        self.author = None
        self.album = None
        self._log_collector = None

        bmp_open = get_bmp(icons["open_cue"], (16, 16))
        bmp_cdinfo = get_bmp(icons["CDinfo"], (16, 16))

        sizer_base = wx.BoxSizer(wx.VERTICAL)
        sizer_base.Add((0, 6))

        # 1. Top Box: CUE File Input & Character Encoding
        box_cue = wx.StaticBox(self, wx.ID_ANY, _("CUE Sheet Source"))
        sizer_cue_box = wx.StaticBoxSizer(box_cue, wx.VERTICAL)
        sizer_base.Add(sizer_cue_box, 0, wx.ALL | wx.EXPAND, 5)

        sizer_cuefile = wx.BoxSizer(wx.HORIZONTAL)
        sizer_cue_box.Add(sizer_cuefile, 0, wx.ALL | wx.EXPAND, 5)

        self.txt_path_cue = wx.TextCtrl(
            box_cue,
            wx.ID_ANY,
            "",
            style=wx.TE_PROCESS_ENTER | wx.TE_READONLY,
        )
        self.txt_path_cue.SetHint(_("Select a .cue file to inspect tracks..."))
        sizer_cuefile.Add(self.txt_path_cue, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        self.btn_import = wx.Button(box_cue, wx.ID_ANY, "", size=(40, -1))
        self.btn_import.SetBitmap(bmp_open, wx.LEFT)
        self.btn_import.SetToolTip(_("Import a CUE sheet file"))

        sizer_cuefile.Add(self.btn_import, 0, wx.ALIGN_CENTER_VERTICAL, 0)

        self.btn_cdinfo = wx.Button(box_cue, wx.ID_ANY, "", size=(40, -1))
        self.btn_cdinfo.SetBitmap(bmp_cdinfo, wx.LEFT)
        self.btn_cdinfo.SetToolTip(_("Audio CD informations"))
        sizer_cuefile.AddSpacer(10)
        sizer_cuefile.Add(self.btn_cdinfo, 0, wx.ALIGN_CENTER_VERTICAL, 0)

        sizer_cenc = wx.BoxSizer(wx.HORIZONTAL)
        sizer_cue_box.Add(sizer_cenc, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)

        self.ckbx_charsenc = wx.CheckBox(box_cue, wx.ID_ANY, _("Custom character encoding:"))
        self.ckbx_charsenc.Disable()
        sizer_cenc.Add(self.ckbx_charsenc, 0, wx.ALIGN_CENTER_VERTICAL, 0)

        self.txt_charsenc = wx.TextCtrl(
            box_cue,
            wx.ID_ANY,
            "auto",
            style=wx.TE_PROCESS_ENTER,
            size=(140, -1),
        )
        self.txt_charsenc.Disable()
        self.txt_charsenc.SetToolTip(
            _(
                "If invalid, type in this text field the correct encoding of "
                "the corresponding CUE file, for example:\n"
                "utf-8, ascii, iso-8859-15, cp1257, etc."
            )
        )
        sizer_cenc.Add(self.txt_charsenc, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 8)

        self.btn_confirm = wx.Button(box_cue, wx.ID_ANY, _("Apply"))
        self.btn_confirm.Disable()
        sizer_cenc.Add(self.btn_confirm, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 8)

        # 2. Central Split Area: Options (Left) + Tracklist (Right)
        sizer_div = wx.BoxSizer(wx.HORIZONTAL)
        sizer_base.Add(sizer_div, 1, wx.EXPAND)

        # Left Column: Settings
        box_opt_sb = wx.StaticBox(self, wx.ID_ANY, _("Settings"))
        boxoptions = wx.StaticBoxSizer(box_opt_sb, wx.VERTICAL)
        sizer_div.Add(boxoptions, 0, wx.ALL | wx.EXPAND, 5)

        panelscroll = scrolled.ScrolledPanel(
            box_opt_sb,
            -1,
            size=(260, -1),
            style=wx.TAB_TRAVERSAL | wx.BORDER_NONE,
            name="panelscr",
        )
        fgs1 = wx.BoxSizer(wx.VERTICAL)

        self.lbl_formats = wx.StaticText(panelscroll, wx.ID_ANY, label=_("Audio format:"))
        fgs1.Add(self.lbl_formats, 0, wx.TOP | wx.LEFT | wx.RIGHT, 5)
        self.cmbx_formats = wx.ComboBox(
            panelscroll,
            wx.ID_ANY,
            choices=("wav", "flac", "opus", "mp3", "ogg"),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        # self.appdata["cueformat_sel"]
        self.cmbx_formats.SetSelection(self.appdata["cueformat_sel"])
        fgs1.Add(self.cmbx_formats, 0, wx.ALL | wx.EXPAND, 5)

        self.lbl_quality = wx.StaticText(panelscroll, wx.ID_ANY, label=_("Quality/Bitrate:"))
        fgs1.Add(self.lbl_quality, 0, wx.TOP | wx.LEFT | wx.RIGHT, 5)
        items = _get_codec_quality_items(self.cmbx_formats.GetValue())
        self.cmbx_quality = wx.ComboBox(
            panelscroll,
            wx.ID_ANY,
            choices=list(items.keys()),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self.cmbx_quality.SetSelection(self.appdata.get("cuequality_sel", 0))
        fgs1.Add(self.cmbx_quality, 0, wx.ALL | wx.EXPAND, 5)

        self.ckbx_codec_copy = wx.CheckBox(panelscroll, wx.ID_ANY, _("Copy codec and format\n(very fast)"))
        self.ckbx_codec_copy.SetValue(self.appdata["cuecodec_copy"])
        fgs1.Add(self.ckbx_codec_copy, 0, wx.ALL, 5)

        fgs1.Add(
            wx.StaticLine(panelscroll, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            8,
        )
        lbl_outdir = wx.StaticText(panelscroll, wx.ID_ANY, label=_("Destination folder:"))
        fgs1.Add(lbl_outdir, 0, wx.TOP | wx.LEFT | wx.RIGHT, 5)

        sizer_outdir = wx.BoxSizer(wx.HORIZONTAL)
        fgs1.Add(sizer_outdir, 0, wx.EXPAND | wx.ALL, 5)
        self.txt_out = wx.TextCtrl(
            panelscroll,
            wx.ID_ANY,
            "",
            style=wx.TE_PROCESS_ENTER | wx.TE_READONLY,
        )
        self.btn_out = wx.Button(panelscroll, wx.ID_ANY, "...", size=(38, -1))
        sizer_outdir.Add(self.txt_out, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 4)
        sizer_outdir.Add(self.btn_out, 0, wx.ALIGN_CENTER_VERTICAL, 0)

        self.ckbx_collection = wx.CheckBox(panelscroll, wx.ID_ANY, _("Create collection folders\n(Author/Album)"))
        self.ckbx_collection.SetValue(self.appdata["cuetracks_colection"])
        fgs1.Add(self.ckbx_collection, 0, wx.ALL, 5)

        fgs1.Add(
            wx.StaticLine(panelscroll, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            8,
        )
        self.btn_tag = wx.Button(panelscroll, wx.ID_ANY, _("Edit tags"))
        fgs1.Add(self.btn_tag, 0, wx.EXPAND | wx.ALL, 5)
        panelscroll.SetSizer(fgs1)
        panelscroll.SetupScrolling(scroll_x=False)
        boxoptions.Add(panelscroll, 1, wx.ALL | wx.EXPAND, 2)

        # Right Column: Tracklist
        box_list_sb = wx.StaticBox(self, wx.ID_ANY, _("CUE Tracklist"))
        boxlistctrl = wx.StaticBoxSizer(box_list_sb, wx.VERTICAL)
        sizer_div.Add(boxlistctrl, 1, wx.ALL | wx.EXPAND, 5)

        self.tracklist = wx.ListCtrl(
            box_list_sb,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.BORDER_THEME | wx.LC_SINGLE_SEL,
        )
        boxlistctrl.Add(self.tracklist, 1, wx.ALL | wx.EXPAND, 5)
        w_trklist = self.appdata["cuetracks_column_width"]
        self.tracklist.InsertColumn(0, _("Track"), width=w_trklist[0])
        self.tracklist.InsertColumn(1, _("Author"), width=w_trklist[1])
        self.tracklist.InsertColumn(2, _("Title"), width=w_trklist[2])
        self.tracklist.InsertColumn(3, _("Duration"), width=w_trklist[3])
        self.tracklist.InsertColumn(4, _("Album"), width=w_trklist[4])

        self.SetSizer(sizer_base)
        self.Layout()

        # ----------------------Binder (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_import_cuefile, self.btn_import)
        self.Bind(wx.EVT_BUTTON, self.on_cd_info, self.btn_cdinfo)
        self.Bind(wx.EVT_BUTTON, self.on_track_tag, self.btn_tag)
        self.Bind(wx.EVT_CHECKBOX, self.on_enable_encoding, self.ckbx_charsenc)
        # self.Bind(wx.EVT_BUTTON, lambda evt: self.on_import_cuefile(evt, loadlast=True), self.btn_confirm)
        self.Bind(wx.EVT_BUTTON, self.on_charset_confirm, self.btn_confirm)
        self.Bind(wx.EVT_COMBOBOX, self.on_format_change, self.cmbx_formats)
        self.Bind(wx.EVT_CHECKBOX, self.on_codec_copy, self.ckbx_codec_copy)
        self.Bind(wx.EVT_BUTTON, self.on_request_outdir, self.btn_out)

        self.Bind(wx.EVT_SHOW, self.on_panel_show)
        self.on_file_save(self.appdata["outputdir"])
        self.on_codec_copy(None)

        pub.subscribe(self.on_file_save, "OUTPUT_DIR_CHANGED")

    def on_panel_show(self, event):
        """Update destination directory showing this panel"""
        if event.IsShown():
            self.on_file_save(self.appdata["outputdir"])
        event.Skip()

    def on_request_outdir(self, event):
        """Ask MainFrame to open the global destination folder dialog."""
        pub.sendMessage("REQUEST_OUTPUT_DIR")

    def on_file_save(self, path: str) -> None:
        """Set destination directory"""
        if self.appdata["outputdir_asinput"]:
            self.txt_out.SetValue(_("Same destination paths as source files"))
        else:
            self.txt_out.SetValue(path)

    def _detach_log_collector(self) -> dict[str, str]:
        """Captures the corresponding warning from the ffcuesplitter
        logger. Returns the dictionary of warnings."""
        if self._log_collector is None:
            return {}
        logging.getLogger("ffcuesplitter").removeHandler(self._log_collector)
        warnings = dict(self._log_collector.warnings)
        self._log_collector = None
        return warnings

    def on_cue_probed(self, audiotracks, error):
        """
        Callback method for worker thread.
        """
        if wx.IsBusy():
            wx.EndBusyCursor()
        if not self:
            return

        warnings = self._detach_log_collector()

        if error is not None:
            self.ckbx_charsenc.Enable()
            # reset all previous data before
            self.data = None
            self.author = None
            self.album = None
            self.tracklist.Freeze()
            self.tracklist.DeleteAllItems()
            self.tracklist.Thaw()
            wx.MessageBox(str(error), "Probe Error", wx.ICON_ERROR, self)
            return

        enc = self.data.chars_enc.get("encoding") or "auto"
        self.txt_charsenc.ChangeValue(enc)
        self.author = self.data.cue.meta.data.get("PERFORMER", "")
        self.album = self.data.cue.meta.data.get("ALBUM", "")
        self.ckbx_charsenc.Enable()

        self.set_data_list_ctrl()

        if warnings:
            with ListWarning(
                self,
                warnings,
                caption=_("Warning list"),
                header=_("Skipped tracks or warnings"),
                color_header=self.appdata["colorscheme"]["ERR0"],
                buttons="OK",
            ) as dlg:
                dlg.ShowModal()

    def load_cuefile(self, newincoming):
        """
        Load the imported CUE file using FFCueSplitter package.
        """
        self.txt_path_cue.SetValue(newincoming)
        newenc = " ".join(self.txt_charsenc.GetValue().split()) or "auto"

        self._detach_log_collector()
        self._log_collector = CueWarningCollector()
        logging.getLogger("ffcuesplitter").addHandler(self._log_collector)

        kwargs = {
            "filename": newincoming,
            "ffprobe_cmd": self.appdata["ffprobe_cmd"],
            "ffmpeg_cmd": self.appdata["ffmpeg_cmd"],
            "ffmpeg_default_args": self.appdata["ffmpeg-default-args"],
            "ffmpeg_loglevel": self.appdata["ffmpeg_loglev"].split()[1],
            "progress_meter": "standard",
            "characters_encoding": newenc,
            "auto_probe": False,
        }
        try:
            self.data = FFCueSplitter(**kwargs)
        except FFCueSplitterError as err:
            self._detach_log_collector()
            self.ckbx_charsenc.Enable()
            # reset all previous data before
            self.data = None
            self.author = None
            self.album = None
            self.tracklist.Freeze()
            self.tracklist.DeleteAllItems()
            self.tracklist.Thaw()
            wx.MessageBox(str(err), "Videomass", wx.ICON_ERROR, self)
            return

        wx.BeginBusyCursor()
        worker = GenericTaskWorker(
            target=self.data.probe_audio_sources,
            callback=self.on_cue_probed,
        )
        worker.start()

    def on_import_cuefile(self, event, loadlast=None):
        """Displays dialog for importing CUE files."""
        if loadlast:
            # changing char set reload cue file
            newincoming = self.txt_path_cue.GetValue()
            if newincoming and os.path.isfile(newincoming):
                self.load_cuefile(newincoming)
            return

        wildcard = "Source (*.cue;*.CUE)|*.cue;*.CUE|All files (*.*)|*.*"
        with wx.FileDialog(
            self,
            _("Open a CUE sheet"),
            "",
            "",
            wildcard,
            wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as filedlg:
            if filedlg.ShowModal() == wx.ID_CANCEL:
                return
            newincoming = filedlg.GetPath()

        self.txt_charsenc.ChangeValue("auto")
        self.ckbx_charsenc.SetValue(False)
        self.txt_charsenc.Disable()
        self.btn_confirm.Disable()
        self.load_cuefile(newincoming)

    def set_data_list_ctrl(self):
        """
        Populate tracklist control from parsed CUE tracks.
        """
        self.tracklist.DeleteAllItems()
        self.tracklist.Freeze()
        try:
            for num, item in enumerate(self.data.audiotracks):
                self.tracklist.InsertItem(num, str(item.get("TRACK_NUM", "N/A")))
                self.tracklist.SetItem(num, 1, item.get("PERFORMER", "N/A"))
                self.tracklist.SetItem(num, 2, item.get("TITLE", "N/A"))
                dur = item.get("DURATION")
                if isinstance(dur, (int, float)):
                    mins, secs = divmod(round(dur), 60)
                    hours, mins = divmod(mins, 60)
                    sec_str = f"{hours:02d}:{mins:02d}:{secs:02d}" if hours else f"{mins:02d}:{secs:02d}"
                else:
                    sec_str = "N/A"
                self.tracklist.SetItem(num, 3, sec_str)
                self.tracklist.SetItem(num, 4, item.get("ALBUM", "N/A"))
        finally:
            self.tracklist.Thaw()

    def on_cd_info(self, event):
        """Show a simple dialog of CD informations from CUE sheet data"""
        if self.data:
            with Cue_CD_Info(
                self,
                self.data.cue.meta.data,
                self.data.probedata,
                self.txt_path_cue.GetValue(),
                self.data.chars_enc,
            ) as dlg:
                dlg.ShowModal()
        else:
            with Cue_CD_Info(self) as dlg:
                dlg.ShowModal()

    def on_track_tag(self, event):
        """
        Show modal dialog with viewing and editing capabilities
        for audio track tags.
        """
        index = self.tracklist.GetFocusedItem()
        if self.data and index >= 0:
            with TrackTag(self, self.author, self.album, self.data.audiotracks, index) as trackinfo:
                if trackinfo.ShowModal() == wx.ID_OK:
                    data = trackinfo.getvalue()
                    if data:
                        self.author = data[0]
                        self.album = data[1]
                        self.data.audiotracks = data[2]
                        self.set_data_list_ctrl()
        else:
            with TrackTag(self) as trackinfo:
                trackinfo.ShowModal()

    def on_format_change(self, event):
        """
        Audio format selection
        """
        items = _get_codec_quality_items(self.cmbx_formats.GetValue())
        self.cmbx_quality.Clear()
        self.cmbx_quality.AppendItems(list(items.keys()))
        if self.cmbx_quality.GetCount() > 0:
            self.cmbx_quality.SetSelection(min(6, self.cmbx_quality.GetCount() - 1))

    def on_codec_copy(self, event):
        """
        Set for copy the source audio codec
        """
        is_copy = self.ckbx_codec_copy.IsChecked()
        self.cmbx_formats.Enable(not is_copy)
        self.cmbx_quality.Enable(not is_copy)

    def on_enable_encoding(self, event):
        """
        Check box event to Enable or Disable text field to
        enter custon characters encoding.
        """
        enabled = self.ckbx_charsenc.IsChecked()
        self.txt_charsenc.Enable(enabled)
        self.btn_confirm.Enable(enabled)

    def on_charset_enter(self, event):
        """
        Text control event for type custon characters encoding.
        This event enables the confirm button.
        """
        if self.btn_confirm.IsEnabled() is False:
            self.btn_confirm.Enable()

    def on_charset_confirm(self, event):
        """
        Button event to applying custon characters encoding.
        This event reload the previous cue file.
        """
        txtcodname = self.txt_charsenc.GetValue()
        try:
            lookup(txtcodname)
        except LookupError as err:
            wx.MessageBox(str(err), "Videomass", wx.ICON_ERROR, self)
            enc = self.data.chars_enc.get("encoding") or "auto"
            self.txt_charsenc.ChangeValue(enc)
            return
        self.on_import_cuefile(self, loadlast=True)

    def update_attributes_of_ffcuesplitter_api(self) -> bool:
        """
        Set required arguments on FFCueSplitter API instance.
        Returns True on validation/setup error, False on success.
        """
        self.data.kwargs["ffmpeg_cmd"] = self.appdata["ffmpeg_cmd"]
        self.data.kwargs["ffmpeg_default_args"] = self.appdata["ffmpeg-default-args"]
        self.data.kwargs["ffmpeg_loglevel"] = self.appdata["ffmpeg_loglev"].split()[1].strip()

        if self.ckbx_codec_copy.IsChecked():
            src_ext = os.path.splitext(self.data.audiosource)[1]
            if src_ext.lower() == ".flac":
                msg = _(
                    "Due to a known issue in FFmpeg with cutting FLAC files, "
                    "Copy Codec and Format may lead to unexpected results.\n"
                    "This issue appears to affect only the FLAC format, so we "
                    "advise against proceeding."
                )
                wx.MessageBox(msg, "Videomass - Information", wx.ICON_INFORMATION, self)
            self.data.kwargs["outputformat"] = src_ext.lstrip(".").lower()
            self.data.kwargs["ffmpeg_add_params"] = "-c copy -avoid_negative_ts make_zero"
        else:
            fmt = self.cmbx_formats.GetValue()
            items = _get_codec_quality_items(fmt)
            self.data.kwargs["outputformat"] = fmt
            self.data.kwargs["ffmpeg_add_params"] = items[self.cmbx_quality.GetValue()]

        dest_dir = self.data.kwargs["dirname"] if self.appdata["outputdir_asinput"] else self.appdata["outputdir"]

        if self.ckbx_collection.IsChecked():
            author = sanitize(self.author) or "Unknown Author"
            album = sanitize(self.album) or "Unknown Album"
            dest_dir = os.path.join(dest_dir, author, album)

        self.data.kwargs["outputdir"] = dest_dir
        self.data.kwargs["tempdir"] = dest_dir
        return False

    def on_start(self):
        """
        Validate CUE data, confirm settings via Formula, and start splitting.
        """
        if not self.data or not getattr(self.data, "audiotracks", None):
            wx.MessageBox(
                _("Please load a valid CUE file first."),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        if self.btn_confirm.IsEnabled():
            msg = _(
                "The character encoding of the CUE file has not been "
                "applied yet. Please click the Apply button before "
                "proceeding."
            )
            wx.MessageBox(msg, "Videomass - Information", wx.ICON_INFORMATION, self)
            return

        if self.update_attributes_of_ffcuesplitter_api():
            return

        final_outdir = self.data.kwargs["outputdir"]
        recipes = self.data.commandargs(self.data.audiotracks)["recipes"]
        expected_files = [os.path.join(final_outdir, os.path.basename(cmd[-1])) for cmd, _ in recipes]

        existing = [f for f in expected_files if os.path.exists(f)]
        if existing:
            msg = _("One or more destination files already exist in:\n«{0}»\n\nDo you want to overwrite them?").format(
                final_outdir
            )
            if (
                wx.MessageBox(
                    msg,
                    _("Please confirm"),
                    wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                    self,
                )
                != wx.YES
            ):
                return

        cue_path = self.txt_path_cue.GetValue()
        is_copy = self.ckbx_codec_copy.IsChecked()
        fmt = self.data.kwargs["outputformat"]
        quality_label = "Copy" if is_copy else self.cmbx_quality.GetValue()
        collection = _("Yes") if self.ckbx_collection.IsChecked() else _("No")

        keyval = self._build_epilogue_dict(
            cue_path=cue_path,
            outdir=final_outdir,
            fmt=fmt,
            quality=quality_label,
            collection=collection,
        )
        with Formula(
            self,
            (700, 260),
            self.state.movetotrash,
            self.state.emptylist,
            **keyval,
        ) as ending:
            if ending.ShowModal() != wx.ID_OK:
                return
            self.state.movetotrash, self.state.emptylist = ending.getvalue()

        payload = {
            "splitter": self.data,
            "recipes": recipes,
            "movetotrash": self.state.movetotrash,
        }
        pub.sendMessage(
            "START_PROCESSING",
            proc_type="audio_cue",
            logname="Audio CUE Splitter.log",
            datalist=payload,
        )

    def _build_epilogue_dict(
        self, cue_path: str, outdir: str, fmt: str, quality: str, collection: str
    ) -> dict[str, str]:
        """
        Prepare summary key/value strings for the Formula confirmation dialog.
        """
        dest = _("Same destination paths as source files") if self.appdata["outputdir_asinput"] else outdir
        keys = _(
            "CUE file\nTracks to extract\nAuthor / Album\n"
            "Destination\nOutput Format\nQuality / Bitrate\n"
            "Collection folders (Author/Album)"
        )
        vals = (
            f"{os.path.basename(cue_path)}\n"
            f"{len(self.data.audiotracks)}\n"
            f"{self.author or 'N/A'} - {self.album or 'N/A'}\n"
            f"{dest}\n"
            f"{fmt.upper()}\n"
            f"{quality}\n"
            f"{collection}"
        )
        return {"key": keys, "val": vals}
