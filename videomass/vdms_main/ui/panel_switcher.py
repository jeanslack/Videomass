# -*- coding: UTF-8 -*-
"""
Name: panel_switcher.py
Purpose: Panel visibility and navigation manager for MainFrame.
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.27.2026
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

from dataclasses import dataclass

import wx
from pubsub import pub

from videomass.vdms_main.ui.tool_bar import ToolID


@dataclass(frozen=True)
class PanelConfig:
    """Configuration profile for each switchable panel."""

    panel_attr: str
    title: str
    topic: str | None
    go_items: tuple[int, ...]
    enabled_tools: tuple[ToolID, ...]
    disabled_tools: tuple[ToolID, ...]
    openmedia: bool = True
    loadqueue: bool = True


PANEL_CONFIGS: dict[str, PanelConfig] = {
    "home": PanelConfig(
        panel_attr="ChooseTopic",
        title="Videomass",
        topic=None,
        go_items=(0, 1, 1, 1, 1, 1, 1, 1),
        enabled_tools=(),
        disabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
            ToolID.STOP,
            ToolID.ADD_QUEUE,
        ),
        openmedia=False,
        loadqueue=False,
    ),
    "av_conversions": PanelConfig(
        panel_attr="AVconvPanel",
        title=_("Videomass - AV Conversions"),
        topic="Audio/Video Conversions",
        go_items=(1, 1, 0, 1, 1, 1, 1, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
            ToolID.ADD_QUEUE,
        ),
        disabled_tools=(ToolID.STOP,),
    ),
    "presets_manager": PanelConfig(
        panel_attr="PrstsPanel",
        title=_("Videomass - Presets Manager"),
        topic="Presets Manager",
        go_items=(1, 0, 1, 1, 1, 1, 1, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
            ToolID.ADD_QUEUE,
        ),
        disabled_tools=(ToolID.STOP,),
    ),
    "concat_demuxer": PanelConfig(
        panel_attr="ConcatDemuxer",
        title=_("Videomass - Concatenate Demuxer"),
        topic="Concatenate Demuxer",
        go_items=(1, 1, 1, 0, 1, 1, 1, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
        ),
        disabled_tools=(
            ToolID.STOP,
            ToolID.ADD_QUEUE,
        ),
    ),
    "video_to_pictures": PanelConfig(
        panel_attr="toPictures",
        title=_("Videomass - From Movie to Pictures"),
        topic="Video to Pictures",
        go_items=(1, 1, 1, 1, 1, 0, 1, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
        ),
        disabled_tools=(
            ToolID.STOP,
            ToolID.ADD_QUEUE,
        ),
    ),
    "slideshow_maker": PanelConfig(
        panel_attr="toSlideshow",
        title=_("Videomass - Still Image Maker"),
        topic="Image Sequence to Video",
        go_items=(1, 1, 1, 1, 0, 1, 1, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.PROPERTIES,
            ToolID.RUN,
        ),
        disabled_tools=(
            ToolID.STOP,
            ToolID.ADD_QUEUE,
        ),
    ),
    "audio_cue": PanelConfig(
        panel_attr="AudioCueSplitter",
        title=_("Videomass - Audio CUE Splitter"),
        topic="Audio CUE Splitter",
        go_items=(1, 1, 1, 1, 1, 1, 0, 1),
        enabled_tools=(
            ToolID.BACK,
            ToolID.FORWARD,
            ToolID.HOME,
            ToolID.RUN,
        ),
        disabled_tools=(
            ToolID.PROPERTIES,
            ToolID.STOP,
            ToolID.ADD_QUEUE,
        ),
        openmedia=False,
        loadqueue=False,
    ),
}

TOPIC_TO_KEY: dict[str, str] = {cfg.topic: key for key, cfg in PANEL_CONFIGS.items() if cfg.topic}


class PanelSwitcher:
    """
    Coordinates panel transitions, menu states, and toolbar states.
    """

    def __init__(self, frame: wx.Frame) -> None:
        """Initializes the PanelSwitcher with the parent main frame.

        Args:
            frame: The main application `wx.Frame` containing the
            panels and UI controls.
        """
        self.frame = frame

    @property
    def all_panels(self) -> list[wx.Panel]:
        """Returns a list of all managed panels within the main frame.

        Returns:
            A list of `wx.Panel` instances controlled by this switcher.
        """
        f = self.frame
        return [
            f.ChooseTopic,
            f.fileDnDTarget,
            f.AVconvPanel,
            f.ProcessPanel,
            f.PrstsPanel,
            f.ConcatDemuxer,
            f.toPictures,
            f.toSlideshow,
            f.AudioCueSplitter,
        ]

    def _hide_all(self) -> None:
        """Hides all managed panels in the main frame."""
        for panel in self.all_panels:
            panel.Hide()

    def _disable_edit_items(self) -> None:
        """Disables file-editing menu items and controls in the main frame."""
        f = self.frame
        f.delfile.Enable(False)
        f.clearall.Enable(False)
        f.rename.Enable(False)
        f.rename_batch.Enable(False)

    def show_panel(self, key: str) -> None:
        """Switch to a standard topic panel by configuration key."""
        f = self.frame
        cfg = PANEL_CONFIGS[key]

        f.state.topicname = cfg.topic
        self._hide_all()
        getattr(f, cfg.panel_attr).Show()

        f.SetTitle(cfg.title)
        f.menu_go_items(cfg.go_items)
        self._disable_edit_items()
        f.openmedia.Enable(cfg.openmedia)
        if cfg.loadqueue:
            f.loadqueue.Enable(True)

        f.toolbar.set_enabled_tools(cfg.enabled_tools, cfg.disabled_tools)
        if f.state.queuelist and key != "home":
            f.toolbar.EnableTool(ToolID.PROC_QUEUE, True)

        if key == "home":
            f.statusbar_msg(_("Ready"), None)

        f.Layout()

        if key == "presets_manager":
            f.PrstsPanel.update_preset_state()

    def show_by_topic(self, topic: str | None) -> None:
        """Switch panel given a human-readable topic string."""
        key = TOPIC_TO_KEY.get(topic or "", "home")
        self.show_panel(key)

    def show_file_import(self) -> None:
        """Switch to the Drag & Drop file list panel."""
        f = self.frame
        self._hide_all()
        f.fileDnDTarget.Show()
        pub.sendMessage("SET_DRAG_AND_DROP_TOPIC", topic=f.state.topicname)

        f.menu_go_items((1, 1, 1, 1, 1, 1, 1, 1))
        if f.state.filedropselected:
            f.delfile.Enable(True)
            f.rename.Enable(True)
        if len(f.state.outputnames) > 1:
            f.clearall.Enable(True)
            f.rename_batch.Enable(True)

        f.openmedia.Enable(True)
        f.toolbar.set_enabled_tools(
            (ToolID.BACK, ToolID.FORWARD, ToolID.HOME, ToolID.PROPERTIES),
            (ToolID.RUN, ToolID.STOP, ToolID.ADD_QUEUE),
        )
        if f.state.queuelist:
            f.toolbar.EnableTool(ToolID.PROC_QUEUE, True)

        f.toolbar.Realize()
        f.Layout()
        f.statusbar_msg(_("Ready"), None)
        f.SetTitle(_("Videomass - File List"))

    def show_processing(self, *args, datalist=None) -> None:
        """Switch to the FFmpeg output/processing monitor panel."""
        f = self.frame
        f.SetTitle(_("Videomass - FFmpeg Message Monitoring"))
        self._hide_all()
        f.ProcessPanel.Show()
        self._disable_edit_items()

        if args[0] != "View":
            f.menu_go_items((0, 0, 0, 0, 0, 0, 0, 0))
            f.openmedia.Enable(False)
            f.loadqueue.Enable(False)
            f.setupItem.Enable(False)
            f.toolbar.set_enabled_tools(
                (ToolID.PROPERTIES, ToolID.STOP),
                (
                    ToolID.BACK,
                    ToolID.FORWARD,
                    ToolID.HOME,
                    ToolID.ADD_QUEUE,
                    ToolID.PROC_QUEUE,
                    ToolID.RUN,
                ),
            )
        else:
            f.menu_go_items((1, 1, 1, 1, 1, 1, 1, 0))
            f.toolbar.set_enabled_tools(
                (ToolID.BACK, ToolID.HOME, ToolID.PROPERTIES, ToolID.RUN),
                (ToolID.FORWARD, ToolID.STOP, ToolID.ADD_QUEUE),
            )

        f.ProcessPanel.topic_thread(args, datalist, f.state.topicname)
        f.Layout()
