package handlers

import (
	"strings"

	"github.com/savedra1/clipse/config"
)

// Both the Wayland watcher and the platform listeners use the same
// transaction and creation-provenance path.
func SaveImage(imgData []byte) error {
	return config.StoreImage(imgData, imgIcon)
}

func SaveText(textData string) error {
	return config.AddClipboardItem(textData, "null")
}

func isAppExcluded(appName string, excludedList []string) bool {
	if appName == "" {
		return false
	}
	appNameLower := strings.ToLower(appName)
	for _, excluded := range excludedList {
		excludedLower := strings.ToLower(excluded)
		if excludedLower != "" && strings.Contains(appNameLower, excludedLower) {
			return true
		}
	}
	return false
}
