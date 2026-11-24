package cmd

import (
	"bufio"
	"flag"
	"fmt"
	"os"
	"strings"

	"github.com/savedra1/clipse/config"
)

// This distinct flag cannot invoke the old upstream -clear-all implementation.
var dragonClear = flag.Bool("dragon-clear", false, "Confirm and clear Clipse history and proven owned images; resume an interrupted clear.")

func prepareDragonClear() bool {
	if flag.NFlag() != 1 || flag.NArg() != 0 {
		fmt.Fprintln(os.Stderr, "Use -dragon-clear alone.")
		return false
	}
	if err := config.ValidateClearConfig(); err != nil {
		fmt.Fprintln(os.Stderr, "Clipse clear not started:", err)
		return false
	}
	tty, err := os.OpenFile("/dev/tty", os.O_RDWR, 0)
	if err != nil {
		fmt.Fprintln(os.Stderr, "Clipse clear requires an interactive terminal:", err)
		return false
	}
	defer tty.Close()
	fmt.Fprintln(tty, "This clears Clipse text history and proven owned image files, including pinned items.")
	fmt.Fprintln(tty, "It also removes proven orphan images belonging to this history generation.")
	fmt.Fprintln(tty, "Unproven images found in history or the temp directory are preserved and reported.")
	fmt.Fprintln(tty, "Other unregistered histories may reference those images; stop older writers before continuing.")
	fmt.Fprintln(tty, "Elephant and the current clipboard are not cleared.")
	fmt.Fprint(tty, "Type CLEAR to confirm or resume this action: ")
	answer, err := bufio.NewReader(tty).ReadString('\n')
	if err != nil || strings.TrimSpace(answer) != "CLEAR" {
		fmt.Fprintln(tty, "Cancelled; no clear was started.")
		return false
	}
	return true
}

func runDragonClear() int {
	if err := config.ClearConfigUnchanged(); err != nil {
		fmt.Fprintln(os.Stderr, "Clipse clear not started:", err)
		return 1
	}
	if err := config.ClearConfirmed(); err != nil {
		fmt.Fprintln(os.Stderr, "Clipse clear incomplete:", err)
		return 1
	}
	fmt.Println("Clipse history and proven owned image files cleared, including pinned entries. Unknown personal files were not removed.")
	return 0
}
