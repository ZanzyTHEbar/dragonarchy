package shell

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"strings"

	"github.com/savedra1/clipse/utils"
)

func GetWLClipBoard() (string, error) {
	output, err := exec.Command(wlPasteHandler).Output()
	if err != nil {
		return "", err
	}
	return string(output), nil
}

func UpdateWLClipboard(s string) error {
	return exec.Command(wlCopyHandler, "--", s).Run()
}

func WLDependencyCheck() error {
	return exec.Command("which", wlCopyHandler).Run()
}

func RunWaylandListener() {
	for _, i := range []string{"image/png", "text"} {
		cmd := exec.Command(wlPasteHandler, wlTypeSpec, i, wlPasteWatcher, ExeName, wlStoreCmd)
		runDetachedCmd(cmd)
	}
}

func WLCopyImage(filePath string) error {
	file, err := os.Open(filePath)
	if err != nil {
		return fmt.Errorf("open image: %w", err)
	}
	defer file.Close()
	cmd := exec.Command(wlCopyHandler, "-t", "image/png")
	cmd.Stdin = file
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("copy image: %w", err)
	}
	return nil
}

func WLSaveImage() ([]byte, error) {
	return exec.Command(wlPasteHandler, "-t", "image/png").Output()
}

func WLActiveWindowTitle() string {
	if title := tryWlrctl(); title != "" {
		return title
	}
	if title := tryHyprctl(); title != "" {
		return title
	}
	utils.LogWARN("Failed to get active window on Wayland: no suitable tool found (Hyprctl, Wlrctl)")
	return ""
}

func tryWlrctl() string {
	output := execOutput("wlrctl", "toplevel", "list", "state:focused")
	for _, line := range strings.Split(output, "\n") {
		fields := strings.Fields(line)
		if len(fields) > 0 {
			return strings.TrimSuffix(fields[0], ":")
		}
	}
	return ""
}

func tryHyprctl() string {
	output := execOutput("hyprctl", "activewindow", "-j")
	if output == "" {
		return ""
	}
	var windowInfo struct {
		Class string `json:"class"`
		Title string `json:"title"`
	}
	if err := json.Unmarshal([]byte(output), &windowInfo); err != nil {
		return ""
	}
	if windowInfo.Class != "" {
		return windowInfo.Class
	}
	return windowInfo.Title
}
