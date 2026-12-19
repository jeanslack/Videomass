# -*- coding: UTF-8 -*-
"""
Name: menu_bar.py
Purpose: MenuBar construction and event bindings for MainFrame.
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

import wx

from videomass.vdms_panels.audiocuesplit import HAS_FFCUESPLITTER


class MainMenuBar(wx.MenuBar):
    """Main application menu bar."""

    def __init__(self, parent: wx.Frame):
        super().__init__()
        self.parent = parent

        self._build_file_menu()
        self._build_edit_menu()
        self._build_tools_menu()
        self._build_view_menu()
        self._build_go_menu()
        self._build_help_menu()

        parent.SetMenuBar(self)

    def _build_file_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()

        p.openmedia = menu.Append(wx.ID_OPEN, _("Import files\tCtrl+O"))
        p.openmedia.Enable(False)
        opendest = menu.Append(wx.ID_ANY, _("Open destination folder of encodings\tCtrl+D"))
        menu.AppendSeparator()
        p.loadqueue = menu.Append(
            wx.ID_ANY,
            _("Load queue file"),
            _("Load a previously exported queue file"),
        )
        menu.AppendSeparator()
        dir_trash = menu.Append(wx.ID_ANY, _("Open trash"), _("Open the Videomass trash folder"))
        empty_trash = menu.Append(
            wx.ID_DELETE,
            _("Empty trash"),
            _("Delete all files in the Videomass trash folder"),
        )
        menu.AppendSeparator()
        exit_item = menu.Append(wx.ID_EXIT, _("Exit\tCtrl+Q"), _("Completely exit the application"))
        self.Append(menu, _("File"))

        p.Bind(wx.EVT_MENU, p.open_media_files, p.openmedia)
        p.Bind(wx.EVT_MENU, p.open_dest_encodings, opendest)
        p.Bind(wx.EVT_MENU, p.on_load_queue, p.loadqueue)
        p.Bind(wx.EVT_MENU, p.open_trash_folder, dir_trash)
        p.Bind(wx.EVT_MENU, p.empty_trash_folder, empty_trash)
        p.Bind(wx.EVT_MENU, p.quiet_app, exit_item)

    def _build_edit_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()

        p.rename = menu.Append(
            wx.ID_ANY,
            _("Rename selected file\tCtrl+R"),
            _("Rename the destination of the selected file"),
        )
        p.rename.Enable(False)
        p.rename_batch = menu.Append(
            wx.ID_ANY,
            _("Batch rename files\tCtrl+B"),
            _("Numerically renames the destination of all items in the list"),
        )
        p.rename_batch.Enable(False)
        menu.AppendSeparator()
        p.delfile = menu.Append(
            wx.ID_REMOVE,
            _("Remove selected entry\tDEL"),
            _("Remove the selected file from the list"),
        )
        p.delfile.Enable(False)
        p.clearall = menu.Append(wx.ID_CLEAR, _("Clear list\tShift+DEL"), _("Clear the file list"))
        p.clearall.Enable(False)
        menu.AppendSeparator()
        p.setupItem = menu.Append(
            wx.ID_PREFERENCES,
            _("Preferences\tCtrl+P"),
            _("Application preferences"),
        )
        self.Append(menu, _("Edit"))

        p.Bind(wx.EVT_MENU, p.on_file_renaming, p.rename)
        p.Bind(wx.EVT_MENU, p.on_batch_renaming, p.rename_batch)
        p.Bind(wx.EVT_MENU, p.fileDnDTarget.on_delete_selected, p.delfile)
        p.Bind(wx.EVT_MENU, p.fileDnDTarget.delete_all, p.clearall)
        p.Bind(wx.EVT_MENU, p.main_setup_dlg, p.setupItem)

    def _build_tools_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()

        searchtopic = menu.Append(
            wx.ID_ANY,
            _("Find FFmpeg topics"),
            _("A useful tool to search for FFmpeg help topics and options"),
        )
        menu.AppendSeparator()
        prstpage = "<https://github.com>"
        p.prstcheck = menu.Append(
            wx.ID_ANY,
            _("Check for preset updates"),
            _("Check for new presets updates from {0}").format(prstpage),
        )
        p.prstdownload = menu.Append(
            wx.ID_ANY,
            _("Get latest presets"),
            _("Get the latest presets from {0}").format(prstpage),
        )
        menu.AppendSeparator()
        notepad = menu.Append(
            wx.ID_ANY,
            _("Work notes\tCtrl+N"),
            _("Read and write useful notes and reminders."),
        )
        self.Append(menu, _("Tools"))

        p.Bind(wx.EVT_MENU, p.find_topics, searchtopic)
        p.Bind(wx.EVT_MENU, p.prst_downloader, p.prstdownload)
        p.Bind(wx.EVT_MENU, p.prst_checkversion, p.prstcheck)
        p.Bind(wx.EVT_MENU, p.reminder, notepad)

    def _build_view_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()

        # FFmpeg submenu
        ffmpeg_menu = wx.Menu()
        menu.AppendSubMenu(ffmpeg_menu, "FFmpeg")
        checkconf = ffmpeg_menu.Append(
            wx.ID_ANY,
            _("Show configuration"),
            _("Show FFmpeg's built-in configuration capabilities"),
        )
        ffmpeg_menu.AppendSeparator()
        ckformats = ffmpeg_menu.Append(
            wx.ID_ANY,
            _("Muxers and Demuxers"),
            _("Muxers and demuxers available on your version of FFmpeg"),
        )
        ffmpeg_menu.AppendSeparator()
        ckcoders = ffmpeg_menu.Append(
            wx.ID_ANY,
            _("Encoders"),
            _("Encoders available on your version of FFmpeg"),
        )
        ckdecoders = ffmpeg_menu.Append(
            wx.ID_ANY,
            _("Decoders"),
            _("Decoders available on your version of FFmpeg"),
        )

        # FFplay submenu
        ffplay_menu = wx.Menu()
        menu.AppendSubMenu(ffplay_menu, "FFplay")
        p.viewtimestamp = ffplay_menu.Append(
            wx.ID_ANY,
            _("Enable timestamps on playback"),
            _("Displays timestamp when playing media with FFplay"),
            kind=wx.ITEM_CHECK,
        )
        p.exitplayback = ffplay_menu.Append(
            wx.ID_ANY,
            _("Auto-exit after playback"),
            _("If checked, the FFplay window will auto-close when playback is complete"),
            kind=wx.ITEM_CHECK,
        )
        ffplay_menu.AppendSeparator()

        win_dim = wx.Menu()
        ffplay_menu.AppendSubMenu(win_dim, _("Window dimension"))
        p.item_native = win_dim.Append(
            wx.ID_ANY,
            _("Native"),
            _("Use native video dimensions"),
            kind=wx.ITEM_RADIO,
        )
        p.item_medium = win_dim.Append(
            wx.ID_ANY,
            _("Medium (854x480)"),
            _("Set preview window to 854x480"),
            kind=wx.ITEM_RADIO,
        )
        p.item_small = win_dim.Append(
            wx.ID_ANY,
            _("Small (640x360)"),
            _("Set preview window to 640x360"),
            kind=wx.ITEM_RADIO,
        )
        dim_map = {
            "medium": p.item_medium,
            "small": p.item_small,
        }
        dim_map.get(p.appdata["ffplay_win_dim"], p.item_native).Check(True)

        ffplay_menu.AppendSeparator()
        tscustomize = ffplay_menu.Append(
            wx.ID_ANY,
            _("Timestamp settings"),
            _("Customize the timestamp style"),
        )
        ffplay_menu.AppendSeparator()
        playing = ffplay_menu.Append(
            wx.ID_ANY,
            _("While playing..."),
            _("Show useful shortcut keys when playing or previewing using FFplay"),
        )

        menu.AppendSeparator()
        p.viewtimeline = menu.Append(
            wx.ID_ANY,
            _("Show timeline editor\tCtrl+T"),
            _("Set duration or trim slices of time to remove unwanted parts from your files"),
            kind=wx.ITEM_CHECK,
        )
        p.viewtimeline.Check(check=p.appdata["timeline_window_show"])
        self.Append(menu, _("View"))
        self.Check(p.exitplayback.GetId(), p.state.autoexit)
        self.Check(p.viewtimestamp.GetId(), True)

        p.Bind(wx.EVT_MENU, p.get_ffmpeg_conf, checkconf)
        p.Bind(wx.EVT_MENU, p.get_ffmpeg_formats, ckformats)
        p.Bind(wx.EVT_MENU, p.get_ffmpeg_codecs, ckcoders)
        p.Bind(wx.EVT_MENU, p.get_ffmpeg_decoders, ckdecoders)
        p.Bind(wx.EVT_MENU, p.showTimestamp, p.viewtimestamp)
        p.Bind(wx.EVT_MENU, p.timestampCustomize, tscustomize)
        p.Bind(wx.EVT_MENU, p.on_ffplay_dim, p.item_native)
        p.Bind(wx.EVT_MENU, p.on_ffplay_dim, p.item_medium)
        p.Bind(wx.EVT_MENU, p.on_ffplay_dim, p.item_small)
        p.Bind(wx.EVT_MENU, p.autoexitFFplay, p.exitplayback)
        p.Bind(wx.EVT_MENU, p.durinPlayng, playing)
        p.Bind(wx.EVT_MENU, p.view_Timeline, p.viewtimeline)

    def _build_go_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()

        p.startpan = menu.Append(
            wx.ID_ANY,
            _("Home panel\tCtrl+Shift+H"),
            _("Go to the «Home» panel"),
        )
        menu.AppendSeparator()
        p.prstpan = menu.Append(
            wx.ID_ANY,
            _("Presets Manager\tCtrl+Shift+P"),
            _("Go to the «Presets Manager» panel"),
        )
        p.avpan = menu.Append(
            wx.ID_ANY,
            _("A/V Conversions\tCtrl+Shift+V"),
            _("Go to the «A/V Conversions» panel"),
        )
        p.concpan = menu.Append(
            wx.ID_ANY,
            _("Concatenate Demuxer\tCtrl+Shift+D"),
            _("Go to the «Concatenate Demuxer» panel"),
        )
        p.slides = menu.Append(
            wx.ID_ANY,
            _("Still Image Maker\tCtrl+Shift+I"),
            _("Go to the «Still Image Maker» panel"),
        )
        p.toseq = menu.Append(
            wx.ID_ANY,
            _("From Movie to Pictures\tCtrl+Shift+S"),
            _("Go to the «From Movie to Pictures» panel"),
        )
        p.toacue = menu.Append(
            wx.ID_ANY,
            _("Audio CUE splitter\tCtrl+Shift+C"),
            _("Go to the «Audio CUE splitter» panel"),
        )
        if not HAS_FFCUESPLITTER:
            p.toacue.Enable(False)
        else:
            p.Bind(wx.EVT_MENU, p.switch_audio_cue, p.toacue)
        menu.AppendSeparator()
        p.logpan = menu.Append(
            wx.ID_ANY,
            _("Output monitor\tCtrl+Shift+O"),
            _("Keeps track of the output for debugging errors"),
        )
        self.Append(menu, _("Go"))

        self.go_items = [
            p.startpan,
            p.prstpan,
            p.avpan,
            p.concpan,
            p.slides,
            p.toseq,
            p.toacue,
            p.logpan,
        ]

        p.Bind(wx.EVT_MENU, p.startPanel, p.startpan)
        p.Bind(wx.EVT_MENU, p.switch_presets_manager, p.prstpan)
        p.Bind(wx.EVT_MENU, p.switch_av_conversions, p.avpan)
        p.Bind(wx.EVT_MENU, p.switch_concat_demuxer, p.concpan)
        p.Bind(wx.EVT_MENU, p.switch_slideshow_maker, p.slides)
        p.Bind(wx.EVT_MENU, p.switch_video_to_pictures, p.toseq)
        # p.Bind(wx.EVT_MENU, p.switch_audio_cue, p.toacue)
        p.Bind(wx.EVT_MENU, p.logPan, p.logpan)

    def _build_help_menu(self) -> None:
        p = self.parent
        menu = wx.Menu()
        help_item = menu.Append(
            wx.ID_HELP,
            _("User guide"),
            "github.io",
        )
        menu.AppendSeparator()
        sysinfo = menu.Append(
            wx.ID_ANY,
            _("System version"),
            _("Get version about your operating system, version of Python and wxPython."),
        )
        menu.AppendSeparator()
        viewlogs = menu.Append(wx.ID_ANY, _("Show log files\tCtrl+L"), _("Viewing log messages"))
        menu.AppendSeparator()
        issue_item = menu.Append(wx.ID_ANY, _("Issue tracker"), "github.com")
        contribution = menu.Append(
            wx.ID_ANY,
            _("Contribute to the project"),
            "github.io",
        )
        spons = menu.Append(
            wx.ID_ANY,
            _("Sponsor this project"),
            _("Become a developer supporter"),
        )
        donat = menu.Append(wx.ID_ANY, _("Donate now ❤️"), _("Donate to the Videomass project."))
        menu.AppendSeparator()
        proj_menu = wx.Menu()
        menu.AppendSubMenu(proj_menu, _("Other projects by the developer"))
        projects = [
            ("Vidtuber", "A simple multi-platform GUI for yt-dlp"),
            (
                "FFcuesplitter",
                "FFmpeg based audio splitter for CDDA images associated with .cue files",
            ),
            (
                "FFaudiocue",
                "GUI based on FFcuesplitter library written in wxPython-Phoenix",
            ),
            (
                "Videomass-Presets",
                "A collection of additional presets for Videomass",
            ),
        ]
        for name, desc in projects:
            item = proj_menu.Append(wx.ID_ANY, name, desc)
            p.Bind(
                wx.EVT_MENU,
                lambda event, topic=name: p.dev_projects(event, topic),
                item,
            )
        menu.AppendSeparator()
        info_item = menu.Append(wx.ID_ABOUT, _("About Videomass"), "")
        chklatest = menu.Append(
            wx.ID_ANY,
            _("Check for newer version"),
            _("Check for the latest Videomass version"),
        )
        self.Append(menu, _("Help"))
        p.Bind(wx.EVT_MENU, p.helpme, help_item)
        p.Bind(wx.EVT_MENU, p.system_vers, sysinfo)
        p.Bind(wx.EVT_MENU, p.view_logs, viewlogs)
        p.Bind(wx.EVT_MENU, p.issues, issue_item)
        p.Bind(wx.EVT_MENU, p.contribute, contribution)
        p.Bind(wx.EVT_MENU, p.sponsor_this_project, spons)
        p.Bind(wx.EVT_MENU, p.donate_to_dev, donat)
        p.Bind(wx.EVT_MENU, p.about_videomass, info_item)
        p.Bind(wx.EVT_MENU, p.check_new_releases, chklatest)

    def set_go_items(self, enablelist: tuple[int, ...] | None = None) -> None:
        """Enable or disable Go menu items changing/switching panel"""
        if not enablelist:
            return

        for item, enabled in zip(self.go_items, enablelist, strict=True):
            if item is self.parent.toacue:
                enabled = enabled and HAS_FFCUESPLITTER
            item.Enable(bool(enabled))
