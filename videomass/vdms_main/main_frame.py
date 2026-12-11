# -*- coding: UTF-8 -*-
"""
Name: main_frame.py
Purpose: top window main frame
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.10.2026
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
from functools import partial

import wx
from pubsub import pub

from videomass.vdms_dialogs import about_dialog, preferences, set_timestamp
from videomass.vdms_dialogs.ffmpeg_codecs import FFmpegCodecs
from videomass.vdms_dialogs.ffmpeg_conf import FFmpegConf
from videomass.vdms_dialogs.ffmpeg_formats import FFmpegFormats
from videomass.vdms_dialogs.ffmpeg_help import FFmpegHelp
from videomass.vdms_dialogs.mediainfo import MediaStreams
from videomass.vdms_dialogs.queuedlg import QueueManager
from videomass.vdms_dialogs.showlogs import ShowLogs
from videomass.vdms_dialogs.while_playing import WhilePlaying
from videomass.vdms_io import io_tools
from videomass.vdms_main import theme
from videomass.vdms_main.controllers import services_ctrl
from videomass.vdms_main.controllers.queue_ctrl import (
    append_to_queue,
    merge_loaded_queue,
    restore_backup_queue,
)
from videomass.vdms_main.state import AppState
from videomass.vdms_main.ui.menu_bar import MainMenuBar
from videomass.vdms_main.ui.panel_switcher import PanelSwitcher
from videomass.vdms_main.ui.tool_bar import MainToolBar, ToolID
from videomass.vdms_miniframes import timeline
from videomass.vdms_panels import (
    av_conversions,
    choose_topic,
    concatenate,
    filedrop,
    presets_manager,
    sequence_to_video,
    video_to_sequence,
)
from videomass.vdms_panels.long_processing_task import LogOut
from videomass.vdms_sys.argparser import info_this_platform
from videomass.vdms_sys.settings_manager import ConfigManager
from videomass.vdms_utils.widget_utils import CountDownDlg


class MainFrame(wx.Frame):
    """
    This main frame is the first ancestor aka the top-level
    window for implementing panels and/or other child frames.
    """

    # Backward-compatible theme aliases for child panels
    AZURE_NEON = theme.AZURE_NEON
    YELLOW_LMN = theme.YELLOW_LMN
    BLUE = theme.BLUE
    ORANGE = theme.ORANGE
    YELLOW = theme.YELLOW
    LIMEGREEN = theme.LIMEGREEN
    DARK_BROWN = theme.DARK_BROWN
    WHITE = theme.WHITE
    BLACK = theme.BLACK

    # State bridge properties for child panels compatibility
    @property
    def data_files(self):
        return self.state.data_files

    @property
    def outputnames(self):
        return self.state.outputnames

    @property
    def file_src(self):
        return self.state.file_src

    @property
    def duration(self):
        return self.state.duration

    @property
    def filedropselected(self):
        return self.state.filedropselected

    @filedropselected.setter
    def filedropselected(self, value):
        self.state.filedropselected = value

    @property
    def time_seq(self):
        return self.state.time_seq

    @time_seq.setter
    def time_seq(self, value):
        self.state.time_seq = value

    @property
    def topicname(self):
        return self.state.topicname

    @topicname.setter
    def topicname(self, value):
        self.state.topicname = value

    @property
    def checktimestamp(self):
        return self.state.checktimestamp

    @checktimestamp.setter
    def checktimestamp(self, value):
        self.state.checktimestamp = value

    @property
    def autoexit(self):
        return self.state.autoexit

    @autoexit.setter
    def autoexit(self, value):
        self.state.autoexit = value

    @property
    def movetotrash(self):
        return self.state.movetotrash

    @movetotrash.setter
    def movetotrash(self, value):
        self.state.movetotrash = value

    @property
    def emptylist(self):
        return self.state.emptylist

    @emptylist.setter
    def emptylist(self, value):
        self.state.emptylist = value

    @property
    def queuelist(self):
        return self.state.queuelist

    @queuelist.setter
    def queuelist(self, value):
        self.state.queuelist = value

    @property
    def removequeue(self):
        return self.state.removequeue

    @removequeue.setter
    def removequeue(self, value):
        self.state.removequeue = value

    @property
    def timestampfilter(self):
        return self.state.timestampfilter

    @timestampfilter.setter
    def timestampfilter(self, value):
        self.state.timestampfilter = value

    # ------------------------------------------------------------------#

    def __init__(self, appdata):
        super().__init__(None, -1, style=wx.DEFAULT_FRAME_STYLE)
        self.appdata = appdata
        self.icons = wx.GetApp().iconset
        self.state = AppState.from_appdata(appdata)

        self._init_panels()
        self._init_window_properties()
        self._init_bars()
        self._bind_events()

        restored = restore_backup_queue(self, self.appdata)
        if restored:
            self.queuelist = restored
            self.queue_tool_counter()

    def _init_panels(self):
        """Instantiate and lay out all main panels and floating timeline."""
        self.ChooseTopic = choose_topic.Choose_Topic(self)
        self.AVconvPanel = av_conversions.AV_Conv(self, self.state)
        self.fileDnDTarget = filedrop.FileDnD(self, self.state)
        self.ProcessPanel = LogOut(self)
        self.PrstsPanel = presets_manager.PrstPan(self)
        self.ConcatDemuxer = concatenate.Conc_Demuxer(self)
        self.toPictures = video_to_sequence.VideoToSequence(self)
        self.toSlideshow = sequence_to_video.SequenceToVideo(self)

        self.TimeLine = timeline.Float_TL(
            parent=wx.GetTopLevelParent(self), state=self.state, get_preview_args=self.get_preview_args
        )
        if self.appdata["timeline_window_show"]:
            self.TimeLine.Show()

        self.switcher = PanelSwitcher(self)
        self.mainSizer = wx.BoxSizer(wx.VERTICAL)
        for panel in self.switcher.all_panels:
            if panel is not self.ChooseTopic:
                panel.Hide()
            self.mainSizer.Add(panel, 1, wx.EXPAND)

    def _init_window_properties(self):
        """Set window icon, title, min size, and initial geometry."""
        self.SetTitle("Videomass")
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(self.icons["videomass"], wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetMinSize((1070, 685))
        self.SetSizer(self.mainSizer)
        self.Fit()

    def _init_bars(self):
        """Build menu bar, toolbar, and status bar."""
        self.menuBar = MainMenuBar(self)
        self.toolbar = MainToolBar(self)
        self.SetToolBar(self.toolbar)

        self.sb = self.CreateStatusBar(1)
        self.statusbar_msg(_("Ready"), None)

        self.toolbar.set_enabled_tools(
            (),
            (
                ToolID.BACK,
                ToolID.FORWARD,
                ToolID.HOME,
                ToolID.PROPERTIES,
                ToolID.RUN,
                ToolID.STOP,
                ToolID.ADD_QUEUE,
                ToolID.PROC_QUEUE,
            ),
        )
        self.menu_go_items((0, 1, 1, 1, 1, 1, 1))
        self.Layout()

        self.SetSize(tuple(self.appdata["main_window_size"]))
        self.Move(tuple(self.appdata["main_window_pos"]))

    def _bind_events(self):
        """Bind top-level window events and pubsub subscriptions."""
        self.Bind(wx.EVT_BUTTON, self.on_destpath_setup)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        pub.subscribe(self._on_start_processing, "START_PROCESSING")
        pub.subscribe(self._on_refresh_presets, "REFRESH_PRESETS")
        pub.subscribe(self._on_timeline_closed, "TIMELINE_CLOSED")
        pub.subscribe(self._on_filedrop_ui_sync, "FILEDROP_UI_SYNC")
        pub.subscribe(self._on_update_statusbar, "UPDATE_STATUSBAR")
        pub.subscribe(self.check_modeless_window, "DESTROY_ORPHANED_WINDOWS")
        pub.subscribe(self.process_terminated, "PROCESS TERMINATED")
        pub.subscribe(self.end_queue_processing, "QUEUE PROCESS SUCCESSFULLY")

    # --------------------- File drop handler --------------------------#
    def _on_filedrop_ui_sync(self, rename: bool, batch: bool, clear: bool, destroy_orphans: bool = False):
        """Sync Edit menu items and orphaned windows when file list changes."""
        if destroy_orphans:
            self.destroy_orphaned_window()
        self.rename.Enable(rename)
        self.delfile.Enable(rename)
        self.rename_batch.Enable(batch)
        self.clearall.Enable(clear)

    def _on_update_statusbar(self, msg: str, bcolor=None, fcolor=None):
        """Update statusbar message via pubsub."""
        self.statusbar_msg(msg, bcolor, fcolor)

    def _on_timeline_closed(self):
        """Update timeline displays via pubsub."""
        self.menuBar.Check(self.viewtimeline.GetId(), False)
        self.appdata["timeline_window_show"] = False

    def _on_start_processing(self, proc_type: str, logname: str, datalist: list):
        """Start to processing"""
        self.switch_to_processing(proc_type, logname, datalist=datalist)

    def _on_refresh_presets(self):
        """Update presets to refreshing"""
        self.PrstsPanel.presets_refresh(self)

    # ---------------------- UI State Helpers --------------------------#

    def queue_tool_counter(self):
        self.toolbar.update_queue_counter(self.queuelist)

    def menu_go_items(self, enablelist: tuple[int, ...] | None = None):
        self.menuBar.set_go_items(enablelist)

    def statusbar_msg(self, msg, bcolor, fcolor=None):
        """Set status-bar text and optional Linux colors."""
        if self.appdata["ostype"] == "Linux":
            if not bcolor:
                self.sb.SetBackgroundColour(wx.NullColour)
                self.sb.SetForegroundColour(wx.NullColour)
            else:
                self.sb.SetBackgroundColour(bcolor)
                self.sb.SetForegroundColour(fcolor)
        self.sb.SetStatusText(msg)
        self.sb.Refresh()

    def _toggle_menu_item(self, item_id, enable):
        if self and self.GetMenuBar():
            self.GetMenuBar().Enable(item_id, enable)

    # ---------------------- Modeless Windows --------------------------#

    def check_modeless_window(self, msg=None):
        """Destroy a specific modeless dialog upon pubsub close notification."""
        win = self.state.modeless_windows.pop(msg, None)
        if win:
            win.Destroy()

    def destroy_orphaned_window(self):
        """Destroy all open modeless dialogs."""
        for win in self.state.modeless_windows.values():
            if win:
                win.Destroy()
        self.state.modeless_windows.clear()

    # ------------------------------------------------------------------#
    def _run_ffmpeg_query(self, key: str, event, query_fn, builder_fn):
        """Generic async runner for FFmpeg inspection dialogs."""
        existing = self.state.modeless_windows.get(key)
        if existing:
            existing.Raise()
            return

        item_id = event.GetId()
        self._toggle_menu_item(item_id, False)
        wx.BeginBusyCursor()
        query_fn(partial(self._on_ffmpeg_query_ready, key, item_id, builder_fn))

    def _on_ffmpeg_query_ready(self, key: str, item_id: int, builder_fn, out):
        self._toggle_menu_item(item_id, True)
        if wx.IsBusy():
            wx.EndBusyCursor()
        if not self or key in self.state.modeless_windows:
            return

        data, err = out
        if err is not None:
            wx.MessageBox(f"\n{err}", "Videomass", wx.ICON_INFORMATION, self)
            return

        win = builder_fn(data)
        self.state.modeless_windows[key] = win
        win.Show()

    # ---------------------- Shutdown & Exit ---------------------------#

    def write_option_before_exit(self):
        """
        Write user settings to the configuration file
        before exit the application.
        """
        services_ctrl.save_window_options(self)

    def checks_running_processes(self):
        """
        Check currently running processes
        """
        return self.ProcessPanel.IsShown() and self.ProcessPanel.thread_type is not None

    def on_close(self, event):
        """
        Application exit request given by the user.
        """
        if self.checks_running_processes():
            wx.MessageBox(
                _("There are still active windows with running processes, make sure you finish your work before exit."),
                "Videomass",
                wx.ICON_WARNING,
                self,
            )
            return

        if (
            self.appdata["warnexiting"]
            and wx.MessageBox(
                _("Are you sure you want to exit the application?"),
                _("Exit"),
                wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                self,
            )
            != wx.YES
        ):
            return

        self.write_option_before_exit()
        self.destroy_orphaned_window()
        self.destroy_application()

    def on_Kill(self):
        """
        This method is called by `main_setup_dlg()` method if
        the user click for application re-start.
        """
        if self.checks_running_processes():
            wx.MessageBox(
                _("There are still active windows with running processes, make sure you finish your work before exit."),
                "Videomass",
                wx.ICON_WARNING,
                self,
            )
            self.appdata["auto-restart-app"] = False
            return
        self.destroy_orphaned_window()
        self.destroy_application()

    def destroy_application(self):
        """
        Permanent exit from the application.
        WARNING Do not use this method directly.
        """
        from videomass.vdms_threads.ffplay_file import BaseFilePlay

        BaseFilePlay.stop_all()
        wx.SafeYield()
        self.Destroy()

    def auto_shutdown(self):
        """
        Turn off the system when processing is finished
        """
        services_ctrl.trigger_auto_shutdown(self)

    def auto_exit(self):
        """
        Auto-exit the application when processing is finished
        """
        if self.checks_running_processes():
            return

        dlg = CountDownDlg(
            self,
            timeout=10,
            message=_("Exiting the application in {0} seconds"),
            caption=_("Videomass - Exiting!"),
        )
        res = dlg.ShowModal() == wx.ID_OK
        dlg.Destroy()
        if res:
            self.write_option_before_exit()
            self.destroy_orphaned_window()
            self.destroy_application()

    # ---------------------- Menu Handlers -----------------------------#

    def open_media_files(self, event):
        """
        Open the file dialog to choose media files.
        The order of selected files only supported by GTK
        """
        wild = (
            "All files |*.*|*.mkv|*.mkv|*.avi|*.avi|*.webm|*.webm"
            "|*.ogv|*.ogv|*.mp4|*.mp4|*.flv|*.flv|*.wav|*.wav"
            "|*.mp3|*.mp3|*.ogg|*.ogg|*.flac|*.flac|*.opus|*.opus"
            "|*.jpg|*.jpg|*.png|*.png|*.bmp|*.bmp"
        )
        with wx.FileDialog(
            self,
            _("Import files"),
            defaultDir=os.path.expanduser("~"),
            wildcard=wild,
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST | wx.FD_PREVIEW,
        ) as filedlg:
            if filedlg.ShowModal() == wx.ID_CANCEL:
                return
            self.switch_file_import(self)
            items = [(path, None) for path in filedlg.GetPaths()]
            self.fileDnDTarget.flCtrl.dropUpdateBatch(items)

    def open_dest_encodings(self, event):
        """
        Open the conversions dir with file manager
        """
        services_ctrl.open_dest_folder(self, self.appdata)

    def on_file_renaming(self, event):
        """
        One file renaming
        """
        self.fileDnDTarget.renaming_file()

    def on_batch_renaming(self, event):
        """
        Batch file renaming
        """
        self.fileDnDTarget.renaming_batch_files()

    def open_trash_folder(self, event):
        """
        Open Videomass trash folder
        """
        services_ctrl.open_trash_folder(self, self.appdata["trashdir_loc"])

    def empty_trash_folder(self, event):
        """
        Delete permanently all files inside trash folder
        """
        services_ctrl.empty_trash_folder(self, self.appdata["trashdir_loc"])

    def quiet_app(self, event):
        """
        Quiet Application by menu bar event.
        """
        self.on_close(self)

    def find_topics(self, event):
        """
        Displays or Raise `Find FFmpeg Topics` modeless dialog.
        """
        if "HelpTopic" in self.state.modeless_windows:
            self.state.modeless_windows["HelpTopic"].Raise()
            return
        win = FFmpegHelp(self)
        self.state.modeless_windows["HelpTopic"] = win
        win.Show()

    def prst_checkversion(self, event):
        """
        Menu event on clicking check for latest release presets.
        """
        services_ctrl.check_presets_version(self, self.appdata)

    def prst_downloader(self, event):
        """Menu event on clicking download latest presets"""
        services_ctrl.download_latest_presets(self)

    def reminder(self, event):
        """
        Open the system default text editor on 'user_memos.txt' file.
        """
        services_ctrl.open_user_memos(self.appdata["confdir"])

    def get_ffmpeg_conf(self, event):
        """
        Displays dialog to check the ffmpeg configuration.
        """
        self._run_ffmpeg_query(
            "FFmpegConf",
            event,
            io_tools.test_conf,
            lambda data: FFmpegConf(
                data,
                self.appdata["ffmpeg_cmd"],
                self.appdata["ffprobe_cmd"],
                self.appdata["ffplay_cmd"],
                self.appdata["ostype"],
            ),
        )

    def get_ffmpeg_formats(self, event):
        """
        Displays dialog to check the ffmpeg supported formats.
        """
        self._run_ffmpeg_query(
            "FFmpegFormats",
            event,
            io_tools.test_formats,
            lambda data: FFmpegFormats(data, self.appdata["ostype"]),
        )

    def get_ffmpeg_codecs(self, event):
        """
        Displays dialog to check the ffmpeg supported codecs.
        Shares the same window as `get_ffmpeg_decoders`
        """
        self._run_ffmpeg_query(
            "FFmpegCodecs",
            event,
            partial(io_tools.test_codecs, "-encoders"),
            lambda data: FFmpegCodecs(data, self.appdata["ostype"], "-encoders"),
        )

    def get_ffmpeg_decoders(self, event):
        """
        Displays dialog to check the ffmpeg supported decoders.
        Shares the same window as `get_ffmpeg_codecs`
        """
        self._run_ffmpeg_query(
            "FFmpegDecoders",
            event,
            partial(io_tools.test_codecs, "-decoders"),
            lambda data: FFmpegCodecs(data, self.appdata["ostype"], "-decoders"),
        )

    def durinPlayng(self, event):
        """
        Displays modeless dialog with shortcuts keyboard
        usable within FFplay window.
        """
        if "WhilePlaying" in self.state.modeless_windows:
            self.state.modeless_windows["WhilePlaying"].Raise()
            return
        win = WhilePlaying(self.appdata["ostype"])
        self.state.modeless_windows["WhilePlaying"] = win
        win.Show()

    def view_logs(self, event, flog=None):
        """
        Displays log file dialog
        flog: filename to select on showlog if any.
        """
        if "ShowLogs" in self.state.modeless_windows:
            win = self.state.modeless_windows["ShowLogs"]
            win.Raise()
            win.on_flog_select(flog)
            return
        win = ShowLogs(self, self.appdata["logdir"], speclogname=flog)
        self.state.modeless_windows["ShowLogs"] = win
        win.Show()

    def view_Timeline(self, event):
        """
        Show or Hide the timeline editor bar
        """
        shown = self.viewtimeline.IsChecked()
        self.TimeLine.Show(shown)
        self.appdata["timeline_window_show"] = shown

    def logPan(self, event):
        """
        Switch to FFmpeg Message Monitoring (Encoding Status) panel.
        """
        self.switch_to_processing("View")

    def on_destpath_setup(self, event):
        """
        This is a menu event and a filedrop button event.
        It sets a new file destination path for conversions.
        """
        with wx.DirDialog(
            self,
            _("Choose Destination"),
            self.appdata["outputdir"],
            wx.DD_DEFAULT_STYLE,
        ) as dialdir:
            if dialdir.ShowModal() != wx.ID_OK:
                return
            getpath = self.appdata["getpath"](dialdir.GetPath())
            self.appdata["outputdir_asinput"] = False
            self.appdata["outputdir"] = getpath
            self.fileDnDTarget.on_file_save(getpath)

            confmanager = ConfigManager(self.appdata["fileconfpath"])
            sett = confmanager.read_options()
            sett["outputdir"] = self.appdata["outputdir"]
            sett["outputdir_asinput"] = self.appdata["outputdir_asinput"]
            confmanager.write_options(**sett)

    def showTimestamp(self, event):
        """
        Enable drawtext filter on FFplay window.
        """
        self.checktimestamp = self.viewtimestamp.IsChecked()

    def timestampCustomize(self, event):
        """
        Displays modal dialog to set text and color properties
        for drawtext filter (FFplay windows).
        """
        ts = self.appdata["ffplaytstamp"]
        with set_timestamp.Set_Timestamp(self, ts) as dialog:
            if dialog.ShowModal() == wx.ID_OK:
                data = dialog.getvalue()
                if data:
                    self.appdata["ffplaytstamp"] = data

    def autoexitFFplay(self, event):
        """
        Set boolean value to self.autoexit attribute to allow
        autoexit at the end of ffplay playback.
        """
        self.autoexit = self.exitplayback.IsChecked()

    def on_ffplay_dim(self, event):
        """
        Set a string value identifier to set ffplay
        window dimension.
        """
        dim_map = {
            self.item_native.GetId(): "native",
            self.item_medium.GetId(): "medium",
            self.item_small.GetId(): "small",
        }
        if event.GetId() in dim_map:
            self.appdata["ffplay_win_dim"] = dim_map[event.GetId()]

    # ------------------------------------------------------------------#

    def main_setup_dlg(self, event):
        """
        Calls user settings dialog. Note, this dialog is
        handle like filters dialogs on Videomass, being need
        to get the return code from getvalue interface.

        update: Modifying the ffmpeg binaries will destroy
                all displayed windows to reset data queries.
        """
        stored = (
            self.appdata["ffmpeg_cmd"],
            self.appdata["ffplay_cmd"],
            self.appdata["ffprobe_cmd"],
        )
        msg = _("Some changes require restarting the application.\n\nDo you want to restart the application now?")
        with preferences.SetUp(self) as set_up:
            if set_up.ShowModal() == wx.ID_OK:
                changes = set_up.getvalue()
                self.fileDnDTarget.on_file_save(self.appdata["outputdir"])

                if stored != (
                    self.appdata["ffmpeg_cmd"],
                    self.appdata["ffplay_cmd"],
                    self.appdata["ffprobe_cmd"],
                ):
                    self.destroy_orphaned_window()

                if (
                    not all(changes)
                    and wx.MessageBox(
                        msg,
                        _("Restart Videomass?"),
                        wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                        self,
                    )
                    == wx.YES
                ):
                    self.appdata["auto-restart-app"] = True
                    self.on_Kill()
                    return

    # ------------------------------------------------------------------#
    def helpme(self, event):
        """Online User Guide"""
        services_ctrl.open_web_link("docs")

    def issues(self, event):
        """Online github issues page"""
        services_ctrl.open_web_link("issues")

    def contribute(self, event):
        """Online github contribute page"""
        services_ctrl.open_web_link("contribute")

    def sponsor_this_project(self, event):
        """Online github sponsor page"""
        services_ctrl.open_web_link("sponsor")

    def donate_to_dev(self, event):
        """Online paypal donate page"""
        services_ctrl.open_web_link("donate")

    def dev_projects(self, event, topic):
        """Open the requested url on appropiate topic"""
        services_ctrl.open_web_link(topic)

    def check_new_releases(self, event):
        """Online Videomass check new release"""
        services_ctrl.check_videomass_releases(self)

    def system_vers(self, event):
        """Information about system, Python and wxPython package"""
        wx.MessageBox(info_this_platform(), "Videomass", wx.ICON_INFORMATION, self)

    def about_videomass(self, event):
        """About dialog for Videomass"""
        about_dialog.show_about_dlg(self, self.icons["videomass"])
        # ---------------------- Toolbar & Panel Navigation ----------------#

    def media_streams(self, event):
        """Displays modeless media stream dialog"""
        if "MediaStreams" in self.state.modeless_windows:
            self.state.modeless_windows["MediaStreams"].Raise()
            return
        indx = self.file_src.index(self.filedropselected) if self.filedropselected else 0
        win = MediaStreams(self.data_files, selindx=indx)
        self.state.modeless_windows["MediaStreams"] = win
        win.Show()

    def on_Back(self, event):
        """Go back (switch to...)"""
        if self.ProcessPanel.IsShown():
            self.panelShown(self.ProcessPanel.previous)
        elif self.fileDnDTarget.IsShown():
            self.startPanel(None)
        else:
            self.switch_file_import(None)

    def on_Forward(self, event):
        """Go forward (switch to...)"""
        if self.fileDnDTarget.IsShown():
            self.switcher.show_by_topic(self.topicname)
        else:
            self.switch_to_processing("View")

    def startPanel(self, event):
        """Go Home panel"""
        self.switcher.show_panel("home")

    def switch_file_import(self, event):
        """Go to file import panel"""
        self.switcher.show_file_import()

    def switch_av_conversions(self, event):
        """Go to AV_Conv panel"""
        self.switcher.show_panel("av_conversions")

    def switch_presets_manager(self, event):
        """Go to Presets manager panel"""
        self.switcher.show_panel("presets_manager")

    def switch_concat_demuxer(self, event):
        """Go to concatenate panel"""
        self.switcher.show_panel("concat_demuxer")

    def switch_video_to_pictures(self, event):
        """Go to video to pictures panel"""
        self.switcher.show_panel("video_to_pictures")

    def switch_slideshow_maker(self, event):
        """Go to slideshow_maker panel"""
        self.switcher.show_panel("slideshow_maker")

    def switch_to_processing(self, *args, datalist=None):
        """
        Go to processing/encoding status panel. This method is called
        by start methods of any topic. It call `ProcessPanel.topic_thread`
        method assigning the corresponding thread.
        """
        self.switcher.show_processing(*args, datalist=datalist)

    def panelShown(self, panelshown=None):
        """
        Set which panel is shown. Clicking Back arrow on tool bar
        it Closes the `long_processing_task` panel and retrieval at
        previous panel shown (see `switch_to_processing` method above).
        """
        self.switcher.show_by_topic(panelshown)

    # ---------------------- Queue & Execution -------------------------#
    def on_load_queue(self, event):
        """
        Load a previously saved json queue file
        """
        self.queuelist = merge_loaded_queue(self, self.queuelist)
        self.queue_tool_counter()

    def on_process_queue(self, event):
        """
        process queue data if any
        """
        with QueueManager(
            self,
            self.queuelist,
            self.movetotrash,
            self.emptylist,
            self.removequeue,
        ) as queman:
            if queman.ShowModal() == wx.ID_OK:
                data = queman.getvalue()
                self.queuelist = data[0]
                self.movetotrash = data[1]
                self.emptylist = data[2]
                self.removequeue = data[3]
                if not self.queuelist:
                    self.toolbar.EnableTool(ToolID.PROC_QUEUE, False)
                    return
                self.switch_to_processing("Queue Processing", "Queue Processing.log", datalist=self.queuelist)
            elif not self.queuelist:
                self.toolbar.EnableTool(ToolID.PROC_QUEUE, False)

    # ------------------------------------------------------------------#

    def end_queue_processing(self, msg):
        """
        QUEUE PROCESS SUCCESSFULLY. This method is called using
        pub/sub protocol. see `long_processing_task.end_proc()`)
        """
        if self.removequeue and msg == "Done":
            queuef = os.path.join(self.appdata["confdir"], "queue.backup")
            if os.path.exists(queuef):
                os.remove(queuef)
            if self.queuelist:
                self.queuelist.clear()
                self.toolbar.EnableTool(ToolID.PROC_QUEUE, False)
                self.queue_tool_counter()
        else:
            self.toolbar.EnableTool(ToolID.PROC_QUEUE, True)

    # ------------------------------------------------------------------#

    def on_add_to_queue(self, event):
        """
        Append data of selected file to queue
        """
        if not self.data_files or not self.filedropselected:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return
        kwargs = None
        if self.AVconvPanel.IsShown():
            kwargs = self.AVconvPanel.queue_mode()
        elif self.PrstsPanel.IsShown():
            kwargs = self.PrstsPanel.queue_mode()
        if not kwargs:
            return
        self.queuelist = append_to_queue(
            self,
            self.queuelist,
            kwargs,
            self.appdata["max_queue_items"],
        )
        self.queue_tool_counter()

    def click_start(self, event):
        """
        Click Start toolbar event, calls the `on_start` method
        of the corresponding class panel shown, which calls the
        'switch_to_processing' method above.
        """
        if not self.topicname:
            self.startPanel(None)
            return
        if not self.data_files:
            self.switch_file_import(None)
            return
        if self.AVconvPanel.IsShown():
            self.AVconvPanel.batch_mode()
        elif self.PrstsPanel.IsShown():
            self.PrstsPanel.batch_mode()
        elif self.ConcatDemuxer.IsShown():
            self.ConcatDemuxer.on_start()
        elif self.toPictures.IsShown():
            self.toPictures.on_start()
        elif self.toSlideshow.IsShown():
            self.toSlideshow.on_start()
        elif self.ProcessPanel.IsShown():
            self.panelShown(self.topicname)

    def click_stop(self, event):
        """
        Click stop toolbar event, set to abort True the current process
        """
        if self.ProcessPanel.IsShown() and self.ProcessPanel.thread_type:
            self.toolbar.EnableTool(ToolID.STOP, False)
            self.statusbar_msg(
                _("Please wait... interruption in progress"),
                theme.YELLOW,
                theme.BLACK,
            )
            self.ProcessPanel.on_stop()

    def process_terminated(self, msg):
        """
        Process report terminated. This method is called using
        pub/sub protocol. see `long_processing_task.end_proc()`)
        """
        self.menu_go_items((1, 1, 1, 1, 1, 1, 0))
        self.openmedia.Enable(False)
        self.loadqueue.Enable(False)
        self.setupItem.Enable(True)
        self.toolbar.set_enabled_tools(
            (ToolID.BACK, ToolID.HOME, ToolID.RUN),
            (ToolID.STOP,),
        )
        if self.emptylist:
            self.fileDnDTarget.delete_all(self)
        if self.filedropselected is not None:
            self.rename.Enable(True)
        if self.file_src:
            self.rename_batch.Enable(True)
        if self.appdata["shutdown"]:
            self.auto_shutdown()
        elif self.appdata["auto_exit"]:
            self.auto_exit()

    # ---------------------- Timeline Callbacks ------------------------#
    def get_preview_args(self):
        """
        Get ffplay command arguments for playback on Timeline.
        """
        return self.AVconvPanel.on_media_preview()

    # def set_audio_index_timeline(self, event, dataindex):
    #     """
    #     Set the selected audio index on Timeline attributes
    #     """
    #     self.TimeLine.on_audio_index(event, dataindex)
