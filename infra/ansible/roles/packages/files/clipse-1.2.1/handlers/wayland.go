package handlers

import (
	"bytes"
	"fmt"
	"image"
	_ "image/jpeg"
	"image/png"
	"io"
	"os"

	"github.com/savedra1/clipse/config"
	"github.com/savedra1/clipse/shell"
	"github.com/savedra1/clipse/utils"
)

func StoreWLData() error {
	if os.Getenv("CLIPBOARD_STATE") == "sensitive" {
		return nil
	}
	activeWindow := shell.WLActiveWindowTitle()
	if isAppExcluded(activeWindow, config.ClipseConfig.ExcludedApps) {
		utils.LogINFO(fmt.Sprintf("Skipping clipboard content from excluded app: %s", activeWindow))
		return nil
	}
	input, err := io.ReadAll(os.Stdin)
	if err != nil {
		return fmt.Errorf("read clipboard input: %w", err)
	}
	if len(input) == 0 {
		return nil
	}
	isPNG := len(input) >= 4 && input[0] == 0x89 && string(input[1:4]) == "PNG"
	isJPEG := len(input) >= 10 && string(input[6:10]) == "JFIF"
	if !isPNG && !isJPEG {
		return config.AddClipboardItem(string(input), "null")
	}

	img, _, err := image.Decode(bytes.NewReader(input))
	if err != nil {
		// Some wl-paste watch events provide incomplete image bytes. Request
		// PNG again without interpreting any path as shell syntax.
		input, err = shell.WLSaveImage()
		if err != nil {
			return fmt.Errorf("capture image: %w", err)
		}
		img, _, err = image.Decode(bytes.NewReader(input))
		if err != nil {
			return fmt.Errorf("decode captured image: %w", err)
		}
	}
	var encoded bytes.Buffer
	if err := png.Encode(&encoded, img); err != nil {
		return fmt.Errorf("encode PNG: %w", err)
	}
	return SaveImage(encoded.Bytes())
}

func WaylandPaste() {
	clipboardContent, err := shell.GetWLClipBoard()
	utils.HandleError(err)
	fmt.Print(clipboardContent)
}

func WaylandCopy(s string) {
	err := shell.UpdateWLClipboard(s)
	utils.HandleError(err)
}
