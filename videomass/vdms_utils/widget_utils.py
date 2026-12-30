# -*- coding: UTF-8 -*-
"""
Name: widget_utils.py
Purpose: Features a set of useful wx widgets to use dynamically
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.30.2026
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

import platform

import wx
import wx.adv
from pubsub import pub


def set_widget_font(
    widget: wx.Window,
    monospace: bool = False,
    bold: bool = False,
    italic: bool = False,
    size_mono: tuple[int, int] = (12, 10),
    size_prop: tuple[int, int] = (11, 9),
    fg_color: str | wx.Colour | None = None,
) -> wx.Font:
    """
    Configure a consistent cross-platform font for any wx widget.

    Args:
        widget: The wxPython widget (e.g., TextCtrl, ListCtrl, StaticText).
        monospace: If True, uses wx.FONTFAMILY_MODERN (for code, logs, CLI).
                   If False, preserves the native system font.
        bold: If True, applies wx.FONTWEIGHT_BOLD.
        size_mono: Point sizes as (macOS, other_OS) for monospace fonts.
        size_prop: Point sizes as (macOS, other_OS) for proportional fonts.
        fg_color: Optional foreground color as hex string (e.g. "#808080")
                  or wx.Colour object.

    Examples:
        set_widget_font(my_list_ctrl)
        set_widget_font(my_text_ctrl, monospace=True)

        # un box di log più compatto (11 su Mac, 9 su Linux/Win)
        set_widget_font(my_log_ctrl, monospace=True, size_mono=(11, 9))

        # un'intestazione più grande e in grassetto
        set_widget_font(label_title, bold=True, size_prop=(14, 12))

        # using Videomass colorscheme (also you can use wx.COLOR constant
        # or a wx.Colour object already Instantiated)
        set_widget_font(descripts, size_prop=(11, 9),
                        fg_color=colorscheme["TXT1"])

    Returns:
        The configured wx.Font object (useful if needed for wx.TextAttr).
    """
    idx = 0 if platform.system() == "Darwin" else 1
    weight = wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL
    style = wx.FONTSTYLE_ITALIC if italic else wx.FONTSTYLE_NORMAL

    if monospace:
        font = wx.Font(
            size_mono[idx],
            wx.FONTFAMILY_MODERN,
            style,
            weight,
        )
    else:
        font = widget.GetFont()
        font.SetPointSize(size_prop[idx])
        font.SetWeight(weight)
        font.SetStyle(style)

    widget.SetFont(font)

    if fg_color is not None:
        widget.SetForegroundColour(wx.Colour(fg_color))

    return font


class NormalTransientPopup(wx.PopupTransientWindow):
    """
    Adds a bit of text and mouse movement to the wx.PopupWindow.
    The purpose of this popup is to display a box with helpful
    explanations that users can immediately consult without
    cluttering the main GUI with too much text.
    """

    def __init__(
        self,
        parent,
        style,
        message,
        backgrdcol=None,
        foregrdcol=None,
        wrap=-1,
    ):
        """
        Some word on these parameters:
        - message: the text you want showing in the popup.
        - backgrdcol: the background colour code (RGB or html), e.g. "#646D6F"
        - foregrdcol: The text colour code, e.g "#80C058"
        - wrap = width in pixels specified as an integer argument
          for the text displayed in the popup.
        """
        # get = wx.GetApp()
        # colorscheme = get.appset["colorscheme"]
        # backgrd = colorscheme["BACKGRD"] if not backgrdcol else backgrdcol
        # foregrd = colorscheme["INFO"] if not foregrdcol else foregrdcol

        backgrd = backgrdcol if backgrdcol else wx.NullColour
        foregrd = foregrdcol if foregrdcol else wx.NullColour

        wx.PopupTransientWindow.__init__(self, parent, style)
        panel = wx.Panel(self, style=wx.BORDER_SIMPLE)
        panel.SetBackgroundColour(backgrd)
        st = wx.StaticText(panel, -1, message)

        if wrap > -1:
            st.Wrap(wrap)
        st.SetForegroundColour(wx.Colour(foregrd))

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(st, 0, wx.ALL, 5)
        panel.SetSizer(sizer)

        popup_sizer = wx.BoxSizer(wx.VERTICAL)
        popup_sizer.Add(panel, 1, wx.EXPAND | wx.ALL, 1)

        self.SetSizer(popup_sizer)
        popup_sizer.Fit(self)
        self.Layout()


def notification_area(title, message, flag, timeout=5):
    """
    Show the user a message on system tray (Notification Area)

    Various options can be set after the message is created if desired.
    notify.SetFlags(wx.ICON_INFORMATION/wx.ICON_WARNING/wx.ICON_ERROR)
    notify.SetTitle("Wooot")
    notify.SetMessage("It's a message!")
    notify.SetParent(self)
    """
    notify = wx.adv.NotificationMessage(title=title, message=message, parent=None, flags=flag)
    notify.Show(timeout=timeout)  # 1 for short timeout, 100 for long timeout
    # notify.Close()       # Hides the notification.


class PopupDialog(wx.Dialog):
    """
    A pop-up dialog box for temporary messages that tell the
    user the process in progress (usually short/medium duration
    operations).
    New in version 5.0.12:
        If your thread has the `stop` method you can pass a running
        `thread` as default arg to interface with the auto-displayed
        Stop button (See `VolumeDetectThread` class as example model).

    Usage:
            loadDlg = PopupDialog(parent, caption, message, thread)
            loadDlg.ShowModal()
            loadDlg.Destroy()
    """

    def __init__(
        self,
        parent=None,
        caption="Pop-Up Dialog",
        msg="Wait, I'm completing a task...",
        thread=None,
    ):
        # Create a dialog
        wx.Dialog.__init__(self, parent, -1, caption, size=(350, 150), style=wx.CAPTION)
        # Add sizers
        self.thread = thread
        boxv = wx.BoxSizer(wx.VERTICAL)
        boxh = wx.BoxSizer(wx.HORIZONTAL)

        if hasattr(wx, "ActivityIndicator"):  # wxPython => 4.1
            # activity add indicator
            ai = wx.ActivityIndicator(self)
            ai.Start()
            boxh.Add(ai, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL | wx.ALL, 10)
        # Add the message
        message = wx.StaticText(self, -1, msg, style=wx.ALIGN_CENTRE_VERTICAL)
        boxh.Add(message, 0, wx.EXPAND | wx.ALL, 10)
        boxv.Add(boxh, 0, wx.EXPAND)
        # Add an Info graphic
        bitmap = wx.Bitmap(48, 48)
        bitmap = wx.ArtProvider.GetBitmap(wx.ART_INFORMATION, wx.ART_MESSAGE_BOX, (48, 48))
        graphic = wx.StaticBitmap(self, -1, bitmap)
        boxh.Add(graphic, 0, wx.TOP | wx.ALL, 10)

        if self.thread:
            # show button stop
            gridbtn = wx.GridSizer(1, 1, 0, 0)
            boxv.Add(gridbtn, flag=wx.ALIGN_RIGHT | wx.RIGHT, border=0)
            self.button_stop = wx.Button(self, wx.ID_ANY, _("Stop"))
            gridbtn.Add(self.button_stop, 1, wx.ALL, 5)
            self.Bind(wx.EVT_BUTTON, self.on_stop, self.button_stop)

        # Handle layout
        self.SetAutoLayout(True)
        self.SetSizer(boxv)
        self.Fit()
        self.Layout()

        pub.subscribe(self.getMessage, "RESULT_EVT")

    # ----------------------------------------------------------#

    def on_stop(self, event):
        """
        If thread is not None, you can call the thread stop
        method here.
        """
        self.button_stop.Disable()
        self.thread.stop()

    def getMessage(self, status):
        """
        Process report terminated. This method is called using
        pub/sub protocol (see generic_download.py, generic_task.py,
        volumedetect.py, ytd_extractinfo.py, filter_stab.py),
        it riceive msg and status from current thread.
        NOTE:
        All'inizio usavo self.Destroy() per chiudere il dialogo modale
        (con modeless ritornava dati None), ma dava warning e critical
        e su OsX non chiudeva affatto. Con EndModal ho risolto tutti
        i problemi e funziona bene. Ma devi ricordarti di eseguire
        Destroy() dopo ShowModal() nel chiamante.
        vedi: https://github.com/wxWidgets/Phoenix/issues/672
        Penso sia fattibile anche implementare un'interfaccia GetValue
        su questo dialogo, ma si perderebbe un po' di portabilità (jeanslack)

        """
        pub.unsubscribe(self.getMessage, "RESULT_EVT")
        if self and self.IsModal():
            self.EndModal(1)


class CountDownDlg(wx.Dialog):
    """
    This dialog notifies the user that something will happen
    when the countdown expires, e.g. exiting the application
    or shutting down the system.
    At the end of the countdown this dialogue will
    self-destroy and events will be allowed to continue unless
    the user clicks on the cancel button.

    Usage example:
        dlg = CountDownDlg(self,
                           timeout=10,
                           message='Something happens in {0} seconds',
                           caption='My awesome title'
                           )
        res = dlg.ShowModal() == wx.ID_OK
        dlg.Destroy()
        if res:
            ...other code here
    """

    TIMER_INTERVAL = 1000  # milliseconds

    def __init__(self, parent, timeout, message, caption):
        """
        parent: -1 to make parent, use 'None' otherwise
        timeout: time second (int)
        message: a message including the format {0} (str)
        caption: title for caption (str)
        """
        wx.Dialog.__init__(self, parent, -1, style=wx.DEFAULT_DIALOG_STYLE)

        get = wx.GetApp()  # get data from bootstrap
        APPICON = get.iconset["videomass"]

        self.timeout = timeout
        self.message = message

        # ------ Add widget controls
        sizbase = wx.BoxSizer(wx.VERTICAL)
        sizbase.Add((0, 20), 0)
        self.msgtxt = wx.StaticText(
            self,
            wx.ID_ANY,
            self.message.format(self.timeout),
            style=wx.ALIGN_CENTRE_VERTICAL,
        )
        sizbase.Add(self.msgtxt, 1, wx.ALL | wx.ALIGN_CENTRE, 5)
        # ------ bottom layout buttons
        sizbott = wx.BoxSizer(wx.HORIZONTAL)
        btn_cancel = wx.Button(self, wx.ID_CANCEL, "")
        sizbott.Add(btn_cancel, 0)
        btn_ok = wx.Button(self, wx.ID_OK)
        sizbott.Add(btn_ok, 0, wx.LEFT, 5)
        sizbase.Add(sizbott, 0, wx.ALL | wx.ALIGN_RIGHT | wx.RIGHT, border=5)
        # ------ Properties
        icon = wx.Icon()
        # icon.CopyFromBitmap(wx.Bitmap(CountDownDlg.APPICON, wx.BITMAP_TYPE_ANY))
        icon.CopyFromBitmap(wx.Bitmap(APPICON, wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)
        self.SetTitle(caption)
        self.SetMinSize((400, 150))
        self.SetSizer(sizbase)
        sizbase.Fit(self)
        self.Layout()
        self.Center()

        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.timer.Start(self.TIMER_INTERVAL)

    # ------------------------------------------------------------------#

    def autodestroy(self):
        """
        stop the timer and destroy this dialog.
        """
        self.timer.Stop()
        return self.Destroy()

    # ----------------------Event handler (callback)----------------------#

    def on_timer(self, event):
        """
        Set the timer countdown on message
        """
        self.timeout -= 1
        self.msgtxt.SetLabel(self.message.format(self.timeout))
        if self.timeout <= 0:
            self.EndModal(wx.ID_OK)
