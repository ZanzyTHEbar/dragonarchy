package display

import (
	"errors"

	"github.com/savedra1/clipse/handlers"
	"github.com/savedra1/clipse/shell"
)

type XDS struct { runtime string }

func (xds *XDS) Runtime() string { return xds.runtime }
func (xds *XDS) CopyText(text string) { handlers.X11SetClipboardText(text) }
func (xds *XDS) CopyImage(filePath string) error {
	return errors.New("image copy is unavailable on X11 in the Wayland build")
}
func (xds *XDS) ReadClipboard() string { return handlers.X11GetClipboardText() }
func (xds *XDS) RunListener() { handlers.RunX11Listener() }
func (xds *XDS) RunDetachedListener() { shell.RunX11Listener() }
func (xds *XDS) Paste() { handlers.X11Paste() }
func (xds *XDS) SendPasteKey(keybind string) { handlers.RobotPaste(keybind) }
