package config

import (
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"syscall"

	"github.com/savedra1/clipse/utils"
	"golang.org/x/sys/unix"
)

// Set only by the explicitly confirmed clear command before Init. Other
// processes refuse a pending plan rather than writing through its recovery.
var DragonClearRecovery bool
var clearConfigSnapshot []byte

type imageEvidence struct {
	Version int `json:"version"`
	History string `json:"history"`
	HistoryDevice uint64 `json:"historyDevice,omitempty"`
	HistoryInode uint64 `json:"historyInode,omitempty"`
	HistoryGeneration string `json:"historyGeneration,omitempty"`
	Image string `json:"image"`
	Anchor string `json:"anchor"`
	Device uint64 `json:"device"`
	Inode uint64 `json:"inode"`
	Size int64 `json:"size"`
	SHA256 string `json:"sha256"`
	ChangeSeconds int64 `json:"changeSeconds"`
	ChangeNanos int64 `json:"changeNanos"`
	Entry ClipboardItem `json:"entry"`
}
type imageIntent struct {
	Version int `json:"version"`
	History string `json:"history"`
	HistoryDevice uint64 `json:"historyDevice,omitempty"`
	HistoryInode uint64 `json:"historyInode,omitempty"`
	HistoryGeneration string `json:"historyGeneration,omitempty"`
	Image string `json:"image"`
	Anchor string `json:"anchor"`
	Entry ClipboardItem `json:"entry"`
}
type clearImage struct {
	ID string `json:"id"`
	Evidence imageEvidence `json:"evidence"`
	Orphan bool `json:"orphan,omitempty"`
}
type clearPlan struct {
	Version int `json:"version"`
	ID string `json:"id"`
	History string `json:"history"`
	Device uint64 `json:"device"`
	Inode uint64 `json:"inode"`
	Before []byte `json:"before"`
	After []byte `json:"after"`
	Images []clearImage `json:"images"`
	Incomplete []string `json:"incomplete"`
}
type historyJournal struct {
	Version int `json:"version"`
	Path string `json:"path"`
	Device uint64 `json:"device"`
	Inode uint64 `json:"inode"`
	Before []byte `json:"before"`
	After []byte `json:"after"`
}

func clearPlanPath(path string) string {
	sum := sha256.Sum256([]byte(path))
	return filepath.Join(filepath.Dir(path), fmt.Sprintf(".dragon-clipse-clear-%x.json", sum))
}

func clearPending(path string) (bool, error) {
	if clearPlanPath(path) == path {
		return false, fmt.Errorf("history conflicts with clear plan")
	}
	_, err := os.Lstat(clearPlanPath(path))
	if os.IsNotExist(err) {
		return false, nil
	}
	return err == nil, err
}

func requireNoClear(path string) error {
	pending, err := clearPending(path)
	if err != nil {
		return err
	}
	if pending {
		return fmt.Errorf("pending confirmed clear; rerun clipse -dragon-clear to resume or inspect %s", clearPlanPath(path))
	}
	return nil
}

// Validate before Init: upstream otherwise continues with partially decoded
// defaults after invalid JSON. Unknown fields are allowed, but nulls and
// case-insensitive aliases of known fields are rejected.
func ValidateClearConfig() error {
	home, err := os.UserConfigDir()
	if err != nil { return err }
	contents, err := os.ReadFile(filepath.Join(home, "clipse", "config.json"))
	if err != nil { return fmt.Errorf("read existing Clipse config: %w", err) }
	d := json.NewDecoder(bytes.NewReader(contents))
	if err := validateJSONValue(d); err != nil { return fmt.Errorf("invalid Clipse config: %w", err) }
	if _, err := d.Token(); err != io.EOF { return fmt.Errorf("Clipse config has trailing JSON") }
	if err := validateJSONStrings(contents); err != nil { return fmt.Errorf("invalid Clipse config: %w", err) }
	var raw map[string]json.RawMessage
	if err := json.Unmarshal(contents, &raw); err != nil || len(raw) == 0 { return fmt.Errorf("Clipse config must be a nonempty object") }
	known := []string{"allowDuplicates", "historyFile", "maxHistory", "deleteAfter", "logFile", "pollInterval", "maxEntryLength", "themeFile", "tempDir", "keyBindings", "imageDisplay", "excludedApps", "autoPaste", "enableMouse", "enableDescription"}
	for key, value := range raw {
		for _, canonical := range known {
			if strings.EqualFold(key, canonical) && key != canonical { return fmt.Errorf("ambiguous config field %q", key) }
			if key == canonical && bytes.Equal(bytes.TrimSpace(value), []byte("null")) { return fmt.Errorf("null config field %q", key) }
		}
	}
	var conf = defaultConfig()
	if err := json.Unmarshal(contents, &conf); err != nil { return fmt.Errorf("invalid Clipse config: %w", err) }
	if conf.HistoryFilePath == "" || conf.TempDirPath == "" { return fmt.Errorf("historyFile and tempDir must not be empty") }
	for _, key := range []string{"imageDisplay", "autoPaste", "keyBindings"} {
		if value, ok := raw[key]; ok {
			var fields map[string]json.RawMessage
			if err := json.Unmarshal(value, &fields); err != nil || fields == nil { return fmt.Errorf("invalid config %s", key) }
			for name, field := range fields {
				var names []string
				if key == "imageDisplay" { names = []string{"type", "scaleX", "scaleY", "heightCut"} }
				if key == "autoPaste" { names = []string{"enabled", "keybind", "buffer"} }
				if key == "keyBindings" && bytes.Equal(bytes.TrimSpace(field), []byte("null")) { return fmt.Errorf("null key binding %s", name) }
				for _, canonical := range names {
					if strings.EqualFold(name, canonical) && name != canonical { return fmt.Errorf("ambiguous config field %s.%s", key, name) }
					if name == canonical && bytes.Equal(bytes.TrimSpace(field), []byte("null")) { return fmt.Errorf("null config field %s.%s", key, name) }
				}
			}
		}
	}
	clearConfigSnapshot = append([]byte(nil), contents...)
	return nil
}

func ClearConfigUnchanged() error {
	home, err := os.UserConfigDir()
	if err != nil { return err }
	contents, err := os.ReadFile(filepath.Join(home, "clipse", "config.json"))
	if err != nil || !bytes.Equal(contents, clearConfigSnapshot) { return fmt.Errorf("Clipse config changed during confirmation; no clear started") }
	return nil
}

// Clear must not run upstream Init: it can create or rewrite files using a
// different configuration before the confirmed snapshot is checked.
func InitDragonClear() error {
	if err := ClearConfigUnchanged(); err != nil { return err }
	home, err := os.UserConfigDir()
	if err != nil { return err }
	conf := defaultConfig()
	if err := json.Unmarshal(clearConfigSnapshot, &conf); err != nil { return err }
	configDir := filepath.Join(home, "clipse")
	conf.HistoryFilePath = utils.ExpandRel(utils.ExpandHome(conf.HistoryFilePath), configDir)
	conf.TempDirPath = utils.ExpandRel(utils.ExpandHome(conf.TempDirPath), configDir)
	ClipseConfig = conf
	DragonClearRecovery = true
	return nil
}

func readPrivate(path string, limit int64, value interface{}) (os.FileInfo, error) {
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil { return nil, err }
	defer f.Close()
	info, err := f.Stat()
	if err != nil { return nil, err }
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 || info.Size() > limit {
		return nil, fmt.Errorf("untrusted record %s", path)
	}
	contents, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(contents)) > limit { return nil, fmt.Errorf("cannot read record %s", path) }
	check := json.NewDecoder(bytes.NewReader(contents))
	if err := validateJSONValue(check); err != nil { return nil, fmt.Errorf("invalid record %s", path) }
	if _, err := check.Token(); err != io.EOF { return nil, fmt.Errorf("invalid record %s", path) }
	if err := validateJSONStrings(contents); err != nil { return nil, fmt.Errorf("invalid record %s: %w", path, err) }
	decoder := json.NewDecoder(bytes.NewReader(contents))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(value); err != nil { return nil, fmt.Errorf("invalid record %s: %w", path, err) }
	switch record := value.(type) {
	case *imageEvidence:
		fields := []string{"version", "history", "image", "anchor", "device", "inode", "size", "sha256", "changeSeconds", "changeNanos", "entry"}
		if record.Version == 2 { fields = append(fields, "historyDevice", "historyInode", "historyGeneration") }
		object, err := requireRecordFields(contents, fields)
		if err != nil { return nil, fmt.Errorf("invalid creation record %s: %w", path, err) }
		if _, err := requireRecordFields(object["entry"], []string{"value", "recorded", "filePath", "pinned"}); err != nil { return nil, fmt.Errorf("invalid creation entry %s: %w", path, err) }
	case *imageIntent:
		fields := []string{"version", "history", "image", "anchor", "entry"}
		if record.Version == 2 { fields = append(fields, "historyDevice", "historyInode", "historyGeneration") }
		object, err := requireRecordFields(contents, fields)
		if err != nil { return nil, fmt.Errorf("invalid image intent %s: %w", path, err) }
		if _, err := requireRecordFields(object["entry"], []string{"value", "recorded", "filePath", "pinned"}); err != nil { return nil, fmt.Errorf("invalid intent entry %s: %w", path, err) }
	case *historyGeneration:
		if _, err := requireRecordFields(contents, []string{"version", "history", "device", "inode", "generation"}); err != nil { return nil, fmt.Errorf("invalid generation record %s: %w", path, err) }
	case *clearMarker:
		if _, err := requireRecordFields(contents, []string{"id", "device", "inode"}); err != nil { return nil, fmt.Errorf("invalid clear marker %s: %w", path, err) }
	}
	return info, nil
}

func requireRecordFields(contents []byte, fields []string) (map[string]json.RawMessage, error) {
	var object map[string]json.RawMessage
	if err := json.Unmarshal(contents, &object); err != nil || object == nil {
		return nil, fmt.Errorf("expected an object")
	}
	if len(object) != len(fields) {
		return nil, fmt.Errorf("missing or unknown fields")
	}
	for _, field := range fields {
		value, ok := object[field]
		if !ok || bytes.Equal(bytes.TrimSpace(value), []byte("null")) {
			return nil, fmt.Errorf("missing or null field %q", field)
		}
	}
	return object, nil
}

func validID(id string) bool {
	if len(id) != 32 { return false }
	_, err := hex.DecodeString(id)
	return err == nil && strings.ToLower(id) == id
}
func sameEntry(a, b ClipboardItem) bool {
	return a.Value == b.Value && a.Recorded == b.Recorded && a.FilePath == b.FilePath
}

// Claim keys must be the actual canonical store pathname, not a different
// spelling of the same path that would evade uniqueness counts.
func canonicalImagePath(dir, path string) bool {
	return filepath.IsAbs(path) && path == filepath.Join(dir, filepath.Base(path)) &&
		regexp.MustCompile(`^[0-9]{1,10}-[0-9]{1,10}\.png$`).MatchString(filepath.Base(path))
}

// History may contain an older spelling or a symlink to a provider image.
// Count each entry once per possible pathname, and refuse image removal when
// a relative or inaccessible reference cannot be resolved reliably.
func historyImageReferences(data ClipboardHistory) (map[string]int, bool) {
	refs := make(map[string]int)
	complete := true
	for _, item := range data.ClipboardHistory {
		if item.FilePath == "null" { continue }
		if !filepath.IsAbs(item.FilePath) {
			complete = false
			continue
		}
		clean := filepath.Clean(item.FilePath)
		refs[clean]++
		resolved, err := filepath.EvalSymlinks(item.FilePath)
		if err == nil {
			if resolved != clean { refs[resolved]++ }
		} else if !os.IsNotExist(err) {
			complete = false
		}
	}
	return refs, complete
}

func imagePathsMatch(dir, id string, r imageEvidence) bool {
	_, digestErr := hex.DecodeString(r.SHA256)
	bindingOK := r.Version == 1 && r.HistoryDevice == 0 && r.HistoryInode == 0 && r.HistoryGeneration == ""
	if r.Version == 2 {
		bindingOK = r.HistoryInode != 0 && validID(r.HistoryGeneration)
	}
	return validID(id) && bindingOK && r.Anchor == filepath.Join(dir, "anchor-"+id) &&
		canonicalImagePath(dir, r.Image) &&
		r.Entry.FilePath == r.Image && r.Size >= 0 && r.Size <= 128<<20 && len(r.SHA256) == 64 && digestErr == nil && strings.ToLower(r.SHA256) == r.SHA256
}

func intentMatchesEvidence(intent imageIntent, r imageEvidence) bool {
	return intent.Version == r.Version && intent.History == r.History &&
		intent.HistoryDevice == r.HistoryDevice && intent.HistoryInode == r.HistoryInode &&
		intent.HistoryGeneration == r.HistoryGeneration && intent.Image == r.Image &&
		intent.Anchor == r.Anchor && sameEntry(intent.Entry, r.Entry)
}

func verifyHistoryGeneration(dir string, r imageEvidence) error {
	if r.Version != 2 || !validID(r.HistoryGeneration) {
		return fmt.Errorf("image record has no history-generation binding")
	}
	var binding historyGeneration
	if _, err := readPrivate(filepath.Join(dir, "history-"+r.HistoryGeneration+".json"), 64<<10, &binding); err != nil {
		return err
	}
	if binding != (historyGeneration{1, r.History, r.HistoryDevice, r.HistoryInode, r.HistoryGeneration}) {
		return fmt.Errorf("history-generation record changed")
	}
	return nil
}
func imageInode(path string, r imageEvidence) (os.FileInfo, error) {
	info, err := os.Lstat(path)
	if err != nil { return nil, err }
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || !info.Mode().IsRegular() || st.Uid != uint32(os.Getuid()) || uint64(st.Dev) != r.Device || st.Ino != r.Inode {
		return nil, fmt.Errorf("image inode changed: %s", path)
	}
	return info, nil
}
// Content is only a change detector: deletion authority still requires the
// exclusive-creation record, unique history identity and anchored inode.
func verifyImageContent(path string, r imageEvidence) error {
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil { return err }
	defer f.Close()
	opened, err := f.Stat()
	if err != nil { return err }
	current, err := imageInode(path, r)
	if err != nil || !os.SameFile(opened, current) || opened.Size() != r.Size || opened.Mode().Perm() != 0600 || opened.Mode()&(os.ModeSetuid|os.ModeSetgid|os.ModeSticky) != 0 { return fmt.Errorf("image changed: %s", path) }
	attributes, err := unix.Flistxattr(int(f.Fd()), nil)
	if err != nil || attributes != 0 { return fmt.Errorf("image attributes require review: %s", path) }
	h := sha256.New()
	n, err := io.Copy(h, io.LimitReader(f, r.Size+1))
	if err != nil || n != r.Size || hex.EncodeToString(h.Sum(nil)) != r.SHA256 { return fmt.Errorf("image content changed: %s", path) }
	after, err := f.Stat()
	if err != nil || after.Size() != opened.Size() || !after.ModTime().Equal(opened.ModTime()) { return fmt.Errorf("image changed while read: %s", path) }
	return nil
}
func validPair(r imageEvidence) error {
	a, err := imageInode(r.Image, r)
	if err != nil { return err }
	b, err := imageInode(r.Anchor, r)
	if err != nil { return err }
	st := a.Sys().(*syscall.Stat_t)
	if !os.SameFile(a, b) || st.Nlink != 2 || st.Ctim.Sec != r.ChangeSeconds || st.Ctim.Nsec != r.ChangeNanos { return fmt.Errorf("image anchor or metadata changed") }
	return verifyImageContent(r.Image, r)
}

// A missing temp directory must not turn into a relative path in the current
// working directory. A dangling final symlink is not an empty directory.
func clearImageParent() (string, error) {
	parent, err := filepath.EvalSymlinks(ClipseConfig.TempDirPath)
	if err == nil {
		return parent, nil
	}
	if os.IsNotExist(err) {
		if _, statErr := os.Lstat(ClipseConfig.TempDirPath); os.IsNotExist(statErr) {
			return "", nil
		}
	}
	return "", fmt.Errorf("resolve image directory: %w", err)
}

// Upstream stored images directly in tempDir, without ownership records.
// Report image-looking entries there, even if no surviving history references
// them. Their names do not authorize removal, and the scan is not recursive.
func legacyImages(parent string) ([]string, error) {
	if parent == "" {
		return nil, nil
	}
	dir, err := os.Open(parent)
	if err != nil { return nil, err }
	entries, err := dir.ReadDir(16385)
	closeErr := dir.Close()
	if err != nil && err != io.EOF { return nil, err }
	if closeErr != nil { return nil, closeErr }
	if len(entries) > 16384 { return nil, fmt.Errorf("image directory exceeds 16384 entries; preserved") }
	var incomplete []string
	for _, entry := range entries {
		ext := strings.ToLower(filepath.Ext(entry.Name()))
		if ext == ".png" || ext == ".jpg" || ext == ".jpeg" ||
			ext == ".gif" || ext == ".webp" || ext == ".bmp" ||
			ext == ".tif" || ext == ".tiff" || ext == ".avif" {
			incomplete = append(incomplete, fmt.Sprintf("unproven image in temp directory %q preserved", filepath.Join(parent, entry.Name())))
		}
	}
	return incomplete, nil
}

type imageInodeKey struct {
	device uint64
	inode  uint64
}

// Claim indexing needs only the pathname and inode. An old incomplete record
// with an identifiable, different path must not block an unrelated orphan;
// it still cannot authorize its own deletion.
type imageClaimIntent imageIntent
type imageClaimEvidence imageEvidence

// Index claims for all histories sharing this image store. If a record cannot
// be read, its possible claim is unknown: image removal must not guess.
func imageClaims(dir string, entries []os.DirEntry) (map[string]int, map[string]int, map[imageInodeKey]int, bool) {
	intents := map[string]int{}
	records := map[string]int{}
	inodes := map[imageInodeKey]int{}
	complete := true
	for _, entry := range entries {
		name := entry.Name()
		switch {
		case strings.HasPrefix(name, "intent-") && strings.HasSuffix(name, ".json"):
			id := strings.TrimSuffix(strings.TrimPrefix(name, "intent-"), ".json")
			var intent imageClaimIntent
			if !validID(id) {
				complete = false
				continue
			}
			if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &intent); err != nil ||
				(intent.Version != 1 && intent.Version != 2) ||
				intent.History == "" || !canonicalImagePath(dir, intent.Image) ||
				intent.Anchor != filepath.Join(dir, "anchor-"+id) || intent.Entry.FilePath != intent.Image {
				complete = false
				continue
			}
			intents[intent.Image]++
		case strings.HasPrefix(name, "created-") && strings.HasSuffix(name, ".json"):
			id := strings.TrimSuffix(strings.TrimPrefix(name, "created-"), ".json")
			var record imageClaimEvidence
			if !validID(id) {
				complete = false
				continue
			}
			if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &record); err != nil ||
				(record.Version != 1 && record.Version != 2) || record.History == "" ||
				!canonicalImagePath(dir, record.Image) || record.Anchor != filepath.Join(dir, "anchor-"+id) ||
				record.Entry.FilePath != record.Image || record.Inode == 0 {
				complete = false
				continue
			}
			records[record.Image]++
			inodes[imageInodeKey{record.Device, record.Inode}]++
		}
	}
	return intents, records, inodes, complete
}

// Do not acquire another history lock while holding the store lock: its writer
// may already hold that history lock while waiting for this store. Cooperating
// image stores cannot add references while we hold the store lock. A journal,
// pending clear, changed identity or unreadable registered history is instead
// treated as unknown and prevents image removal.
func otherHistoryReferences(dir, path string, entries []os.DirEntry) (map[string]int, error) {
	refs := make(map[string]int)
	seen := make(map[string]bool)
	inspect := func(history string, binding *historyGeneration) error {
		if !filepath.IsAbs(history) || filepath.Clean(history) != history {
			return fmt.Errorf("invalid other history path %q", history)
		}
		if pending, err := clearPending(history); err != nil || pending {
			return fmt.Errorf("other history has a pending or unreadable clear: %s", history)
		}
		if err := requireNoJournal(history); err != nil { return err }
		data, f, _, err := readHistory(history)
		if err != nil { return fmt.Errorf("inspect other history %s: %w", history, err) }
		info, statErr := f.Stat()
		current, pathErr := os.Lstat(history)
		closeErr := f.Close()
		if statErr != nil || pathErr != nil || closeErr != nil || !os.SameFile(info, current) {
			return fmt.Errorf("other history changed: %s", history)
		}
		st, ok := info.Sys().(*syscall.Stat_t)
		if !ok || len(data.ClipboardHistory) > 4096 ||
			(binding != nil && (uint64(st.Dev) != binding.Device || st.Ino != binding.Inode ||
				data.DragonGeneration != binding.Generation)) {
			return fmt.Errorf("other history identity or generation changed: %s", history)
		}
		if pending, err := clearPending(history); err != nil || pending {
			return fmt.Errorf("other history has a pending or unreadable clear: %s", history)
		}
		if err := requireNoJournal(history); err != nil { return err }
		other, complete := historyImageReferences(data)
		if !complete { return fmt.Errorf("other history has unresolved image references: %s", history) }
		for image, count := range other { refs[image] += count }
		seen[history] = true
		return nil
	}
	for _, entry := range entries {
		name := entry.Name()
		if !strings.HasPrefix(name, "history-") || !strings.HasSuffix(name, ".json") { continue }
		id := strings.TrimSuffix(strings.TrimPrefix(name, "history-"), ".json")
		var binding historyGeneration
		if !validID(id) { return nil, fmt.Errorf("invalid history generation record %q", name) }
		if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &binding); err != nil { return nil, err }
		if binding.Version != 1 || binding.Generation != id || binding.Inode == 0 ||
			!filepath.IsAbs(binding.History) || filepath.Clean(binding.History) != binding.History {
			return nil, fmt.Errorf("invalid history generation record %q", name)
		}
		if binding.History == path { continue }
		if err := inspect(binding.History, &binding); err != nil { return nil, err }
	}
	// A v1 record may identify a live history without a generation receipt.
	// Its path is not deletion authority, but it is a reason to inspect that
	// history before deleting a differently owned image.
	for _, entry := range entries {
		name := entry.Name()
		var history string
		switch {
		case strings.HasPrefix(name, "intent-") && strings.HasSuffix(name, ".json"):
			var intent imageClaimIntent
			if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &intent); err != nil { return nil, err }
			history = intent.History
		case strings.HasPrefix(name, "created-") && strings.HasSuffix(name, ".json"):
			var record imageClaimEvidence
			if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &record); err != nil { return nil, err }
			history = record.History
		default:
			continue
		}
		if history == path || seen[history] { continue }
		if err := inspect(history, nil); err != nil { return nil, err }
	}
	return refs, nil
}

// Select unique live entries and generation-bound orphans. An absent entry is
// not ownership evidence: the complete intent, creation, anchor, generation,
// inode and unchanged content checks are all still required.
func planImages(path string, data ClipboardHistory, historyInfo os.FileInfo, storeLocked bool) ([]clearImage, []ClipboardItem, []string, error) {
	if len(data.ClipboardHistory) > 4096 { return nil, nil, nil, fmt.Errorf("history exceeds 4096 entries; preserved") }
	parent, err := clearImageParent()
	if err != nil { return nil, nil, nil, err }
	incomplete, err := legacyImages(parent)
	if err != nil { return nil, nil, nil, err }
	dir := filepath.Join(parent, ".dragon-clipse-images-v1")
	if parent == "" || !storeLocked {
		var keep []ClipboardItem
		for _, item := range data.ClipboardHistory {
			if item.FilePath != "null" { keep = append(keep, item); incomplete = append(incomplete, fmt.Sprintf("preserved image entry %q", item.FilePath)) }
		}
		if len(keep) != 0 { incomplete = append(incomplete, fmt.Sprintf("%d image entries have no provider provenance", len(keep))) }
		sort.Strings(incomplete)
		return nil, keep, incomplete, nil
	}
	if _, err := ownedImageDir(); err != nil { return nil, nil, nil, err }
	directory, err := os.Open(dir)
	if err != nil { return nil, nil, nil, err }
	entries, err := directory.ReadDir(16385)
	closeErr := directory.Close()
	if err != nil && err != io.EOF { return nil, nil, nil, err }
	if closeErr != nil { return nil, nil, nil, closeErr }
	if len(entries) > 16384 { return nil, nil, nil, fmt.Errorf("image store exceeds 16384 entries; preserved") }
	created := map[string]bool{}
	intents := map[string]bool{}
	known := map[string]bool{"owner":true, "store.lock":true}
	var historyStat *syscall.Stat_t
	if historyInfo != nil {
		historyStat, _ = historyInfo.Sys().(*syscall.Stat_t)
	}
	for _, entry := range entries {
		name := entry.Name()
		if strings.HasPrefix(name, "created-") && strings.HasSuffix(name, ".json") { created[strings.TrimSuffix(strings.TrimPrefix(name, "created-"), ".json")] = true; known[name] = true }
		if strings.HasPrefix(name, "intent-") && strings.HasSuffix(name, ".json") { intents[strings.TrimSuffix(strings.TrimPrefix(name, "intent-"), ".json")] = true; known[name] = true }
		if strings.HasPrefix(name, "history-") && strings.HasSuffix(name, ".json") {
			id := strings.TrimSuffix(strings.TrimPrefix(name, "history-"), ".json")
			var generation historyGeneration
			if validID(id) {
				if _, err := readPrivate(filepath.Join(dir, name), 64<<10, &generation); err == nil &&
					generation.Version == 1 && generation.Generation == id && generation.History != "" && generation.Inode != 0 {
					known[name] = true
					if generation.History == path {
						if historyStat == nil || generation.Device != uint64(historyStat.Dev) ||
							generation.Inode != historyStat.Ino || generation.Generation != data.DragonGeneration {
							incomplete = append(incomplete, "unreferenced history generation record "+id)
						}
					}
				}
			}
		}
	}
	intentClaims, recordClaims, inodeClaims, claimsComplete := imageClaims(dir, entries)
	references, referencesComplete := historyImageReferences(data)
	if !referencesComplete {
		incomplete = append(incomplete, "relative or inaccessible history image reference; images preserved")
	}
	otherReferences, otherErr := otherHistoryReferences(dir, path, entries)
	if otherErr != nil {
		incomplete = append(incomplete, fmt.Sprintf("other history requires review; images preserved: %s", otherErr))
	}
	matched := map[int]bool{}
	ambiguous := map[string]bool{}
	var selected []clearImage
	var selectedBytes int64
	for id := range intents {
		if !created[id] { incomplete = append(incomplete, "unpaired image creation intent "+id) }
	}
	for id := range created {
		var r imageEvidence
		var intent imageIntent
		if !validID(id) || !intents[id] { incomplete = append(incomplete, "unpaired image creation record "+id); continue }
		if _, err := readPrivate(filepath.Join(dir, "created-"+id+".json"), 64<<10, &r); err != nil { incomplete = append(incomplete, "invalid image record "+id); continue }
		if _, err := readPrivate(filepath.Join(dir, "intent-"+id+".json"), 64<<10, &intent); err != nil { incomplete = append(incomplete, "invalid image intent "+id); continue }
		if !imagePathsMatch(dir, id, r) || !intentMatchesEvidence(intent, r) { incomplete = append(incomplete, "inconsistent image record "+id); continue }
		known[filepath.Base(r.Image)] = true
		known[filepath.Base(r.Anchor)] = true
		known["clearing-"+id+".json"] = true
		known["cleared-"+id+".json"] = true
		if r.History != path { continue }
		var done clearMarker
		if _, err := readPrivate(filepath.Join(dir, "cleared-"+id+".json"), 4096, &done); err == nil {
			_, ie := os.Lstat(r.Image); _, ae := os.Lstat(r.Anchor)
			if done.ID == id && done.Device == r.Device && done.Inode == r.Inode && os.IsNotExist(ie) && os.IsNotExist(ae) { continue }
			incomplete = append(incomplete, "changed cleared image state "+id); continue
		} else if !os.IsNotExist(err) { incomplete = append(incomplete, "invalid image completion record "+id); continue }
		if _, err := os.Lstat(filepath.Join(dir, "clearing-"+id+".json")); err == nil {
			incomplete = append(incomplete, "unfinished image clear marker "+id); continue
		} else if !os.IsNotExist(err) {
			incomplete = append(incomplete, "cannot inspect image clear marker "+id); continue
		}
		if r.Version == 2 {
			if historyStat == nil { incomplete = append(incomplete, "image history is absent "+id); continue }
			if uint64(historyStat.Dev) != r.HistoryDevice || historyStat.Ino != r.HistoryInode ||
				data.DragonGeneration != r.HistoryGeneration || verifyHistoryGeneration(dir, r) != nil {
				incomplete = append(incomplete, "image history generation changed "+id); continue
			}
		}
		index, count, pathCount := -1, 0, references[r.Image]
		for i, item := range data.ClipboardHistory {
			if sameEntry(item, r.Entry) { index = i; count++ }
		}
		orphan := count == 0 && pathCount == 0
		if !referencesComplete || otherErr != nil || otherReferences[r.Image] != 0 || !claimsComplete || intentClaims[r.Image] != 1 || recordClaims[r.Image] != 1 ||
			inodeClaims[imageInodeKey{r.Device, r.Inode}] != 1 ||
			(orphan && r.Version != 2) ||
			(!orphan && (count != 1 || pathCount != 1 || matched[index])) {
			if matched[index] { ambiguous[r.Image] = true }
			incomplete = append(incomplete, "orphaned or ambiguous image record "+id); continue
		}
		if len(selected) >= 512 || selectedBytes+r.Size > 512<<20 { incomplete = append(incomplete, "image clear work limit reached; preserved "+id); continue }
		if err := validPair(r); err != nil { incomplete = append(incomplete, "changed image or anchor "+id); continue }
		selectedBytes += r.Size
		if !orphan {
			matched[index] = true
			r.Entry = data.ClipboardHistory[index] // include the current pinned state in the plan
		}
		selected = append(selected, clearImage{ID:id, Evidence:r, Orphan:orphan})
	}
	filtered := selected[:0]
	for _, img := range selected {
		if !ambiguous[img.Evidence.Image] { filtered = append(filtered, img) }
	}
	selected = filtered
	var keep []ClipboardItem
	for i, item := range data.ClipboardHistory {
		if item.FilePath != "null" && (!matched[i] || ambiguous[item.FilePath]) {
			keep = append(keep, item)
			incomplete = append(incomplete, fmt.Sprintf("preserved image entry %q", item.FilePath))
		}
	}
	for _, entry := range entries {
		if !known[entry.Name()] { incomplete = append(incomplete, fmt.Sprintf("unrecognized image-store entry %q preserved", entry.Name())) }
	}
	if len(keep) != 0 { incomplete = append(incomplete, fmt.Sprintf("%d image entries preserved without unique provenance", len(keep))) }
	sort.Strings(incomplete)
	return selected, keep, incomplete, nil
}

func planHistoryFile(path string, p clearPlan) (*os.File, []byte, error) {
	f, err := os.OpenFile(path, os.O_RDWR|syscall.O_NOFOLLOW, 0)
	if err != nil { return nil, nil, err }
	info, err := f.Stat()
	if err != nil { f.Close(); return nil, nil, err }
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || !info.Mode().IsRegular() || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 || uint64(st.Dev) != p.Device || st.Ino != p.Inode || info.Size() > 64<<20 {
		f.Close(); return nil, nil, fmt.Errorf("history inode does not match clear plan")
	}
	if err := sameHistory(path, f); err != nil { f.Close(); return nil, nil, err }
	if err := requireWritableMetadata(f, info); err != nil { f.Close(); return nil, nil, err }
	current, err := io.ReadAll(io.LimitReader(f, (64<<20)+1))
	if err != nil || len(current) > 64<<20 { f.Close(); return nil, nil, fmt.Errorf("history exceeds clear limit or cannot be read") }
	return f, current, nil
}

func validTransition(p clearPlan, dir string) error {
	if p.Version != 1 || !validID(p.ID) || len(p.Before) > 64<<20 || len(p.After) > 64<<20 || len(p.Images) > 512 { return fmt.Errorf("invalid or oversized clear plan") }
	before, err := decodeHistory(p.Before)
	if err != nil { return err }
	after, err := decodeHistory(p.After)
	if err != nil { return err }
	if before.DragonGeneration != after.DragonGeneration { return fmt.Errorf("clear changes history generation") }
	references, referencesComplete := historyImageReferences(before)
	if len(p.Images) != 0 && !referencesComplete { return fmt.Errorf("history image references cannot be resolved; preserve clear plan") }
	selected := map[ClipboardItem]bool{}
	ids := map[string]bool{}
	paths := map[string]bool{}
	orphans := map[string]bool{}
	var imageBytes int64
	for _, img := range p.Images {
		r := img.Evidence
		if ids[img.ID] || paths[r.Image] || !imagePathsMatch(dir, img.ID, r) || r.History != p.History { return fmt.Errorf("invalid clear image plan") }
		if r.Version == 2 && (r.HistoryDevice != p.Device || r.HistoryInode != p.Inode || r.HistoryGeneration != before.DragonGeneration) {
			return fmt.Errorf("clear image history generation changed")
		}
		if img.Orphan {
			if r.Version != 2 { return fmt.Errorf("orphan lacks generation-bound creation evidence") }
			if references[r.Image] != 0 { return fmt.Errorf("orphan image remains referenced by history") }
			orphans[r.Image] = true
		} else {
			if references[r.Image] != 1 { return fmt.Errorf("image history path is ambiguous") }
			if selected[r.Entry] { return fmt.Errorf("duplicate clear image selection") }
			selected[r.Entry] = true
		}
		imageBytes += r.Size
		if imageBytes > 512<<20 { return fmt.Errorf("clear image plan exceeds work limit") }
		ids[img.ID], paths[r.Image] = true, true
	}
	remaining := make([]ClipboardItem, 0, len(before.ClipboardHistory))
	found := map[ClipboardItem]int{}
	for _, item := range before.ClipboardHistory {
		if orphans[item.FilePath] { return fmt.Errorf("orphan image remains referenced by history") }
		if selected[item] { found[item]++; continue }
		if item.FilePath != "null" { remaining = append(remaining, item) }
	}
	for item := range selected { if found[item] != 1 { return fmt.Errorf("clear selection is not unique") } }
	if len(remaining) != len(after.ClipboardHistory) { return fmt.Errorf("clear history transition changed") }
	for i := range remaining { if remaining[i] != after.ClipboardHistory[i] { return fmt.Errorf("clear history transition changed") } }
	return nil
}

func evidenceStillMatches(dir string, img clearImage) error {
	var record imageEvidence
	var intent imageIntent
	if _, err := readPrivate(filepath.Join(dir, "created-"+img.ID+".json"), 64<<10, &record); err != nil { return err }
	if _, err := readPrivate(filepath.Join(dir, "intent-"+img.ID+".json"), 64<<10, &intent); err != nil { return err }
	r := img.Evidence
	if !imagePathsMatch(dir, img.ID, record) || record.Version != r.Version || record.History != r.History ||
		record.HistoryDevice != r.HistoryDevice || record.HistoryInode != r.HistoryInode ||
		record.HistoryGeneration != r.HistoryGeneration || record.Image != r.Image || record.Anchor != r.Anchor ||
		record.Device != r.Device || record.Inode != r.Inode || record.Size != r.Size ||
		record.SHA256 != r.SHA256 || record.ChangeSeconds != r.ChangeSeconds ||
		record.ChangeNanos != r.ChangeNanos || !sameEntry(record.Entry, r.Entry) || !intentMatchesEvidence(intent, record) {
		return fmt.Errorf("image provenance changed for %s", img.ID)
	}
	if r.Version == 2 {
		if err := verifyHistoryGeneration(dir, r); err != nil { return err }
	}
	return nil
}

// Recheck uniqueness on retry too: the durable plan is not permission to act
// after a conflicting or unreadable record has appeared in the shared store.
func requireUniqueImages(dir, history string, images []clearImage) error {
	if len(images) == 0 { return nil }
	directory, err := os.Open(dir)
	if err != nil { return err }
	entries, readErr := directory.ReadDir(16385)
	closeErr := directory.Close()
	if readErr != nil && readErr != io.EOF { return readErr }
	if closeErr != nil { return closeErr }
	if len(entries) > 16384 { return fmt.Errorf("image store exceeds 16384 entries; preserve clear plan") }
	intents, records, inodes, complete := imageClaims(dir, entries)
	if !complete { return fmt.Errorf("an image claim is unreadable or ambiguous; preserve clear plan") }
	other, err := otherHistoryReferences(dir, history, entries)
	if err != nil { return fmt.Errorf("other known history requires review; preserve clear plan: %w", err) }
	for _, img := range images {
		r := img.Evidence
		if other[r.Image] != 0 || intents[r.Image] != 1 || records[r.Image] != 1 || inodes[imageInodeKey{r.Device, r.Inode}] != 1 {
			return fmt.Errorf("image provenance is no longer unique: %s", img.ID)
		}
	}
	return nil
}

type clearMarker struct {
	ID string `json:"id"`
	Device uint64 `json:"device"`
	Inode uint64 `json:"inode"`
}
func markerMatches(path string, expected clearMarker) (bool, error) {
	var marker clearMarker
	_, err := readPrivate(path, 4096, &marker)
	if os.IsNotExist(err) { return false, nil }
	if err != nil { return false, err }
	if marker != expected { return false, fmt.Errorf("image clear marker changed: %s", path) }
	return true, nil
}

func syncMarker(path, dir string) error {
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil { return err }
	err = f.Sync()
	closeErr := f.Close()
	if err != nil { return err }
	if closeErr != nil { return closeErr }
	return syncDirectory(dir)
}

// The start marker is durable before unlinking either path. The anchor stays
// until the image pathname has been unlinked and the directory synced.
func finishImage(dir string, img clearImage) error {
	if err := evidenceStillMatches(dir, img); err != nil { return err }
	r := img.Evidence
	mark := clearMarker{img.ID, r.Device, r.Inode}
	start := filepath.Join(dir, "clearing-"+img.ID+".json")
	done := filepath.Join(dir, "cleared-"+img.ID+".json")
	finished, err := markerMatches(done, mark)
	if err != nil { return err }
	started, err := markerMatches(start, mark)
	if err != nil { return err }
	if finished {
		_, ie := os.Lstat(r.Image); _, ae := os.Lstat(r.Anchor)
		if !started || !os.IsNotExist(ie) || !os.IsNotExist(ae) { return fmt.Errorf("finished image state changed: %s", img.ID) }
		return syncMarker(done, dir)
	}
	if !started {
		if err := validPair(r); err != nil { return err }
		content, err := json.Marshal(mark)
		if err != nil { return err }
		if err := writeImageRecord(start, content); err != nil { return err }
	}
	// A previous attempt may have created the marker but failed before its
	// file or directory sync. Make it durable before unlinking anything.
	if err := syncMarker(start, dir); err != nil { return err }
	image, imageErr := imageInode(r.Image, r)
	anchor, anchorErr := imageInode(r.Anchor, r)
	if imageErr == nil && anchorErr == nil {
		if err := validPair(r); err != nil { return err }
		st := image.Sys().(*syscall.Stat_t)
		if !os.SameFile(image, anchor) || st.Nlink != 2 { return fmt.Errorf("image links changed: %s", img.ID) }
		if err := os.Remove(r.Image); err != nil { return err }
		if err := syncDirectory(dir); err != nil { return err }
		imageErr = os.ErrNotExist
	} else if imageErr != nil && !os.IsNotExist(imageErr) { return imageErr }
	if !os.IsNotExist(imageErr) { return fmt.Errorf("unexpected image state: %s", img.ID) }
	if _, err := os.Lstat(r.Image); !os.IsNotExist(err) { return fmt.Errorf("image pathname reappeared or cannot be inspected: %s", img.ID) }
	// Also sync when resuming after unlink succeeded but its sync failed.
	if err := syncDirectory(dir); err != nil { return err }
	if anchorErr == nil {
		anchor, err = imageInode(r.Anchor, r)
		if err != nil { return err }
		if anchor.Sys().(*syscall.Stat_t).Nlink != 1 { return fmt.Errorf("image anchor has unexpected links: %s", img.ID) }
		if err := verifyImageContent(r.Anchor, r); err != nil { return err }
		if err := os.Remove(r.Anchor); err != nil { return err }
		if err := syncDirectory(dir); err != nil { return err }
	} else if !os.IsNotExist(anchorErr) { return anchorErr }
	if _, err := os.Lstat(r.Image); !os.IsNotExist(err) { return fmt.Errorf("image pathname reappeared: %s", img.ID) }
	if _, err := os.Lstat(r.Anchor); !os.IsNotExist(err) { return fmt.Errorf("image anchor reappeared: %s", img.ID) }
	if err := syncDirectory(dir); err != nil { return err }
	content, err := json.Marshal(mark)
	if err != nil { return err }
	return writeImageRecord(done, content)
}

// A partial WriteAt can only have replaced a prefix of the original bytes.
func isPartialPublication(current, before, after []byte) bool {
	if bytes.Equal(current, before) || bytes.Equal(current, after) { return true }
	if len(current) > len(before) {
		return len(current) <= len(after) && bytes.Equal(current, after[:len(current)])
	}
	if len(current) != len(before) { return false }
	prefix := 0
	for prefix < len(current) && prefix < len(after) && current[prefix] == after[prefix] { prefix++ }
	suffix := len(before)
	for suffix > 0 && current[suffix-1] == before[suffix-1] { suffix-- }
	return suffix <= prefix
}

func completeHistory(path string, p clearPlan) error {
	f, current, err := planHistoryFile(path, p)
	if err != nil { return err }
	defer f.Close()
	jpath := journalPath(path)
	var j historyJournal
	jinfo, err := readPrivate(jpath, 1<<30, &j)
	if os.IsNotExist(err) {
		// A previous write may have reached the final bytes but failed fsync
		// or journal cleanup. Persist both before removing the clear plan.
		if bytes.Equal(current, p.After) {
			if err := f.Sync(); err != nil { return err }
			return syncDirectory(filepath.Dir(path))
		}
		if !bytes.Equal(current, p.Before) { return fmt.Errorf("history changed during clear; preserve plan") }
		data, err := decodeHistory(p.After)
		if err != nil { return err }
		return publishHistory(path, f, p.Before, data)
	}
	if err != nil { return fmt.Errorf("history journal needs review: %w", err) }
	if j.Version != 1 || j.Path != path || j.Device != p.Device || j.Inode != p.Inode || !bytes.Equal(j.Before, p.Before) || !bytes.Equal(j.After, p.After) || !isPartialPublication(current, p.Before, p.After) {
		return fmt.Errorf("history journal does not match clear plan; preserve both")
	}
	if err := syncMarker(jpath, filepath.Dir(path)); err != nil { return err }
	if err := sameHistory(path, f); err != nil { return err }
	if _, err := f.WriteAt(p.After, 0); err != nil { return err }
	if err := f.Truncate(int64(len(p.After))); err != nil { return err }
	if err := f.Sync(); err != nil { return err }
	if err := sameHistory(path, f); err != nil { return err }
	currentInfo, err := os.Lstat(jpath)
	if err != nil || !os.SameFile(jinfo, currentInfo) { return fmt.Errorf("history journal changed; preserve it") }
	if err := os.Remove(jpath); err != nil { return err }
	return syncDirectory(filepath.Dir(path))
}

func requireAbsentImageStore(parent, dir string) error {
	currentParent, err := clearImageParent()
	if err != nil { return err }
	if currentParent != parent { return fmt.Errorf("image directory changed; retry confirmed clear") }
	if parent == "" { return nil }
	if _, err := os.Lstat(dir); !os.IsNotExist(err) {
		return fmt.Errorf("image store appeared or cannot be inspected; retry confirmed clear")
	}
	return nil
}

// ClearConfirmed removes text and uniquely proven images, including pinned
// entries. A pending plan is resumed, never replaced, under the same lock.
func ClearConfirmed() error {
	path, err := historyPath()
	if err != nil { return err }
	lock, err := historyLock(path)
	if err != nil { return err }
	defer unlockHistory(lock)
	parent, err := clearImageParent()
	if err != nil { return err }
	dir := filepath.Join(parent, ".dragon-clipse-images-v1")
	storeLocked := false
	if parent != "" {
		if _, statErr := os.Lstat(dir); statErr == nil {
			if _, err := ownedImageDir(); err != nil { return err }
			storeLock, err := imageStoreLock(dir)
			if err != nil { return err }
			defer unlockHistory(storeLock)
			storeLocked = true
		} else if !os.IsNotExist(statErr) {
			return statErr
		}
	}
	pending, err := clearPending(path)
	if err != nil { return err }
	var p clearPlan
	var planInfo os.FileInfo
	if pending {
		planInfo, err = readPrivate(clearPlanPath(path), 1<<30, &p)
		if err != nil { return fmt.Errorf("clear plan needs review: %w", err) }
	} else {
		if err := requireNoJournal(path); err != nil { return err }
		data, history, before, err := readHistory(path)
		if os.IsNotExist(err) {
			_, _, incomplete, scanErr := planImages(path, ClipboardHistory{}, nil, storeLocked)
			if scanErr != nil { return scanErr }
			if !storeLocked {
				if err := requireAbsentImageStore(parent, dir); err != nil { return err }
			}
			if len(incomplete) != 0 { return fmt.Errorf("history is absent; images preserved: %s", strings.Join(incomplete, "; ")) }
			return nil
		}
		if err != nil { return err }
		info, statErr := history.Stat()
		history.Close()
		if statErr != nil { return statErr }
		st := info.Sys().(*syscall.Stat_t)
		images, keep, incomplete, err := planImages(path, data, info, storeLocked)
		if err != nil { return err }
		if !storeLocked {
			if err := requireAbsentImageStore(parent, dir); err != nil { return err }
		}
		after, err := json.Marshal(ClipboardHistory{ClipboardHistory: append([]ClipboardItem{}, keep...), DragonGeneration: data.DragonGeneration})
		if err != nil { return err }
		var nonce [16]byte
		if _, err := rand.Read(nonce[:]); err != nil { return err }
		p = clearPlan{Version:1, ID:hex.EncodeToString(nonce[:]), History:path, Device:uint64(st.Dev), Inode:st.Ino, Before:before, After:after, Images:images, Incomplete:incomplete}
		if err := validTransition(p, dir); err != nil { return err }
		content, err := json.Marshal(p)
		if err != nil { return err }
		if err := writeImageRecord(clearPlanPath(path), content); err != nil { return fmt.Errorf("prepare clear plan: %w", err) }
		planInfo, err = readPrivate(clearPlanPath(path), 1<<30, &p)
		if err != nil { return err }
	}
	if p.History != path { return fmt.Errorf("clear plan has a different history") }
	if len(p.Images) != 0 {
		if !storeLocked { return fmt.Errorf("image store is absent; preserve clear plan") }
		if _, err := os.Lstat(dir); err != nil { return fmt.Errorf("image store changed: %w", err) }
		if _, err := ownedImageDir(); err != nil { return err }
	}
	if err := validTransition(p, dir); err != nil { return err }
	// Verify the same inode and a recognized history phase before any unlink.
	f, current, err := planHistoryFile(path, p)
	if err != nil { return err }
	f.Close()
	var j historyJournal
	_, jerr := readPrivate(journalPath(path), 1<<30, &j)
	if jerr == nil {
		if j.Version != 1 || j.Path != path || j.Device != p.Device || j.Inode != p.Inode || !bytes.Equal(j.Before, p.Before) || !bytes.Equal(j.After, p.After) || !isPartialPublication(current, p.Before, p.After) { return fmt.Errorf("history journal does not match pending clear") }
	} else if !os.IsNotExist(jerr) || (!bytes.Equal(current, p.Before) && !bytes.Equal(current, p.After)) {
		return fmt.Errorf("history state changed during pending clear; preserve plan")
	}
	currentPlan, err := os.Lstat(clearPlanPath(path))
	if err != nil || !os.SameFile(planInfo, currentPlan) { return fmt.Errorf("clear plan changed; preserve for review") }
	// An earlier attempt may have created a complete plan but failed to sync
	// it. It must be durable before any image can be unlinked.
	if err := syncMarker(clearPlanPath(path), filepath.Dir(path)); err != nil { return err }
	if err := requireUniqueImages(dir, path, p.Images); err != nil { return err }
	for _, img := range p.Images {
		if err := finishImage(dir, img); err != nil { return fmt.Errorf("clear incomplete at image %s; rerun confirmed clear: %w", img.ID, err) }
	}
	if !storeLocked {
		if err := requireAbsentImageStore(parent, dir); err != nil { return err }
	}
	if err := completeHistory(path, p); err != nil { return fmt.Errorf("clear history incomplete; rerun confirmed clear: %w", err) }
	if !storeLocked {
		if err := requireAbsentImageStore(parent, dir); err != nil { return err }
	}
	currentPlan, err = os.Lstat(clearPlanPath(path))
	if err != nil || !os.SameFile(planInfo, currentPlan) { return fmt.Errorf("clear plan changed; preserve for review") }
	if err := os.Remove(clearPlanPath(path)); err != nil { return err }
	if err := syncDirectory(filepath.Dir(path)); err != nil { return err }
	if len(p.Incomplete) != 0 { return fmt.Errorf("partial clear: %s", strings.Join(p.Incomplete, "; ")) }
	return nil
}
