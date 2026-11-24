package config

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strconv"
	"syscall"
	"time"
	"unicode/utf8"

	"github.com/savedra1/clipse/utils"
	"golang.org/x/sys/unix"
)

// History operations share a lock adjacent to the canonical parent directory,
// not the history inode. Old Clipse binaries
// do not participate, so this requires a quiescent provider cutover.
type ClipboardItem struct {
	Value    string `json:"value"`
	Recorded string `json:"recorded"`
	FilePath string `json:"filePath"`
	Pinned   bool   `json:"pinned"`
}

type ClipboardHistory struct {
	ClipboardHistory []ClipboardItem `json:"clipboardHistory"`
	DragonGeneration string          `json:"dragonGeneration,omitempty"`
}

func historyPath() (string, error) {
	configured, err := filepath.Abs(ClipseConfig.HistoryFilePath)
	if err != nil {
		return "", err
	}
	path, err := filepath.EvalSymlinks(configured)
	if err != nil {
		// A dangling final symlink is not an absent history to initialize.
		if _, statErr := os.Lstat(configured); statErr == nil || !os.IsNotExist(statErr) {
			return "", fmt.Errorf("resolve history: %w", err)
		}
		parent, parentErr := filepath.EvalSymlinks(filepath.Dir(configured))
		if parentErr != nil {
			return "", fmt.Errorf("resolve history directory: %w", parentErr)
		}
		path = filepath.Join(parent, filepath.Base(configured))
	}
	if filepath.Base(path) == ".dragon-clipse-history.lock" {
		return "", fmt.Errorf("history path conflicts with the transaction lock")
	}
	return path, nil
}

func historyLock(path string) (*os.File, error) {
	f, err := os.OpenFile(filepath.Join(filepath.Dir(path), ".dragon-clipse-history.lock"), os.O_RDWR|os.O_CREATE|syscall.O_NOFOLLOW, 0600)
	if err != nil {
		return nil, fmt.Errorf("open history lock: %w", err)
	}
	info, err := f.Stat()
	if err == nil {
		st, ok := info.Sys().(*syscall.Stat_t)
		if !ok || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 {
			err = fmt.Errorf("history lock is not a private regular file")
		}
	}
	if err == nil {
		err = syscall.Flock(int(f.Fd()), syscall.LOCK_EX)
	}
	if err != nil {
		f.Close()
		return nil, fmt.Errorf("lock history: %w", err)
	}
	return f, nil
}

func unlockHistory(f *os.File) {
	_ = syscall.Flock(int(f.Fd()), syscall.LOCK_UN)
	_ = f.Close()
}

func journalPath(path string) string {
	sum := sha256.Sum256([]byte(path))
	return filepath.Join(filepath.Dir(path), fmt.Sprintf(".dragon-clipse-history-%x.journal", sum))
}

func requireNoJournal(path string) error {
	journal := journalPath(path)
	if journal == path {
		return fmt.Errorf("history path conflicts with the recovery journal")
	}
	_, err := os.Lstat(journal)
	if os.IsNotExist(err) {
		return nil
	}
	if err != nil {
		return err
	}
	return fmt.Errorf("history recovery journal %s exists; preserve and review it before continuing", journal)
}

// Reject duplicate JSON keys instead of silently losing one on rewrite.
func validateJSONValue(d *json.Decoder) error {
	token, err := d.Token()
	if err != nil {
		return err
	}
	delim, ok := token.(json.Delim)
	if !ok {
		return nil
	}
	switch delim {
	case '{':
		seen := map[string]bool{}
		for d.More() {
			keyToken, err := d.Token()
			if err != nil {
				return err
			}
			key, ok := keyToken.(string)
			if !ok || seen[key] {
				return fmt.Errorf("history contains duplicate or invalid JSON keys")
			}
			seen[key] = true
			if err := validateJSONValue(d); err != nil {
				return err
			}
		}
	case '[':
		for d.More() {
			if err := validateJSONValue(d); err != nil {
				return err
			}
		}
	default:
		return fmt.Errorf("invalid history JSON delimiter")
	}
	_, err = d.Token()
	return err
}

// encoding/json replaces invalid UTF-8 and unpaired UTF-16 surrogates with
// U+FFFD. Refuse such input before using paths or rewriting history.
// The JSON decoder has already checked the syntax when this is called.
func validateJSONStrings(contents []byte) error {
	if !utf8.Valid(contents) {
		return fmt.Errorf("JSON contains invalid UTF-8; preserve for review")
	}
	inString := false
	for i := 0; i < len(contents); i++ {
		switch {
		case !inString && contents[i] == '"':
			inString = true
		case inString && contents[i] == '"':
			inString = false
		case inString && contents[i] == '\\':
			i++
			if contents[i] != 'u' {
				continue
			}
			value, _ := strconv.ParseUint(string(contents[i+1:i+5]), 16, 16)
			i += 4
			if value >= 0xdc00 && value <= 0xdfff {
				return fmt.Errorf("JSON contains an unpaired Unicode surrogate; preserve for review")
			}
			if value >= 0xd800 && value <= 0xdbff {
				if i+6 >= len(contents) || contents[i+1] != '\\' || contents[i+2] != 'u' {
					return fmt.Errorf("JSON contains an unpaired Unicode surrogate; preserve for review")
				}
				low, err := strconv.ParseUint(string(contents[i+3:i+7]), 16, 16)
				if err != nil || low < 0xdc00 || low > 0xdfff {
					return fmt.Errorf("JSON contains an unpaired Unicode surrogate; preserve for review")
				}
				i += 6
			}
		}
	}
	return nil
}

func decodeHistory(contents []byte) (ClipboardHistory, error) {
	var data ClipboardHistory
	check := json.NewDecoder(bytes.NewReader(contents))
	if err := validateJSONValue(check); err != nil {
		return data, fmt.Errorf("read history: %w", err)
	}
	if _, err := check.Token(); err != io.EOF {
		return data, fmt.Errorf("history has trailing JSON data")
	}
	if err := validateJSONStrings(contents); err != nil {
		return data, err
	}
	var root map[string]json.RawMessage
	if err := json.Unmarshal(contents, &root); err != nil || root == nil {
		return data, fmt.Errorf("history must be a JSON object")
	}
	for key := range root {
		if key != "clipboardHistory" && key != "dragonGeneration" {
			return data, fmt.Errorf("unknown history field %q; preserve for review", key)
		}
	}
	if _, ok := root["clipboardHistory"]; !ok {
		return data, fmt.Errorf("history has no clipboardHistory field; preserve for review")
	}
	if raw, ok := root["clipboardHistory"]; ok && string(raw) != "null" {
		var entries []json.RawMessage
		if err := json.Unmarshal(raw, &entries); err != nil || entries == nil {
			return data, fmt.Errorf("clipboardHistory must be an array or null")
		}
		for _, rawEntry := range entries {
			var entry map[string]json.RawMessage
			if err := json.Unmarshal(rawEntry, &entry); err != nil || entry == nil {
				return data, fmt.Errorf("history entry must be an object")
			}
			for _, key := range []string{"value", "recorded", "filePath", "pinned"} {
				if _, ok := entry[key]; !ok {
					return data, fmt.Errorf("history entry missing %q; preserve for review", key)
				}
			}
			for key, value := range entry {
				if key != "value" && key != "recorded" && key != "filePath" && key != "pinned" {
					return data, fmt.Errorf("unknown history entry field %q; preserve for review", key)
				}
				if string(value) == "null" {
					return data, fmt.Errorf("null history entry field %q; preserve for review", key)
				}
			}
		}
	}
	if err := json.Unmarshal(contents, &data); err != nil {
		return data, fmt.Errorf("read history: %w", err)
	}
	if _, present := root["dragonGeneration"]; present && !validID(data.DragonGeneration) {
		return data, fmt.Errorf("invalid history generation; preserve for review")
	}
	if data.ClipboardHistory == nil {
		data.ClipboardHistory = []ClipboardItem{}
	}
	return data, nil
}

func readHistory(path string) (ClipboardHistory, *os.File, []byte, error) {
	var data ClipboardHistory
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil {
		return data, nil, nil, err
	}
	info, err := f.Stat()
	if err == nil {
		st, ok := info.Sys().(*syscall.Stat_t)
		if !ok || !info.Mode().IsRegular() || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 {
			err = fmt.Errorf("history must be a user-owned regular file without hard links")
		} else if DragonClearRecovery && info.Size() > 64<<20 {
			err = fmt.Errorf("history exceeds the 64 MiB clear limit; preserved")
		}
	}
	var contents []byte
	if err == nil {
		if DragonClearRecovery {
			contents, err = io.ReadAll(io.LimitReader(f, (64<<20)+1))
			if err == nil && len(contents) > 64<<20 { err = fmt.Errorf("history exceeds the 64 MiB clear limit; preserved") }
		} else {
			contents, err = io.ReadAll(f)
		}
	}
	if err == nil {
		data, err = decodeHistory(contents)
	}
	if err != nil {
		f.Close()
		return data, nil, nil, err
	}
	return data, f, contents, nil
}

func syncDirectory(path string) error {
	dir, err := os.Open(path)
	if err != nil {
		return err
	}
	defer dir.Close()
	return dir.Sync()
}

func sameHistory(path string, opened *os.File) error {
	resolved, err := historyPath()
	if err != nil || resolved != path {
		return fmt.Errorf("configured history path changed during transaction")
	}
	fileInfo, err := opened.Stat()
	if err != nil {
		return err
	}
	pathInfo, err := os.Lstat(path)
	if err != nil || !os.SameFile(fileInfo, pathInfo) {
		return fmt.Errorf("history pathname changed during transaction")
	}
	return nil
}

// Some security labels and file capabilities can be changed by the kernel on
// write; refuse them rather than silently altering metadata we cannot restore.
func requireWritableMetadata(f *os.File, info os.FileInfo) error {
	if info.Mode()&(os.ModeSetuid|os.ModeSetgid) != 0 {
		return fmt.Errorf("history has set-id metadata; preserve for review")
	}
	size, err := unix.Flistxattr(int(f.Fd()), nil)
	if err != nil {
		return fmt.Errorf("inspect history attributes: %w", err)
	}
	if size == 0 {
		return nil
	}
	attributes := make([]byte, size)
	size, err = unix.Flistxattr(int(f.Fd()), attributes)
	if err != nil {
		return fmt.Errorf("inspect history attributes: %w", err)
	}
	for _, name := range bytes.Split(attributes[:size], []byte{0}) {
		if len(name) == 0 || bytes.HasPrefix(name, []byte("user.")) || string(name) == "system.posix_acl_access" {
			continue
		}
		return fmt.Errorf("history attribute %q may change on write; preserve for review", name)
	}
	return nil
}

// In-place updates preserve inode metadata, ACLs and xattrs. The durable
// before/after journal remains if a write or sync fails or the process dies.
// Recovery is deliberately not automatic in the presence of unknown writers.
func publishHistory(path string, original *os.File, before []byte, data ClipboardHistory) error {
	after, err := json.Marshal(data)
	if err != nil {
		return err
	}
	if bytes.Equal(before, after) {
		return nil
	}
	f, err := os.OpenFile(path, os.O_RDWR|syscall.O_NOFOLLOW, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	oldInfo, err := original.Stat()
	if err != nil {
		return err
	}
	newInfo, err := f.Stat()
	if err != nil || !os.SameFile(oldInfo, newInfo) {
		return fmt.Errorf("history inode changed before publication")
	}
	if err := sameHistory(path, f); err != nil {
		return err
	}
	if err := requireWritableMetadata(f, newInfo); err != nil {
		return err
	}
	st := newInfo.Sys().(*syscall.Stat_t)
	record, err := json.Marshal(struct {
		Version int `json:"version"`
		Path string `json:"path"`
		Device uint64 `json:"device"`
		Inode uint64 `json:"inode"`
		Before []byte `json:"before"`
		After []byte `json:"after"`
	}{1, path, uint64(st.Dev), st.Ino, before, after})
	if err != nil {
		return err
	}
	journal := journalPath(path)
	j, err := os.OpenFile(journal, os.O_WRONLY|os.O_CREATE|os.O_EXCL|syscall.O_NOFOLLOW, 0600)
	if err != nil {
		return fmt.Errorf("create history recovery journal: %w", err)
	}
	journalInfo, err := j.Stat()
	if err == nil {
		_, err = j.Write(record)
	}
	if err == nil {
		err = j.Sync()
	}
	if closeErr := j.Close(); err == nil {
		err = closeErr
	}
	if err == nil {
		err = syncDirectory(filepath.Dir(path))
	}
	if err != nil {
		return fmt.Errorf("prepare history recovery journal %s: %w", journal, err)
	}
	current, err := io.ReadAll(f)
	if err != nil || !bytes.Equal(current, before) {
		return fmt.Errorf("history changed before publication; preserve journal %s", journal)
	}
	if err = sameHistory(path, f); err != nil {
		return err
	}
	if _, err = f.WriteAt(after, 0); err == nil {
		err = f.Truncate(int64(len(after)))
	}
	if err == nil {
		err = f.Sync()
	}
	if err == nil {
		err = sameHistory(path, f)
	}
	if err != nil {
		return fmt.Errorf("history publication incomplete; preserve journal %s: %w", journal, err)
	}
	currentJournal, err := os.Lstat(journal)
	if err != nil || !os.SameFile(journalInfo, currentJournal) {
		return fmt.Errorf("history journal identity changed; preserve it for review")
	}
	if err := os.Remove(journal); err != nil {
		return fmt.Errorf("history updated; journal cleanup incomplete: %w", err)
	}
	return syncDirectory(filepath.Dir(path))
}

func initHistoryFile() error {
	path, err := historyPath()
	if err != nil {
		return err
	}
	lock, err := historyLock(path)
	if err != nil {
		return err
	}
	defer unlockHistory(lock)
	pending, err := clearPending(path)
	if err != nil {
		return err
	}
	if pending {
		if DragonClearRecovery {
			return nil
		}
		return requireNoClear(path)
	}
	if err := requireNoJournal(path); err != nil {
		return err
	}
	_, file, _, err := readHistory(path)
	if err == nil {
		return file.Close()
	}
	if !os.IsNotExist(err) {
		return err
	}
	// Link a fully synced private file into place without replacing any new path.
	temp, err := os.CreateTemp(filepath.Dir(path), ".clipse-history-init-*")
	if err != nil {
		return err
	}
	defer temp.Close()
	name := temp.Name()
	info, err := temp.Stat()
	if err == nil {
		_, err = temp.Write([]byte(`{"clipboardHistory":[]}`))
	}
	if err == nil {
		err = temp.Sync()
	}
	if err == nil {
		current, statErr := os.Lstat(name)
		if statErr != nil || !os.SameFile(info, current) {
			err = fmt.Errorf("history initialization file changed; preserve it for review")
		}
	}
	if err == nil {
		err = os.Link(name, path)
	}
	if err == nil {
		published, statErr := os.Lstat(path)
		if statErr != nil || !os.SameFile(info, published) {
			return fmt.Errorf("history initialization identity changed; preserve both paths for review")
		}
		err = syncDirectory(filepath.Dir(path))
	}
	if current, statErr := os.Lstat(name); statErr == nil && info != nil && os.SameFile(info, current) {
		if removeErr := os.Remove(name); err == nil {
			err = removeErr
		}
	}
	if err == nil {
		err = syncDirectory(filepath.Dir(path))
	}
	return err
}

// The callback runs under the same cross-process lock for the entire read,
// mutation and publication, including expiry in readers.
func historyTransaction(change func(*ClipboardHistory) (bool, error)) error {
	return historyTransactionFile(func(data *ClipboardHistory, _ *os.File) (bool, error) {
		return change(data)
	})
}

func historyTransactionFile(change func(*ClipboardHistory, *os.File) (bool, error)) error {
	path, err := historyPath()
	if err != nil {
		return err
	}
	lock, err := historyLock(path)
	if err != nil {
		return err
	}
	defer unlockHistory(lock)
	if err := requireNoClear(path); err != nil {
		return err
	}
	if err := requireNoJournal(path); err != nil {
		return err
	}
	data, file, before, err := readHistory(path)
	if err != nil {
		return err
	}
	defer file.Close()
	changed, err := change(&data, file)
	if err != nil || !changed {
		return err
	}
	return publishHistory(path, file, before, data)
}

func GetHistory() []ClipboardItem {
	var result []ClipboardItem
	err := historyTransaction(func(data *ClipboardHistory) (bool, error) {
		changed := false
		items := make([]ClipboardItem, 0, len(data.ClipboardHistory))
		for _, item := range data.ClipboardHistory {
			if ClipseConfig.DeleteAfter > 0 && int64(ClipseConfig.DeleteAfter) <= int64(^uint64(0)>>1)/int64(time.Second) && !item.Pinned {
				recorded, err := time.Parse(utils.DateLayout, item.Recorded)
				now, nowErr := time.Parse(utils.DateLayout, utils.GetTime())
				if err == nil && nowErr == nil && recorded.Add(time.Duration(ClipseConfig.DeleteAfter)*time.Second).Before(now) {
					changed = true
					continue
				}
			}
			items = append(items, item)
		}
		data.ClipboardHistory = items
		result = items
		return changed, nil
	})
	utils.HandleError(err)
	return result
}

func DeleteItems(timeStamps []string) error {
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		selected := make(map[string]bool, len(timeStamps))
		for _, ts := range timeStamps {
			selected[ts] = true
		}
		counts := make(map[string]int, len(selected))
		for _, item := range data.ClipboardHistory {
			if selected[item.Recorded] { counts[item.Recorded]++ }
		}
		for ts := range selected {
			if counts[ts] != 1 { return false, fmt.Errorf("selected timestamp is missing or ambiguous") }
		}
		items := make([]ClipboardItem, 0, len(data.ClipboardHistory))
		for _, item := range data.ClipboardHistory {
			if !selected[item.Recorded] {
				items = append(items, item)
			}
		}
		data.ClipboardHistory = items
		return true, nil
	})
}

// TUI selections carry the complete displayed identity, including the pinned
// state that the user confirmed. A stale or duplicated identity is not deleted.
func DeleteSelectedItems(selection []ClipboardItem) error {
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		selected := make(map[ClipboardItem]bool, len(selection))
		for _, item := range selection { selected[item] = true }
		counts := make(map[ClipboardItem]int, len(selected))
		for _, item := range data.ClipboardHistory {
			if selected[item] { counts[item]++ }
		}
		for item := range selected {
			if counts[item] != 1 { return false, fmt.Errorf("selected item changed or is ambiguous; refresh and retry") }
		}
		items := make([]ClipboardItem, 0, len(data.ClipboardHistory))
		for _, item := range data.ClipboardHistory {
			if !selected[item] { items = append(items, item) }
		}
		data.ClipboardHistory = items
		return len(selected) != 0, nil
	})
}

func ToggleSelectedItem(selected ClipboardItem) (bool, error) {
	err := historyTransaction(func(data *ClipboardHistory) (bool, error) {
		index, count := -1, 0
		for i, item := range data.ClipboardHistory {
			if item == selected { index, count = i, count+1 }
		}
		if count != 1 { return false, fmt.Errorf("selected item changed or is ambiguous; refresh and retry") }
		data.ClipboardHistory[index].Pinned = !selected.Pinned
		return true, nil
	})
	return selected.Pinned, err
}

func ClearHistory(clearType string) error {
	// A safe provenance-based removal and its recovery are not implemented yet.
	// Do not report image or all-clear while leaving image payloads behind.
	if clearType == "all" || clearType == "images" {
		return fmt.Errorf("image clear is not implemented; history and image files were preserved")
	}
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		items := make([]ClipboardItem, 0, len(data.ClipboardHistory))
		for _, item := range data.ClipboardHistory {
			if (clearType == "text" && item.FilePath != "null") || (clearType != "text" && item.Pinned) {
				items = append(items, item)
			}
		}
		data.ClipboardHistory = items
		return true, nil
	})
}

func TextItems() []ClipboardItem {
	items := []ClipboardItem{}
	for _, item := range GetHistory() {
		if item.FilePath == "null" {
			items = append(items, item)
		}
	}
	return items
}

func addItem(data *ClipboardHistory, item ClipboardItem) ClipboardItem {
	items := make([]ClipboardItem, 0, len(data.ClipboardHistory)+1)
	if !ClipseConfig.AllowDuplicates {
		for _, old := range data.ClipboardHistory {
			duplicate := old.FilePath == "null" && item.FilePath == "null" && old.Value == item.Value
			if old.FilePath != "null" && item.FilePath != "null" {
				// Upstream compares only image byte lengths, which can discard
				// distinct image entries. Do not infer equality from names.
				duplicate = old.FilePath == item.FilePath && old.Value == item.Value
			}
			if duplicate {
				item.Pinned = item.Pinned || old.Pinned
			} else {
				items = append(items, old)
			}
		}
	} else {
		items = append(items, data.ClipboardHistory...)
	}
	items = append([]ClipboardItem{item}, items...)
	if len(items) > ClipseConfig.MaxHistory {
		for i := len(items)-1; i >= 0; i-- {
			if !items[i].Pinned {
				items = append(items[:i], items[i+1:]...)
				break
			}
		}
	}
	data.ClipboardHistory = items
	return item
}

func AddClipboardItem(text, fp string) error {
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		addItem(data, ClipboardItem{Value: utils.SanitizeChars(text), Recorded: utils.GetTime(), FilePath: fp})
		return true, nil
	})
}

func RemoveClipboardItem(index int) error {
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		if index < 0 || index >= len(data.ClipboardHistory) {
			return false, fmt.Errorf("history index is out of range")
		}
		data.ClipboardHistory = append(data.ClipboardHistory[:index], data.ClipboardHistory[index+1:]...)
		return true, nil
	})
}

func TogglePinClipboardItem(timeStamp string) (bool, error) {
	var wasPinned bool
	err := historyTransaction(func(data *ClipboardHistory) (bool, error) {
		index, count := -1, 0
		for i, item := range data.ClipboardHistory {
			if item.Recorded == timeStamp {
				index, count = i, count+1
			}
		}
		if count != 1 {
			return false, fmt.Errorf("selected timestamp is missing or ambiguous")
		}
		wasPinned = data.ClipboardHistory[index].Pinned
		data.ClipboardHistory[index].Pinned = !wasPinned
		return true, nil
	})
	return wasPinned, err
}

func SanitizeHistory() error {
	return historyTransaction(func(data *ClipboardHistory) (bool, error) {
		items := make([]ClipboardItem, 0, len(data.ClipboardHistory))
		for _, item := range data.ClipboardHistory {
			if item.FilePath != "null" {
				if _, err := os.Stat(item.FilePath); os.IsNotExist(err) {
					continue
				} else if err != nil {
					return false, err
				}
			} else {
				item.Value = utils.SanitizeChars(item.Value)
			}
			items = append(items, item)
		}
		data.ClipboardHistory = items
		return true, nil
	})
}
